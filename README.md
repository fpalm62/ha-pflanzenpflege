<p align="center"><img src="assets/leaf.svg" width="96" alt="Blatt-Logo"></p>

# Pflanzenpflege für Home Assistant

[![Repository in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=fpalm62&repository=ha-pflanzenpflege&category=integration)
[![Integration zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pflanzenpflege)

Der erste Button öffnet das Repository im Marketplace (HACS) deiner Home-Assistant-Instanz, der zweite startet die Einrichtung, sobald die Integration installiert ist. Beide benötigen einmalig die Adresse deiner Instanz auf [my.home-assistant.io](https://my.home-assistant.io).

Eine Home-Assistant-Integration für Gieß-, Dünge-, Umtopf- und Gesundheitshinweise zu Zimmerpflanzen. Langfristiges Ziel: Hinweise, die Temperatur und Luftfeuchte des jeweiligen Raums berücksichtigen.

*English: a Home Assistant custom integration for plant care reminders (watering, fertilizing, repotting, health), aiming to account for room temperature and humidity.*

## Status

Frühe Entwicklung (v0.11.0). Nicht für den produktiven Einsatz gedacht.

Aktuell vorhanden:
- Pflanzen als Unterkonfigurationen (Name, Art, Wasserbedarf, Standort drinnen oder draußen, Bereich, Topf, Licht, Substrat, Drainage, Kaufdatum, zuletzt gegossen, Herkunft, Giftigkeit, optional eigene Sensoren)
- Zwei Sensoren pro Pflanze: "Nächstes Gießen" und "Nächstes Düngen"
- Klimaabhängiges Gießintervall, siehe unten
- Eine Todo-Liste "Pflegeaufgaben" mit allen fälligen Aufgaben, nach Raum und dann Pflanze sortiert. Abhaken trägt die Pflege ein.
- Pflanzen draußen: Klima aus der Wetter-Entität, Regen siehe unten
- Service `pflanzenpflege.log_care` zum Eintragen von Pflegeaktionen
- Historie im Home-Assistant-Speicher
- Tägliche Push-Erinnerung pro Raum mit Aktionsbuttons, Buttons "Gegossen" und "Gedüngt" pro Pflanze, siehe unten
- Optional: Artdaten aus OpenPlantbook (Artsuche, Wasserbedarf-Vorschlag, Hinweise, Pflegetexte), siehe unten

### Gießintervall

`Intervall = Basis x Temperatur x Luftfeuchte x Topf x Material x Substrat x Drainage x Licht x Jahreszeit`, begrenzt auf das 0,5- bis 3-fache der Basis.

- Basis nach Wasserbedarf: trocken 18, mäßig 9, feucht 5 Tage
- Temperatur: Referenz 20 °C, 4 % pro Grad (Faktor 0,7 bis 1,3)
- Luftfeuchte: Referenz 50 % (Faktor 0,85 bis 1,15)
- Temperatur und Feuchte kommen aus dem Bereich der Pflanze oder aus eigenen Sensoren und werden über etwa sieben Tage geglättet. Ohne Sensor gilt der Faktor 1,0, die Entität zeigt dann `no_climate_data`.
- Düngen: alle 28 Tage (Licht wirkt mit), nur von März bis September

### Lernen aus Rückmeldungen

Das berechnete Gießintervall lässt sich pro Pflanze anpassen. Dafür gibt es zwei Wege:

- **Pro Pflanze:** Bei mehreren Pflanzen im Raum kommt die Rückfrage nacheinander für jede einzelne, mit "Zu früh", "Zu spät" und "Passt".
- **Buttons:** Pro Pflanze die Entitäten "Zu früh" (Intervall war zu kurz, die Erde war noch feucht) und "Zu spät" (die Pflanze war schon trocken).
- **Push:** Nach "Alle gegossen" fragt eine zweite Nachricht, ob der Termin gepasst hat. Keine Antwort heißt "passt". Die Frage lässt sich in den Optionen abschalten.

Jede Rückmeldung ändert den Lernfaktor der Pflanze um 10 Prozent (Bereich 0,5 bis 2,0), "zu früh" verlängert das Intervall, "zu spät" verkürzt es. Pro Gießen zählt nur eine Antwort. Eine andere Antwort für dasselbe Gießen ersetzt die erste, dieselbe Antwort noch einmal wird ignoriert. Der Faktor steht im Attribut `learned_factor`, die Zahl der Antworten in `feedback_count`. Die Zahlen sind Startannahmen.

### Hydro-Pflanzen

Bei Substrat "Hydro" gelten andere Aufgaben: Der Gieß-Sensor steht für "Wasser nachfüllen" (Basis trocken 10, mäßig 7, feucht 5 Tage, nur Temperatur, Luftfeuchte und Jahreszeit wirken mit), der Dünge-Sensor für "Lösung wechseln" (alle 28 Tage, ohne Saison). Topf, Material, Drainage und Licht spielen keine Rolle. Die Attribute zeigen `mode: hydro_refill` bzw. `hydro_solution`. Die Zahlen sind Startannahmen.

### Düngung

Das Düngeintervall ist 28 Tage (Licht wirkt mit, nur März bis September) und lernt wie das Gießen: Die Buttons "Düngen zu früh" und "Düngen zu spät" sowie die Rückfrage nach "Alle gedüngt" ändern einen eigenen Faktor um 10 Prozent. Der Text der Art zur Düngung steht, falls OpenPlantbook ihn liefert, im Attribut `species_care`.

### Umtopfen

Der Sensor "Nächstes Umtopfen" nennt den Termin zwei Jahre nach dem letzten Umtopfen (oder dem Kaufdatum bzw. dem Anlegen der Pflanze), nur von März bis September. Fällige Termine stehen in der Todo-Liste und in der Push-Nachricht. Mit dem Button "Umgetopft" oder dem Service `pflanzenpflege.log_care` (Typ `repotted`, optional mit `pot_diameter_cm`) wird das Umtopfen eingetragen, ein neuer Topfdurchmesser wird in die Pflanze übernommen.

### Schädlinge und Gesundheit

Über `pflanzenpflege.log_care` mit den Typen `pest_found`, `illness_found`, `pest_treated` und `checked` hältst du Beobachtungen mit Notiz fest. Es gibt dazu keine Erinnerungen. Die letzten fünf Einträge stehen im Attribut `health_log` des Gieß-Sensors, den ganzen Verlauf liefert der Service `pflanzenpflege.get_history` (mit Antwortdaten, optional nach Typ gefiltert).

### Pflanzen draußen

- Temperatur und Luftfeuchte kommen, falls kein Sensor gewählt ist, aus der Wetter-Entität (pro Pflanze wählbar, sonst der Standard aus den Optionen der Integration, sonst die erste gefundene).
- **Regen zählt als Gießen:** Aus einem Regenintensitäts-Sensor (mm/h) wird die Regenmenge der letzten 24 Stunden aufsummiert. Ab 5 mm gilt die Pflanze als gegossen und das Intervall beginnt neu. Der Sensor ist pro Pflanze wählbar, sonst gilt der Standard aus den Optionen. Ein reiner Nass/Trocken-Sensor kennt keine Menge und reicht dafür nicht.
- **Vorhersage verschiebt den Termin:** Wird in den nächsten 24 Stunden Regen erwartet (Wetterlage, Niederschlagsmenge ab 0,5 mm oder Wahrscheinlichkeit ab 60 %) oder regnet es laut Sensor gerade, wird ein fälliges Gießen um einen Tag verschoben, insgesamt höchstens zwei Tage.
- **Regengeschützte** (überdachte) Pflanzen ignorieren Regen und Vorhersage.

Alle Zahlen sind Startannahmen aus Faustregeln und nicht wissenschaftlich geprüft. Die Sensoren zeigen die verwendeten Faktoren als Attribute.

### Kältewarnung

Wird es draußen in etwa den nächsten 24 Stunden kälter als die Mindesttemperatur der Art (falls OpenPlantbook sie liefert) oder als der Grenzwert aus den Optionen (Standard 5 °C), kommt zur Uhrzeit der täglichen Erinnerung ein Hinweis zum Reinholen, pro Pflanze höchstens einmal in sieben Tagen. Pflanzen mit "Winterhart" sind ausgenommen. Der Grenzwert ist eine Startannahme.

### Bodenfeuchtesensor

Im Abschnitt "Eigene Sensoren" ordnest du einer Pflanze einen Sensor (Geräteklasse `moisture`, Prozent) zu. Liegt der Wert am oder unter dem Grenzwert, ist das Gießen heute fällig, darüber frühestens morgen. Der Grenzwert kommt aus dem Formular, sonst aus der Art, sonst gelten 20 %. Werte, die älter als 24 Stunden sind, werden ignoriert, dann zählt wieder das berechnete Intervall. In den ersten 12 Stunden nach dem Gießen wird "trocken" ignoriert. Mit gültigem Messwert verschiebt die Regenvorhersage den Termin nicht. Für Hydro-Pflanzen gilt der Sensor nicht.

### Urlaub

Über "Urlaub" in der Raumkarte gibst du Abreise und Rückkehr ein (höchstens 120 Tage). Die Vorschau zeigt, was vorher und währenddessen fällig wird, unter der Annahme, dass alles pünktlich erledigt wird. "Liste teilen" gibt die Aufgaben als Text weiter. Auf Wunsch pausieren Push, Kältewarnung und Ansage in dieser Zeit.

### Ansage

In den Optionen wählst du Lautsprecher, eine Sprachausgabe (TTS-Entität) und die Uhrzeit (Standard 18:00). Angesagt wird nur, wenn etwas fällig ist. Der Service `pflanzenpflege.announce` startet die Ansage sofort.

### Erinnerungen und Dashboard

- **Push:** In den Optionen wählst du einen oder mehrere `notify`-Dienste (Companion-App) und die Uhrzeit (Standard 08:00). Zur Uhrzeit kommt pro Raum mit fälligen Pflanzen eine Nachricht mit den Buttons "Alle gegossen", "Alle gedüngt" und "Später". "Später" schickt dieselbe Nachricht des Raums nach 3 Stunden erneut (nicht über einen Neustart hinaus). Die App erlaubt nur wenige Buttons pro Nachricht, einzelne Pflanzen hakst du in der Todo-Liste oder per Button ab.
- **Sofort senden:** Service `pflanzenpflege.send_reminders`.
- **Buttons:** Pro Pflanze gibt es die Entitäten "Gegossen" und "Gedüngt". Ein Druck trägt die Pflege ein.
- **Dashboard:** Mit Standardkarten, eine Karte pro Raum (Namen sind Beispiele):

```yaml
type: entities
title: Wohnzimmer
entities:
  - entity: sensor.wohnzimmer_monstera_naechstes_giessen
  - entity: button.wohnzimmer_monstera_gegossen
```

### Fotos

Beim Hinzufügen oder Bearbeiten einer Pflanze kannst du ein Foto hochladen. Es wird auf höchstens 1024 Pixel Kantenlänge verkleinert und im Konfigurationsordner unter `pflanzenpflege/` gespeichert, ist also Teil deiner Sicherung. Nicht mehr genutzte Fotos werden beim Start gelöscht.

- **Fototagebuch:** Im Detailfenster der Raumkarte fügst du weitere Fotos hinzu. Sie werden mit Datum gesammelt, das neueste ist das Titelbild. Löschen können nur Administrator:innen.

- Jede Pflanze mit Foto bekommt eine Bild-Entität "Foto". Karte und Push nutzen signierte Adressen, die nach höchstens 24 Stunden ablaufen, es gibt keine dauerhaft öffentliche URL.
- **Dashboard:** Die Karte "Bild-Entität" (`picture-entity`) oder eine Kachel mit der Bild-Entität zeigt das Foto.
- **Push:** Die Nachricht eines Raums enthält das Foto der ersten fälligen Pflanze mit Foto. Die Companion-App muss dafür Home Assistant erreichen.
- Die Todo-Liste kann technisch keine Bilder zeigen.

### Pflanzenerkennung per Foto (optional)

Erzeuge auf [my.plantnet.org](https://my.plantnet.org) einen API-Schlüssel und trage ihn in den Optionen unter "Pflanzenerkennung per Foto" ein. Er liegt nur in deinem Home Assistant. Danach erscheint in der Raumkarte beim Anlegen einer Pflanze nach der Fotoauswahl der Button "Art erkennen". Du bekommst bis zu fünf Vorschläge mit Wahrscheinlichkeit und wählst selbst aus. Ist OpenPlantbook eingerichtet, wird die gewählte Art dort gesucht.

- **Datenschutz:** Erst beim Tippen auf den Button geht das Foto an Pl@ntNet, verkleinert und ohne Metadaten wie den Standort.
- **Limit:** Kostenlos sind laut Pl@ntNet bis zu 500 Erkennungen pro Tag (Stand Dezember 2026). Es gelten die [Nutzungsbedingungen](https://my.plantnet.org/terms_of_use).
- **Tipp:** Blüten und Früchte werden besser erkannt als Blätter.

The image-based plant species identification service used, is based on the Pl@ntNet recognition API, regularly updated and accessible through the site https://my.plantnet.org/

### Artdaten über OpenPlantbook (optional)

Die Integration kann Artdaten von [OpenPlantbook](https://open.plantbook.io) abrufen. Dafür legst du dort ein Konto an, erzeugst unter "API keys" eine Client-ID samt Secret und trägst beides in den Optionen der Integration ein. Sie liegen nur in deinem Home Assistant. Dieses Repository enthält keine Daten der Datenbank. Abgerufene Arten werden lokal 30 Tage zwischengespeichert. Lies vorab die Nutzungsbedingungen von OpenPlantbook, sie gelten für deine Nutzung.

- **Artsuche:** Beim Hinzufügen einer Pflanze kannst du die Art suchen. Der Name wird übernommen. Beim Bearbeiten verknüpft "Artdaten in OpenPlantbook neu suchen" oder eine geänderte Art die Artdaten neu.
- **Wasserbedarf-Vorschlag:** Aus der Mitte des Bodenfeuchte-Bereichs der Art: unter 30 % trocken, ab 50 % feucht, sonst mäßig. Das ist eine Annahme, du kannst den Wert im Formular ändern.
- **Hinweise:** Die Gieß-Sensoren zeigen das Attribut `species_hints`, wenn die geglättete Temperatur oder Luftfeuchte außerhalb des Artbereichs liegt (`too_cold`, `too_warm`, `too_dry`, `too_humid`) oder die gewählte Lichtstufe nicht zum Lux-Bereich passt (`too_dark`, `too_bright`). Die Lichtstufen entsprechen grob 15000, 6000 und 1500 Lux, ebenfalls eine Annahme. Die Einheiten der Artwerte nennt die API-Beschreibung nicht, angenommen werden °C, Prozent und Lux.
- **Vorauswahl:** Im Suchdialog gibt es ein Auswahlfeld mit Tippfilter. Die Liste wird einmal täglich aus OpenPlantbook aktualisiert, und zwar für die Suchbegriffe aus den Optionen (Standard: eine Startliste häufiger Zimmerpflanzen) plus die Arten deiner Pflanzen. Sie liegt nur lokal im Home-Assistant-Speicher, nicht im Repository. Pro Begriff wird eine Anfrage gesendet (je bis zu 40 Treffer). Der Abgleich nutzt höchstens 100 Anfragen pro Tag, die Integration sendet insgesamt höchstens 180 pro Tag. Als Tageslimit des kostenlosen Zugangs sind 200 Anfragen pro Nutzer bekannt, prüfe das auf open.plantbook.io. Einen eigenen Namen kannst du im Feld frei eintippen, dann wird gesucht.
- **Suchkarte:** Die Karte `custom:pflanzenpflege-search-card` zeigt beim Anklicken die lokale Vorauswahl und filtert sie beim Tippen sofort. Ab 3 Zeichen kommt zusätzlich die Live-Suche in OpenPlantbook dazu. Ein Klick auf einen Treffer zeigt eine Vorschau mit Temperatur-, Feuchte-, Boden- und Lichtbereich, dem Wasserbedarf-Vorschlag und den Pflegetexten. "Art vormerken" merkt die Art 30 Minuten vor, bei "Pflanze hinzufügen" entfällt dann die Suche im Formular. Bereits genutzte Arten sind gekennzeichnet, bedienbar ist die Karte auch mit der Tastatur. Sie ist nur für Administrator:innen nutzbar. Beispiel:

```yaml
type: custom:pflanzenpflege-search-card
title: Pflanzenart suchen
```

- **Raumkarte:** Die Karte `custom:pflanzenpflege-room-card` zeigt die Pflanzen eines Raums (oder aller Räume) mit Foto und den Fristen für Gießen, Düngen und Umtopfen. Direkt in der Liste stehen die Buttons "Gegossen" und "Gedüngt". Danach erscheint für 20 Sekunden eine Zeile mit "Zu früh", "Zu spät" und "Rückgängig" (für Einträge der letzten 24 Stunden). Ein Klick auf die Pflanze öffnet die Details: Erledigt, Rückgängig und Rückmeldung je Pflegeart, Umtopfen mit optionalem neuem Topfdurchmesser sowie Schädlinge, Krankheit, Behandelt und Kontrolliert mit Notiz und den letzten Einträgen, dazu das Fototagebuch. Oben stehen "Gießrunde" (fällige Pflanzen nacheinander abhaken), "Pflanze" (anlegen, nur für Administrator:innen) und "Urlaub". Die Karte aktualisiert sich live und kann von allen Nutzer:innen bedient werden, die das Dashboard sehen. Beispiel:

```yaml
type: custom:pflanzenpflege-room-card
room: Wohnzimmer # optional: Name oder ID des Bereichs, ohne Angabe alle Räume
title: Pflanzen # optional, "" blendet die Überschrift aus
tools: true # optional, false blendet Gießrunde, Pflanze und Urlaub aus
```

- **Pflegetexte:** Falls vorhanden, steht der Text der Art im Attribut `species_care`.

## Geplant

1. Weitere Artdatenquellen und eigene Profile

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
