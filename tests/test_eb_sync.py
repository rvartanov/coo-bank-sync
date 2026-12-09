"""Offline tests: geen netwerk, geen echte sleutels. Draai met: python3 -m unittest -v"""
import base64, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eb_sync  # noqa: E402


def pad(x):
    return x + "=" * (-len(x) % 4)


class TestJwt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.key = os.path.join(cls.tmp, "test.pem")
        cls.pub = os.path.join(cls.tmp, "test.pub")
        subprocess.run(["openssl", "genrsa", "-out", cls.key, "2048"], check=True, capture_output=True)
        subprocess.run(["openssl", "rsa", "-in", cls.key, "-pubout", "-out", cls.pub], check=True, capture_output=True)

    def test_jwt_header_claims_and_signature(self):
        tok = eb_sync.jwt({"app_id": "test-app", "key": self.key})
        h, b, s = tok.split(".")
        head = json.loads(base64.urlsafe_b64decode(pad(h)))
        body = json.loads(base64.urlsafe_b64decode(pad(b)))
        self.assertEqual(head, {"typ": "JWT", "alg": "RS256", "kid": "test-app"})
        self.assertEqual(body["iss"], "enablebanking.com")
        self.assertEqual(body["aud"], "api.enablebanking.com")
        self.assertLessEqual(body["exp"] - body["iat"], 86400)
        sig = os.path.join(self.tmp, "sig")
        with open(sig, "wb") as f:
            f.write(base64.urlsafe_b64decode(pad(s)))
        r = subprocess.run(["openssl", "dgst", "-sha256", "-verify", self.pub, "-signature", sig],
                           input=(h + "." + b).encode(), capture_output=True)
        self.assertIn(b"Verified OK", r.stdout)

    def test_key_from_environment(self):
        with open(self.key) as f:
            pem = f.read()
        env = {"EB_APP_ID": "env-app", "EB_PRIVATE_KEY": pem.replace("\n", "\\n")}
        with mock.patch.dict(os.environ, env):
            conf = eb_sync.need_conf()
            self.assertEqual(conf["app_id"], "env-app")
            self.assertTrue(eb_sync.jwt(conf).count(".") == 2)


class TestFlat(unittest.TestCase):
    def test_debit_is_negative_and_uses_creditor(self):
        t = {"transaction_amount": {"amount": "12.50", "currency": "EUR"}, "credit_debit_indicator": "DBIT",
             "booking_date": "2026-12-02", "creditor": {"name": "Winkel"},
             "creditor_account": {"iban": "NL00TEST0000000000"}, "remittance_information": ["boodschappen"],
             "entry_reference": "abc"}
        r = eb_sync.flat("Bank", {"iban": "NL00TEST0123456789", "name": None}, t)
        self.assertEqual(r["bedrag"], -12.5)
        self.assertEqual(r["tegenpartij"], "Winkel")
        self.assertEqual(r["id"], "abc")

    def test_credit_is_positive_and_uses_debtor(self):
        t = {"transaction_amount": {"amount": "100", "currency": "EUR"}, "credit_debit_indicator": "CRDT",
             "value_date": "2026-12-03", "debtor": {"name": "Werkgever"}}
        r = eb_sync.flat("Bank", {"iban": None, "name": "Rekening"}, t)
        self.assertEqual(r["bedrag"], 100.0)
        self.assertEqual(r["tegenpartij"], "Werkgever")
        self.assertEqual(r["datum"], "2026-12-03")


class TestLinkFinish(unittest.TestCase):
    def test_rejects_unknown_state(self):
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(eb_sync, "PENDING", os.path.join(d, "p.json")):
            with self.assertRaises(SystemExit):
                eb_sync.finish_link({}, "https://localhost:8765/callback?code=x&state=onbekend")


if __name__ == "__main__":
    unittest.main()
