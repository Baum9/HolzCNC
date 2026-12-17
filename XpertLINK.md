# XpertMILL und XpertLINK untersuchen

## Womit wir anfangen

[XpertMILL-Befunde und Eingangsprotokoll](XpertMILL-Befunde.md) mit Rampenanzeige, Treiberbestand, X-Korrektur und Parametervergleich.

Pro Versuch eine einzige Funktion untersuchen. Für den ersten Versuch eignet sich
**Controller driver → Common properties → new request**, weil wir die angezeigte
Firmware und das Board bereits aus einem Versuch mit dem Adapter allein kennen.
Wir wollen wissen, ob ein Klick neue USB-Daten liefert, welche Daten schon im
Leerlauf kommen und welche Anzeige eventuell aus dem Zwischenspeicher stammt.
„Lesen“ in der Oberfläche kann eine ausgehende Anfrage umfassen.

Der dokumentierte Test vom 14.12.2026 lief in der VM STEP-FOUR Windows XP 32 Bit,
XpertMILL LT 2.00.4 Build 134, XpertLINK 1.1.0.2, USB 03EB:0921, Firmware 1.3.9,
Board 1.0, SF-C2 getrennt. Die Anzeige „wait for manual reset“ gehört zu diesem
früheren Versuch. Diese Angaben bei jedem neuen Versuch mit dem realen Aufbau abgleichen.
Controller 5154 ist eine bisherige Zuordnung. 03EB:6124 ist eine andere Gerätekennung.

Die Aufnahme erfasst die USB-Grenze zwischen Gast und XpertLINK. Interne Vorgänge in
XpertMILL, die Signale am 25-poligen Anschluss und der mechanische Weg bleiben offen.
Ein erfolgreicher USB-Abschluss belegt weder eine Achsbewegung noch ihre Genauigkeit.

## Erster Mitschnitt mit VirtualBox

1. Den ersten Versuch als reinen Adaptertest mit vom Maschinenantrieb getrenntem
   XpertLINK planen. Falls der Aufbau dafür geändert werden müsste, zuerst nach
   Herstelleranleitung spannungsfrei herstellen. Bei ungeklärtem Aufbau zunächst
   vorhandene Exporte sichern. Keine Initialisierung, Parameterübertragung oder
   Bewegung für diesen Vergleich auslösen.
2. In einer PowerShell im Projektordner `.\XpertLINK-Aufnahme.ps1` aufrufen.
   Ohne Schalter prüft es nur VirtualBox, den VM-Zustand und die USB-Kennung.
   Es erwartet die oben benannte XP-32-Bit-VM, einen einzelnen freien Adapter und
   VBoxManage im Installationsordner von Oracle. Bei „Captured“ oder „Busy“ keine
   laufende Verbindung unterbrechen. Bei automatischer VM-Zuordnung ist ein
   separater geplanter Start ohne automatische Übernahme erforderlich.
3. XP 32 Bit starten, XpertMILL zunächst geschlossen lassen. Der Adapter muss vor
   der Zuordnung am Host verfügbar sein. Erst wenn die Prüfung „Bereit“ meldet,
   `.\XpertLINK-Aufnahme.ps1 -Aufnehmen` ausführen. **Dieser Aufruf weist der
   laufenden VM den Adapter zu.** VirtualBox schreibt in XpertLINK-Daten/XP-….pcapng.
   Die Aufnahme beginnt mit der Zuordnung, auch die Geräteinitialisierung kann enthalten sein.
   Die Ausgabe nennt den Zielpfad. Uhrzeit bzw. Stoppuhr beim Start notieren.
4. XpertMILL öffnen und den Dialog aufrufen. Sobald sich die Anzeige stabilisiert hat,
   zehn Sekunden ohne Bedienung abwarten. Zeitpunkt und sichtbare Felder festhalten.
   Einmal „new request“ anklicken, Rückmeldung und Zeit notieren, weitere zehn Sekunden
   warten. Den gleichen Klick zweimal mit jeweils genügend Abstand wiederholen.
   Falls ein anderer Dialog, eine Resetaufforderung oder ein Fehler erscheint,
   Wortlaut und Zeitpunkt erfassen und den Versuch dort beenden.
