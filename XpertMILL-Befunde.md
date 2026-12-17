# XpertMILL – Befunde und Eingangsprotokoll für HolzCNC

Neue Angaben hier mit Datum, Herkunft, Einheiten, Zuordnung und offenen Punkten ergänzen. Einträge bleiben erhalten, auch wenn spätere Beobachtungen davon abweichen. Vor einem neuen Versuch [Parametervergleich](XpertLINK-Daten/Auswertung-2026-12-15/Parametervergleich.csv) und [Versuchsplan](XpertLINK.md) abgleichen. Nur fehlende Beobachtungen wiederholen.

## 15.12.2026 · Rampendaten aus dem deutschen Dialog

Quelle R01 ist der im Chat übermittelte Screenshot **Controllertreiber: XpertLink → Rampendaten**. Die Werte sind hier transkribiert. Eine Originalbilddatei liegt im Projekt nicht vor. Die Aufnahme zeigt weder den angeschlossenen Controller noch eine Bestätigung, dass die Werte übertragen wurden.

| Anzeige | Abgelesener Wert | Zuordnung in Controller/XpertLink.cfg |
|---|---|---|
| Speed | 1.000 mm/min | Eingabewert der Rampenansicht, keine Zuordnung zu einer Maximalgeschwindigkeit |
| Rampe bei Geschwindigkeitsänderung neu berechnen | angehakt | Zuordnung offen |
| Lineare Rampe | abgewählt | P0703 wäre 0 |
| Exponentielle Rampe | ausgewählt | P0703 = 1 |
| Startfrequenz | 120 Hz | P0020 = 120, laut info.dat Vollschritte/s |
| Beschleunigung | 15.000 Steps/s², Feld ausgegraut | P0702 = 15000, laut info.dat nur für lineare Rampe |
| Maximalfrequenz | 7.500 Hz | P0023 = 7500 |
| Rampensteigung | 80 % | P0022 = 80 |
| Beschleunigungszeit | 88 ms | Ergebnisfeld, Beschriftung in der Grafik sieht nach 87 ms aus. Ursache offen |
| Anzahl der Schritte | 99 Steps | Ergebnisfeld, Schrittart nicht bestätigt |
| Weg von V-max bis Stop | 0,74 mm | Angezeigter Rechenwert, kein gemessener Anhalteweg |

Die Skizze zeigt X/Y und ein graues Z. Keine eindeutige Achszuordnung aus der Skizze ableiten. Sichtbar sind auch „übernehmen“, Controller Info, Allgemeine Daten, IO-Test, XpertLink Parameter und Fehlerstatistik. Der frühere Test vom 14.12. mit getrenntem SF-C2 zeigte bereits 120 Hz, 7.500 Hz, 80 %, 88 ms, 99 Schritte und 0,74 mm. Die sichtbaren Rampendaten allein bestätigen deshalb keine Rückmeldung der Maschine.

## 15.12.2026 · Programm- und Treibersicherung

Quelle F01 ist der frühere Screenshot des Öffnen-Dialogs in XP. Er zeigt den Ordner `C:\Program Files\XpertMill\Program\Firmware`. Quelle D01 ist die laufende XP32.vdi der VM „STEP-FOUR Windows XP 32 Bit“, nur lesend ausgewertet. Das [Inventar](XpertLINK-Daten/XP32/Inventar.json) enthält Gastpfade, Größen, Änderungszeiten soweit zuordenbar und SHA-256. Die [Dateiliste](XpertLINK-Daten/Auswertung-2026-12-15/Dateien.csv) lässt sich filtern.

- Vollständiger [XpertMill-Ordner](XpertLINK-Daten/XP32/Program%20Files/XpertMill) mit 367 Dateien, 14 Unterordnern und 37.601.555 Bytes. Zusätzlich 15 zugehörige Windows-Dateien aus inf, system32/drivers und system32/DRVSTORE. Insgesamt 382 geprüfte Kopien und 38.021.886 Bytes. Alle zehn extrahierten DRVSTORE-Dateien stimmen nach Dekompression mit Paketdateien überein.
- Die VM lief während des Lesens. Bei der zweiten Prüfung unterschied sich `Program/XpertMill.cfg` in zwei Bytes des Felds TIME. Die erste Fassung bleibt im Bestand, die [zweite Fassung](XpertLINK-Daten/Versionen/89665a0792f23aeb/Program%20Files/XpertMill/Program/XpertMill.cfg) ist separat gesichert. Das ist eine Dateisicherung ohne gemeinsamen Snapshot-Zeitpunkt, Registry oder vollständiges XP-System.
- Beide Fassungen der Konfiguration und alle Exporte lokal halten. Die Binärdateien und Rohdaten liegen im von Git ausgeschlossenen Ordner XpertLINK-Daten. Die folgenden Pfade sind relativ zu XpertMill/Program.
- Der lokale Stand aus dem bisherigen [STEP-FOUR-Profil](profiles/step_four_540_16.toml) dokumentiert XpertMILL LT 2.00.4 Build 134, Board 1.0, Firmwareanzeige 1.3.9 und USB 03EB:0921. Der Besitzer meldete Anschluss der SF-C2 und Kompatibilitätsprobleme beim Versuch mit XpertMILL. Genaue Fehlerursache und aktueller Verbindungszustand sind offen.

### Was bereits vorhanden ist

| Fund | Belegt und für HolzCNC relevant |
|---|---|
| Controller/info.dat | Beschreibungen in XLINK und TIP. P0001 ist je nach Controller unterschiedlich definiert. PX steht in vielen Schlüsseln für eine Achsnummer. |
| Controller/XpertLink.drv | 1.077.248 Bytes, x86, Dateiversion 2.0.0.0. [109 benannte Exporte](XpertLINK-Daten/Auswertung-2026-12-15/XpertLink-Exporte.txt). Enthält Verweise auf SetupAPI, DeviceIoControl, ReadFile und WriteFile. |
| Programmschnittstelle | GETFIRMWAREVERSION, GETRAWSTATUS, GETAXISSTAT, GETINPUTS, GETPOS, GETABSPOS, GETREALPOS, GETIOPOS, SETPOSCALLBACK und WERKZEUGMESSEN. Signaturen, Einheiten, Rückgabewerte und tatsächliche Positionsquelle sind offen. GETREALPOS belegt keinen Encoder. |
| S4MillingMachine.dll, S4Machine.dll, Machines/Config20.dll | Kandidaten für Maschinenlogik und Kalibrierung. Config20 exportiert GetPosCfg, LoadKorrData, SaveKorrData und ConvertV2. Lang/EN/XpertLink.dll enthält keine benannten Exporte. |
| USB Driver | Alle 20 Dateien bytegleich zur VM. Alle in den fünf INF-Dateien genannten Quelldateien vorhanden. DPInst.exe x86 und dpinst.xml enthalten eine ältere Installationsvariante. Kein x64-Treiber im Paket. |
| XpertLink.inf und XpertLink.sys | 03EB:0921, x86, Version 1.1.0.2. SYS mit 82.245 Bytes stimmt mit der installierten Datei überein. INF stimmt mit oem3.inf und XpertLink.Inf in WINDOWS/inf überein. |
| Xpert6124.Inf und Xpert6124.sys | Separates Paket für 03EB:6124, unprogrammierter Controller, x86, SYS 18.232 Bytes, Version 1.0.0.0. INF entspricht oem2.inf. Beide USB-Pakete nennen MaximumTransferSize 4096 und DebugLevel 2. Das ergibt keine feste Paketlänge. |
| Weitere USB-Pakete | FTDIBUS.INF und XPERTMILL.INF betreffen FTDI 0403, IWUSB.INF betrifft 0E50:0001. Die CAT-Dateien gehören zu FTDI. Keine eingebettete Signatur in den zwei XpertLink-SYS-Dateien festgestellt. |
| Firmware | XpertLink.cfg verweist über FILE auf XpertLink.bin (35.732 Bytes), über FILE_FA auf XpertLink-FA.bin (43.868 Bytes). sfu550_41.bin hat 25.282 Bytes. Die erste Sicherung von XpertLink.bin stimmt mit der Ordnerkopie überein. Firmwareversion im Gerät und Dateiversion sind noch nicht abgeglichen. |
| Hilfen und Beispiele | XpertMill.chm und Lang/EN/XpertMill-EN.chm sind lesbar. Sechs S4M-Beispiele, zwei S4B-Makros, 44 WKZ- und 24 MD-Dateien, darunter Sprachvarianten. Filter/GCDEC2.dll ist für den G-Code-Import relevant. |
| Laufzeit | Bei 31 statisch geprüften PE-Modulen waren die namentlichen internen Importe auflösbar. glut32.dll, mfc42.dll und msvcp60.dll sind in XP unter WINDOWS/system32 vorhanden. Die Sicherung ist kein geprüfter eigenständiger Installer. |

## 15.12.2026 · Maschinen- und Parametervergleich

Die CSV enthält 309 unterschiedliche numerische Parameterkennungen aus vier Abschnitten [PARAMETER]. Die Bezeichnungen stammen aus info.dat, bei Achsen über das PX-Muster. Leer bedeutet im betreffenden Abschnitt nicht gefunden. Positionen im Abschnitt [POS] sind gespeicherte Werte ohne Messnachweis.

| Parameter | XpertLink.cfg | basic540.dat | XpertLink V2.cfg und XPERTLINK.old |
|---|---:|---:|---:|
| P1004, Vollschritte/m für X | 66688.896000 | 66688.896000 | 66666.666667 |
| P2004 und P3004, Y und Z | 66666.666667 | 66666.666667 | 66666.666667 |
| P1023, Arbeitsbereich X roh | 510000 | 510000 | 530000 |
| P2023 und P3023, Y und Z roh | 308000 / 70000 | 308000 / 70000 | 308000 / 70000 |
| P1022, P2022, P3022, Abstand roh | 500 | 500 | 500 |
| P0020 / P0022 / P0023 | 120 / 80 / 7500 | 120 / 80 / 7500 | 120 / 80 / 7500 |
| P0702 / P0703 | 15000 / 1 | fehlt | 13100 / −1 |
| P0026 | 0 | 0 | 1 |

