# HolzCNC 0.7 · Windows-Simulator

Für die private Installation auf einem Windows-11-x64-Surface siehe [Komplettsetup und Updates](packaging/windows/README.md).

Start.cmd im Projektordner doppelklicken. HolzCNC startet ohne geladenes Programm.
Ein eigenes Projekt öffnen, einen Fräsjob anlegen oder unter **Programmierung → NC-Programm → NC öffnen**
eine bestehende Bahn laden. Die Dateien unter `examples` dienen als Testdaten.

## Rastergrundplatte vorbereiten

Unter **Maschine → Rastergrundplatte erstellen …** erzeugt HolzCNC ein separates Simulationsprojekt. Das Beispiel [Rastergrundplatte_25.holzprojekt](examples/Rastergrundplatte_25.holzprojekt) nutzt 510 × 308 mm Verfahrweg aus dem Maschinenprofil, 12 mm Plattenstärke und die simulierte Oberseite absolut Z20 mm. Der Werkstücknullpunkt XY liegt am Profilminimum. Das 25-mm-Gravierraster ist 500 × 300 mm groß und liegt zentriert von X5/Y4 bis X505/Y304. Die Randzahlen geben Millimeter ab der unteren linken Rasterecke an. Das separate 100-mm-Bohrungsraster ist ebenfalls zentriert und ergibt im Profil 5 × 3 Bohrungen mit Ø 4,5 mm. Die Tiefe ist im Dialog änderbar und beträgt im Beispiel 12 mm. Der 3-mm-Fräser fährt eine segmentierte Helix und am Boden einen ebenen Umlauf. Der 90°-Stichel graviert Raster und Randzahlen 1 mm tief. Das Raster ist um die Bohrungen und Ziffern unterbrochen.

Der Generator lässt um den profilierten Werkzeugtaster 20 mm Radius frei und berücksichtigt den Werkzeugradius auch bei der Positionierung. Alternativ lässt sich ein von Hand vorbereiteter rechteckiger Eckausschnitt vorgeben. Im Simulationsmodell bleibt das Rohteil ein Quader. Eine Konturgruppe zeigt die vorbereitete Aussparung, und die Werkzeugwege meiden sie.

In der XP-Freigabe enthält `R25_PLAN.S4M` die Geometrie beider Jobs auf getrennten Ebenen. `R25_TEST.NC` enthält den NC-Auftrag und `R25_GEO.S4M` die erste Helix. Die Gegenprobe für den vollständigen S4M-Plan in XpertMILL steht aus.

Für Folgeprojekte unter **Maschine → Werkstücknullpunkt** den Eintrag **Grundplatte** wählen. Die Platte erscheint in der Maschinenansicht und unter **Elemente**. An ihrer linken unteren Ecke liegt X0/Y0, an ihrer Oberseite Z0. Rohteile und neu geladene 3D-Modelle werden mit der Unterseite auf Z0 gesetzt. Beim Erzeugen eines Rohteils mit Aufmaß bleibt das eingestellte Z-Aufmaß unter dem Modell erhalten.

Über **Bearbeiten …** die absolute Z-Höhe der Grundplattenoberseite einstellen. Der Startwert Z20 ergibt sich aus der Auflagehöhe im Maschinenprofil plus 12 mm Plattenstärke. HolzCNC speichert den eingestellten Wert gemeinsam für alle Projekte, in denen **Grundplatte** ausgewählt ist. Koordinaten im Projekt beziehen sich weiterhin auf die Plattenoberseite.

## Ein 3D-Modell aus einem Rohteil bearbeiten

1. Unter **Elemente → Rechtsklick → 3D-Modelle** ein Modell laden. Das Modell auswählen und unter **Rohteil → Rohteil mit Aufmaß um Modell …** das Aufmaß je Seite eingeben. Beispiel: Ein Modell mit 80 × 50 × 15 mm ergibt bei X = 2, Y = 3 und Z = 1 mm ein Rohteil mit 84 × 56 × 17 mm. Modell und Rohteil bilden anschließend eine gemeinsam verschiebbare Gruppe. Ein vorhandenes Rohteil lässt sich im selben Dialog anpassen.
2. Unter **Programmierung → Fräsjobs → Modell aus Rohteil bearbeiten …** das Fertigteil wählen. Fehlt das Rohteil, öffnet sich zuerst der Aufmaßdialog. Die Berechnung verwendet die gespeicherte Größe und Position des Modells und die Draufsicht von +Z.
3. In den drei Reitern die gewünschten Schritte auswählen und Werkzeug, Zustellungen und Vorschübe einstellen. Die Schritte erscheinen als einzelne Jobs im Plan. Mit **Übernehmen und zur Simulation** die Bahn laden und im Materialabtrag ansehen.

