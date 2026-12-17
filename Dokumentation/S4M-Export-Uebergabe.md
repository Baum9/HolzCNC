# Übergabe: S4M-Export und sichere Gegenprobe

## Ziel

HolzCNC soll einen XpertMILL-Auftrag mit definiertem Werkstücknullpunkt und einer nachvollziehbaren Kontur exportieren. Zunächst offline eine einfache Linie und geschlossene Kontur, danach Z-Rampe und Helix. Anschließend separate, vom Nutzer vor Ort beaufsichtigte Überprüfung in XpertMILL und gegebenenfalls an der Maschine. Ein Softwarebild ist kein Nachweis einer gefahrenen Bahn.

## Zuerst lesen

- Projekt-AGENTS.md, README.md, Dokumentation/S4M-Versuchsplan.md.
- Dokumentation/S4M-Versuche-2026-12-17.md: Ergebnisse, Dateinamen, konkrete Gegenproben und Unsicherheiten.
- XpertMILL-Befunde.md: Abschnitt vom 17.12.2026 zum Nullpunkt (A/B, C/D/E/F).
- src/holzcnc/xpert_export.py: bisher NC-Vorbereitung; kein hier nachgewiesener vollständiger S4M-Export.
- Lokale Ordner XpertMILL-Import (XP P:, schreibgeschützt) und XpertMILL-Rueckgabe (XP R:, Nutzerdateien). Dateien im Host-Arbeitsordner sind Arbeitsdaten, kein Ersatz für gesicherte Originale.
- Separate Maschinenunterlagen: C:/Users/felix/Documents/ChatGPT/Holz CNC Postprozessor/NAECHSTE_SESSION.md und Dokumentation/Werkzeugtest.md. Hinweise zu Zustand und Hardware vor einem realen Lauf vor Ort erneut verifizieren.

## Nachgewiesene Offline-Befunde

- Vorlage S4WMF V2.5/V2R0: drei NPGH-Felder beeinflussen X/Y/Z der absoluten Nullpunktanzeige einzeln; externe freie XYZ-Werte wurden angezeigt. Profilfaktoren/Rundung und Zuordnung zwischen HolzCNC-Koordinaten und Maschinenbezug sind nicht abschließend geklärt.
- XpertMILL speichert in den untersuchten LineElement-Daten XYZ als float32-Punkte mit 16 Byte Abstand; einzelne Koordinaten und mehrere Punkte wurden extern verändert und in der Software bestätigt. Nicht alle Begleitfelder und Verweise sind verstanden.
- G19_RECHT bleibt nach Wiederöffnen geschlossen: der anfängliche Geometriepunkt muss bei dieser Importvorlage ausdrücklich enthalten sein. „Geometrie geschlossen“ erzeugte in einem anderen Versuch eine unerwünschte Verbindung. Nicht pauschal auf alle Objektarten verallgemeinern.
- Geradliniger Z-Verlauf wurde nach Import und Wiederöffnen angezeigt. G29 zerlegte die NC-Helix in viele Punkte mit vier Z-Stufen. G30 änderte die Z-Koordinaten der 1265 untersuchten Punkte extern; Nutzer bestätigte eine gleichmäßig steigende 3D-Vorschau auch nach Speichern und Wiederöffnen. Kein Beleg für maschinelles Abfahren oder Bogen-Primitive.
- Gegenproben bestätigen Anzeige von Tiefe, Materialstärke, XY-/Z-Vorschub, Drehzahl, Positionierungshöhe und Zustellungen. G31 kombiniert diese Felder; Screenshot bestätigt angezeigte Werte. Unterschiedliche Ebenenwerte in G32 bestätigt.
- F246/F247 bleiben in XpertMILL sichtbar; beim Wechsel ändern sich mehrere Daten. Ein sicherer allgemeiner Werkzeugexport und seine Abhängigkeit von der lokalen Werkzeugdatenbank sind offen.

## Nicht als fertig betrachten

- Kein frei generierter vollständiger S4M-Auftrag aus HolzCNC wurde bisher in XpertMILL importiert, unabhängig gegengeprüft oder in der Maschine gefahren. Vorlagen-Offsets nicht als global konstante Offsets behandeln: Dateilängen, Vorschau und Datensatzpositionen ändern sich.
- Struktur, Längen, Verweise, Gruppen, Ebenen, Werkzeugdaten, unbekannte Felder und Dateiversionen ausreichend klären. Der Speicherlauf kann Vorschau und Daten verändern; bei Fehlinterpretation nicht stillschweigend plausible Dateien erzeugen.
- Nullpunktumrechnung, Koordinatenrahmen, Einheiten, Skalierung und Rundung unabhängig gegenprüfen; sichtbare Werte von Ist- und Sollposition nicht verwechseln.
- Offene und geschlossene Konturen, Start-/Endpunkt, Reihenfolge, An-/Abfahrt und Z-Verlauf unterscheiden. Für Bögen/Helix eine nachweisbare Toleranz bei Liniensegmentierung verwenden und nicht annehmen, dass der NC-Importer Helices korrekt überträgt.
- Werkzeugidentität, Durchmesser, Datenbankbezug, Korrektur, Bearbeitungsparameter und Zustellungen vor einem Lauf verbindlich klären. Unbekannte oder nicht unterstützte Varianten explizit ablehnen.
- Bei Änderungen am Exporter: vorhandene Nutzeränderungen erhalten; Beispiele und dokumentierte Grenzen abgleichen. AGENTS.md untersagt Tests ohne Nutzerauftrag; diese Übergabe ist keine Freigabe zur Maschinensteuerung.

## Nächster Arbeitsablauf

1. Bekannte Originale und tatsächlich verwendete Vorlagen identifizieren, vor Änderungen sichern; Git-Status lesen. Ein unabhängiges, bisher nicht zur Feldzuordnung verwendetes Beispiel für Gegenproben zurückhalten.
2. Exportentwurf und unabhängiges Zurücklesen entwickeln. Alle verwendeten Felder, Vorbedingungen und Grenzen dokumentieren. Eine klar definierte Untermenge statt eines ungeprüften Anspruchs auf vollständiges S4M wählen.
3. Ein Beispiel mit bekanntem Nullpunkt, geschlossener Kontur, Rampe und danach Helix exportieren. In XpertMILL öffnen, XYZ-/Nullpunktwerte, Werkzeug, Ebenen, Parameter, Reihenfolge und 3D-Verlauf mit den Sollwerten vergleichen; erneut speichern und nochmals prüfen. Screenshot/Anzeigen festhalten.
4. Erst nach bestandener Offlineprüfung und expliziter Beauftragung einen einzelnen beaufsichtigten Luftlauf vor Ort planen. Maschinenbezug, referenzierte Position, sichere Wege und Grenzen, Werkzeugaufnahme, Werkstücklage und -nullpunkt, Zustellungen, Vorschub, Spindel und tatsächlich wirksames Stoppen vor Ort klären. Danach ein separates Probeteil und unabhängige Messung. Nichts davon ist durch die bisherigen Daten freigegeben.
