# HolzCNC 0.7 · Windows-Simulator

Start.cmd im Projektordner doppelklicken. HolzCNC startet ohne geladenes Programm.
Ein eigenes Projekt öffnen, einen Fräsjob anlegen oder unter **Programmierung → NC-Programm → NC öffnen**
eine bestehende Bahn laden. Die Dateien unter `examples` dienen als Testdaten.

## Einen Fräsjob anlegen

1. Unter **Elemente** eine Linie zeichnen oder ein Bild oder 3D-Modell laden.
2. Das gewünschte Element anklicken und **Fräsjob erstellen** wählen. Ohne vorausgewähltes Element öffnet sich die Elementauswahl.
3. Je nach Element Werkzeug, Strategie, Tiefe und Vorschübe einstellen. Der Job erscheint in der Jobliste.
4. **Übernehmen und zur Simulation** öffnet die berechnete Bahn. Mit **Start** die Simulation abspielen.

Unter **Programmierung → Fräsjobs** findest du die Jobliste und die
Werkzeugbibliothek. In der Jobliste lassen sich Jobs umsortieren und bearbeiten.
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
| Maschine | Alt+1 | 3D-Maschinenmodell, Maschinenprofil, Arbeitsraum und Werkstücknullpunkt |
| Programmierung | Alt+2 | Fräsjobs und NC-Code neben der Arbeitsansicht |
| Simulation | Alt+3 | Koordinaten, Handbetrieb, Werkzeugbahn, Materialabtrag, Prüfbericht und Wiedergabe |
| Elemente | Alt+4 | Geometrie, Gruppen und XYZ-Positionen |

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

**Simulation → Materialabtrag anzeigen** wechselt für die aktuell geladene Bahn
zur Materialansicht. **Start** spielt die Bearbeitung ab, **Endzustand** zeigt das
Ergebnis direkt.

Bei eigenen NC-Dateien, Bildbahnen oder Reliefs oberhalb der 3D-Ansicht von **Werkzeugbahn**
auf **Materialabtrag** wechseln. Der aktuelle Zeitpunkt bleibt erhalten.
Die Ansicht lässt sich drehen, verschieben und zoomen. **XY** zeigt das Werkstück
von oben. Die Zeitleiste erlaubt den Vergleich verschiedener Zeitpunkte.
**Zurücksetzen** stellt das unberührte Rohteil wieder her.

![Beispiel für Materialabtrag](removal.png)

**Programmierung → Rohteil einrichten** legt ein Rohteilelement im Projekt an.
Ohne Rohteilelement bestimmt die Simulation die Abmessungen aus der geladenen Bahn.
Die Oberkante ist standardmäßig Z = 0. Eine Bahn auf Z = 0 hinterlässt dann keinen
Abtrag. Bei unbekannten oder fehlenden T-Nummern gilt das im Dialog wählbare Ersatzwerkzeug,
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

## Geometrie organisieren

Der Bereich **Elemente** (Alt+4) zeigt rechts eine Elementtabelle mit Symbol und XYZ-Position in Millimetern sowie links die XY-Ansicht. Linien und STL-/OBJ-Modelle werden unter **Programmierung ? Vorlagen** hinzugef?gt; dort lassen sich Geometriearbeitsr?ume auch ?ffnen und speichern. Beim Zeichnen zwei Punkte in der XY-Ansicht anklicken. Einzelne Elemente in der Liste ausw?hlen oder in der Ansicht anklicken und mit der linken Maustaste verschieben. Rechts ziehen verschiebt die Ansicht, das Mausrad zoomt.

Ein Rechtsklick in der Elementtabelle ?ffnet die Gruppen- und Verwaltungsfunktionen. Elemente lassen sich per Drag-and-drop auf eine Gruppe ziehen oder ?ber **Aus Gruppe l?sen** wieder herausnehmen. Gruppen sind eine Ebene tief. Die Position eines einzelnen Elements oder einer Gruppe kann in der Tabelle per Doppelklick ge?ndert werden. Eine Gruppe hat eine gemeinsame Position; ihre Elemente behalten beim Verschieben ihre Abst?nde. Auch beim Ziehen eines Gruppenelements bewegt sich die gesamte Gruppe. Die Ansicht zeigt die XY-Draufsicht, die Z-Position steht in der Tabelle.

**Geometrie speichern/?ffnen** verwendet eine eigenst?ndige `.holzgeo`-Datei und speichert die importierte Netzgeometrie mit. Das ?ffnen ersetzt den aktuellen Geometriearbeitsraum nach R?ckfrage. Die Elemente sind derzeit unabh?ngig von Jobplan, Fr?sbahnen, NC-Ausgabe und Simulation: Verschieben oder Gruppieren ver?ndert keine Bearbeitung. Gro?e Netze ?ber 50.000 Dreiecken werden nicht importiert.

## Gemeinsames Projekt und Maschinenarbeitsraum