| Schritt | Bearbeitung |
| --- | --- |
| Schruppen | Ein flacher Schaftfräser räumt von der Rohteiloberseite bis zur Modellunterkante. Jede Z-Ebene umfasst alle zugänglichen Rasterzüge und Randbahnen, bevor die nächste beginnt. Rasterrichtung X, Y oder je Schicht wechselnd. Der XY-Abstand darf höchstens dem Fräserdurchmesser entsprechen. Zum Freiräumen der Ränder kann die Werkzeugmitte bis zu einem Radius je Achse über das Rohteil hinausfahren. |
| Konturschnitt | Die Werkzeugmitte umläuft die projizierte Außensilhouette in mehreren Tiefenstufen bis zur Rohteilunterseite. Der Schnitt ist durchgehend, ohne Haltestege. |
| Relief schlichten | Das Werkzeug folgt der von oben sichtbaren Modelloberfläche mit 3D-Radiuskorrektur. Punktabstand in X und Bahnabstand in Y bestimmen die Auflösung. |

Die drei Schritte referenzieren Modell und Rohteil. Verschieben der Gruppe sowie Änderungen der Rohteilmaße lösen eine Neuberechnung aus. Bei einem Fertigteil außerhalb des Rohteils meldet die Berechnung die Abweichung. Hinterschneidungen sind aus der gewählten Draufsicht nicht erreichbar.

## Einen Fräsjob anlegen

1. Unter **Elemente** per Rechtsklick **Linien → Linie zeichnen**, **Bilder → Bild laden** oder **3D-Modelle → 3D-Modell laden** wählen.
2. Das gewünschte Element anklicken und im Rechtsklickmenü **Bearbeitung → Bearbeitung erstellen** wählen. Ohne vorausgewähltes Element öffnet sich die Elementauswahl.
3. Je nach Element Werkzeug, Strategie, Tiefe und Vorschübe einstellen. Der Job erscheint in der Jobliste.
4. **Übernehmen und zur Simulation** öffnet die berechnete Bahn. Mit **Start** die Simulation abspielen.

Unter **Programmierung → Fräsjobs** findest du die Jobliste und die
Werkzeugauswahl. In der Jobliste lassen sich Jobs umsortieren und bearbeiten.
**+ Fräsjob** erlaubt eine Mehrfachauswahl. **Projekt öffnen** und **Speichern**
stehen im Fensterkopf.

In **Programmierung** wechselst du zwischen **Geometrie (XY)** und
**Programmvorschau**. Die XY-Ansicht teilt sich Auswahl und Kamera mit **Elemente**.
Die Programmvorschau teilt sich Blickrichtung, Werkzeugbahn, Materialabtrag und
Zeitposition mit **Simulation**. Ein Doppelklick in der Fräsjobliste öffnet den Job
zum Bearbeiten.

Das 3D-Modell der STEP-FOUR Basic 540-16 orientiert sich am Farbfoto auf dem
Deckblatt der Montageanleitung. Die Gehäusemaße sind angenähert. In Simulation und
Programmvorschau folgen Portal und Spindel der simulierten Position. Über
**Maschine** unterhalb der Vorschau wechselst du zur Nahansicht von Bahn oder
Rohteil. In der XY-Geometrie lässt sich der Maschinenhintergrund separat ausblenden.

## Arbeitsbereiche

| Bereich | Tastenkürzel | Funktionen |
|---|---|---|
| Maschine | Alt+1 | Maschinenmodell, Live-Daten, Werkzeugauswahl und Werkstücknullpunkt |
| Elemente | Alt+2 | Geometrie, Gruppen und XYZ-Positionen |
| Programmierung | Alt+3 | Fräsjobs und NC-Code neben der Arbeitsansicht |
| Simulation | Alt+4 | Koordinaten, Handbetrieb, Werkzeugbahn, Materialabtrag, Prüfbericht und Wiedergabe |

### Maschine einrichten

Rechts stehen die passiven XpertLINK-Daten. Frische Antworten liefern XYZ, das Vorschubfeld und WTAST-IN. Vor der Bestätigung des Maschinenbezugs sind die Positionswerte als unbestätigt gekennzeichnet.

