# Werkzeugtaster und USB-Mitschnitt

## Einzelversuch am 16.12.2026

| Feld | Stand und Quelle |
|---|---|
| Startposition | X 0 / Y 0 / Z 50 mm laut Versuchsauftrag. Koordinatenbezug und Anzeige beim Start offen. |
| Z-Absenkvorschub WKZ-TEST | 150 mm/min laut Versuchsauftrag und zuletzt dokumentierter Konfiguration. |
| Werkzeugtest, Eingang, Schalter | Werkzeugtest aktiv, Öffner und Sofortstop bei Kontakt laut letztem dokumentierten Screenshot. E1–E8 ohne sichtbare Auswahl und ausgegraut. Verdrahteter Eingang und Signalwechsel offen. |
| Werkzeugschalterposition | X 3,44 / Y 307,90 mm im früheren Screenshot. Aktueller Dialogwert offen. Startposition und Schalterposition sind getrennte Felder. |
| Automatische Z-Nullpunktermittlung | Im letzten dokumentierten Screenshot aus. Angezeigter H-Wert 0,000 mm. Ein Messwert für H liegt noch nicht vor. |
| VM und Adapter | Bei der Vorprüfung gegen 15:08 Uhr MEZ lief die XP-32-Bit-VM unter VirtualBox 7.2.22 ohne USB-Gerätefilter. Der XpertLINK 03EB:0921 war bereits zugeordnet (`Captured`). Im Projekt lag zu diesem Zeitpunkt keine neue PCAPNG-Datei vor. |

## Aufnahme und Zeitmarken