5. XpertMILL regulär schließen, XP herunterfahren und die fertige Datei prüfen.
   Ein erster kurzer Mitschnitt genügt. Die Skriptausgabe allein belegt keine
   vollständige Datei. Andere USB-Geräte sind für den Versuch überflüssig.
6. In HolzCNC über **Maschine → XpertLINK · Offline-Analyse** die Funktion wählen.
   Aufbau, Zeitpunkt, Klicks, Rückmeldungen und die Herkunft der Werte notieren.
   Screenshots und beliebige Originalexporte mit Kategorie und Zeitpunkt hinzufügen.
   Auch eine reine Dokumentation ohne Mitschnitt lässt sich sichern.
7. Unter **USB-Aufnahmen vergleichen** dieselbe Datei als A und B laden. Die Adresse
   anhand des zugeordneten Adapters bestimmen. VirtualBox kann bei der Anmeldung
   von Adresse 0 auf eine andere wechseln. Nur die aktive Adresse vergleichen.
   Bei USBPcap die Zuordnung in der Aufnahme prüfen. Die Auswahl im Dialog ist manuell.
   Zeitfenster relativ zum ersten Paket der Datei in Millisekunden wählen. Beispiel
   bei Klick um Sekunde 32 und ruhiger Anzeige ab Sekunde 20
   **A 20000-30000**, **B 31000-41000**. Ende jeweils ausgeschlossen.
   Kein Zeitfenster bedeutet die vollständige Aufnahme. Die Einzelansicht zählt
   ab dem ersten ausgewählten Paket. Die Frame-Nummer bezieht sich auf die Originaldatei.
8. **Versuch sichern** legt einen neuen Ordner an. Für die Wiederholungen dieselbe
   Referenz und jeweils ein eigenes B-Fenster wählen. Zusätzlich zwei ruhige Fenster
   vergleichen, damit Zähler und periodische Meldungen auffallen.

Falls keine USB-Pakete vorliegen, zuerst Dateigröße, VM, Zeitpunkt und Gerätezuordnung
prüfen. Als zweite Quelle werden vorhandene USBPcap-Aufzeichnungen unterstützt.
Nur auf die eigene Maschine begrenzte Dateien verwenden. Beim Sichern wird die ganze
Originaldatei kopiert, auch wenn nur ein Gerät oder ein Zeitfenster angezeigt wird.

## Welche Daten wir sammeln

| Reihenfolge | Einzelne Beobachtung | Vergleich und erwarteter Nachweis |
|---|---|---|
| 00 | XpertMILL geschlossen, Start, Leerlauf | Initialisierung und periodische Übertragungen voneinander trennen |
| 01 | Common properties aktualisieren | Firmware, Board, Status und leere SF-C2-Felder mit Frames verknüpfen |
| 02 | Fehlerstatistik anzeigen | Vorher/Nachher vergleichen, auch leere Antworten belegen, nichts löschen |
| 03 | Treiberdaten exportieren | Lokalen Export und explizites Auslesen in getrennten Versuchen untersuchen |
| 04 | Rampen anzeigen und exportieren | Achse, Profil, Einheiten, Diagramm und Rohwerte derselben Einstellung zuordnen |
| 05 | Maschinenprofil exportieren | Sollprofil, gespeicherte Daten und tatsächlich gelesene Parameter unterscheiden |
| 06 | Vorhandene Aufzeichnungen mit SF-C2 vergleichen | Herkunft von Firmware, Seriennummer und Status klären |
| 07 | Positionsanzeige untersuchen | Quelle, Bezug, Einheit, Aktualisierung und Verhalten bei fehlenden Werten prüfen |
| 08 | Referenz, Werkzeug, Nullpunkt, Handbetrieb | Zunächst nur vorhandene Protokolle oder simulierte Zustandsfolgen auswerten |