Unter **Eingespanntes Werkzeug** das von Hand geladene Werkzeug auswählen. Mit **Werkzeug erstellen** neue Werkzeugdaten eingeben. Die Auswahl ist die Vorlage für neue Jobs. Die Werkzeuggeometrie ist im Maschinenmodell sichtbar. Ihre dargestellte Länge ist schematisch, solange XpertLINK keinen eindeutig zugeordneten Messwert liefert.

Mit **Nullpunkt erstellen** einen freien Platz G54 bis G59 wählen und X, Y, Z in absoluten Maschinenkoordinaten eintragen. Der neue Punkt wird ausgewählt und erscheint etwa als **G54 · X100 Y100 Z10**. **Bearbeiten** ändert bereits belegte Plätze. Im Maschinenmodell sind alle gespeicherten Nullpunkte sichtbar. Der aktive Punkt ist hervorgehoben. Der Werkzeugtaster steht an der dokumentierten XY-Position mit einer ungefähren absoluten Kontakthöhe von Z16 mm. Die Oberkanten der vorhandenen unteren Spannschienen im Modell liegen absolut bei Z8 mm. Die Körperformen sind schematisch.

Unter **Simulation → Rohteil einrichten** bleibt ein Rohteil mit der Option **Rohteil liegt auf den Spannschienen** bei einem Nullpunktwechsel auf der absoluten Auflagehöhe. Die Oberkante liegt bei Z8 mm plus Plattendicke. In **Nullpunkt erstellen** und **Bearbeiten** übernimmt die Schaltfläche **Rohteiloberfläche übernehmen** diesen absoluten Wert in das Z-Feld. Erst Speichern ändert den Nullpunkt in HolzCNC.

Werkzeuge und Nullpunkte werden projektübergreifend im lokalen Benutzerprofil unter **HolzCNC** gespeichert. Bereits vorhandene Dateien im Projektordner **profiles** werden beim ersten Speichern übernommen. Ein Projekt speichert den gewählten Nullpunktplatz. Die Auswahl dient der Vorbereitung in HolzCNC und muss in XpertMILL separat abgeglichen werden.

## Jobplan

Fräsjobs werden von oben nach unten bearbeitet. Über **Weitere Schritte**
lassen sich vorhandene NC-Dateien, Programmstopps und Zeitpausen einfügen.
Ein Doppelklick öffnet den ausgewählten Job. **Speichern** im Fensterkopf speichert
Elemente samt Jobplan. **Berechnete Bahn speichern** im Reiter **NC-Programm** speichert die
berechnete Simulationsbahn als NC-Datei.

### Einstellungen pro Bild und Relief

Im Reiter **Elemente** Werkzeug und Vorlage einstellen. Unter **Bearbeitung** Drehzahl,
Vorschub, Eintauchvorschub, Rückzug und Versatz in X/Y/Z wählen. Die Vorschau bleibt lokal.
Die gemeinsame Simulation zeigt die verschobenen Bahnen. Für die Verbindungen und
Rückzüge nutzt der Plan die höchste angeforderte Rückzugsebene aller Jobs.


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

**Simulation → Materialabtrag anzeigen** wechselt für die aktuell geladene Bahn
zur Materialansicht. **Start** spielt die Bearbeitung ab, **Endzustand** zeigt das
Ergebnis direkt.

Bei eigenen NC-Dateien, Bildbahnen oder Reliefs oberhalb der 3D-Ansicht von **Werkzeugbahn**
auf **Materialabtrag** wechseln. Der aktuelle Zeitpunkt bleibt erhalten.
Die Ansicht lässt sich drehen, verschieben und zoomen. **XY** zeigt das Werkstück
von oben. Die Zeitleiste erlaubt den Vergleich verschiedener Zeitpunkte.
**Zurücksetzen** stellt das unberührte Rohteil wieder her.


**Simulation → Rohteil einrichten** öffnet die Einstellungen für den Materialabtrag.
Ohne Rohteilelement bestimmt die Simulation die Abmessungen aus der geladenen Bahn.
Die Oberkante ist standardmäßig Z = 0. Eine Bahn auf Z = 0 hinterlässt dann keinen
Abtrag. Bei unbekannten oder fehlenden T-Nummern gilt das im Dialog wählbare Ersatzwerkzeug,
anfangs der erste Bibliothekseintrag.

