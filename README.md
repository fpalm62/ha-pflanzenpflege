<p align="center"><img src="assets/leaf.svg" width="96" alt="Blatt-Logo"></p>

# Pflanzenpflege für Home Assistant

[![Repository in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=fpalm62&repository=ha-pflanzenpflege&category=integration)
[![Integration zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pflanzenpflege)

Der erste Button öffnet das Repository im Marketplace (HACS) deiner Home-Assistant-Instanz, der zweite startet die Einrichtung, sobald die Integration installiert ist. Beide benötigen einmalig die Adresse deiner Instanz auf [my.home-assistant.io](https://my.home-assistant.io).

Eine Home-Assistant-Integration für Gieß-, Dünge-, Umtopf- und Gesundheitshinweise zu Zimmerpflanzen. Langfristiges Ziel: Hinweise, die Temperatur und Luftfeuchte des jeweiligen Raums berücksichtigen.

*English: a Home Assistant custom integration for plant care reminders (watering, fertilizing, repotting, health), aiming to account for room temperature and humidity.*

## Status

Frühe Entwicklung (v0.3.0). Nicht für den produktiven Einsatz gedacht.

Aktuell vorhanden:
- Pflanzen als Unterkonfigurationen (Name, Art, Wasserbedarf, Standort drinnen oder draußen, Bereich, Topf, Licht, Substrat, Drainage, Kaufdatum, Herkunft, Giftigkeit, optional eigene Sensoren)
- Zwei Sensoren pro Pflanze: "Nächstes Gießen" und "Nächstes Düngen"
- Klimaabhängiges Gießintervall, siehe unten
- Eine Todo-Liste "Pflegeaufgaben" mit allen fälligen Aufgaben, nach Raum und dann Pflanze sortiert. Abhaken trägt die Pflege ein.
- Pflanzen draußen: Klima aus der Wetter-Entität, Regen siehe unten
- Service `pflanzenpflege.log_care` zum Eintragen von Pflegeaktionen
- Historie im Home-Assistant-Speicher

### Gießintervall

`Intervall = Basis x Temperatur x Luftfeuchte x Topf x Material x Substrat x Drainage x Licht x Jahreszeit`, begrenzt auf das 0,5- bis 3-fache der Basis.

- Basis nach Wasserbedarf: trocken 18, mäßig 9, feucht 5 Tage
- Temperatur: Referenz 20 °C, 4 % pro Grad (Faktor 0,7 bis 1,3)
- Luftfeuchte: Referenz 50 % (Faktor 0,85 bis 1,15)
- Temperatur und Feuchte kommen aus dem Bereich der Pflanze oder aus eigenen Sensoren und werden über etwa sieben Tage geglättet. Ohne Sensor gilt der Faktor 1,0, die Entität zeigt dann `no_climate_data`.
- Düngen: alle 28 Tage (Licht wirkt mit), nur von März bis September

### Pflanzen draußen

- Temperatur und Luftfeuchte kommen, falls kein Sensor gewählt ist, aus der Wetter-Entität (pro Pflanze wählbar, sonst der Standard aus den Optionen der Integration, sonst die erste gefundene).
- **Regen zählt als Gießen:** Aus einem Regenintensitäts-Sensor (mm/h) wird die Regenmenge der letzten 24 Stunden aufsummiert. Ab 5 mm gilt die Pflanze als gegossen und das Intervall beginnt neu. Der Sensor ist pro Pflanze wählbar, sonst gilt der Standard aus den Optionen. Ein reiner Nass/Trocken-Sensor kennt keine Menge und reicht dafür nicht.
- **Vorhersage verschiebt den Termin:** Wird in den nächsten 24 Stunden Regen erwartet (Wetterlage, Niederschlagsmenge ab 0,5 mm oder Wahrscheinlichkeit ab 60 %) oder regnet es laut Sensor gerade, wird ein fälliges Gießen um einen Tag verschoben, insgesamt höchstens zwei Tage.
- **Regengeschützte** (überdachte) Pflanzen ignorieren Regen und Vorhersage.

Alle Zahlen sind Startannahmen aus Faustregeln und nicht wissenschaftlich geprüft. Die Sensoren zeigen die verwendeten Faktoren als Attribute.

## Geplant

1. Gießlogik lernend über Rückmeldungen ("zu früh", "zu spät")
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
