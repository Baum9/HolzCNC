# HolzCNC 0.7 · Windows-Simulator

Start.cmd im Projektordner doppelklicken. Die mitgelieferte Demo zeigt ein Rechteck
von 80 × 50 mm. Über **Programmierung → NC öffnen** lässt sich auch **examples/BOGEN.NC** laden.
Diese zweite Demo zeigt abgerundete Ecken, einen Vollkreis und eine Verweilzeit.
Beide Dateien sind selbst erstellte Beispiele für die Simulation.

## Die drei Arbeitsbereiche

Oben den Bereich wählen. Die 3D-Ansicht und die Wiedergabeleiste bleiben sichtbar.
Der Wechsel ändert weder die Kameraposition noch den Jobplan oder die laufende Simulation.

| Bereich | Tastenkürzel | Funktionen |
|---|---|---|
| Maschine | Alt+1 | Maschinenprofil, Koordinaten, Handbetrieb, Werkzeugbibliothek |
| Modelle | Alt+2 | Bilder und 3D-Modelle hinzufügen oder bearbeiten, Rohteil einrichten und Abtragsdemo laden |
| Programmierung | Alt+3 | Jobplan, NC-Dateien, G-Code und Prüfbericht |

**Programmierung** ist beim Start aktiv. Über der Ansicht lassen sich Werkzeugbahn,
Materialabtrag und Blickrichtung wählen. Unten befinden sich Wiedergabe, Tempo und Zeitachse.

![Programmierung](programming.png)

**Modelle** zeigt die Bild- und Reliefjobs des bearbeitbaren Plans mit ihren Jobnummern.
Ein Doppelklick öffnet die Vorlage. Übernehmen ersetzt diesen Job an derselben Stelle
und berechnet die Simulation von vorn. Ein separat geöffnetes NC-Programm verändert
den gespeicherten Jobplan im Arbeitsspeicher nicht. Rohteil einrichten bezieht sich
auf die aktuelle Simulation und wechselt nach dem Übernehmen zur Abtragsansicht.

![Modelle](models.png)

**Maschine** zeigt die simulierten Koordinaten. Für den Handbetrieb zunächst zurücksetzen.

![Maschine](machine.png)

## Jobplan

**Programmierung → Jobplan öffnen → Plan öffnen → examples/Beispiel.holzcnc → Plan übernehmen → Start**
zeigt eine Bildkontur, wartet bei „Kontur prüfen“ auf **Weiter**, bearbeitet das
um 95 mm in X verschobene Relief und wartet zum Schluss drei Sekunden.

![Jobliste](plan.png)

- **Jobplan öffnen** oder **Jobplan bearbeiten** öffnet den bearbeitbaren Plan. **Neu** leert die Liste im Dialog.
  **Abbrechen** verwirft Änderungen seit dem Öffnen. **Plan übernehmen** stellt
  die gemeinsame Simulation an den Anfang und passt das Rohteil neu an.
- **+ Bild**, **+ 3D-Relief** und **+ NC** hängen Jobs unten an. Über **Hoch** und
  **Runter** die Reihenfolge festlegen. Doppelklick öffnet die Bearbeitung.
  **Kopieren** hängt eine unabhängige Kopie an. Der aktive Job erscheint unter der Ansicht.
- **+ Stopp** wartet beim Abspielen auf **Weiter**. Den Hinweis per Doppelklick ändern.
  **+ Zeitpause** wartet die gewünschte Anzahl simulierter Sekunden. Zeitraffer gilt
  auch für Zeitpausen. Die Zeitleiste und **Endzustand** springen über Stopps hinweg.
- **Speichern** im Jobplan schreibt eine .holzcnc-Datei mit Parametern, Bahnen und
  Quellpfaden. Zum Neuberechnen werden die Originalbilder oder Modelle benötigt.
  **Programmierung → NC speichern** exportiert nur die berechnete .nc-Datei.
  Rohteileinstellungen sind nicht Bestandteil des Plans.
- **Programmierung → NC öffnen** zeigt einzeln geladene Programme unabhängig vom Plan.
  **Jobplan → + NC** übernimmt bestehende Programme in den Plan. Sie behalten ihre
  programmierten Drehzahlen und Vorschübe. Doppelklick ändert ihren Namen.
  Beim Zusammenfügen werden NC-Bewegungen ab XYZ 0 separat ausgewertet, Bögen
  segmentiert und Koordinaten in absolute Millimeter übertragen. Ohne Werkzeugangabe
  verwendet der NC-Job T0 als Platzhalter. Jeder NC-Job fährt zum simulierten Ursprung.
  Das ist eine Offline-Vorschau, keine Maschinenfreigabe.

### Einstellungen pro Bild und Relief