Das Höhenraster hat 192, 384 oder 768 Zellen auf der längsten Seite. Höhere Auflösung
zeigt feinere Details und benötigt mehr Rechenzeit. Jede Zelle speichert die größte
bisherige Schnitttiefe an ihrer Mitte, begrenzt auf die Rohteildicke. Angezeigt werden
das geschätzte abgetragene Volumen in cm³ und die größte erfasste Tiefe in mm.
Durchbrüche erscheinen als Öffnungen. Schmale Details können zwischen Zellen liegen.


Alle Vorschubbewegungen gelten als Schnitte, auch ohne M3. Eilgang, Verweilzeit
und Handbetrieb tragen kein Material ab. Die Simulation bildet die Schneidengeometrie
in vertikaler Ausrichtung ab. Hinterschneidungen, abgelöste Teile, Halter, Spannmittel
und Kollisionen werden nicht simuliert.

## XpertLINK untersuchen

[XpertMILL-Befunde und Eingangsprotokoll](XpertMILL-Befunde.md) mit Rampenanzeige, Treiberbestand, X-Korrektur und Parametervergleich.

**Maschine → XpertLINK · Offline-Analyse** sammelt Treiber-, Rampen- und Maschinenexporte
und vergleicht USB-Mitschnitte von VirtualBox oder USBPcap. Der [Versuchsplan](XpertLINK.md)
beschreibt die Aufnahme mit der XP-VM, Zeitfenster und die Auswertung einer Funktion.
HolzCNC arbeitet dabei ausschließlich mit Dateien.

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

**Maschine → Werkzeug erstellen** öffnen. Eine eindeutige T-Nummer und einen Namen vergeben und die Form wählen.
Die Vorschau zeigt das Profil der Schneide. Die gestrichelte Linie markiert Z an der Spitze.

| Form | Geometrie | Beispiel |
|---|---|---|
| Schaftfräser | ebene Stirnfläche | T01 Ø 6 mm |
| Kugelfräser | Halbkugel | T02 Ø 6 mm |
| Torusfräser | ebene Mitte, abgerundete Ecken | T03 Ø 8 mm, R 1 mm |
| V-Fräser | idealer Kegel mit vollem Spitzenwinkel | T04 Ø 10 mm, 60° |

**Werkzeuge speichern** aktualisiert die gemeinsame Werkzeugliste im Benutzerprofil.
Bis zum ersten Speichern stehen die vier Beispiele zur Verfügung. Beim Laden
einer NC-Datei mit T und M6 verwendet die Vorschau das passende Werkzeug.
Eine aus HolzCNC gespeicherte Bahn enthält zusätzlich ihre Werkzeuggeometrie im
Dateikopf. Diese hat beim erneuten Laden Vorrang. Eine Änderung der Bibliothek
verändert keine vorhandenen Bahnen. Für eine andere Geometrie das Modell neu importieren.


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

## Geometrie organisieren

Der Bereich **Elemente** (Alt+2) zeigt die XY-Ansicht und den Elementbrowser mit absoluten XYZ-Positionen ab Maschinenminimum. Ein Rechtsklick in einem der beiden Bereiche öffnet die Werkzeuge, etwa **Konturen → Kontur importieren** oder **Bearbeitung → Bearbeitung erstellen**. Objekte lassen sich mit der Maus verschieben. Ziehen mit gedrückter rechter Maustaste verschiebt die Ansicht, das Mausrad zoomt.

Im Rechtsklickmenü unter **Gruppen** lassen sich Gruppen erstellen und ausgewählte Elemente mit **Aus Gruppe lösen** herausnehmen. Elemente lassen sich per Drag-and-drop auf eine Gruppe ziehen. Gruppen sind eine Ebene tief. Die Position eines einzelnen Elements oder einer Gruppe kann in der Tabelle per Doppelklick geändert werden. Eine Gruppe hat eine gemeinsame Position. Ihre Elemente behalten beim Verschieben ihre Abstände. Auch beim Ziehen eines Gruppenelements bewegt sich die gesamte Gruppe. Die Ansicht zeigt die XY-Draufsicht, die Z-Position steht in der Tabelle.

**Geometrie speichern/?ffnen** verwendet eine eigenst?ndige `.holzgeo`-Datei und speichert die importierte Netzgeometrie mit. Das ?ffnen ersetzt den aktuellen Geometriearbeitsraum nach R?ckfrage. Die Elemente sind derzeit unabh?ngig von Jobplan, Fr?sbahnen, NC-Ausgabe und Simulation: Verschieben oder Gruppieren ver?ndert keine Bearbeitung. Gro?e Netze ?ber 50.000 Dreiecken werden nicht importiert.