Unter **Geometrie** in der oberen Leiste lassen sich Linien erstellen und Bilder sowie STL-/OBJ-Netze als Elemente laden. Die Elementliste in **Elemente** zeigt Typ und Position. Unter **Linien verbinden** lassen sich Linien einer geschlossenen, ebenen Kontur auswählen. Daraus entsteht eine Fläche als separates Element. Die Quelllinien bleiben erhalten.

Unter **Fräsjobs → + Elementjob** lassen sich mehrere Elemente auswählen. Linien und Flächen können zusammen abgefahren werden. Bilder werden als Konturen oder Schraffur bearbeitet, 3D-Netze als Reliefs. Bilder und 3D-Netze verwenden je Typ eigene Jobs. Die Maße eines Bilds in der Arbeitsfläche bestimmen seine Bearbeitungsbreite. Die Bildbreite lässt sich im Kontextmenü der Elementliste einstellen. Ein Relief verwendet die im Job eingestellte Orientierung und Größe. Die Vorschau im Bearbeitungsdialog zeigt das erste gewählte Element, die Simulation den gesamten Job. Nach Positionsänderungen oder Entfernen eines Elements zeigt der Jobplan an, welche Jobs neu berechnet werden müssen. Dazu den Job bearbeiten und erneut übernehmen.

Beim Laden alter `.holzcnc`-Pläne werden erreichbare Bild- und Modellquellen in Elemente umgewandelt. Ihre zuvor berechneten Bahnen bleiben erhalten. Bei fehlenden oder unlesbaren Quellen bleibt der bisherige Job verwendbar und kann unter **Alte Vorlagen** bearbeitet werden. Speichern als `.holzprojekt` sichert Elementgeometrie, Rohteil, Jobs, Werkzeuge, Verfahrwege und Werkstücknullpunkt gemeinsam.

Unter **Maschine → Arbeitsraum und Nullpunkt** lassen sich die Verfahrwege und die Lage des Werkstücknullpunkts ab dem Maschinenminimum einstellen. **Elemente** zeigt die XY-Grenzen, **Simulation → Arbeitsraum** das Begrenzungsvolumen in der Werkzeugbahnansicht. Der Prüfbericht vergleicht die simulierten Bewegungen mit diesem Projektmodell. Ohne gesetzten Werkstücknullpunkt vergleicht er nur die Bahnspanne mit den Verfahrwegen. Die Standardeinstellung stammt aus dem XP-Profil (510 × 308 × 70 mm). Maschinenbezug und tatsächlicher Verfahrbereich sind vor Ort zu bestätigen.

## Rohteil als Projektelement

Unter **Geometrie → Rohteil einrichten** ein rechteckiges Rohteil anlegen oder bearbeiten. X und Y bezeichnen die Ecke mit den kleinsten Koordinaten, Z die Oberkante. Breite und Länge gehen in positive Achsrichtung, die Dicke reicht unter die Oberkante. Der Geometriearbeitsraum zeigt die Grundfläche, und die XYZ-Spalten der Elementliste erlauben das Verschieben.

Jedes Projekt kann ein Rohteil enthalten. Position, Abmessungen und Rasterauflösung werden mit den Elementen in der Projektdatei gespeichert. Der Materialabtrag verwendet dieses Rohteil auch beim Laden einer neuen Bahn. Ohne Rohteilelement bestimmt die Simulation das Rohteil aus der Bahn.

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

**Für XpertMILL bereitstellen** im Reiter **NC-Programm** exportiert die geladene NC-Bahn oder den berechneten Jobplan. Der Dialog schlägt den Ordner **XpertMILL-Import** vor. Der Export verwendet ASCII und Windows-Zeilenenden, entfernt Kommentare und vergleicht die Bewegungen im ursprünglichen und im aufbereiteten NC-Text mit dem HolzCNC-Parser.

In der VM **STEP-FOUR Windows XP 32 Bit** ist dieser Ordner als schreibgeschützte VirtualBox-Freigabe **HOLZCNC** eingerichtet. Im XP-Explorer den Pfad **\\VBOXSVR\HOLZCNC** öffnen. Dafür benötigt XP die VirtualBox-Gasterweiterungen. In XpertMILL den G-Code-Import auswählen und die NC-Datei aus der Freigabe lesen. Ein bearbeitetes XpertMILL-Projekt auf dem XP-Laufwerk speichern.

Für den ersten Importvergleich enthält **PRUEFUNG.NC** eine rechteckige Bahn von 10 × 5 mm. Die Kontur beginnt bei X 2 / Y 3, verläuft auf Z −0,5 mm und endet mit Rückzug auf Z +5 mm. Eintauchvorschub 120 mm/min, Konturvorschub 300 mm/min. Die Anzeige nach dem Import mit diesen Werten vergleichen. Der Test deckt lineare Bewegungen ab. Werkzeugwechsel, Stopps, Verweilzeiten und die Übernahme von Vorschüben des jeweiligen Produktionsauftrags müssen im installierten Importfilter geprüft werden. Der reale Lauf erfolgt nach Prüfung von Werkzeug, Werkstücknullpunkt und Bahn durch den Bediener in XpertMILL.