**X-Korrektur des Monteurs.** Der Nutzer berichtet eine Korrektur für X. Bei 1,8° pro Vollschritt entsprechen 200 Vollschritte einer Umdrehung. Aus 200 × 1.000 / P1004 folgt für X rund 2,999 mm/U, für Y und Z 3,000 mm/U. Damit ist eine achsspezifische Korrektur in zwei Dateien bereits enthalten. Die frühere pauschale Angabe 3,000 mm/U im VM-Profil ist für X ungenau. Zielwert laut Monteur und aktiver Gerätestand bleiben getrennt zu bestätigen. Keine zweite Korrektur auf diese Werte aufschlagen.

**Rampen.** Im Maschinenprofil enthalten P1031, P2031 und P3031 den Wert 112, während der globale Parameter P0022 den Wert 80 enthält. Priorität und Verwendung offen. Die Bedeutung von −1 bei P0703 ist in der erfassten Hilfe für 0 und 1 nicht erklärt. Die ältere Firmwareanzeige von 0,750 mm gegenüber 0,500 mm im Profil ist weiterhin ungeklärt.

## 15.12.2026 · A01 Allgemeine Daten und D02 Defaultwerte

Quelle A01 ist der neue Screenshot „Controllertreiber: XpertLink → Allgemeine Daten“. Firmware V1.3.9, Board V1.0, XpertLink-Seriennummer nur Nullen. Der Dialog zeigt jetzt **SFC2-Version ST4FR REV 2.1** und **SFC2-Seriennummer 5154**. Die Nummer stimmt mit der bisherigen Zuordnung überein. Am 14.12. waren beide Felder bei getrennter SF-C2 leer. Der neue Screenshot belegt die Anzeige. Ob unmittelbar davor „neue Abfrage“ ausgelöst wurde und woher die Werte stammen, ist offen. Der Firmwarepfad lautet `.\Firmware\XpertLink.bin`, rechts ist ein grüner Punkt sichtbar. Kein Update belegt.

D02 zeigt den Dialog „Defaultwerte“. Die Schaltflächen erlauben das Einlesen aus Firmwaredatei, XpertLink oder Parameterdatei. Die zuletzt verwendete Quelle ist unbekannt. Die Zahlen passen zu [DEFAULTS] in der gesicherten XpertLink.cfg. Sie sind getrennt von [PARAMETER], den Rampendaten R01 und dem aktiven Gerätespeicher zu bewerten.

| Feld | Anzeige |
|---|---|
| Referenzfahrt X / Y / Z | je 1.000 mm/min |
| Dauertest / Pause / Werkzeugtest / Default | 0 / 1.000 / 500 / 700 mm/min |
| Referenzpunktabstand X / Y / Z | je 0,750 mm |
| Schritte pro mm X / Y / Z | je 133,333, Datei je 133.332993 |
| Maximaler Verfahrweg X / Y / Z | 510,001 / 308,003 / 69,998 mm |
| Z-Position bei Pause | 0,000 mm |
| Rampenanfahrt / Beschleunigung | 300 Hz / 100 Steps/s² |
| STEP H-Akt. X / Y / Z | an / an / an |
| DIR H-Akt. X / Y / Z | an / aus / an |
| Select-Leitung invertieren (HIGH-ACTIVE) | aus |
| 4. Achse | Schrittmotortreiber X-Achse ausgewählt, Relais-Modul abgewählt, Relais 1 (PIN6) und 2 (PIN7) invertieren beide aus |
| Neue Firmwaredefaultwerte bei Update mit gespeicherten Defaultwerten überschreiben | angehakt |

Die Differenz 0,750 zu 0,500 mm ist jetzt zwei getrennten Konfigurationsbereichen zugeordnet. 100 Referenzschritte geteilt durch 133,332993 Schritte/mm ergeben gerundet 0,750 mm. Die Werte 68.000, 41.067 und 9.333 Schritte erklären mit demselben Faktor die drei angezeigten Wege. Der tatsächliche Abstand am Gerät bleibt ungeklärt.

## 15.12.2026 · I01 IO-Test

Der Screenshot zeigt den 25-poligen Anschluss. „Testmode (ohne SFC2!)“ ist nicht angehakt. Obere Reihe von links nach rechts an Pins 1–9 rot, 10–13 grün. Untere Reihe Pins 14–17 rot, grün, rot, rot. Pins 18–25 als GND gruppiert. CLK/DIR 1–4 und ES-Z bzw. ES-XY sind sichtbar. Das ist eine Momentaufnahme. Signalpegel, Polarität und Schalterfunktion wurden nicht durch Zustandswechsel geprüft.

## 15.12.2026 · P01 XpertLink Parameter

Vier überlappende Ausschnitte im Chat. 33 globale und neun X-Achsen-Parameter vollständig lesbar. Die [Tabelle mit 203 Parametern](XpertLINK-Daten/Auswertung-2026-12-15/XpertLink-203-Parameter.csv) enthält die Transkription in der Spalte „Anzeige P01“. Alle 42 stimmen zeichengetreu mit dem erneuten Lesezugriff auf XP32.vdi überein. Die übrigen 161 Werte stammen aus der Datei. Angeschnittene Zeilen wurden nicht ergänzt. Die 309 IDs im früheren Vergleich sind die Vereinigungsmenge von vier Dateien.

Datei `C:\Program Files\XpertMill\Program\Controller\XpertLink.cfg`, SHA-256 `55ee607d0c25d589fb5e26dac2a6a56083912380f131729b388d8224339a41e7`. Sie ist bytegleich zur ersten Sicherung. P1004 = 66688.896000 ist damit auch im X-Achsen-Dialog sichtbar. Ob es sich um frisch vom Controller gelesene Daten handelt, ist unbekannt.

Die Dialogtexte in Controller/XpertLink.drv bestätigen „Parameterdatei erstellen...“ und „Achsenparameter exportieren“ als getrennte Optionen. Der Exportversuch ist unter M01–M12 dokumentiert.

## 15.12.2026 · M01–M12 Maschinentreiber Basic 540

Der Besitzer meldet, dass beim Anklicken des Exports nichts sichtbar passiert und die Fehlerstatistik leer ist. Die [203 Parameter aus der aktuell gesicherten XpertLink.cfg](XpertLINK-Daten/Auswertung-2026-12-15/XpertLink-203-Arbeitsstand-M01.csv) gelten als Arbeitsstand für HolzCNC. Der Export ist dafür nicht mehr erforderlich. Die 42 Zeilen aus P01 belegen den damaligen Stand. Die CSV trennt diese Beobachtung vom neu gelesenen Stand. Keine Bestätigung des laufenden Gerätespeichers.

### Vergleich nach Änderung der Referenzschalter-Konfiguration

Laut Besitzer läuft der Ablauf nach Abwahl der Referenzschalter wie in der Anleitung. Die genaue Passage, die mechanische Ausstattung und die Funktion der Schalter sind offen. Die ursprüngliche Sicherung bleibt erhalten. Erneut aus XP32.vdi gelesen und separat archiviert wurden [XpertLink.cfg](XpertLINK-Daten/Versionen/ec97e4d1f9ae7bcf/Program%20Files/XpertMill/Program/Controller/XpertLink.cfg) und [basic540.dat](XpertLINK-Daten/Versionen/f6f507ae40368d57/Program%20Files/XpertMill/Program/Machines/basic540.dat). Beide enthalten dieselben fünf Änderungen im Abschnitt PARAMETER. 198 von 203 bzw. 264 von 269 Parametern sind gleich geblieben.

| ID | Vorher | M01 | Bedeutung nach Controller/info.dat |
|---|---:|---:|---|
| P0505 | 1 | 0 | Referenzschalter deaktiviert |
| P1025, P2025, P3025 | je 0 | je 1 | X, Y, Z ignorieren laut PX025 aktive Referenzschalter während der Fahrt. Für 0 beschreibt die Datei eine Notausreaktion. Das ist kein Nachweis zur unabhängigen Not-Halt-Schaltung. |
| P7100 | 5 | 0 | Eingang für Werkstückvermessung. Das Eingabefeld für die Messplatte ist jetzt leer. Die Ursache der Änderung ist offen. |

Außerdem hat sich im Abschnitt POS der gespeicherte Wert YABS in der CFG von 10719 auf 41066 und in der DAT von 257.602500 auf 0.000000 geändert. Einheiten, Bezug und Aktualisierungszeit sind nicht gleichgesetzt. Daraus keine reale Position oder Fahrt ableiten. Die Einzeloptionen P0541–P0543 blieben 0. Sie sind von PX025 zu unterscheiden.

### Transkription der zwölf Dialogansichten