Im Reiter **Geometrie** Werkzeug und Vorlage einstellen. Unter **Bearbeitung** Drehzahl,
Vorschub, Eintauchvorschub, Rückzug und Versatz in X/Y/Z wählen. Die Vorschau bleibt lokal.
Die gemeinsame Simulation zeigt die verschobenen Bahnen. Für die Verbindungen und
Rückzüge nutzt der Plan die höchste angeforderte Rückzugsebene aller Jobs.

![Bearbeitung](params.png)

- **Senkrecht** fährt direkt zum ersten Bahnpunkt. **Rampe auf Bahn** senkt die Spitze
  entlang der ersten Bahnlänge ab und fährt auf dem Profil zum Start zurück.
  Kurze Bahnen begrenzen die Rampenlänge. **Stufen** teilen das Eintauchen in
  Schritte mit je 0,2 s Pause dazwischen. Die restliche Bahn wird einmal abgefahren.
- **Konturen** laufen auf dem Umriss oder um den Nennradius nach innen bzw. außen
  versetzt. Die Seite gilt für jeden Ring separat, auch für Löcher. Die Umlaufrichtung
  ist frei wählbar. Bei zu engem Innenversatz meldet die Vorschau einen Fehler.
- **3D-Reliefs** erlauben Zickzack und Einweg in +X oder −X. Punktabstand X und
  Bahnabstand Y sind unabhängige Maximalabstände.

## Materialabtrag

**Modelle → Abtragsdemo laden** lädt `examples/ABTRAG.NC`. **Start** zeigt den
laufenden Schnitt. **Endzustand** springt direkt zum Ergebnis. Die Demo verwendet
T01, T02 und T04 aus der aktuellen Bibliothek. Mit den Beispielwerkzeugen entstehen
eine flache Nut, ein gerundeter Ring und eine V-Gravur.

![Simulierter Schnitt](top.png)

Bei eigenen NC-Dateien, Bildbahnen oder Reliefs oberhalb der 3D-Ansicht von **Werkzeugbahn**
auf **Materialabtrag** wechseln. Der aktuelle Zeitpunkt bleibt erhalten.
Die Ansicht lässt sich drehen, verschieben und zoomen. **XY** zeigt das Werkstück
von oben. Die Zeitleiste erlaubt den Vergleich verschiedener Zeitpunkte.
**Zurücksetzen** stellt das unberührte Rohteil wieder her.

![Endzustand der Demo](removal.png)

**Modelle → Rohteil einrichten** legt Breite, Länge, Dicke, linke und untere Kante sowie Oberkante Z
in Programmkoordinaten fest. Beim Laden wird ein neues Rohteil um die Bahn gelegt.
Die Oberkante ist standardmäßig Z = 0. Eine Bahn auf Z = 0 hinterlässt dann keinen
Abtrag. Die Rohteileinstellungen gelten nur für das aktuelle Programm im Speicher.
Bei unbekannten oder fehlenden T-Nummern gilt das im Dialog wählbare Ersatzwerkzeug,
anfangs der erste Bibliothekseintrag.

Das Höhenraster hat 192, 384 oder 768 Zellen auf der längsten Seite. Höhere Auflösung
zeigt feinere Details und benötigt mehr Rechenzeit. Jede Zelle speichert die größte
bisherige Schnitttiefe an ihrer Mitte, begrenzt auf die Rohteildicke. Angezeigt werden
das geschätzte abgetragene Volumen in cm³ und die größte erfasste Tiefe in mm.
Durchbrüche erscheinen als Öffnungen. Schmale Details können zwischen Zellen liegen.

![Korrigierte Reliefbahn mit Kugelfräser](relief_removal.png)

Alle Vorschubbewegungen gelten als Schnitte, auch ohne M3. Eilgang, Verweilzeit
und Handbetrieb tragen kein Material ab. Die Simulation bildet die Schneidengeometrie
in vertikaler Ausrichtung ab. Hinterschneidungen, abgelöste Teile, Halter, Spannmittel
und Kollisionen werden nicht simuliert.

## Maschinendaten der STEP-FOUR

**Maschine → Maschinendaten** zeigt die protokollierten Angaben. Das Profil steht in
`profiles/step_four_540_16.toml`. Die VM-Werte sind von aktiven Simulationsparametern getrennt.
Der Prüfbericht vergleicht die Spanne aller Bahnpunkte einschließlich Start und Eilgängen
mit dem jeweiligen Profilweg. Ein kleinerer Wert bestätigt keine gültige Werkstücklage.
Der bisherige simulierte Eilgang bleibt unverändert.

Quellen im Ordner `Dokumente/ChatGPT/Holz CNC Postprozessor`

- `Dokumentation/Maschinendaten.md` und `NAECHSTE_SESSION.md` enthalten Besitzerangaben
  und das Protokoll des USB-Tests vom 14.12.2026. Nur XpertLINK war angeschlossen.