Für jeden Schritt die konkrete Oberfläche, Programmversion, Hardwarezustand und
genaue Fehlermeldung dokumentieren. Unbekannte Werte leer lassen. Treiber-, Rampen-
und Maschinenexporte möglichst im ursprünglichen Dateiformat zusammen mit einem
Screenshot der jeweiligen Anzeige sichern. Bei manuellen Angaben helfen
Parameter-ID, Achse, Feldname, angezeigter Text inklusive Dezimalkomma, Einheit,
Quelle und Zeitpunkt. Werte nicht für den Vergleich ändern.

Offene Punkte aus dem Profil sind der X-Korrekturwert des Monteurs, der Unterschied
zwischen 0,500 und 0,750 mm Referenzabstand, die gemeinsame X/Y-Schalterangabe
und die tatsächliche Positionsquelle. Keine davon aus dem Dateinamen oder einer
ähnlich aussehenden Zahl ableiten.

## Vom Versuch zur Funktion in HolzCNC

1. **Rohdaten sichern.** Versuch.json enthält die Zuordnung, Notizen, das bisherige
   Profil als Referenz, Zeitfenster und SHA-256 der Originalkopien. Nur Ordner mit
   vollständigem Manifest verwenden. A.jsonl und B.jsonl enthalten pro Frame Zeit,
   Kanal, Status, Setup und Nutzdaten. B enthält zusätzlich seen_in_A.
   Vergleich.txt fasst die ersten 100 Häufigkeitsunterschiede zusammen und prüft
   auch die Reihenfolge. Zum erneuten Analysieren die in Versuch.json genannten
   Originale und Zeitfenster wählen.
2. **USB auswerten.** usb_capture.py liest VirtualBox-PCAPNG (Linktyp 220, 64-Byte-
   usbmon-Kopf) und USBPcap (249, PCAP oder PCAPNG). Eine Schnittstelle, ein Abschnitt,
   Enhanced Packet Blocks, höchstens 64 MiB und 200.000 Pakete. S/C/E stehen für
   Anfrage, Abschluss und Fehler. Die IRP-ID verbindet Anfragen und Abschlüsse
   innerhalb eines Fensters, soweit eindeutig. Ein fehlender Partner bleibt offen.
   Bei VirtualBox können angeforderte und enthaltene Bytezahl verschieden sein.
   Die USB-Zeit beschreibt den Transfer. Die Steuerung kann später reagieren.
3. **Vermutungen prüfen.** Nur gleichartige Quellen und gleich lange Zeitfenster
   vergleichen. Der Vergleich ignoriert absolute Zeiten und IRP-IDs. Ein neuer
   Bytewert kann auch ein Zähler sein. Kein USB-Unterschied kann lokale Verarbeitung
   oder eine laufende Hintergrundabfrage bedeuten. Für jedes Feld Frame, Bytebereich,
   Richtung, Bytefolge, Einheit, Skalierung, Version, Gegenbeispiel und offene
   Alternativen festhalten. Anfrage und fachliche Antwort können über mehrere
   USB-Transfers verteilt sein.
4. **Eine Funktion offline nachbilden.** In xpertlink.py liefert TraceSource die
   gespeicherten Transfers. Ein ProtocolDecoder pro belegter Funktion liefert
   Observation mit Framebezug, Quelle und Nachweis. Erstes Ziel ist die Anzeige
   aus „Common properties“. Unbekannte oder verkürzte Antworten dürfen keine
   früheren Werte als aktuell bestätigen. Für Exporte nach Sichtung der Originale
   eigene Leser je Format und Version ergänzen. Unbekannte Felder erhalten.
