# Pflanzenpflege für Home Assistant

Eine Home-Assistant-Integration für Gieß-, Dünge-, Umtopf- und Gesundheitshinweise zu Zimmerpflanzen. Langfristiges Ziel: Hinweise, die Temperatur und Luftfeuchte des jeweiligen Raums berücksichtigen.

*English: a Home Assistant custom integration for plant care reminders (watering, fertilizing, repotting, health), aiming to account for room temperature and humidity.*

## Status

Frühe Entwicklung (v0.0.1). Nicht für den produktiven Einsatz gedacht.

Aktuell vorhanden:
- Pflanzen als Unterkonfigurationen (Name, Art, Bereich, Topf, Licht, Substrat, Drainage, Kaufdatum, Herkunft, Giftigkeit)
- Zwei Sensoren pro Pflanze: "Nächstes Gießen" und "Nächstes Düngen" (derzeit feste Intervalle von 7 und 30 Tagen)
- Service `pflanzenpflege.log_care` zum Eintragen von Pflegeaktionen
- Historie im Home-Assistant-Speicher

## Geplant

1. Klimaabhängige Gießlogik (Temperatur und Luftfeuchte des Bereichs, Topf, Substrat, Licht, Jahreszeit), später lernend über Rückmeldungen
2. Artdaten über OpenPlantbook und weitere Quellen, eigene Profile
3. Ausgabe über Todo-Listen, Push-Benachrichtigungen mit Aktionsbuttons und eine Dashboard-Karte
4. Umtopfen und Schädlings- bzw. Gesundheitschecks
5. Erfassung von Pflanzen über ein Foto

## Installation

Über HACS (bzw. den Home-Assistant-Marketplace) als benutzerdefiniertes Repository:

1. Repository `fpalm62/ha-pflanzenpflege` mit der Kategorie *Integration* hinzufügen
2. Integration herunterladen und Home Assistant neu starten
3. Unter Einstellungen > Geräte & Dienste die Integration "Pflanzenpflege" hinzufügen
4. Pflanzen über "Pflanze hinzufügen" anlegen

Manuell: den Ordner `custom_components/pflanzenpflege` nach `/config/custom_components/` kopieren.

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```

## Mitwirken

Issues und Pull Requests sind willkommen. Bitte keine persönlichen Daten, Zugangsdaten oder Details zum eigenen Netzwerk in Issues, Logs oder Code posten.

## Lizenz

[GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0)
