# S4M-Export für XpertMILL – Versuchsplan

## Ziel und Einstieg nächste Session

HolzCNC soll für die installierte XpertMILL-Version passende S4M-Aufträge mit Geometrie, Werkzeugzuordnung, Bearbeitungsparametern und Werkstücknullpunkt bereitstellen. Erstes Ziel ist ein einfacher, klar begrenzter Auftrag. Der Weg bis zur beaufsichtigten Bearbeitung umfasst Dateivergleiche, Gegenproben in XpertMILL, einen Luftlauf und ein Probeteil.

**Als Nächstes:** In der XP-Offline-Sitzung einen einfachen Auftrag zweimal unverändert als zwei getrennte S4M-Dateien nach R: speichern. Die Dateien, ihre Herkunft und die sichtbaren Einstellungen dokumentieren. Auf Windows 10 Unterschiede vergleichen und Veränderungen durch erneutes Speichern oder Vorschau von fachlichen Feldern unterscheiden. Danach eine einzelne gerade Linie untersuchen.

## Bisheriger Stand

Für die untersuchte Vorlage S4WMF V2.5/V2R0 ließen sich drei Nullpunktfelder einzeln ändern und in XpertMILL ablesen. Ein Test mit frei berechneten XYZ-Rohwerten ergab gegenüber den gewählten Sollwerten Anzeigen von höchstens 0,004 mm Abweichung. Skalierung und Anzeige-Rundung sind noch nicht abschließend geklärt. Einzelheiten und Dateizuordnung stehen in [XpertMILL-Befunde.md](../XpertMILL-Befunde.md).

P: ist in XP der schreibgeschützte Eingang, R: die beschreibbare Rückgabe. Die Rückgabe liegt auf dem Host unter XpertMILL-Rueckgabe. Bei einem früheren NC-Import stimmte die angezeigte XY-Kontur. Die Ebenentabelle zeigte 200 mm/min bei F300 in der Datei; die tatsächliche Vorschubübernahme ist offen. Siehe das Importprotokoll im separaten Projekt unter Importtest/README.md.

## Vorgehen für jeden Dateivergleich

Originale unter eindeutigen neuen Namen erhalten. Sichtbare Werte, Einheiten, verwendetes Werkzeug, Dateinamen und die eine absichtlich veränderte Eigenschaft festhalten. Binärvergleich mit mindestens einer Wiederholung auswerten. Vor einer Gegenprobe die erwartete Anzeige und Feldänderung dokumentieren. Eine Kopie extern ändern, in XpertMILL öffnen und mit der Vorhersage vergleichen. Eine zuvor nicht zur Entzifferung verwendete Datei für die Gegenprobe zurückhalten. Unbekannte Felder, Versionen, Rundung und alternative Erklärungen offen dokumentieren.

## Reihenfolge

1. **Unverändert speichern.** Einfache Vorlage zweimal ohne Bearbeitung speichern. Änderungen durch Speicherlauf, Vorschaubild und mögliche Zeitangaben identifizieren. Beide Dateien wieder öffnen und sichtbare Inhalte vergleichen.
2. **Linien und Konturen.** Eine einzelne Linie erstellen. Je Datei nur Länge, Startpunkt oder Richtung variieren. Anschließend ein Rechteck mit bekannten Eckpunkten untersuchen. Koordinaten, Einheiten, Objekte, Reihenfolge, Datenlängen und Verweise zuordnen.
3. **Z und Zustellungen.** Gleiche Kontur mit einzeln veränderter Frästiefe, Materialstärke und Zustellschritten speichern. Echten Z-Verlauf getrennt prüfen. Klären, welche Daten Geometrie und welche Bearbeitungsparameter sind.
4. **Werkzeuge.** Zuerst nur die Werkzeugnummer ändern, anschließend Durchmesser und Form einzeln variieren. Beim Wiederöffnen prüfen, welche Daten eingebettet sind und welche aus der Werkzeugdatenbank stammen.
5. **Fräsparameter.** XY- und Z-Vorschub, Drehzahl, Richtung und Werkzeugkorrektur einzeln ändern. Speicherung, Einheiten, Übernahme und Verhalten beim NC-Import vergleichen.
6. **Objekte und Ebenen.** Zwei unterscheidbare Konturen auf einer und dann auf zwei Ebenen mit verschiedenen Werkzeugen speichern. Reihenfolge und Zuordnung einzeln ändern. Werkzeugwechsel und Ebenenreferenzen nachvollziehen.
7. **Weitere Geometrie und Funktionen.** Kreisbögen, geschlossene Konturen, Ein- und Ausfahrten sowie gegebenenfalls Stopps getrennt untersuchen. Unterstützte Funktionen und Grenzen festlegen.

## Implementierung und Nachweis

Nach belastbarer Zuordnung der für einen einfachen Auftrag erforderlichen Felder einen begrenzten S4M-Export und einen unabhängigen Leser implementieren. Unbekannte Versionen und nicht verstandene Funktionen eindeutig behandeln. Geschriebene Dateien zurücklesen und mit den HolzCNC-Sollwerten vergleichen. Die erzeugte Datei in XpertMILL öffnen, sichtbare Geometrie, XYZ-Nullpunkt, Werkzeug, Ebenen, Tiefen, Vorschübe und Reihenfolge prüfen und erneut speichern. Eine zuvor zurückgehaltene Vorlage für die Gegenprobe verwenden.

Erst nach diesen Offline-Prüfungen einen ausdrücklich beaufsichtigten Luftlauf vor Ort planen. Dabei gehören Maschinenbezug, Werkzeug und Werkstücknullpunkt, freie An- und Rückfahrwege, Achsgrenzen und das tatsächlich beobachtete Stoppverhalten zur Vorbereitung. Anschließend ein kleines Probeteil bearbeiten und Maße mit dem Soll vergleichen. Simulation, Softwareanzeige, Maschinenbewegung und unabhängige Messung jeweils als eigene Beobachtung festhalten.