1. Der Bediener vor Ort bedient XpertMILL und die CNC. Für die Aufzeichnung braucht VirtualBox eine laufende XP-32-Bit-VM und einen verfügbaren XpertLINK 03EB:0921. Hält XP den Adapter bereits, stimmt der Bediener die Freigabe mit dem Aufzeichnenden ab und führt sie bei stillstehender Maschine und geschlossenem XpertMILL aus.
2. Der Aufzeichnende startet die Zuordnung mit [XpertLINK-Aufnahme.ps1](../XpertLINK-Aufnahme.ps1) und dem Schalter `-Aufnehmen`. Er notiert Dateiname und Host-Uhrzeit und bestätigt anhand der PCAPNG-Datei, sobald USB-Pakete vorliegen. [Oracle VirtualBox · usbattach](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html#vboxmanage-controlvm)
3. Der Bediener hält vor seinem Test die tatsächlich angezeigte Startposition und ihren Koordinatenbezug, die Schalterposition, den Vorschub, den zugeordneten Eingang und die am Eingang beobachtete Kontaktlogik fest. Für die aktuelle Konfiguration bleiben der Eingang und der Signalwechsel zu klären. Der dokumentierte Handbuchablauf und die Dialogbefunde stehen in `Dokumentation/Werkzeugtest.md` des separaten Maschinenprojekts.
4. Rund zehn Sekunden bei stabiler Anzeige als Vorlauf erfassen. Der Bediener meldet die lokale Uhrzeit beim Klick auf **Antasten** und, soweit beobachtet, bei Kontakt, Stop, Z-Rückfahrt und Ergebnis oder Fehlermeldung. Angezeigte Z-Werte jeweils mit Koordinatenbezug festhalten. Nach Ende rund zehn Sekunden Nachlauf erfassen und dem Aufzeichnenden das Testende melden.
5. Der Bediener beendet XpertMILL und fährt XP nach Absprache regulär herunter, damit VirtualBox die Datei schließt. Die Rohdatei bleibt erhalten. In HolzCNC unter **Maschine → XpertLINK · Offline-Analyse** die aktive USB-Adresse auswählen und Vorlauf, Antastphase und Nachlauf vergleichen.

## Auswertung

Paketanzahl, USB-Zeitbereich, Geräteadresse, Endpunkte, Transferfehler und Original-Frames festhalten. Zeitmarken des Bedieners mit USB-Anfragen und -Antworten abgleichen. Periodische Statusabfragen anhand des Vorlaufs erkennen. Eine Interpretation von Statusbytes als Tasterwechsel erfordert den passenden Signalnachweis. Ein Abstand oder mechanischer Z-Weg braucht eine entsprechende Anzeige oder Messung vor Ort.

**Aufnahmestart:** Nach der Freigabe durch den Bediener ordnete das Projektskript den Adapter um 15:10:18 Uhr MEZ mit Mitschnitt zu. Die Rohdatei ist [XP-20261216-151018-201.pcapng](../XpertLINK-Daten/XP-20261216-151018-201.pcapng). Der Bediener meldete gegen 15:13:39 Uhr „bin in startposition“. Koordinaten und Bezug wurden in dieser Meldung nicht wiederholt. Kontakt, angezeigter Z-Wert und Rückfahrt stehen aus.

**Vor dem Start noch offen:** Der passende Eingang und der Wechsel zwischen Ruhe- und Kontaktzustand müssen am realen Aufbau bei stillstehenden Achsen bestätigt werden. XpertMILL berücksichtigt den Taster laut Handbuch erst nach dem Positionieren auf die eingestellte Z-Position. Deshalb braucht der Eilgang bis dorthin Abstand zum Taster. Vor Ort auch X/Y-Schalterposition und freie Z-Rückfahrt prüfen. [XpertMILL-Handbuch · Werkzeugtestkonfiguration](https://thecooltool.com/fileadmin/Downloads/Archive/XpertMill_Handbuch.pdf#page=197)

### USB-Zwischenbefund zur Eingangsprüfung

Gerät 2, Endpunkt 0x80, erfolgreiche Statusantworten mit 24 Byte. Die beobachteten Controllerzähler blieben bei X 0 / Y 41066 / Z 2666. Das bisher als Vorschub interpretierte Feld blieb 0. Byte 21 (ab 0) wechselte in zwei Gruppen mit je drei Intervallen von 0x80 auf 0xC0 (XOR 0x40) und anschließend auf 0x80 zurück.

| Beginn und letztes Paket mit 0xC0 (MEZ) | Original-Frames mit 0xC0 | Erstes Folgepaket mit 0x80 |
|---|---|---|
| 15:14:57,584 bis 15:14:57,970 | 19071–19106 | 19111 um 15:14:58,034 |
| 15:14:59,833 bis 15:15:00,123 | 19271–19296 | 19301 um 15:15:00,179 |
| 15:15:01,600 bis 15:15:01,832 | 19426–19446 | 19451 um 15:15:01,883 |
| 15:15:33,146 bis 15:15:33,360 | 22491–22517 | 22525 um 15:15:33,417 |
| 15:15:34,427 bis 15:15:34,582 | 22640–22658 | 22666 um 15:15:34,639 |
| 15:15:35,548 bis 15:15:35,699 | 22768–22789 | 22794 um 15:15:35,753 |

Der Bediener bestätigte die erste Gruppe von drei manuellen Tasterbetätigungen und den Eingang **WTAST-IN** am XpertLINK. Sein Screenshot zeigt die Anzeige dieses Eingangs. Für diesen Aufbau ist der Wechsel von Bit 6 in Byte 21 mit der manuellen Tasterbetätigung korreliert. Eine Zuordnung zu einem allgemeinen E1–E8-Eingang bleibt offen. Im VBox.log treten während der Aufzeichnung VERR_BUFFER_OVERFLOW-Ereignisse auf. Zeitpunkte beziehen sich auf erfasste USB-Frames, der tatsächliche Umschaltzeitpunkt lag zwischen den Stichproben.

### Lauf 1 · Antastfahrt und Rückfahrt im USB-Mitschnitt

Die Auswertung verwendet erfolgreiche 24-Byte-Statusantworten von Gerät 2 auf Endpunkt 0x80. X/Y/Z sind vorzeichenbehaftete Controllerzähler. Die Umrechnung für Z verwendet den zuvor dokumentierten Maßstab von rund 133,333 Halbschritten/mm. Uhrzeiten in MEZ.

| Phase | USB-Zeit / Original-Frames | Beobachtung |
|---|---|---|
| Anfahrt beginnt | 15:17:41,320 / 35798 | Erste Änderung nach dem Vorlauf, Z-Zähler zunächst 2666. |
| Antastvorschub | 15:18:01,532–15:18:21,538 / 36709–37604 | 180 Statusantworten mit Vorschubfeld 150. X/Y bleiben bei 459/13. Z steigt von 2666 auf zuletzt 9297 bei aktivem Vorschub. |
| Erster beobachteter Z-Stopp | 15:18:21,655 / 37609 | Z 9333, Vorschubfeld 0. Zählerdifferenz ab Beginn des Antastvorschubs 6667 Schritte, rechnerisch rund 50,00 mm. |
| Rückfahrt | 15:18:21,871–15:18:25,542 / 37632–37812 | Vorschubfeld 1000 während der Rückfahrt. Erste Antwort mit Z 1333 und Vorschubfeld 0 um 15:18:25,542. |

In den 425 ausgewerteten Statusantworten von Frame 35788 bis 37937 war das zuvor mit WTAST-IN korrelierte Bit 6 in Byte 21 durchgehend 0. Zwischen letzter Abwärtsstichprobe und erster Stillstandsstichprobe liegen rund 117 ms. Wegen dieses Abstands und der Aufzeichnungslücken kann ein kurzer Impuls fehlen. Der Mitschnitt belegt Absenkung und Rückfahrt anhand der Controllerzähler. Der Bediener meldete keinen Kontakt, weil der Stift zu kurz eingespannt war. Damit ist Lauf 1 ohne bestätigten Messwert beendet. Für Lauf 2 kündigte der Bediener an, den Stift länger einzuspannen. Der USB-Mitschnitt blieb geöffnet.

### Lauf 2 · Stift weiter ausgespannt

| Phase | USB-Zeit / Original-Frames | Beobachtung |
|---|---|---|
| Anfahrt | 15:20:55,972–15:20:56,677 / 51177–51275 | Z-Zähler steigt von 1335 auf 2666. X/Y bleiben bei 459/13. |
| Antastvorschub | 15:20:56,760–15:21:12,989 / 51283–52008 | 146 Statusantworten mit Vorschubfeld 150. Die erste Probe zeigt Z 2686, die letzte Z 8066. |
| Z-Stopp | 15:21:13,096 / 52013 | Z 8076, Vorschubfeld 0. Delta ab Z 2666 entspricht rund 40,58 mm. Der Stopp lag damit rund 9,43 mm früher als in Lauf 1. |
| Rückfahrt | 15:21:13,207–15:21:16,694 / 52043–52288 | Z fährt über den Zwischenstand 2666 zurück auf 1333. |

Beim ersten beobachteten Stillstand wechselte Byte 20 (ab 0) von 0x00 auf 0x20. Das Bit blieb nach der Rückfahrt in den Nachlaufdaten gesetzt. Bei Lauf 1 blieb Byte 20 in den Statusantworten am Stopppunkt 0x00. Das bei der manuellen Tasterbetätigung sichtbare Bit 6 in Byte 21 war auch am beobachteten Umkehrpunkt von Lauf 2 nicht gesetzt. Zwischen der letzten Abwärtsantwort und der ersten Stillstandsantwort lagen rund 107 ms. Der frühere Halt und das neue Statusbit stützen die Zuordnung zu einem Antastereignis. Die technische Bedeutung von Byte 20 Bit 5 bleibt offen.

### Ergebnis in XpertMILL und gesicherter Mitschnitt

Der Screenshot des Bedieners zeigt im Dialog **Manueller Werkzeugwechsel** beim neuen Werkzeug **Stift (8.00)** den Messwert **60,570 mm**. Das Feld für den Messwert des aktuellen Werkzeugs und die Längendifferenz zeigen jeweils Striche. Die Schaltfläche **Nullpunkt korrigieren** ist ausgegraut. Damit ist für Lauf 2 ein angezeigter Messwert belegt.

Der Messwert entspricht dem Z-Zählerstand 8076 in Frame 52013 geteilt durch den dokumentierten Maßstab von rund 133,333 Halbschritten/mm. Die 40,58 mm aus der Laufanalyse sind der Zählerweg ab Beginn des Antastvorschubs. Die tatsächliche Stiftlänge wurde nicht unabhängig vermessen.

Der [gesicherte PCAPNG-Ausschnitt](../XpertLINK-Daten/Werkzeugtaster-20261216-Laeufe-1-2.pcapng) enthält unveränderte vollständige Blöcke vom Dateianfang bis einschließlich Frame 53379. Zeitraum 15:10:19,800 bis 15:21:28,997 Uhr MEZ. 6.016.048 Byte. SHA-256 `21991aabc25939369388c5761ab2714e0ff2e6609d5d28cea625c93a8abc56d7`. Der HolzCNC-Parser liest alle 53.379 Frames. Die erfassten USB-Abschlüsse zeigen keine Fehlercodes. Das VirtualBox-Protokoll meldet weiterhin Aufzeichnungslücken. Die laufende Originaldatei wurde für den Ausschnitt nur gelesen.

### Zeichentest mit dem eingespannten Stift

Der Bediener meldete am 16.12.2026, dass XpertMILL den 10-mm-Kreis mit dem eingespannten Stift gezeichnet hat. Die [Importdatei KREIS10.NC](../XpertMILL-Import/KREIS10.NC) enthält eine geschlossene XY-Kontur mit Soll-Ø 10 mm und Mittelpunkt X10/Y10. Zeichenergebnis und Ausführung beruhen auf der Bedienermeldung. Ein separat gemessener Durchmesser der Zeichnung und die eingestellten Z-Werte wurden nicht protokolliert.

## Abschluss und nächster Versuch

- **Werkzeugtaster.** Die manuelle Betätigung wurde am WTAST-IN erkannt. Beim ersten Lauf erreichte der zu kurze Stift den Taster nicht. Beim zweiten Lauf zeigte XpertMILL nach dem Antasten **60,570 mm**. Der USB-Zähler bestätigt den Anzeigewert. Eine automatische Werkstück-Z-Nullpunktermittlung wurde in diesem Versuch nicht nachgewiesen.
- **Zeichnen.** Der Bediener bestätigte den gezeichneten Kreis. In den letzten kreisförmigen USB-Stichproben (Frames 232479–233022) blieb der Z-Zähler bei 7243 und das Vorschubfeld bei 200. Die X- und Y-Spanne beträgt mit der dokumentierten Skalierung rund **9,99 × 10,00 mm**. Das belegt die Kontur in den Controllerzählern. Der tatsächliche Strichdurchmesser wurde nicht separat gemessen. Die XpertMILL-Ebenentabelle zeigte nach dem Test 0,000 mm Tiefe, XY-Vorschub 200 mm/min und Z-Vorschub 80 mm/min.
- **Nächster Versuch.** Mit demselben Stift und derselben Aufspannung den Werkstücknullpunkt und die freie Z-Höhe vor Ort prüfen und für den Lauf dokumentieren. Den vorhandenen Kreis auf zwei freien Stellen wiederholen, beide Durchmesser in X und Y am Papier messen und die Ergebnisse mit dem Sollmaß vergleichen. Falls der Werkstücknullpunkt später automatisch vom stationären Taster abgeleitet werden soll, den Abstand **H** zur Zeichenfläche in einem eigenen Versuch ermitteln.

### Mitschnitt beendet

Um **15:59:59 Uhr MEZ** wurde der XpertLINK bei XpertMILL-Anzeige **Ready** und Istwerten F=0 und S=0 aus der XP-VM freigegeben. XP lief weiter. Die USB-Datei wuchs danach nicht mehr. Die VirtualBox-Bildschirmaufnahme war ausgeschaltet. Es wurde kein weiterer USB- oder Bildschirmrekorder für den Versuch gefunden.

Die [abgeschlossene PCAPNG-Rohdatei](../XpertLINK-Daten/XP-20261216-151018-201.pcapng) enthält 249.241 vollständige Frames von 15:10:19,800 bis 15:59:59,635 Uhr MEZ und 27.894.408 Byte. SHA-256 `a58d98299246f2a51c9d70b173bef277586ecded2d5a67768f608123885325b2`. Die vollständige Datei übersteigt die Grenze von 200.000 Paketen der HolzCNC-Oberfläche. Der oben verlinkte Ausschnitt bleibt dort direkt lesbar und umfasst die beiden Antastläufe. Die vollständige Rohdatei enthält zusätzlich die späteren Zeichenfahrten.

Die Bedienerbeobachtungen zur Einrichtung und zur Kreisanfahrt sind mit den nächsten Umsetzungsschritten unter [Import und Einrichtung](Import-und-Einrichtung.md) festgehalten.

### Absolute Bezugshöhen laut Bediener

Die Kontaktposition des Werkzeugtasters liegt ungefähr bei absolut Z16 mm. Die obere Auflagefläche der Spannschienen liegt bei absolut Z8 mm. Ein direkt darauf gespanntes Rohteil hat seine Oberfläche bei Z8 mm plus tatsächlicher Plattendicke. Der Werkzeugtaster und die Spannschienen sind zwei verschiedene Bezugshöhen. Die ungefähre Tasterhöhe ersetzt keine Messung des für die automatische Z-Nullpunktermittlung benötigten Abstands H.
