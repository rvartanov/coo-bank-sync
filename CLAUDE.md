# coo-bank-sync

Klein hulpmiddel dat banktransacties ophaalt via Enable Banking (alleen-lezen). Zie README.md.

- Deze repo is **openbaar**. Nooit sleutels, session_id's, IBAN's, namen, bedragen of andere persoonlijke gegevens committen, ook niet in tests, issues of PR-teksten. Gebruik verzonnen voorbeelden.
- Alleen Python-standaardbibliotheek plus `openssl`. Voeg geen afhankelijkheden toe zonder reden.
- Alleen-lezen houden: geen endpoints voor betalingen (`/payments`) toevoegen.
- Draai `python3 -m unittest discover -s tests -v` voor elke PR. Tests mogen geen netwerk gebruiken.
- Antwoord in het Nederlands.
