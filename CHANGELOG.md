# Changelog

Alle Änderungen an diesem Projekt. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionierung nach [SemVer](https://semver.org/lang/de/).

Beim Erhöhen der Version in `manifest.json` zuerst hier einen Abschnitt `## [x.y.z] - Datum` anlegen. Der Release-Workflow übernimmt ihn als Versionshinweise.

## [0.14.0] - 2026-12-23

### Neu
- **Pflanzenerkennung per Foto** beim Anlegen in der Raumkarte über [Pl@ntNet](https://my.plantnet.org) (optional, eigener API-Schlüssel). Das Foto wird erst beim Tippen auf "Art erkennen" gesendet, ohne Metadaten wie den Standort

### Geändert
- Artdetails werden ohne Giftigkeitsdaten abgefragt, weil OpenPlantbook diese Kategorie nicht kennt. Das spart eine Anfrage und die Warnung im Log. Die Giftigkeit wird pro Pflanze im Formular gesetzt

## [0.13.1] - 2026-12-22

### Behoben
- Lehnt OpenPlantbook die Abfrage der Artdetails mit Fehler 400 ab, wird sie ohne die Giftigkeitsdaten wiederholt
- Die Begründung von OpenPlantbook steht jetzt im Log
- Eine abgelehnte Art wird erst nach 24 Stunden erneut abgefragt statt jede Stunde

## [0.13.0] - 2026-12-22

### Neu
- **Gießrunde** in der Raumkarte: alle fälligen Pflanzen Raum für Raum abhaken
- **Pflanze in der Karte anlegen** mit Artsuche und Foto, "Speichern und nächste" für viele Pflanzen hintereinander (nur Administrator:innen)
- **Urlaubsmodus:** Vorschau der fälligen Pflege, Liste zum Teilen für die Vertretung, Erinnerungen auf Wunsch pausieren
- **Fototagebuch:** mehrere Fotos pro Pflanze mit Datum, das neueste ist das Titelbild
- **Bodenfeuchtesensor** pro Pflanze: Trockene Erde macht das Gießen fällig, feuchte verschiebt es
- **Kältewarnung** per Push für Pflanzen draußen, die nicht winterhart sind
- **Ansage** der fälligen Pflege über Lautsprecher (z. B. Sonos) und Service `pflanzenpflege.announce`
- "Zuletzt gedüngt" und "Zuletzt umgetopft" im Formular
- Giftigkeit im Detailfenster

### Geändert
- Formular: Regenschutz, Wetter und Regensensor werden nur noch bei Pflanzen draußen abgefragt, eigene Sensoren stehen in einem eingeklappten Abschnitt, das Feld "Herkunft" entfällt
- Hydro-Pflanzen: Buttons heißen "Wasser nachgefüllt" und "Lösung gewechselt"
- Ein neues Foto ersetzt das alte nicht mehr, das alte bleibt im Fototagebuch

### Behoben
- Kartenbuttons bekommen auch während eines Neuladens der Integration eine Antwort, statt zu hängen
- Browser und App laden die Karten nach einem Update neu

## [0.12.1] - 2026-12-22

### Behoben
- Die Raumkarte zeigt nach dem Anlegen oder Bearbeiten einer Pflanze wieder aktuelle Daten, ohne Neuladen der Seite
- "Zuletzt gegossen" beim Bearbeiten korrigiert jetzt den Verlauf (neuere Gießeinträge werden dabei entfernt)
- Eine geänderte Art behält nicht mehr die Artdaten der alten. Neue Option "Artdaten in OpenPlantbook neu suchen" beim Bearbeiten
- Eingaben im Detailfenster gehen bei einer Aktualisierung nicht mehr verloren
- Leere Suchbegriffe schalten den täglichen Abgleich ab, statt die Standardliste zu nutzen
- Fotos in Karte und Push nutzen signierte Links, die mindestens 12 Stunden gelten
- Buttons neuer Pflanzen tragen den Pflanzennamen in der Entity-ID

### Geändert
- "Rückgängig" gilt nur für Einträge der letzten 24 Stunden
- Die Rückfrage im Push kommt pro Pflanze nacheinander, neu mit der Antwort "Passt"
- Das gespeicherte OpenPlantbook-Secret wird nicht mehr an das Formular übertragen, leer lassen behält es
- Raumkarte: ausgeschriebene Fristen, Winterpause beim Düngen, letzter Eintrag je Pflegeart, Hinweise und Pflegetipps zur Art, besseres Layout auf dem Handy, Bedienung per Tastatur

## [0.12.0] - 2026-12-21

### Hinzugefügt
- Raumkarte `custom:pflanzenpflege-room-card`: Pflanzen je Raum mit Foto, Fristen und den Buttons "Gegossen" und "Gedüngt" direkt in der Liste, danach "Zu früh", "Zu spät" und "Rückgängig"
- Detailansicht je Pflanze mit Umtopfen, Rückgängig und Rückmeldung je Pflegeart sowie Schädlingen, Krankheit, Behandlung und Kontrolle mit Notiz
- Rückgängig macht den letzten Eintrag (Gießen, Düngen, Umtopfen) samt zugehöriger Rückmeldung am Lernfaktor rückgängig
- Websocket-Befehle `pflanzenpflege/overview` (Live-Abo), `care`, `undo` und `feedback`

## [0.11.1] - 2026-12-21

### Hinzugefügt
- Beim Anlegen und Bearbeiten einer Pflanze lässt sich "Zuletzt gegossen" angeben, das Datum startet das Gießintervall (Zukunftsdaten werden ignoriert)

## [0.11.0] - 2026-12-21

### Hinzugefügt
- Hydro-Pflanzen: "Wasser nachfüllen" und "Lösung wechseln" mit eigenen Intervallen statt der Erde-Logik
- Düngung lernt aus Rückmeldungen (Buttons "Düngen zu früh" und "Düngen zu spät", Rückfrage nach "Alle gedüngt")
- Umtopfen: Sensor "Nächstes Umtopfen", Todo und Push, Button "Umgetopft", optional neuer Topfdurchmesser im Service `log_care`
- Protokoll für Schädlinge und Krankheiten (`pest_found`, `illness_found`), Attribut `health_log` und Service `get_history`

### Geändert
- Todo-Liste und Push nutzen dieselben Aufgabentexte

## [0.10.0] - 2026-12-21

### Hinzugefügt
- Lernender Faktor pro Pflanze: Rückmeldungen "zu früh" und "zu spät" ändern das Gießintervall um je 10 Prozent (Faktor 0,5 bis 2,0)
- Buttons "Zu früh" und "Zu spät" pro Pflanze
- Rückfrage per Push nach "Alle gegossen", abschaltbar in den Optionen
- Attribute `learned_factor` und `feedback_count` am Gieß-Sensor

## [0.9.0] - 2026-12-21

### Hinzugefügt
- Foto pro Pflanze (Upload beim Hinzufügen und Bearbeiten, Entfernen beim Bearbeiten), verkleinert gespeichert
- Bild-Entität "Foto" pro Pflanze für Dashboards
- Foto der ersten fälligen Pflanze eines Raums in der Push-Nachricht

### Geändert
- Die Integration benötigt jetzt die Komponente `file_upload` (für den Foto-Upload)

## [0.8.0] - 2026-12-21

### Geändert
- Suchkarte: Vorauswahl beim Anklicken, sofortiger Filter beim Tippen, Vorschau der Artdaten vor dem Vormerken, Kennzeichnung bereits genutzter Arten, Vormerkung löschen, Tastatursteuerung

## [0.7.0] - 2026-12-21

### Hinzugefügt
- Auswahlfeld mit Tippfilter im Suchdialog, gefüllt aus einer lokalen Vorauswahlliste
- Täglicher Abgleich der Vorauswahl mit OpenPlantbook anhand von Suchbegriffen aus den Optionen (Standardliste häufiger Zimmerpflanzen)
- Tageslimit für Anfragen: Abgleich höchstens 100, insgesamt höchstens 180 pro Tag

## [0.6.0] - 2026-12-21

### Hinzugefügt
- Dashboard-Karte `pflanzenpflege-search-card` mit Live-Suche in OpenPlantbook beim Tippen
- Gewählte Art wird für die nächste neue Pflanze vorgemerkt und überspringt die Suche im Formular

## [0.5.2] - 2026-12-21

### Geändert
- Artdaten werden jetzt auch mit der Kategorie `poison` abgerufen, bereits zwischengespeicherte Arten werden einmal neu geladen
- Neues Attribut `species_extra` zeigt Felder der Art, die noch nicht ausgewertet werden (zum Prüfen der Giftigkeitsdaten)

## [0.5.1] - 2026-12-21

### Behoben
- Version 0.5.0 enthielt eine leere `manifest.json` und ließ sich nicht laden. Bitte direkt auf 0.5.1 aktualisieren.
- Links zu Dokumentation und Fehlerberichten zeigen auf das richtige Repository

## [0.5.0] - 2026-12-21

### Hinzugefügt
- Tägliche Push-Erinnerung pro Raum (Companion-App) mit Buttons "Alle gegossen", "Alle gedüngt" und "Später"
- Optionen: Benachrichtigungsdienste und Uhrzeit der Erinnerung
- Service `pflanzenpflege.send_reminders`
- Buttons "Gegossen" und "Gedüngt" pro Pflanze für Dashboards

## [0.4.0] - 2026-12-21

### Hinzugefügt
- Optionale Anbindung an OpenPlantbook mit eigenen Zugangsdaten (Optionen der Integration, Prüfung beim Speichern)
- Artsuche beim Hinzufügen einer Pflanze, Wasserbedarf wird vorgeschlagen
- Attribut `species_hints` an den Gieß-Sensoren bei Abweichung von Temperatur, Luftfeuchte oder Licht
- Attribut `species_care` mit Pflegetexten der Art
- Lokaler Cache der Artdaten (30 Tage)

## [0.3.0] - 2026-12-21

### Hinzugefügt
- Pflanzen draußen mit Klima aus der Wetter-Entität
- Regen zählt als Gießen (ab 5 mm in 24 Stunden) und eine Regenvorhersage verschiebt fällige Termine
- Option "regengeschützt" pro Pflanze
- Todo-Liste "Pflegeaufgaben", nach Raum sortiert, Abhaken trägt die Pflege ein
- Blatt-Symbol und Button "Zu Home Assistant hinzufügen" im README

## [0.2.0] - 2026-12-21

### Hinzugefügt
- Klimaabhängiges Gießintervall (Temperatur, Luftfeuchte, Topf, Material, Substrat, Drainage, Licht, Jahreszeit)
- Feld "Wasserbedarf" und geglättetes Raumklima
- Düngeintervall mit Saison (März bis September)

## [0.1.0]

### Hinzugefügt
- Erste Fassung: Pflanzen als Unterkonfigurationen, Sensoren "Nächstes Gießen" und "Nächstes Düngen", Service `pflanzenpflege.log_care`, Historie