- `VirtualBox/STEP-FOUR Windows XP 32 Bit/XP32.vdi` enthält die lesend gefundenen
  Profilblöcke Basic 540 und Kress6990E, Version 1.7. PX023 bestätigt die Wege,
  PX022 den Profilabstand. P9000 nennt Typ 2, P9203 und P9202 den zugehörigen
  Drehzahlbereich. Diese Blöcke belegen weder ein aktives Controllerprofil noch
  den eingebauten Motor. Gespeicherte Positionen wurden nicht als Messwerte übernommen.
- Referenzabstand im Profil 0,500 mm, frühere Firmware-Standardanzeige 0,750 mm.
  Der tatsächliche Wert bleibt offen. Ebenso ungeprüft sind Endschalter und Nullpunkte.

## Werkzeugverwaltung

**Maschine → Werkzeugbibliothek** öffnen. Über **Neu** oder **Kopieren** ein Werkzeug anlegen,
eine eindeutige T-Nummer und einen Namen vergeben und die Form wählen.
Die Vorschau zeigt das Profil der Schneide. Die gestrichelte Linie markiert Z an der Spitze.

| Form | Geometrie | Beispiel |
|---|---|---|
| Schaftfräser | ebene Stirnfläche | T01 Ø 6 mm |
| Kugelfräser | Halbkugel | T02 Ø 6 mm |
| Torusfräser | ebene Mitte, abgerundete Ecken | T03 Ø 8 mm, R 1 mm |
| V-Fräser | idealer Kegel mit vollem Spitzenwinkel | T04 Ø 10 mm, 60° |

**Bibliothek speichern** schreibt die gesamte Liste nach `profiles/tools.json`.
Bis zum ersten Speichern stehen die vier Beispiele zur Verfügung. Beim Laden
einer NC-Datei mit T und M6 verwendet die Vorschau das passende Werkzeug.
Eine aus HolzCNC gespeicherte Bahn enthält zusätzlich ihre Werkzeuggeometrie im
Dateikopf. Diese hat beim erneuten Laden Vorrang. Eine Änderung der Bibliothek
verändert keine vorhandenen Bahnen. Für eine andere Geometrie das Modell neu importieren.

![Werkzeugverwaltung](tools.png)

## Vom Bild zur Bahn

1. **Modelle → + Bild** und zum Beispiel `examples/KREISE.png` auswählen.
2. Breite und Tiefe einstellen. Die Breite bezieht sich auf das gesamte Bild inklusive Rand.
   Der Ursprung liegt links unten. PNG, JPG, BMP und WebP werden angeboten.
3. Der Schwellwert wählt dunkle Pixel bis einschließlich zum Grenzwert.
   Helle Flächen auswählen kehrt die Auswahl um. Alpha unter 128 bleibt ausgeschlossen.
   Konturen folgen den Rändern inklusive Löchern. Schraffur fährt parallele Zeilen in
   wechselnder Richtung. Der Zeilenabstand ist in Millimetern angegeben.
4. **Vorschau berechnen** und anschließend **Job übernehmen**.
   Große Bilder werden auf maximal 1600 Pixel Kantenlänge verkleinert.
   Die Genauigkeit hängt vom Pixelraster ab. Dünne Linien können zwei Ränder ergeben.

![Bildimport](image.png)

## Vom Modell zum Relief

**Modelle → + 3D-Modell** öffnet STL oder OBJ, etwa `examples/PYRAMIDE.obj`.
Im Reiter 3D-Modell mit der Maus drehen. Diese Drehung verändert nur die Ansicht.
Die Blickrichtung für die Berechnung wird separat aus +Z, +X oder +Y gewählt.
Die Breite skaliert beide ebenen Achsen proportional. Die Reliefhöhe legt die Z-Spanne
unabhängig davon fest. Das Raster bestimmt den maximalen Abstand der Proben.
Unter Werkzeugwege die Vorschau prüfen. Maximal 25 MB, 100000 Dreiecke und 60000 Rasterpunkte.

### 3D-Radiuskorrektur

Werkzeug wählen, **3D-Radiuskorrektur** aktivieren und **Vorschau berechnen** drücken.
Standardmäßig ist die Korrektur aktiv. Falls vorhanden, ist ein Kugelfräser vorausgewählt.
Unter **Z-Anhebung** zeigt die Karte die Differenz zur unkorrigierten Spitzenbahn.
Mit der Maus über die Karte fahren, um X, Y und die Anhebung in mm abzulesen.
Die Farbskala passt sich dem Maximum jeder Berechnung an.

![Z-Anhebung an der Pyramide](lift.png)