## Gemeinsames Projekt und Maschinenarbeitsraum

Unter **Linien → Linien verbinden** im Rechtsklickmenü lassen sich Linien einer geschlossenen, ebenen Kontur auswählen. Daraus entsteht eine Fläche als separates Element. Die Quelllinien bleiben erhalten.

Unter **Fräsjobs → + Elementjob** lassen sich mehrere Elemente auswählen. Linien und Flächen können zusammen abgefahren werden. Bilder werden als Konturen oder Schraffur bearbeitet, 3D-Netze als Reliefs. Bilder und 3D-Netze verwenden je Typ eigene Jobs. Die Maße eines Bilds in der Arbeitsfläche bestimmen seine Bearbeitungsbreite. Die Bildbreite lässt sich im Kontextmenü der Elementliste einstellen. Ein Relief verwendet die im Job eingestellte Orientierung und Größe. Die Vorschau im Bearbeitungsdialog zeigt das erste gewählte Element, die Simulation den gesamten Job. Nach dem Verschieben eines referenzierten Elements berechnet HolzCNC die betroffenen Bahnen mit den gespeicherten Jobparametern neu. Unter **Programmierung → Fräsjobs** zeigt der Baum zu jedem Job die referenzierten Elemente und den Berechnungsstatus. Ein Doppelklick auf ein Element öffnet es im Elementebrowser. Über das Kontextmenü eines Jobs lässt sich die Bahn auch manuell neu berechnen. Fehlt ein Element, lässt sich die Referenz über **Job bearbeiten** neu zuordnen.

Beim Laden alter `.holzcnc`-Pläne werden erreichbare Bild- und Modellquellen in Elemente umgewandelt. Ihre zuvor berechneten Bahnen bleiben erhalten. Bei fehlenden oder unlesbaren Quellen bleibt der bisherige Job verwendbar und kann unter **Alte Vorlagen** bearbeitet werden. Speichern als `.holzprojekt` sichert Elementgeometrie, Rohteil, Jobs, Verfahrwege und die Referenz auf den gewählten Nullpunkt. Berechnete Jobs behalten ihre Werkzeuggeometrie in der Bahn.

Unter **Maschine → Verfahrwege** lässt sich der Arbeitsraum des Projektmodells einstellen. Der ausgewählte Werkstücknullpunkt bezieht sich auf das absolute Maschinenkoordinatensystem. **Elemente** zeigt die XY-Grenzen, **Simulation → Arbeitsraum** das Begrenzungsvolumen in der Werkzeugbahnansicht. Der Prüfbericht vergleicht die simulierten Bewegungen mit diesem Projektmodell. Ohne gesetzten Werkstücknullpunkt vergleicht er nur die Bahnspanne mit den Verfahrwegen. Die Standardeinstellung stammt aus dem XP-Profil (510 × 308 × 70 mm). Maschinenbezug und tatsächlicher Verfahrbereich sind vor Ort zu bestätigen.

## Rohteil als Projektelement

Unter **Elemente** per Rechtsklick **Rohteil → Rohteil erstellen** wählen. Breite X, Länge Y und Dicke Z eingeben. Einer von neun Punkten in der Draufsicht legt fest, wo X/Y = 0 auf dem Rohteil liegt. Ein Klick auf die Mitte zentriert das Rohteil um den Projektursprung. Bei einem vorhandenen Rohteil öffnet dasselbe Menü **Rohteil bearbeiten**. Die XYZ-Spalten im Elementbrowser erlauben das Verschieben.

Jedes Projekt kann ein Rohteil enthalten. Position, Abmessungen, gewählter XY-Bezugspunkt und Rasterauflösung werden mit den Elementen in der Projektdatei gespeichert. Der Materialabtrag verwendet dieses Rohteil auch beim Laden einer neuen Bahn. Ohne Rohteilelement bestimmt die Simulation das Rohteil aus der Bahn.

### 3D-Außenkontur

Ein 3D-Modell auswählen und einen Fräsjob erstellen. Unter **Strategie** die
**Außenkontur (XY)** wählen. Sie folgt der Silhouette des Modells in der
Draufsicht mit Abstand um den Werkzeugradius. Innenlöcher bleiben ausgespart.

