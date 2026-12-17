# S4M-Offlineversuche – 17.12.2026

Die Ergebnisse gelten für die untersuchten Dateien, nicht allgemein für S4M. Anzeigen sind keine Maschinenmessungen. Dateien in XpertMILL-Import sind nur für Offline-Tests.

- G2_A: LINIE1.NC (X10/Y10 nach X50/Y10); G2_B: LINIE2.NC; G3_A: LINIE3.NC (X10/Y10 nach X60/Y10). G2_C entstand durch erneutes Öffnen/Speichern von G2_A. G3_C entsprechend aus G3_A. Der Nutzer meldete nach Wiederöffnen Punktdarstellung, aber eine Linie in der Simulation; Ursache offen.
- Externe Gegenproben auf Basis G2_C: G4_X55 änderte den angezeigten Geometriepunkt X50 auf X55, G5_Y20 Y10 auf Y20; G6_START änderte die Positionierung X10 auf X15, G7_STARTY Y10 auf Y15. Übrige jeweils geprüfte XY-Anzeigen blieben wie vorhergesagt. In dieser Datei liegen die vier little-endian float32-Werte bei 0x16769, 0x1676d, 0x1677d und 0x16781; Offsets sind dateispezifisch.
- G8_A: RECHTECK.NC. Nach erneutem Öffnen/Speichern G8_B 16 Bytes kürzer; ein vorher doppelt angezeigter letzter Punkt fehlte. Nutzer beobachtet fehlende untere Schließkante. Ursache und Schlusslogik offen. G9_ECKE änderte den zweiten Geometriepunkt von X50/Y30 auf X45/Y30 wie angezeigt.
- G10_MEHR auf Basis G8_B: vier XYZ-Punkte extern geändert, alle vier Tripel wie vorhergesagt angezeigt. Die Kontur war offen; Anfangs- und Endpunkt haben unterschiedliche Z-Werte, zudem ist die Schlusslogik offen.
- G11_PARAM: Tiefe 2 mm, XY 300 mm/min, Z 100 mm/min, Drehzahl 20000 U/min laut Nutzer-Screenshot. G12_VORSCH: extern float32 bei 0x187a7 und 0x187ab auf 350 bzw. 120 geändert; Anzeige bestätigte beide, Tiefe blieb 2. G13_TIEF: vermeintlicher Double-Wert bei 0x18791 auf 3 geändert: Anzeige Tiefe 2,125 statt 3; Drehzahl bei 0x187af als float32 auf 18000 geändert, Anzeige bestätigt. G14_TIEFE: float32 bei 0x18795 auf 3 geändert; Nutzer meldet Anzeige passt. Offsets gelten für die jeweilige G11-basierte Datei, nicht pauschal.

## Ergänzung: Vorschübe, Werkzeug und Konturschluss

G16_MAT änderte auf Basis G15 Materialstärke von 10 auf 12 mm und Positionierungshöhe von 2 auf 4 mm; beide Anzeigen wurden bestätigt, F246 blieb erhalten. In G15 waren die entsprechenden float32-Werte bei 0x18799 und 0x187b3. G17_WERK enthält F247 (0,80 mm) statt F246 (2,00 mm); der Nutzer bestätigt F247 nach Wiederöffnen. Werkzeugwechsel ändert mehrere Daten; Zuordnung und Datenbankabhängigkeit offen.

Das Einschalten von „Geometrie geschlossen“ bei G8_B erzeugte laut Nutzer eine falsche diagonale Verbindung. RECHTECK2.NC ergänzt gegenüber RECHTECK.NC am Anfang G1 X10 Y10 unmittelbar nach G0 X10 Y10. Der Nutzer bestätigt geschlossene Darstellung nach Import und nach Speichern/Wiederöffnen als G19_RECHT.S4M. In G19 sind die fünf XY-Geometriepaare ab 0x18721 in 16-Byte-Abständen (10,10), (50,10), (50,30), (10,30), (10,10). Der frühere Verdacht, der zusätzliche Punkt sei entbehrlich, war falsch; genaue Interpretation von Positionierung und Schließlogik bleibt zu untersuchen.