Die Werkzeugachse bleibt parallel zur gewählten Reliefachse. An jeder XY-Stützstelle
sucht die Berechnung die höchste erforderliche Spitzenposition aus den Kontakten
mit Dreiecksflächen, Kanten und Ecken. Dazu wird die lokale Profilhöhe von der
Oberflächenhöhe abgezogen und das Maximum innerhalb des Werkzeugradius verwendet.
Die XY-Position bleibt gleich. Die Korrektur ist auf 3,5 Millionen mögliche
Punkt-Dreieck-Paare begrenzt. Bei Überschreitung Raster vergrößern oder Netz vereinfachen.

Für das Beispiel PYRAMIDE.obj mit Blick von +Z, 80 mm Breite, 5 mm Reliefhöhe und
1 mm Raster beträgt die maximale Anhebung mit T01 rund 0,600 mm, mit T02 rund 0,059 mm.
Bei Bildkonturen ist ein seitlicher Versatz um den Werkzeugradius wählbar. Beim Öffnen fertiger NC-Dateien
findet keine erneute Korrektur statt.

Die Korrektur gilt für diskrete Bahnpunkte des 2,5D-Reliefs. Die linearen Verbindungen
dazwischen können die Modelloberfläche schneiden. Hinterschneidungen, Schaft- und
Halterkollisionen und Zustellstufen werden nicht geprüft.

![Reliefbahnen](result.png)

**Programmierung → NC speichern** schreibt die erzeugte Bahn als .nc.
Über **Programmierung → NC öffnen** lässt sie sich wieder laden. Die Datei enthält
Beispielwerte für die Wiedergabe. Sie ist ausschließlich für den Simulator bestimmt.

## Bedienung

- Start, Pause und Weiter steuern die Wiedergabe mit 1×, 5× oder 10×.
  Die Zeitangabe bezieht sich auf die simulierte Programmdauer.
- Die Zeitleiste springt zum gewählten Zeitpunkt und pausiert. Ein Doppelklick
  in der Programmliste springt zum ersten simulierten Schritt ab dieser Zeile.
- Links ziehen dreht die Ansicht. Rechts ziehen verschiebt sie. Das Mausrad zoomt.
  Doppelklick oder Einpassen setzt Zoom und Verschiebung zurück.
  ISO, XY, XZ und YZ stellen die Kamera neu aus.
- Modell und Fräser sind einzeln ausblendbar. Tisch und Rohteil sind schematisch.
  Bekannte Fräser zeigen ihr Profil im Bahnmaßstab mit schematischer Länge. Auch verdeckte Bahnen bleiben sichtbar.
- Für den Handbetrieb zuerst zurücksetzen. Mit X, Y und Z in Schritten von
  0,1 / 1 / 10 mm fahren. Vor Programmstart zurücksetzen oder zum Ursprung zurückkehren.
- Der Prüfbericht zeigt Achsbereiche, Weglängen, Werkzeugnummern und geschätzte Zeit.
  Er vergleicht simulierte Stützpunkte mit optionalen Wertepaaren X, Y und Z
  im TOML-Abschnitt [limits] in Programmkoordinaten (mm).
  Für die STEP-FOUR sind keine Grenzen hinterlegt.

## Import und Grenzen

UTF-8 mit oder ohne BOM, ersatzweise Windows-1252. Die Simulation startet bei XYZ 0
mit absoluten Koordinaten in Millimetern. Höchstens 100000 Segmente pro Programm.

| Befehle | Verhalten |
|---|---|
| G0, G1, F | Eilgang pauschal 3000 mm/min, Vorschub in aktuellen Einheiten pro Minute |
| G2, G3, G17 | XY-Bögen mit I/J relativ zum Start, auch Vollkreise und lineare Z-Änderung |
| G20, G21, G90, G91 | Zoll, mm, absolute und relative Ziele |
| G4 P | Verweilzeit in Sekunden |
| M3, M5, S | Simulierte Drehzahl am jeweiligen Bewegungsschritt |
| T, M6 | Vorauswahl und Übernahme der Werkzeugnummer |
| M0 | Programmstopp auf eigener Zeile |
| N, M30 | Satznummer und Programmende |

Bögen werden in Geraden unterteilt. Zeit und Abmessungen sind Näherungen.
Beschleunigungen und Werkzeugwechselzeiten sind unberücksichtigt.
R-Bögen, G18/G19 und Werkstückverschiebungen sind noch nicht unterstützt.
Fehler beim Öffnen belassen das vorherige Programm im Simulator.

Keine Hardwareverbindung. Keine Prüfung realer Nullpunkte, Kollisionen oder
Maschinengrenzen. Der Prüfbericht ist keine Freigabe für eine Maschine.

## Entwicklung

Mit Python 3.12 im Projektordner

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-Essentials==6.12.1 numpy==2.5.5 opencv-python-headless==5.1.0.95 trimesh==5.2.5 shapely==2.2.0 pytest
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe main.py
~~~

Alternativ mit uv über uv run main.py und uv run pytest.
