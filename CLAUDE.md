# Hinweise für die Arbeit an diesem Repository

Dieses Repository ist **öffentlich**. Nichts hineinschreiben, was nicht öffentlich sein soll:

- keine E-Mail-Adressen, Namen oder sonstigen persönlichen Angaben der Nutzer:innen
- keine Zugangsdaten, Tokens, API-Keys, URLs mit Geheimnissen
- keine IP-Adressen, Hostnamen oder Netzwerkdetails
- keine echten Entity-IDs, Bereichs-, Geräte- oder Pflanzennamen aus einer privaten Home-Assistant-Instanz (in Tests und Doku neutrale Beispielwerte nutzen)
- keine Links zu privaten Sitzungen oder Chats in Commit-Nachrichten, Issues oder Dateien
- keine Modellnamen oder interne Werkzeugdetails in Commits, Code oder Doku

Vor jedem Commit prüfen: `git diff --cached` auf solche Inhalte durchsehen.

Lizenz: AGPL-3.0. Neue Abhängigkeiten müssen damit kompatibel sein.

Versionierung: Semantic Versioning. Die Version in `custom_components/pflanzenpflege/manifest.json` entspricht dem Release-Tag (`v0.1.0`). Vor jedem Release Version erhöhen, Tests ausführen und in `CHANGELOG.md` einen Abschnitt `## [x.y.z] - Datum` anlegen (wird vom Workflow als Versionshinweise übernommen). Tag und GitHub-Release erstellt der Workflow `.github/workflows/release.yml` automatisch, sobald die Manifest-Version auf `main` steigt.