Unter **Zustellung** legt **Gesamttiefe ab Z0** den tiefsten Schnitt fest.
Die **Zustelltiefe je Durchgang** begrenzt den Schritt zwischen Z-Ebenen.
Die **seitliche Bearbeitungsbreite** bestimmt, wie weit die erste Bahn
zusätzlich außen liegt. Die **Zustellbreite XY** begrenzt die Schritte
von dort nach innen. Bei seitlicher Breite 0 entsteht je Z-Ebene eine
Konturbahn. Die erste Bahn pro Ebene kann je nach Rohteil noch mit voller
Werkzeugbreite eingreifen. Die Simulation zeigt den geometrischen Abtrag,
die Werkzeuglast hängt vom Eingriff und Material ab.

## Bahn an XpertMILL übergeben

**Auftrag an XP übergeben** im Reiter **NC-Programm** legt unter **XpertMILL-Import** einen neuen Ordner mit Auftragsname und Zeitstempel an. **BAHN.NC** enthält die geladene NC-Bahn oder den berechneten Jobplan. **AUFTRAG.TXT** enthält die Sollwerte einschließlich des im Projekt eingestellten Werkstücknullpunkts. Bei explizitem Rohteil sind seine Z-Ober- und Unterseite im Werkstückbezug angegeben. Die NC-Koordinaten bleiben im programmierten Bezug. **Einzelne NC-Datei exportieren** öffnet weiterhin die freie Dateiauswahl.

**S4M-Geometrie exportieren** legt jeden Fräsjob auf eine Ebene. Vorschubbewegungen einschließlich Anfahren und Eintauchen bilden Linienzüge. Eilgänge trennen die Linienzüge. XpertMILL übernimmt die Positionierung. Pausen und Stopps werden beim Geometrieexport abgewiesen. Bögen und Helices verwenden die Liniensegmente der Simulation.

Beim Export den unter Maschine gewählten Werkstücknullpunkt bestätigen oder einen anderen gespeicherten Nullpunkt auswählen. Die Umrechnung verwendet die Profilfaktoren aus Versuch F_XYZ_MM. Werkzeug, Ebenenparameter und gespeichertes Vorschaubild stammen aus der jeweiligen Vorlage G20_Z oder G19_RECHT. Zur Gegenprobe den Auftrag öffnen und die Punktliste, die neu berechnete 3D-Ansicht und die absolute Nullpunktanzeige mit den Sollwerten vergleichen.

In XP einmal im Explorer `\\VBOXSVR\HOLZCNC\XP-Verknuepfungen.vbs` ausführen. **Fraesauftraege** öffnet danach auf dem XP-Desktop den Eingang. **S4M-Rueckgabe** öffnet `\\VBOXSVR\HOLZCNC_OUT`. Beim Speichern in XpertMILL diesen Rückgabeordner wählen. Die Dateien landen auf Windows 10 unter **XpertMILL-Rueckgabe** neben dem Eingangsordner.

Eine mit `--transient` eingerichtete Rückgabe gilt für die aktuelle VM-Sitzung. Für die dauerhafte Einrichtung bei vollständig ausgeschalteter XP32-VM im HolzCNC-Projektordner in PowerShell ausführen:

```powershell
& "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe" sharedfolder add "STEP-FOUR Windows XP 32 Bit" --name HOLZCNC_OUT --hostpath (Resolve-Path .\XpertMILL-Rueckgabe).Path
```

In der VM **STEP-FOUR Windows XP 32 Bit** ist dieser Ordner als schreibgeschützte VirtualBox-Freigabe **HOLZCNC** eingerichtet. Im XP-Explorer den Pfad **\\VBOXSVR\HOLZCNC** öffnen. Dafür benötigt XP die VirtualBox-Gasterweiterungen. In XpertMILL den G-Code-Import auswählen und die NC-Datei aus der Freigabe lesen. Ein bearbeitetes XpertMILL-Projekt auf dem XP-Laufwerk speichern.

Für den ersten Importvergleich enthält **PRUEFUNG.NC** eine rechteckige Bahn von 10 × 5 mm. Die Kontur beginnt bei X 2 / Y 3, verläuft auf Z −0,5 mm und endet mit Rückzug auf Z +5 mm. Eintauchvorschub 120 mm/min, Konturvorschub 300 mm/min. Die Anzeige nach dem Import mit diesen Werten vergleichen. Der Test deckt lineare Bewegungen ab. Werkzeugwechsel, Stopps, Verweilzeiten und die Übernahme von Vorschüben des jeweiligen Produktionsauftrags müssen im installierten Importfilter geprüft werden. Der reale Lauf erfolgt nach Prüfung von Werkzeug, Werkstücknullpunkt und Bahn durch den Bediener in XpertMILL.