1. **M01 Allgemeine Daten.** Z-Achse bei HALT auf Nullposition (Referenzschalter-Z-Position) fahren ist angehakt. Interpoliertes Positionieren ist ausgewählt, beide Positionieroptionen sind ausgegraut. Z-Nullpunkt auf Materialoberseite. HALT-Verhalten unter deaktivierter Referenzierung ungeklärt.
2. **M02 Maschinenabmessungen.** Maximaler Verfahrweg X 510, Y 308, Z 70 mm. Das sind Weglängen. Absolute Maschinenkoordinaten der Endpunkte stehen hier nicht.
3. **M03 Achsenkonfiguration.** X, Y und Z aktiviert, Motorwinkel jeweils 1,800°. X über Schrittweite 66.688,896 Steps/m eingestellt, abgeleitete Steigung 2,999 mm/U grau. Y und Z über Steigung 3,000 mm/U eingestellt, je 66.666,667 Steps/m grau. T und U als Parallelachsen aus. Damit bestätigt die Oberfläche die schon gespeicherte individuelle X-Einstellung. Die mechanische Kalibrierung ist nicht gemessen.
4. **M04 Geschwindigkeiten.** Maximum je Achse 2.001 mm/min. Positionieren 1.000, Z heben 1.000, Z senken 1.200 mm/min.
5. **M05 Rampen.** Anfahrt 120 Hz, Steigung 80 %, maximale Frequenz der e-Funktion B 7.500 Hz, Rampensprungfrequenz 150 Hz. Exponentielle Rampe ausgewählt. Rampentyp, Speed 1.000 mm/min und Beschleunigung 15.000 Steps/s² ausgegraut. Vmax-X/Y/Z je 0 mm/min in der Rampenansicht, getrennt von M04. Diagramm f [Hz] gegen t [s], Skalenmarken bei 0,206 / 0,310 / 0,398 / 0,479 / 0,556 / 0,630 / 0,702 s. Keine gemessene Rampendauer.
6. **M06 Werkzeugtest.** Werkzeugtest und automatische Z-Nullpunktermittlung beide aus. Inaktive Felder zeigen X 3,44, Y 307,90, Positionieren bis Z 50,00 mm, Z senken 300 mm/min, kein markierter Eingang E1–E8, Öffner und Sofortstop bei Kontakt markiert. Unten über Werkzeugtestschalter, Messplatte oder Nivellierstift keine Auswahl, Eingang leer, Z senken 200 mm/min, H 0,000 mm. Die Beispielgrafik zeigt die Materialunterseite, maßgeblich für die Einstellung ist M01. Keine bestätigte Tasterposition.
7. **M07–M08 Ausgänge.** Maschinenspezifische Konfiguration. OUT1 und OUT2 bei „Motor ein“ beide EIN, bei „Motor aus“ und „Verhalten bei Notaus“ beide AUS. Kreuzsymbole bei Programmstart/-ende, Frässtart/-ende, Motor ein nach Hochlaufzeit, Beginn und Ende von Z senken, Zustellung senken/heben, Z heben, Fräspause (HALT) und Fräsabbruch. Alle sichtbaren VZ1 und VZ2 jeweils 0,0. L- und H-Impulsdauer 0 ms. Die beiden Schaubilder sind für XpertCNC551/552 beschriftet. Die reale Belegung der SF-C2 ist damit nicht bestätigt.
8. **M09 Eingänge.** Alle acht Zuordnungsfelder leer. Die ausgegrauten Typen zeigen E5 als Öffner und E1–E4 sowie E6–E8 als Schließer. Gleiche Schaubilder für XpertCNC551/552.
9. **M10 Referenzschalter.** „Referenzschalter vorhanden“ aus. Nach Reset letzte bekannte Position, keine automatische Referenzierung. Inaktive Reihenfolge ZYX (auch P0501–P0503 = 90, 89, 88). Dieser Stand korrigiert die frühere Angabe ZXY im dokumentarischen TOML. Angezeigte Geschwindigkeiten X/Y/Z 1.500 / 1.500 / 250 mm/min, Abstände X/Y/Z je 0,500 mm, U/T je 1,000 mm, maximaler Wegfahrweg je 10,000 mm. XY gemeinsam, XYZ Schließer. Die drei einzelnen Kästchen „Ref-Schalter ignorieren“ sind leer und ausgegraut. Positionen X-min, Y-max, Z-max. Separate Endschalter XYZ nicht markiert. Keine Aussage über die reale Verdrahtung.
10. **M11 Schrittmotor.** Je Achse 1.450 mA und 50 % Stromabsenkung grau. Absenkung bei Stillstand aktiviert, Toff 800 ms. Keine Drehrichtungsumkehr, Halbschrittbetrieb gewählt. Keine Strommessung.
11. **M12 HBox.** X +/− unvertauscht, Y und Z vertauscht. Frässteuertasten aktiviert. Normalbetrieb / Eilgang jeweils 750 / 1.200 mm/min, Override-Schritt 3 / 15 %, Wegschritt 0,100 / 1,000 mm und Spindeldrehzahl 8.000 / 15.000 U/min. Vorhandensein einer physischen HBox nicht belegt.

### Konsequenz für die Planung von HolzCNC

Die letzte bekannte Position nach Reset bleibt als historischer Wert gekennzeichnet. Ohne nachgewiesenen Maschinenbezug sind die absoluten Softwaregrenzen und die Z-Zielposition bei HALT nicht verifiziert. Die leere Fehlerstatistik belegt keine Schalterfunktion. Das lokale XpertMILL-Handbuch, S. 140, verweist für Änderungen der Referenzschalterparameter auf STEP-FOUR-Supportanweisungen. Die genaue anlagenspezifische Anleitung und das reale Schalterverhalten bleiben zu klären. Der Simulator erhält keine automatische Freigabe zur Maschinensteuerung.

## 15.12.2026 · L01 Vorbereitung der Positionsaufzeichnung

Der Besitzer meldet, dass manuelles Nullen am Ende des Verfahrwegs funktioniert. Das lokale STEP-FOUR Basic 540-16 Maschinenhandbuch beschreibt auf S. 2-25 (PDF-Seite 43) das manuelle Bestätigen der X/Y-Position am mechanischen Anschlag und in Abschnitt 2.18 optionale Referenzschalter. Die Aussage „Hardware-Endschalter“ ist eine Besitzerangabe. Elektrisches Schaltsignal, Abschaltwirkung, Bezug aller drei Achsen, Wiederholgenauigkeit und Positionsrückmeldung sind damit nicht nachgewiesen. Maschinenreferenz, Werkstücknullpunkt und Werkzeugspitze getrennt erfassen.

Als „Test 2mm“ kommt Importtest/SIM2MM.S4M infrage, 207.985 Bytes, S4WMF V4.5/V1R1, SHA-256 45F09EC7376FB7BD3ED020939AE1E0C00F722C46F1B6B373E572866BE0FB37AB. TEST/SIM2MM.S4M ist auf S4M-20261214-215904.iso gelistet. In XP war XpertMILL_V2.iso eingelegt. Das aktuell geöffnete Projekt konnte nicht abgelesen werden. Die S4M enthält Werkzeug- und Materialtexte. Keine verifizierte Z-Spanne, Anfahrt, Rückfahrt, Spindel- oder HALT-Funktion. Die Dateibezeichnung belegt keinen Luftlauf.

VirtualBox meldete die XP-32-Bit-VM laufend mit XpertLink 03EB:0921. Keine PCAP-Datei im Projekt gefunden. Das Aufnahmeskript benötigt bei der Zuordnung einen freien Adapter. Keine laufende Verbindung getrennt, kein Fahrbefehl und kein Aufnahmebeginn. Keine Messdaten zu L01.

### Vergleichsfolge für die spätere Auswertung

| Teil | Beobachtung | Auswertung |
|---|---|---|
| L01a | Stillstand mit bestehender Positionsanzeige, Koordinatenbezug und Zeitmarke | Regelmäßige USB-Meldungen und Ruhewerte bestimmen |
| L01b | Einzelne reine Anzeigeabfrage, falls vorhanden, sonst Dialogwechsel ohne Fahrt | Mit L01a vergleichen. Lokale Umrechnung und Geräteantwort unterscheiden |
| L01c | Erst nach Klärung von Maschinenbezug und freiem Weg eine isolierte Achsänderung durch den Bediener | Start, Ende, Achse, Vorzeichen, angezeigte Differenz und zeitlich passende IN-/OUT-Daten vergleichen |
| L01d | Zweite unabhängige Beobachtung zur Gegenprobe | Einheiten und Zeitversatz prüfen. Schrittzähler und physische Messung unterscheiden |

Je Versuch Aufnahmedatei, Zeitfenster, Referenzstatus, Maschinen- und Werkstück-XYZ vor und nach der Aktion, Anzeige währenddessen sowie Meldungen festhalten. Fehlende Werte bleiben unbekannt. Für die spätere S4M-Prüfung vollständige Vorschau mit Ebenen, Werkzeug und Z-Werten zuordnen.

## 15.12.2026 · L01a – Hauptfenster im Stillstand, erste Anzeige

Quelle ist der übermittelte Screenshot „Xpert Mill - [XpertMill1]“. Die Titelzeile enthält keinen Dateinamen mit S4M-Endung. Die Zuordnung zu SIM2MM.S4M ist daher offen. XpertLink Firmware V1.3.9, Board V1.0, SerNr 05154. VirtualBox meldete die XP-VM laufend, XpertLink zugeordnet. Im Projektordner XpertLINK-Daten lag kein PCAP-Mitschnitt vor. Aufnahmezeit und USB-Frames fehlen.

| Anzeige | Ablesung |
|---|---|
| Maschinenstatus | XYZ rot, X 0,000 mm, Y 307,995 mm, Z ca. 69,99 mm (letzte Z-Stelle nicht sicher ablesbar). F 0 mm/min und S 0 U/min. Keine unabhängige Messung des Stillstands. |
| Statuslampen | E1–E4 grau, A1/A2 gelb, A3/A4 grau. Physische Ausgänge und Spindelzustand daraus nicht abgeleitet. |
| Werkstückanzeige | 295,744 × 199,952 × 0,000 mm. Die dritte Abmessung beschreibt hier keine garantierte Z-Freiheit. |
| Auswahl oben | HM-Fräser (1.20), daneben 0. Die Taste Sim ist sichtbar, ihr Betriebszustand ist aus dem Screenshot nicht gesichert. |
| Ebene 2 | 4 Objekte, Materialstärke 5,000 mm, Gesamttiefe 6,000 mm, Fräser F246 (2,00). Erste Zustellung 2,500 mm, dann 1 × 3,500 mm (G), letzte Zustellung 0,000 mm. |
| Ebene 2 Vorschub und Drehzahl | XY 450 mm/min, Z 150 mm/min, 50.000 U/min, Startverzögerung 0,0 s. Hinterlegtes VM-Profil Kress6990E bis 27.000 U/min. Tatsächlicher Spindeltyp und Umsetzung der Drehzahl offen. |