## Ergänzung: Zustellungen, Ebenen und Helix

G20_Z zeigte nach NC-Import und Wiederöffnen drei Geometriepunkte mit Z0, Z2 und Z4; der beim Import zusätzlich angezeigte Endpunkt entfiel beim Wiederöffnen. G21_ZUST: Tiefe 4 mm, vier Zustellungen, angezeigter berechneter Wert je 1 mm. G22_ZUST änderte extern die Anzahl auf zwei; XpertMILL zeigte 2 × 2 mm. Bei G23_ZUST wurden erste Zustellung 0,5 und letzte 1 mm eingestellt; angezeigt wurden vier Zwischenzustellungen à 0,625 mm. G24_ZUST setzte diese extern auf 0,25 bzw. 0,75 mm; der Nutzerscreenshot bestätigt vier Zwischenzustellungen à 0,75 mm. Offsets in G23: 0x1878d und 0x18793 float32, Anzahl bei 0x18791 als mindestens zweibyte-Integer; vollständige Breite und Flagsemantik offen.

G25_ZWEI zeigte zwei geschlossene Rechtecke auf einer Ebene, als zwei Objekte in einer Gruppe. G26_EBENEN ordnet zwei Objekte getrennten Ebenen zu; G27_EBENEN zeigte Ebene 1 ohne Werkzeug mit XY 200 und Ebene 2 mit F247 und XY 350 mm/min; Nutzer bestätigt Erhalt beim Wiederöffnen. Gruppenzugehörigkeit blieb bestehen.

G29_KONTUREN aus KONTUREN.NC: fünf Objekte, einschließlich Kreis, Bögen, Z-Rampe und Helix. Nutzer beobachtet stufenförmige Helix. Dateiauswertung: 1265 untersuchte XYZ-Punkte, beginnend 0x2260d mit 16 Bytes Abstand; erster Z0, danach jeweils 316 Punkte auf Z1, Z2, Z3 und Z4. Damit übernahm dieser NC-Import die Helix in vier ebenen Viertelkreisen mit Z-Sprüngen. G30_HELIX ersetzt ausschließlich die Z-Werte dieser Punktfolge durch stufenlose lineare Interpolation von 0 bis 4. Nutzer bestätigt passenden Verlauf in der 3D-Softwarevorschau. Keine Aussage zu Maschinenlauf oder anderen Importern; Datei nur offline.

## Ergänzung: Wiederöffnen und kombinierte Gegenproben

G30_HELIX: Nutzer bestätigt nach Speichern und Wiederöffnen weiterhin den passenden Helixverlauf. G31_GESAMT auf G15-Basis kombiniert extern geänderte Felder: Material 12 mm, Tiefe 3 mm, XY 350 und Z 120 mm/min, Drehzahl 18000 U/min und Positionierungshöhe 4 mm; Screenshot bestätigt alle Werte und F246. Dies bestätigt die Softwareanzeige, nicht die tatsächliche Maschinenbahn. G32_EBENEN auf G27-Basis setzt XY für Ebene 1 auf 250 und Ebene 2 auf 400 mm/min; Screenshot bestätigt beide Werte und F247 auf Ebene 2.

Achtung: G11_PARAM wurde im Verlauf später erneut gespeichert und ist nicht mehr bytegleich mit der ursprünglichen G11-Version, aus der G12–G14 erzeugt wurden. Die ursprüngliche Fassung ist daher nicht als aktuelle G11-Datei vorauszusetzen; G12–G14 bewahren jeweils ihre extern geänderten Kopien. Die hier genannten absoluten Offsets sind nur für die konkret bezeichneten Dateien gültig.