5. **Gegenprobe.** Zwei Wiederholungen zum Erkennen verwenden, die dritte vorher
   zurückhalten. Den Decoder am dritten Mitschnitt gegen den Screenshot prüfen.
   Leerlauf, fehlende Antwort, veränderte Reihenfolge, USB-Fehler und abgeschnittene
   Daten mit Offline-Beispielen abdecken. Erst bei Übereinstimmung die nächste
   Funktion untersuchen. Ohne abweichende Beispielwerte bleibt die Skalierung offen.
6. **Position gesondert bewerten.** Geplante Bahn, ausgegebene Schritte, Rückmeldung
   vom Antrieb und unabhängig gemessene Achse unterscheiden. Für jeden Wert Achse,
   Maschinen- oder Werkstückbezug, Zeitbasis, Alter und Referenzzustand festhalten.
   Alte, fehlende oder zeitlich nicht zuordenbare Werte gelten als unbekannt.
   Eine plausible Anzeige belegt keine Erkennung von Schrittverlusten.
7. **Spätere Hardwareanbindung.** Vor einem eigenen Live-Treiber den verfügbaren
   Host-Treiber, die Initialisierung, Nebenwirkungen, Zeitüberschreitungen und das
   Verhalten bei Verbindungsabbruch belegen. Als erstes nur eine verifizierte
   Abfrage mit definiertem Antwortformat umsetzen. Keine aufgezeichneten Bytes
   pauschal erneut senden. Für Maschinenbewegungen sind separat die Schutzfunktionen,
   Referenzierung, Achsgrenzen, Puffer und das Stoppverhalten zu prüfen.
   Die Analyse ist vom SimulatorDriver getrennt. Es gibt keinen USB-Sendepfad in HolzCNC.

## Quellen

- Lokale Unterlagen in Dokumente/ChatGPT/Holz CNC Postprozessor/Dokumentation/Maschinendaten.md
  und [bisheriges Maschinenprofil](profiles/step_four_540_16.toml)
- [Oracle VirtualBox 7.2, VBoxManage controlvm usbattach](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html)
- [VirtualBox-Quelltext zum PCAPNG-Format](https://github.com/mirror/vbox/blob/master/src/VBox/Devices/USB/VUSBSnifferPcapNg.cpp)
- [USBPcap-Format](https://desowin.org/usbpcap/captureformat.html)

## 16.12.2026 · USB-Aufnahme für den Werkzeugtest vorbereiten

Der XpertMILL-Dialog **Werkzeugtestkonfiguration** wurde als Ausgangsstand dokumentiert; eine Antastung ist nicht erfolgt. Für den USB-Vergleich gilt der Ablauf oben: die VM starten, den Aufnahmeaufruf ohne Schalter nur zur Prüfung verwenden und erst nach VM-Status `running` sowie genau einem XpertLINK 03EB:0921 mit Host-Status `Available` die Aufnahme explizit starten. Der Schalter `-Aufnehmen` hängt das Gerät an die VM und erstellt eine PCAPNG-Datei; das ist keine read-only Prüfung.

Read-only VBoxManage-Vorprüfung: XP-32-Bit-VM war `poweroff`; der Host listete den XpertLINK als `Unavailable`. Daher kein Mitschnitt und keine Gerätezuordnung. Ein Aufruf des Skripts ohne `-Aufnehmen` wurde in dieser PowerShell durch die Ausführungsrichtlinie blockiert; dieselbe Statusinformation wurde direkt mit `VBoxManage showvminfo` und `list usbhost` gelesen. Keine Richtlinie geändert.

Für einen späteren Einzelversuch: vor dem Antasten eine ruhige Ausgangsphase mitschneiden, sichtbare Einstellung und Zeitpunkt festhalten, nur den einen Testvorgang auslösen, Rückmeldung und automatische Z-Bewegung zeitlich markieren, danach eine ruhige Endphase erfassen. USB-Daten korrelieren eine Host-/Controllerkommunikation, beweisen aber weder elektrischen Kontakt am Werkzeugschalter noch eine tatsächliche mechanische Z-Bewegung. Rohdatei sichern und Offline-Analyse verwenden.