Das XpertMILL-Handbuch S. 146–147 ordnet rot der absoluten Achsanzeige und gelb der Anzeige relativ zum definierten Nullpunkt zu. Die Umschaltung ist je Achse getrennt. Der Software-STOP kann im Fräsvorgang einen Rückzug und eine anschließende Fahrt zum Werkzeugwechselpunkt auslösen. Siehe [Handbuch](https://de.scribd.com/document/406983276/XpertMILL-Handbuch-pdf). Aus der Anzeige allein ist kein Rückschluss auf die Quelle der Positionswerte möglich.

Plausibilitätsvergleich mit M01 ohne zeitliche Kopplung: Der gespeicherte YABS-Wert 41066 ergibt bei 400 Halbschritten/U und 3 mm/U genau 307,995 mm. Ein einzelner Treffer ist ein Hinweis auf die Skalierung. Der frühere ZABS-Wert 0 passt nicht direkt zur aktuellen Z-Anzeige. Unterschiedliche Zeitpunkte, Achsrichtung und Bezug prüfen. Keine Zuordnung von USB-Bytes aus diesem Vergleich.

Nächster Vergleich L01b im Stillstand: Nur die roten Achsbuchstaben im Statusfeld auf gelb umschalten, keine Nullpunkte verändern. Alle drei relativen Werte gemeinsam mit den absoluten Werten und unveränderter physischer Lage dokumentieren. Pro Achse Differenz absolut minus relativ bilden. Bei gleicher Anzeige vor und nach Rückschalten prüfen, ob der Unterschied bei identischem Bezug reproduzierbar ist. Für Aussagen über USB später unter aktivem Mitschnitt wiederholen. Keine Fernüberwachung und keine Freigabe zur Bewegung.

## 15.12.2026 · L01b – Relative Anzeige und Taster

Der Besitzer meldet die Umstellung auf F247 und einen bereits eingebauten Taster. Der Bildausschnitt zeigt nur die drei gelben Koordinatenfelder. Werkzeugzuordnung in Ebene 2, tatsächlich eingespanntes Werkzeug, Drehzahl und Art des Tasters sind darin nicht sichtbar. Ob die Achsen oder der Bezug zwischen L01a und L01b verändert wurden, ist offen.

| Achse | L01a rot, mm | L01b gelb, mm (abgelesen) | Absolut minus relativ, grob |
|---|---:|---:|---:|
| X | 0,000 | −99,994 | +100 mm |
| Y | 307,995 | 207,997 | +100 mm |
| Z | ca. 69,99 | ca. 40,00 | +30 mm |

Das Handbuch S. 146 beschreibt die gelben Anzeigen relativ zum eingestellten Nullpunkt. Nur bei gleicher physischer Lage, unverändertem Nullpunkt und gleicher Werkzeugkorrektur ergibt die Differenz den jeweiligen Bezug. Die gerundeten Werte sind eine Hypothese für den späteren USB-Vergleich. Kein gemessener Offset und kein Nachweis einer Positionsrückmeldung. Für eine Gegenprobe absolute und relative Anzeige bei identischem Werkzeugzustand und unveränderter Achslage vergleichen.

Die gesicherte Datei Program/Tools/Fräser F247.wkz enthält 15 Varianten. Für 2,000 mm gibt es TYP11 „Fräser F247 lang“ und TYP12 „Fräser F247“. Die genaue Variante bleibt offen. Der frühere Hinweis auf 50.000 U/min und 6 mm Tiefe betrifft L01a, aktualisierte Ebenenwerte fehlen.

In M06 waren Werkzeugtest und automatische Z-Nullpunktermittlung abgewählt. Controller/info.dat bezeichnet P7100 als Eingang für Werkstückvermessung und P7200 als Eingang für Werkzeugvermessung. Im gesicherten Stand M01 ist P7100 = 0, P7200 fehlt in XpertLink.cfg und basic540.dat. Das belegt keine bestimmte Anschlussbelegung des vorhandenen Tasters. Art, Ort und aktive Zuordnung vor einer automatischen Messung klären.

## 15.12.2026 · L02 – Vorbereitung des angekündigten Luftlaufs

Stand 20:37 Uhr Ortszeit. Tasterprüfung auf Wunsch zurückgestellt. XP-32-Bit-VM läuft, Adapter XpertLink zugeordnet. Im Projekt keine PCAP/PCAPNG-Aufnahme und kein laufender USBPcapCMD-, dumpcap- oder tshark-Prozess festgestellt. Keine Aufzeichnung gestartet. Der vorhandene Anschluss bleibt bestehen. Kein Beleg für einen Programmstart oder Maschinenbewegung.

Vor dem nächsten Mitschnitt die USB-Zuordnung mit Aufnahme in einer neuen Sitzung bei gesichertem Maschinenstillstand vorbereiten. Eine gültige Aufnahmedatei mit USB-Frames im Leerlauf bestätigen. Für die spätere Zuordnung Dateiname, Zeitpunkt, absolute und relative XYZ, Vorschub, Drehzahl, Programmphase und Meldungen erfassen. Luftlauf noch ungeprüft. Insbesondere fehlen die aktualisierten Einstellungen nach F247, die Spindelfreigabe und der freie Weg für Z einschließlich Anfahrt und Rückzug.

### L02 · Spindel und USB-Zuordnung

Der Besitzer bestätigt am 15.12.2026 eine separate Spindel mit manuellem Start und manueller Drehzahleinstellung ohne Ansteuerung durch XpertMILL. Der Wert 50.000 U/min aus L01a ist ein Ebenenparameter. Er belegt weder eine tatsächliche Drehzahl noch ein Schalten dieses Motors. Für HolzCNC die Bedienart als manuell dokumentieren. Der reale Betriebszustand ist aus S und den Ausgangssymbolen nicht ablesbar. Der Taster wird später untersucht.

Vorbereitung um 20:40 Uhr. XpertLink 03EB:0921 war der laufenden XP-32-Bit-VM zugeordnet, Zustand Captured. Das bedeutet Gerätezuordnung. Eine Mitschnittdatei im Projekt war noch nicht nachweisbar. Die Aufnahmeoption gehört bei dieser Methode zum VirtualBox-Befehl usbattach. Für die erneute Zuordnung ist keine Änderung des Maschinenprofils vorgesehen.

### L02a · USB-Aufzeichnung seit 20:41:15 Uhr am 15.12.2026

Nach der Bereitschaftsmeldung wurde nur der XpertLink 03EB:0921 von der laufenden XP-VM getrennt und mit Aufnahme wieder zugeordnet. VirtualBox 7.2.22 akzeptierte den separaten Parameter --capturefile gefolgt vom Pfad. Die Form mit Gleichheitszeichen scheiterte mit „Wrong number of arguments“. Aufnahmeskript entsprechend korrigiert.

[PCAPNG-Aufnahme](XpertLINK-Daten/XP-20261215-204115-422.pcapng) zunächst 6.132 Bytes. HolzCNC hat 56 USB-Ereignisse bis 20:41:17,486 Uhr gelesen, 24 Anfragen und 32 Abschlüsse mit insgesamt 432 Byte Nutzdaten. Im Deskriptor ist die Kennung 03EB:0921 enthalten. Bus 0, zunächst Gerät 0, danach 2. In diesem Abschnitt nur Steuertransfers an Endpunkt 0. Das VBox.log enthält 29 Meldungen „Capturing URB … failed with VERR_BUFFER_OVERFLOW“. Diese erste Phase als lückenhaft behandeln. Keine belastbare Aussage zu Positionswerten oder zur SF-C2. Vor dem Auswerten der nächsten Phase die Zahl der Fehler mit dem Anfangsstand vergleichen.

### L02b · Erste identifizierte USB-Antworten

Ab 20:42:04,836 Uhr weitere Control-Transfers. Zwischenstand bei 4.866 Frames, 545.732 Bytes. Im Mitschnitt enthält Gerät 2 auf EP 0x80 61-mal „XpertLink Firmware V1.3.9“ sowie 60-mal „XpertLink Board V1.0“. Diese Antworten bestätigen erstmals beide Anzeigen direkt im USB-Datenstrom. Wiederkehrende Antworten mit 24 Byte liegen in zwei Mustern vor, 637 bzw. 47 Exemplare. Die ersten 21 Bytes sind jeweils null, die letzten drei C0 80 88 bzw. C0 84 88. Bedeutung offen, keine Positionszuordnung. Bei Gerät 0 tauchen zusätzliche Daten mit vorangestellten acht Setup-Bytes auf. Für die Zählung nicht mit Gerät 2 vermischen.

VBox.log enthält bereits um 20:42:26 Uhr 1.121 Fehler beim Aufzeichnen von URBs. Nur tatsächlich enthaltene Daten als Beobachtung verwenden. Keine Vollständigkeit der Anfrage-Antwort-Folge annehmen. Noch keine Achsbewegung veranlasst.

### L02c · Maschineninitialisierung wartet auf die SF-C2

Der Screenshot zeigt „XpertLink - Reset... wait SFC2 serial number“ und „Version ???“. Die roten XYZ-Felder enthalten bereits X 0,000 mm, Y 307,995 mm und Z ca. 69,99 mm. F und S zeigen 0. Die Initialisierung ist noch offen. Angezeigte Koordinaten allein belegen daher weder eine neue Geräteantwort noch einen gültigen Maschinenbezug. Ob die Werte aus dem gespeicherten Stand stammen, bleibt offen.

Werkzeug oben und Ebene 2 stimmen jetzt bei Fräser F247 (2,00) überein. Vier Objekte, 295,744 × 199,952 × 0,000 mm Werkstückanzeige, 5 mm Material, 6 mm Tiefe, erste Zustellung 2,5 mm und weitere 3,5 mm, letzte 0 mm. Vorschub XY 450, Z 150 mm/min, Ebenenwert 50.000 U/min, Startverzögerung 0 s. Spindel laut Besitzer manuell. Der Fenstertitel XpertMill1 bestätigt keinen Dateinamen.

[Gesicherter Anfang des Mitschnitts](XpertLINK-Daten/L02c-Warten-SFC2-17791.pcapng) bis 20:44:35,184 Uhr, 17.791 Frames, 1.995.536 Bytes, SHA-256 d46f5851a30212b08df3f400eea5dfab2b79a5c5ac98cc685fb39238ae6867eb. Kein exakter Zeitstempel des Screenshots. Nach den ersten 56 Frames enthalten 3.414 Abschlüsse an Gerät 2 auf EP 0x80 Nutzdaten. Darunter 2.533 Antworten mit 24 Byte, 441 mit 64, 220 mit 8 und 220 mit 16 Byte. Keine lesbaren Kennungen 5154 oder ST4FR und kein eindeutiger Koordinatennachweis. Der bekannte Y-Kandidat 41066 ist in diesen Antworten nicht als zusammenhängende 16-Bit-Folge in einer der beiden Bytefolgen enthalten. Die 24-Byte-Muster treten bereits beim Warten auf. Wegen der fortgesetzten Aufzeichnungsfehler ist der Mitschnitt lückenhaft. Für den nächsten Vergleich die erste Änderung der Initialisierungsanzeige, Firmware und Seriennummer mit den Folgeframes abgleichen. Keine Achsbewegung erforderlich.

### L02d · SF-C2 erkannt, 15.12.2026

Der Besitzer meldet „Ok läuft“. Screenshot im Zustand nach der Initialisierung mit SerNr 05154, Firmware V1.3.9 und Board V1.0. F und S stehen auf 0, XYZ rot wie zuvor bei ca. 0 / 307,995 / 69,99 mm. F247 (2,00) oben und auf Ebene 2. Die Warteanzeige ist verschwunden. Kein Nachweis einer Fahrt.

[Unveränderter Anfang des Mitschnitts bis Frame 34366](XpertLINK-Daten/L02d-SFC2-05154.pcapng) und [ausgewählte Antworten mit Bytepositionen](XpertLINK-Daten/L02d-SFC2-05154.json). Die ersten 17.791 Frames sind bytegleich mit L02c. Zeitpunkte beziehen sich auf die Aufnahme, nicht auf den Versand des Screenshots. Wegen weiterer VERR_BUFFER_OVERFLOW-Meldungen sind Lücken möglich.

| Ortszeit | Frame | Beobachtung |
|---|---:|---|
| 20:46:00,349 | 27806 | Erste 24-Byte-Antwort mit Endung B0 80 88 statt C0 80 88 oder C0 84 88 |
| 20:46:00,787 | 27851 | Gerät 2 liefert ASCII 0005154 mit abschließendem Nullbyte. Dasselbe Antwortmuster mit Setup-Präfix an Gerät 0 in Frame 27848. Zuvor 343 erfasste Antworten auf dieselbe Anfrage mit acht Nullbytes. |
| 20:46:00,841 | 27877 | 64 Byte. Vermutlich Maschinenparameter, u. a. 1500/1500/250, 80, 7500 und 2001/2001/2001. |
| 20:46:00,868 | 27887 | 60 Byte. Starke Übereinstimmung mit den Defaultwerten D02, u. a. 1000/1000/1000 sowie 100/100/100. |
| 20:46:00,919 bis 20:47:14,317 | 27900–34365 | Alle 1.294 erfassten Antworten mit Nutzdaten an Gerät 2 EP 0x80 sind identisch, 21 Nullbytes und B0 C0 CC. Bedeutung der Bits offen. |

**Korrektur zum YABS-Vergleich aus L01a.** In Frame 27877 ergeben drei Little-Endian-32-Bit-Werte ab Byteoffset 16 die Zahlen 68022 / 41066 / 9333. Geteilt durch die drei float32-Werte ab Offset 36 (133,377792 / 133,333328 / 133,333328) ergibt das rund 509,995 / 307,995 / 69,998 mm. X zeigt zeitgleich im Vergleichsbild 0 mm. Das spricht für die Weglängen des Profils, nicht für einen Live-Positionsvektor. Der zweite Block liefert ab Offset 20 bzw. 40 rund 510,001 / 308,003 / 69,998 mm, genau wie die gerundeten Defaultwerte. Der Y-Treffer allein belegt keine Rückmeldung. In der Aufzeichnung ist keine unabhängig gemessene Istposition identifiziert.

Nächste Gegenprobe im Stillstand: nur die Anzeige von X zwischen absolut und relativ wechseln und zurückstellen. Zeitfenster und angezeigte Zahlen zuordnen. Keine Änderung der Nullpunkte. Unveränderte USB-Werte würden zu einer lokalen Anzeigeumrechnung passen. Wegen Aufzeichnungslücken wäre dies kein abschließender Beweis.

### L02e · X-Anzeige rot → gelb → rot, 15.12.2026

Der Besitzer meldete die angeforderte Umschaltung als abgeschlossen. Die Klicks sind nicht separat zeitgestempelt. [Gesicherter Mitschnitt bis Frame 47515](XpertLINK-Daten/L02e-X-Anzeige.pcapng), SHA-256 29931896c0b8ba2f470c6cc9b2f66164a6f17e465996243611d3b68f2c63ec63. Der Anfang stimmt bytegenau mit L02d überein.

- Im gesamten Anschlussabschnitt ab Frame 34367 bis 47515 (20:47:14,379 bis 20:49:42,802 Uhr) keine neue Kombination aus Gerät, Endpunkt, Ereignis, Transferart, Status, Setup und Nutzdaten gegenüber Frames 27900–34366. Alle 2.630 Antworten von Gerät 2 mit Nutzdaten enthielten dieselben 24 Byte.
- Engeres Vergleichsfenster seit der letzten protokollierten Ablesung vor dem Auftrag, Frames 40566–47515 (20:48:24,665 bis 20:49:42,802). Exakt 1.390 Wiederholungen derselben Folge von fünf USB-Ereignissen. 1.390 Antworten auf Gerät 2, EP 0x80 mit 21 Nullbytes und B0 C0 CC. Median des Antwortabstands 55,66 ms, Maximum 65,43 ms, rund 17,8 Antworten/s. Das ist die beobachtete Abfragerate im Stillstand.
- Die Umschaltung passt zu einer lokalen Umrechnung in XpertMILL. Ein gesonderter USB-Befehl dafür ist im erfassten Verkehr nicht erkennbar. Kein Beleg für eine unabhängige Messung, die Bedeutung einzelner Positionsfelder oder das Verhalten während einer Fahrt. Das VirtualBox-Protokoll meldet weiterhin Pufferüberläufe.

Nächste Gegenprobe im Stillstand: im XpertLink-Dialog „Allgemeine Daten“ einmal „neue Abfrage“ auslösen. Mit einer sichtbaren Änderung im Datenverkehr lässt sich die bisherige Seriennummernzuordnung unabhängig vom Programmstart prüfen. Kein Reset oder Parametertransfer vorgesehen.

### L02f · Allgemeine Daten und „neue Abfrage“ am 15.12.2026

Der Besitzer meldet den Einzelversuch abgeschlossen. [Mitschnitt bis 20:51:31,727 Uhr](XpertLINK-Daten/L02f-Neue-Abfrage.pcapng) mit 57.274 Frames, SHA-256 9a964ea79831f84fd6037ba93f6f76832def301d85a5f3ef3bc3057408b892eb. [Zehn ausgewertete Antworten](XpertLINK-Daten/L02f-Neue-Abfrage.json) mit Zeit, Anfrage, Antwort und Feldbezeichnung.

Im Auswertefenster 20:50:18–20:51:31 Uhr liegen zwei identische Folgen mit Beginn um 20:50:52,426 und 20:50:59,985 Uhr. Das passt zum Öffnen des Dialogs und einer anschließenden Aktualisierung. Die Klicks sind nicht separat zeitgestempelt. Die 1.318 regulären Statusantworten waren bytegleich zum Stillstand. Einzelne andere Transfers sind nicht zugeordnet. VirtualBox meldet weiterhin Pufferüberläufe.

| Feld | Antwort | Frames auf Gerät 2 |
|---|---|---|
| SF-C2 Seriennummer | 0005154 | 53700 / 54428 |
| XpertLink Firmware | V1.3.9 | 53705 / 54433 |
| XpertLink Board | V1.0 | 53710 / 54438 |
| Wahrscheinliches SF-C2-Versionsfeld | 2.1, passend zu A01, ohne Text ST4FR REV | 53715 / 54443 |
| XpertLink Seriennummer | 15 ASCII-Nullen | 53720 / 54448 |

HolzCNC zeigt diese historischen Felder in der Offline-Analyse für das ausgewählte Gerät an. Die Erkennung verlangt unmittelbar aufeinanderfolgende, zusammengehörige Anfragen und erfolgreiche Antworten mit passender Länge. Beide Folgen in der Oberfläche geprüft. Der Startabschnitt liefert vier passende Felder ohne das Versionsfeld 2.1. Die reine Ruhephase in L02d erzeugt keine Geräteidentifikation. Die Positionsfelder sind weiterhin offen.

### L02g · Ausgangslage nahe Anschlag

Der Besitzer meldet, dass der Fräskopf praktisch am Anschlag steht. Welche Achsen tatsächlich anliegen, ist offen. Die letzte absolute Anzeige X 0,000 / Y 307,995 / Z ca. 69,99 mm liegt nahe X-min, Y-max und Z-max bei den dokumentierten Verfahrwegen. Der Dialog zeigte ähnliche Werte schon vor der Initialisierung. Aus der Anzeige lässt sich kein verlässlicher Restweg bestimmen.

Stand 20:54:48,858 Uhr, Frame 74654. Die letzten 15 Sekunden enthalten 265 gleiche 24-Byte-Antworten an Gerät 2 EP 0x80 mit Endung B0 C0 CC. Im VBox.log treten weiter Pufferüberläufe auf. Diese Antwort ist damit als Vergleichswert für die gemeldete Ausgangslage dokumentiert. Sie liefert keinen bestätigten Schalterzustand. Keine Fahrt ausgelöst. Für den nächsten Vergleich die tatsächliche Lage der Achsen und den Bezug des manuellen Nullpunkts klären.

### L03 · Erste X-Fahrt am 15.12.2026

Besitzerangabe X-Ziel 10,000 mm, Anzeige am Ende 10,002 mm, eingestellter Vorschub 1.000 mm/min. [Mitschnitt bis 21:00:13,561 Uhr](XpertLINK-Daten/L03-X10.pcapng) enthält den unveränderten Anfang L02f. [Statusverlauf mit Frame-Nummern](XpertLINK-Daten/L03-X10.csv), identische aufeinanderfolgende Antworten zusammengefasst.

Seit 20:56:49 zunächst 2.529 Antworten mit unverändertem Nullwert. Unter den 24-Byte-Antworten von Gerät 2 zeigt der Anfang ab Frame 97981 um 20:59:09,281 Uhr 20 ansteigende Zwischenstände von 7 bis 1.315. Ab Frame 98081 um 20:59:10,037 Uhr bleibt der Wert 1.334 für 1.130 Antworten stabil. Anfangsbytes 36 05 als Little Endian ergeben 1.334. Höhere Bytes bleiben null, daher sind Feldbreite und Vorzeichen noch offen. Bytes 16–17 (ab 0) enthalten unterwegs E8 03 = 1.000, davor und danach 0. Das passt zum eingestellten Vorschub, auch während der Rampen. Statusende 30 C9 CC in Fahrt, B0 C1 CC für die ersten 26 Endwerte, dann B0 C0 CC.

10,000 mm × 133,377792 Halbschritte/mm = 1.333,77792. Der nächste ganze Halbschritt ist 1.334, entsprechend 10,001665 mm. Auf drei Nachkommastellen ergibt das die Anzeige 10,002 mm. Die Differenz ist durch die Schrittauflösung erklärbar. Keine Kalibrierkorrektur daraus ableiten. Die Daten stützen einen X-Schrittzähler für diese Fahrt. Absolute Lage, Messung des realen Wegs oder Erkennung von Schrittverlusten sind nicht belegt. Mitschnitt weiterhin mit möglichen Lücken. Eine zweite X-Endposition mit unverändertem Bezug kann zeigen, ob der Zähler über mehrere Fahrten hinweg fortläuft.

### L04 · Zweite X-Fahrt auf 20 mm

Der Besitzer meldet „ok ist gemacht“. Im weiterlaufenden Mitschnitt ist der X-Schrittzähler von 1.334 auf 2.668 gestiegen und bleibt dort stehen. 2.668 / 133,377792 = 20,00333 mm. Das bestätigt einen kumulativen Zähler über zwei Fahrten, passend zu den Sollpunkten 10 und 20 mm sowie den angezeigten Rundungen. Eine unabhängige Messung des realen Weges liegt weiterhin nicht vor. Der aktuelle Capture bis 21:02:40 enthält 116.830 Frames.

### L05 · Y-Fahrt um 10 mm nach innen

Besitzer meldet „fertig“. Seit stabiler Ausgangslage (X 2668, Y 0, Z 0 Halbschritte) steigt Y auf 1333 Halbschritte und bleibt dort. Um 1333 / 133,333328 = 9,999999 mm. Das bestätigt Vorzeichen und Skalierung von Y bei der Fahrt vom Y-Max nach innen. Der rohe Zähler scheint für Y ab Referenz-Maximum als Weg nach innen geführt. Keine unabhängige Wegmessung.

### L06 · Z-Fahrt 5 mm nach unten

Besitzer meldet Z-Anzeige 64,995 mm. USB-Positionsantwort wechselt von (X=2668, Y=1333, Z=0) auf (2668, 1333, 667) Halbschritte. 667 / 133,333328 = 5,0025 mm. Differenz aus Schrittquantisierung und Anzeige-Rundung plausibel. X und Y unverändert. Damit sind drei getrennte Achsbewegungen und drei Koordinatenskalen in Statusantworten sichtbar. Noch nicht mit unabhängigem Längenmaß gegen Schrittverlust geprüft.

### L07 · Luftlauf mit Fräser F247, 15.12.2026

Der Bediener meldet alle Testkonturen in zwei Z-Zustellungen vollständig abgefahren. Endanzeige in mm: X 50,001 / Y 50,002 / Z 60,000. Spindel für den Luftlauf laut Versuchsaufbau manuell ausgeschaltet, Taster nicht Teil des Versuchs.

Quelle: [laufender VirtualBox-Mitschnitt](XpertLINK-Daten/XP-20261215-204115-422.pcapng), Gerät 2, EP 0x80, erfolgreiche Antworten mit 24 Byte. Bei XY-Bewegung und Vorschubfeld 450 liegen in Frames 140000–197812 zwei konstante Z-Zählerstände vor: 5666 und 6133. Ihr Abstand von 467 Halbschritten entspricht 3,5025 mm, passend zur programmierten zweiten Zustellung von 3,500 mm. Endzähler ab Frame 197812 (21:20:34) X 6669 / Y 34399 / Z 1333, unverändert bis zur ausgewerteten Statusantwort 223332 (21:25:23). Die Endanzeige passt innerhalb der Schrittauflösung zu den drei Controllerzählern mit Bezug X-min / Y-max / Z-max. Die mechanische Position wurde nicht unabhängig gemessen.

## Sitzungsübergabe · 15.12.2026 nach dem ersten vollständigen Luftlauf

**Hier wieder einsteigen.** Die Einzelachsenversuche L03–L06 und der Luftlauf L07 sind abgeschlossen. XpertMILL hat den Auftrag mit Werkzeug F247 (2 mm) gefahren. Letzte vom Bediener abgelesene Maschinenposition am Laufende in mm: X 50,001 / Y 50,002 / Z 60,000. Diese Angabe gehört zum Lauf vom 15.12. Für eine spätere Sitzung muss der dann gültige Maschinenbezug festgestellt werden.

**Aufbau und Bedienung.** XpertMILL läuft in der XP-VM, XpertLink Board V1.0 mit Firmware V1.3.9 und SF-C2 Seriennummer 5154. Laut Bediener wird am Hardwareanschlag manuell referenziert. Beim Setzen trägt XpertMILL X-min, Y-max und Z-max ein. Im Maschinentreiber ist „Referenzschalter vorhanden“ abgewählt. Die Spindel wird separat von Hand bedient. Der Werkzeugtaster ist eingebaut, seine Auswertung steht noch aus. Programmdateien, Firmware, USB-Treiber und der bisherige Parametervergleich sind bereits im Projekt gesichert. Der Parameterexport aus dem Dialog lieferte laut Bediener kein sichtbares Ergebnis. Die vorhandene Parameterliste dient als Arbeitsgrundlage.

**Positionsmodell für diesen Lauf.** Erfolgreiche 24-Byte-Statusantworten von Gerät 2 auf EP 0x80 enthalten die drei beobachteten Zähler ab Byte 0, 4 und 8 (Little Endian). X zählt ab X-min nach innen mit rund 133,377792 Halbschritten/mm, Y und Z ab ihrem Maximum nach innen mit rund 133,333328 Halbschritten/mm. XpertMILL zeigt deshalb bei steigenden Y- und Z-Zählern kleinere Maschinenkoordinaten. Hinweis zu L05: 1333 Halbschritte auf Y entsprechen rechnerisch rund 9,9975 mm. Die Einzelversuche und L07 stützen den Abgleich von Controllerzähler und Anzeige. Unabhängige Wegmessung, Erkennung von Schrittverlusten und die Wirksamkeit der Softwareendschalter sind weiterhin offen. VirtualBox meldete Pufferüberläufe, daher sind Lücken im Verkehr möglich.

**Datei für den Wiedereinstieg.** Der [feste Ausschnitt für die Offline-Analyse](XpertLINK-Daten/L07-Luftlauf-Ausschnitt.pcapng) enthält die Originalframes 116831 bis 223332 einschließlich, mit Vorlauf und Stillstand nach dem Auftrag. HolzCNC hat alle 106502 Frames mit read_capture eingelesen. Für den Vergleich mit L07 gilt Originalframe = Ausschnittframe + 116830. SHA-256: cd672fee9606e614c39f759572f1a249c0c16258a838fb1e333951fcce4736b2.

**Erste Aufgabe der nächsten Sitzung.** Den festen Ausschnitt mit dem vorhandenen Parser in src/holzcnc/usb_capture.py öffnen. In der Offline-Ansicht von HolzCNC den zeitlichen Verlauf von X/Y/Z und Vorschub für Anfahrt, Konturen und Endfahrt darstellen. Als Abgleich dienen die beiden Z-Zählerstände 5666 und 6133 bei Vorschubfeld 450 sowie der Endstand (6669, 34399, 1333). HolzCNC hat bisher Gerätedaten offline dekodiert. Diese Bahnansicht und der Vergleich mit den Sollpositionen des Auftrags stehen noch aus. Für diesen Schritt ist keine neue Maschinenfahrt erforderlich.

### Klarstellung des Besitzers zur Achsausstattung und Positionsführung

An X, Y und Z sind laut Besitzer weder Referenz- noch Endschalter verbaut. Die früher offen gelassene Frage zur Ausstattung ist damit beantwortet. Die Achsen werden ausschließlich über das Programm bewegt. Der eingebaute Werkzeugtaster dient einem anderen Zweck.

Bei gültigem Maschinenbezug bleibt die zuletzt bekannte Maschinenposition aktuell, solange die Positionsinformation erhalten bleibt, alle weiteren Bewegungen berücksichtigt sind und die Achsen keine Schritte verloren haben. Bei unklarem Verlauf ist die letzte bekannte Position als solche zu kennzeichnen. Die mechanischen Anschläge liefern kein elektrisches Schaltsignal. Für HolzCNC folgt daraus, dass die Bahnplanung die Softwaregrenzen und den Bremsweg bereits vor dem Anschlag berücksichtigen muss.

## Offline-Auswertung des L07-Ausschnitts · 16.12.2026

Der reproduzierbare [Auswerter](XpertLINK-Daten/analyse_l07.py) liest den unveränderten L07-Ausschnitt mit `read_capture`. Er erzeugt eine [Tabelle aller Statusantworten](XpertLINK-Daten/L07-Statusverlauf.csv), einen [Zeitverlauf](XpertLINK-Daten/L07-Zeitverlauf.svg) und eine [XY-Darstellung](XpertLINK-Daten/L07-XY-Bahn.svg). Die Linien verbinden erfasste Stichproben; Zwischenpositionen sind nicht unabhängig belegt. Die Diagramme verwenden Zählerwege, keine gesichert aktuellen Maschinen- oder Werkstückkoordinaten. Der Ausschnitt enthält auch den Vorlauf mit den Einzelachsenfahrten L05 und L06; er ist nicht ausschließlich der Auftrag L07.

Von 106.502 Frames erfüllen 20.783 die Auswahl Gerät 2, EP 0x80, erfolgreicher Abschluss, 24 Byte. Sie reichen von 21:02:40,386 bis 21:25:23,125 Uhr Ortszeit (MEZ). Der größte Abstand zwischen aufeinanderfolgenden ausgewählten Statusantworten beträgt rund 0,285 s. Das belegt keine vollständige Aufzeichnung: VirtualBox meldete Pufferüberläufe und Bewegungsbefehle können unabhängig von den Statusantworten fehlen.

- Beobachtete Zählerbereiche: X 2.668–50.212, Y 0–34.399, Z 0–6.133 Halbschritte. Daraus folgen mit den dokumentierten Faktoren Zählerwege von etwa X 20,00–376,46, Y 0–258,00 und Z 0–46,00 mm. Das sind beobachtete Werte für den gesamten Ausschnitt, keine zugesicherten Verfahrgrenzen.
- Das Vorschubfeld ist in 13.456 Antworten 0, in 6.280 Antworten 450, in 817 Antworten 1.000, in 204 Antworten 150 und in 26 Antworten 1.200. Diese Häufigkeiten zählen Antworten, keine Befehle. Die Übereinstimmung von 450 und 150 mit den dokumentierten Einstellungen stützt die Interpretation als Vorschub; Feldsemantik und Einheit bleiben ohne weitere Gegenproben vorläufig.
- Alle 6.280 Antworten mit Vorschubfeld 450 liegen bei Z-Zähler 5.666 oder 6.133, jeweils 3.169 bzw. 3.111 Antworten. Die Differenz von 467 Schritten entspricht rund 3,5025 mm und passt zur dokumentierten zweiten Zustellung von 3,5 mm. Die Zahlen allein beweisen nicht, dass die gesamte Sollkontur korrekt abgefahren wurde.
- Die letzte beobachtete Positionsänderung endet um 21:20:34,002 Uhr Ortszeit bei Originalframe 197812 mit (6.669, 34.399, 1.333); danach bleibt die Position bis zum Ausschnittende gleich. Die 7.347 unterschiedlichen aufeinanderfolgenden Positionsstichproben schließen den Anfangswert ein.

Ein Vergleich der gesamten Bahn mit Sollkonturen ist weiterhin offen: Das tatsächlich in XpertMILL geöffnete Projekt ist nicht eindeutig identifiziert, und eine verlässliche Sollbahn mit Nullpunkt und Ebeneneinstellungen liegt nicht vor. Die angezeigte XY-Linie ist daher eine Rekonstruktion aus Statuswerten, kein Nachweis der realen Werkzeugbahn oder von Schrittverlustfreiheit.

## 16.12.2026 · Werkzeugdatenbank, Werkzeugtest und Nullpunkt laut Handbuch

Quelle: lokal bereitgestelltes XpertMILL-Handbuch Version 1.0 unter `%USERPROFILE%\Documents\ChatGPT\Holz CNC Postprozessor\Dokumentation\PDFs\XpertMILL Handbuch.pdf - Step four.pdf`. Die installierte Software wurde in älteren Befunden als XpertMILL LT 2.00.4 Build 134 dokumentiert; Versionsunterschied berücksichtigen.

- **Werkzeug aufnehmen:** gedruckte Handbuchseiten 106–109 (PDF 109–112): vorhandenes Werkzeug des passenden Typs auswählen, Werte ändern und über **Neuer Fräser** als neuen Datensatz speichern. **Übernehmen** ändert das bestehende Werkzeug. Werkzeugdatenbank und Werkzeugsatz sind getrennte Funktionen.
- **Werkzeugwechselkorrektur:** gedruckte Seite 111 (PDF 114): Bei Auswahl des neuen Werkzeugs korrigiert XpertMILL den Nullpunkt durch Vermessen des aktuellen und des neuen Werkzeugs. Dies dokumentiert keine bestimmte ISO-Kompensation wie G43/H.
- **Werkzeugtestschalter:** gedruckte Seiten 134–136 (PDF 137–139): aktivieren, X/Y-Position, Z-Senkgeschwindigkeit, Eingang und Schaltertyp definieren. Testschalterposition über die Istposition übernehmen. Bei eingespanntem Werkzeug startet **Antasten** die Messung. Nach erfolgreicher Messung fährt Z laut Handbuch zur Werkzeugwechselposition.
- **Z-Nullpunkt:** Abstand H zwischen Werkzeugtestschalter und gewünschtem Werkstück-Z-Nullpunkt über die Istposition ermitteln. Die Funktion **Nullpunkt-Z über Werkzeugtestschalter ermitteln** nutzt den gespeicherten Wert WKZ-TEST – Z-NP (H). Nullpunktdialog: gedruckte Seite 113 (PDF 116). Materialunterseite ist eine eigene Option (S. 66/PDF 69).
- **Antastverhalten:** Handbuch nennt Sofortstop als genau bis ca. 200 mm/min und Bremsrampe für höhere Geschwindigkeiten als ungenau. Keine Messung an der vorhandenen Maschine.

**Abgleich mit dem bekannten XP-Befund:** M06 dokumentiert Werkzeugtest und automatische Z-Nullpunktermittlung als ausgeschaltet; kein Eingang war ausgewählt, H war 0,000 mm. Der Stand M01 enthält P7100=0 für Werkstückvermessung; P7200 für Werkzeugvermessung fehlt in den geprüften Dateien. Das beweist weder Tastererkennung noch Anschlussbelegung. Der Nutzer meldet am 16.12.2026 einen Stift in der Spindel und eine Platte aufgespannt. Maße des Stifts, Funktion/Elektrik der Platte, Eingang, Schaltertyp, H-Abstand und Werkzeugwechselposition sind offen. Keine neue Datenbankaufnahme oder Messung in dieser Sitzung.

Vollständige Handbuchschritte und Prüfpunkte: `%USERPROFILE%\Documents\ChatGPT\Holz CNC Postprozessor\Dokumentation\Werkzeugtest.md`. Vor Simulatorabbildung zuerst den Unterschied zwischen Werkzeugdatenbankeintrag, stationärem Werkzeugtestschalter und Werkstück-Z-Nullpunkt abbilden.
## 16.12.2026 · M06 Werkzeugtestkonfiguration vor der Messung

Quelle: vom Nutzer übermittelter Screenshot „Maschinentreiber: Basic 540 → Werkzeugtestkonfiguration“. Der Screenshot dokumentiert die Parametrierung, nicht eine ausgeführte Messung.

| Feld | Screenshot |
|---|---|
| Werkzeugtest aktivieren | an |
| Werkzeugschalterposition X/Y | 3,44 / 307,90 mm |
| Positionieren bis Z-Pos | 50,00 mm |
| Z senken WKZ-TEST | 300 mm/min |
| Eingang für Werkzeugtestschalter | E1–E8 keiner sichtbar ausgewählt; Auswahlfelder erscheinen ausgegraut |
| Schaltertyp | Öffner ausgewählt |
| Antastverhalten | Sofortstop bei Kontakt ausgewählt |
| Z-Nullpunkt automatisch ermitteln | aus |
| Untere Auswahl über Werkzeugtestschalter / Messplatte / Nivellierstift | keine Auswahl sichtbar; Felder ausgegraut |
| Z-Absenken der automatischen Z-Nullpunktermittlung | 200 mm/min, ausgegraut |
| Abstand H | 0,000 mm |
| Abstand ermitteln | Schaltfläche ausgegraut |

**Abgleich mit Handbuch:** Es ist ein Widerspruch zwischen eingestelltem Antastvorschub und der Genauigkeitsbeschreibung zu klären: Das Handbuch nennt Sofortstop bei Kontakt bis etwa 200 mm/min als genau; der gezeigte Werkzeugtest steht auf 300 mm/min. Keine Einstellung geändert und keine Antastung ausgeführt. „Werkzeugtest aktivieren“ bedeutet nicht, dass der Eingang elektrisch erkannt wurde. H=0 und die deaktivierte automatische Z-Ermittlung belegen noch keine gespeicherte Werkzeuglänge oder Werkstückhöhe.

## 16.12.2026 · USB-Aufnahmevorprüfung zum Werkzeugtest

Der Aufnahme- und Auswerteweg ist in [XpertLINK.md](XpertLINK.md) und im lokalen Skript `XpertLINK-Aufnahme.ps1` dokumentiert. Das Skript prüft ohne `-Aufnehmen` nur VM und Geräteverfügbarkeit; `-Aufnehmen` ordnet den XpertLINK der VM zu und schreibt eine PCAPNG-Datei. Danach werden Leerlauf, einzelner Bedienvorgang, Zeitpunkte und Dialoganzeigen gemeinsam dokumentiert; die PCAPNG wird offline über **Maschine → XpertLINK · Offline-Analyse** ausgewertet.

Read-only-Vorprüfung mit VBoxManage am 16.12.2026:

- VM `STEP-FOUR Windows XP 32 Bit`: `VMState="poweroff"`.
- Host listet Step-Four XpertLink 03EB:0921, `Current State: Unavailable`.
- Keine USB-Aufnahme gestartet; keine Daten über den Werkzeugtest erfasst.
- Das Skript ließ sich in der aktuellen PowerShell-Umgebung wegen der Ausführungsrichtlinie nicht aufrufen. Der Gerätestatus wurde deshalb direkt über die read-only VBoxManage-Abfrage ermittelt. Es wurde keine Ausführungsrichtlinie geändert.

**Folge:** Eine USB-Aufzeichnung kann erst beginnen, wenn die VM läuft und VirtualBox den einzelnen XpertLINK als `Available` meldet. Kein USB-Gerät gewaltsam lösen oder zuweisen, solange die Ursache von `Unavailable` offen ist. Der Screenshot allein enthält keine Messung oder USB-Antwort.
## 16.12.2026 · Aktualisierung M06 nach Änderung des Vorschubs

Quelle: zweiter Nutzerscreenshot derselben Werkzeugtestkonfiguration und Nutzerangabe „150 mm/min eingestellt und gespeichert; CNC steht am Referenzpunkt“.

Die vorher dokumentierten 300 mm/min sind ein früherer Stand und werden vom späteren Screenshot mit **150 mm/min** abgelöst. „Werkzeugtest aktivieren“ ist angehakt, **Öffner** und **Sofortstop bei Kontakt** sind gewählt. Die E1–E8-Auswahl erscheint weiterhin ausgegraut, ohne sichtbaren Eingang. Automatische Z-Nullpunktermittlung ist aus; keine Auswahl Werkzeugtestschalter/Messplatte/Nivellierstift; H=0,000 mm; **Abstand ermitteln** ausgegraut. Damit ist der Vorschub angepasst, ein messbereiter/erkannter Taster aber weiterhin nicht belegt.

Der Nutzer meldet die CNC am Referenzpunkt. Das ersetzt keine Prüfung des Werkzeugtest-Eingangs und belegt weder die sichere Werkzeugwechselposition noch den vorgesehenen Z-Rückweg. Keine Messung oder Bewegung in dieser Sitzung ausgelöst. Nächster Schritt vor **Antasten**: real verdrahteten E-Eingang sowie Öffnerkontakt am Eingangsstatus bestätigen und klären, warum die Eingangswahl in der gezeigten Ansicht deaktiviert ist.
## 16.12.2026 · Laufender Werkzeugversuch – Status vor Start

Der Nutzer stellt klar, dass er die CNC selbst bedient; der Assistent soll die Softwaremessung und USB-Auswertung übernehmen. Nutzerangabe zur aktuellen Maschinenposition: X0 / Y0 / Z60. In `XpertLINK-Daten` liegt keine neue PCAPNG-Datei aus diesem Versuch; die jüngste gefundene Aufnahme ist `XP-20261215-204115-422.pcapng` vom Vortag.

Statusabgleich ist widersprüchlich: VirtualBox-Fenster trägt den Titel `STEP-FOUR Windows XP 32 Bit [wird ausgeführt]` und meldet im USB-Status ein angeschlossenes Gerät; die VBoxManage-Abfrage meldet beide registrierten XP-VMs `poweroff`. Der XpertLink 03EB:0921 wird auf dem Host als `Unavailable` gemeldet. Eine laufende USB-Aufnahme ist nicht sichtbar; der Statusindikator zeigte „Aufnahme gestoppt“. Deshalb keine USB-Zuordnung getrennt und keine Messung über die Software ausgelöst. Für eine neue PCAPNG-Aufnahme muss der XpertLink frei und die tatsächliche VM-Laufzeit verifiziert sein.

## 17.12.2026 · Werkstücknullpunkt beim Wiederöffnen zweier S4M-Dateien

Quelle sind die Nutzerangabe zum Wiederöffnen, zwei Screenshots des Dialogs „Nullpunkt setzen“ und der Vergleich von A.s4m und B.s4m in XpertMILL-Rueckgabe. Die Zuordnung der Screenshots folgt der Reihenfolge A, B und den passenden Rohwerten. Beide Dateien tragen die Kennung S4WMF V2.5/V2R0.

| Achse | Position A (abs, mm) | Position B (abs, mm) | B − A (mm) | NPGH-Rohwert A → B |
|---|---:|---:|---:|---:|
| X | 226,192 | 221,191 | −5,001 | 30169 → 29502 |
| Y | 141,945 | 151,942 | +9,997 | 18926 → 20259 |
| Z | 15,772 | 12,772 | −3,000 | 2103 → 1703 |

Die angezeigte Istposition beträgt in beiden Bildern X 0,000 / Y 307,995 / Z 69,997 mm. Für dieses Dateipaar stellt XpertMILL die unterschiedlichen XYZ-Nullpunkte wieder her. Bei der vom Nutzer als X +5 mm beschriebenen Änderung sinken sowohl der gespeicherte X-Rohwert als auch die absolute X-Position im Dialog. Wie die Eingaberichtung auf absolute Koordinaten abzubilden ist, bleibt für einen HolzCNC-Export zu klären. Der Versuch verwendet zwei von XpertMILL geschriebene Dateien.

### Gegenprobe mit einzeln ersetztem X-Feld

C_NUR_X.S4M ist eine Kopie von A mit dem ersten 32-Bit-Rohwert des NPGH-Datensatzes aus B. Zwei Bytes unterscheiden sich von A. Der Nutzerscreenshot vom 17.12.2026 zeigt im Dialog „Nullpunkt setzen“ unter „Position“ (abs) X 221,191, Y 141,945 und Z 15,772 mm. Das entspricht auf allen drei Achsen der Vorhersage. Damit ist die gezielte Übernahme des extern geänderten X-Feldes für diese Vorlage bestätigt. Für D_NUR_Y.S4M und E_NUR_Z.S4M wurde jeweils nur das entsprechende Feld aus B übernommen. Die Anzeige in XpertMILL steht für beide noch aus.

### Gegenproben mit einzeln ersetztem Y- und Z-Feld

Die beiden folgenden Nutzerscreenshots vom 17.12.2026 zeigen in der vereinbarten Reihenfolge die rechte Spalte „Position“ (abs) des Dialogs „Nullpunkt setzen“. Die Dateinamen sind im Dialog selbst nicht sichtbar.

| Probe | X (mm) | Y (mm) | Z (mm) |
|---|---:|---:|---:|
| D_NUR_Y.S4M | 226,192 | 151,942 | 15,772 |
| E_NUR_Z.S4M | 226,192 | 141,945 | 12,772 |

Beide Anzeigen entsprechen auf 0,001 mm den vorher notierten Sollanzeigen. Zusammen mit C ist für die untersuchte Vorlage S4WMF V2.5/V2R0 belegt, dass die drei aufeinanderfolgenden 32-Bit-Felder ab NPGH + 8 jeweils die absolute Nullpunktanzeige X, Y und Z bestimmen. Verwendet wurden vorhandene Rohwerte aus A und B. Die Umrechnung frei vorgegebener Millimeterwerte und deren Rundung wurden in diesen drei Versuchen nicht getestet.

### F_XYZ_MM.S4M · Vorhersage vor dem Öffnen

Offline-Testdatei in XpertMILL-Import, aufgebaut auf A.s4m. Frei gewählte absolute Sollkoordinaten X 123,456 / Y 87,654 / Z 14,321 mm. Je Achse Sollwert mal angenommener Profilfaktor (133,377792 / 133,333328 / 133,333328 pro mm), gerundet auf die nächstliegende ganze Zahl. Eingesetzte Rohwerte 16466 / 11687 / 1909. Zurückgerechnet 123,453836 / 87,652504 / 14,317501 mm. Bei Rundung auf drei Nachkommastellen wird 123,454 / 87,653 / 14,318 mm erwartet. Y und Z liegen sehr nahe an der Rundungsgrenze. Abweichungen der letzten Stelle für die Auswertung exakt notieren. Datei zurückgelesen und alle Bytes außerhalb der drei NPGH-Felder mit A verglichen. Prüfung im Dialog noch offen.

### F_XYZ_MM.S4M · Beobachtung im Nullpunktdialog

Der Nutzerscreenshot zeigt unter „Position“ (abs) X 123,454 / Y 87,652 / Z 14,317 mm. Gegenüber der vorab gerundeten Anzeige beträgt die Differenz 0,000 / −0,001 / −0,001 mm. Gegenüber den gewählten Millimeter-Sollwerten beträgt sie −0,002 / −0,002 / −0,004 mm. Die angezeigte Istposition ist X 0,000 / Y 307,995 / Z 69,997 mm. Damit ist die Übernahme dreier neu berechneter Rohwerte für diese Vorlage im Offline-Dialog bestätigt. Bei Y und Z liegt die Anzeige an der unteren benachbarten Tausendstelstelle. Die genaue interne Skalierung und Rundungsregel lässt sich aus dieser Probe nicht eindeutig bestimmen. Die Differenzen beschreiben Softwareanzeigen, keine mechanische Messung.
