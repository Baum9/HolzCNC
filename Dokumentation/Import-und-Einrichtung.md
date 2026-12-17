# Werkstück einrichten, Konturen platzieren und Import vorbereiten

## Erfahrungen aus dem Zeichentest am 16.12.2026

| Beobachtung des Bedieners | Anforderung an HolzCNC |
|---|---|
| Werkzeugwechsel und Werkzeugmessung funktionierten im Versuch. Beim zweiten Antasten zeigte XpertMILL 60,570 mm. | Werkzeugdatensatz und Messung im Ablauf beibehalten. Die Werkzeugmessung und den Bezug des Werkstücknullpunkts in der Einrichtung sichtbar machen. |
| Der Nullpunkt muss von Hand angefahren werden. Eine Nullpunktliste war im verwendeten Ablauf nicht verfügbar. Die schlechte Sicht erschwert die Kontrolle an der Maschine. | Benannte Werkstücknullpunkte pro Projekt speichern. Aktiven Nullpunkt und Koordinatenbezug in Draufsicht und Einrichtung anzeigen. Eine gemessene Istposition erst über eine verifizierte Schnittstelle übernehmen. |
| Nach dem Import ist das Platzieren der Kontur über mehrere Menüs umständlich. | Importierte Konturen in der Draufsicht auf Rohteil oder Zeichenfläche ablegen. Verschieben, Drehen und exakte XY-Eingabe im selben Schritt anbieten. Eingabekoordinaten, Werkstücklage und Verfahrbereich sichtbar machen. |
| Vom PC aus ist die Maschine schlecht einzusehen. Körper für Werkstück und Aufspannung fehlen in der benutzten Ansicht. | Tisch, Rohteil, Spannmittel und Stift in der Arbeitsansicht zeigen. Z-Höhe beim Anfahren in der Seitenansicht kontrollieren können. Für eine spätere Maschinenbedienung die Bedienposition mit direktem Blick auf die Maschine berücksichtigen. |
| XpertMILL fuhr den Kreis laut Bediener von innen an. | Startpunkt auf der Kontur festlegen und Anfahrt, Absenken, Kontur und Rückzug einzeln anzeigen. Beim Zeichnen quer zur Kontur nur mit angehobenem Stift verfahren. |

### Befund zur Kreisanfahrt

Die Quelldatei [KREIS10.NC](../XpertMILL-Import/KREIS10.NC) beginnt bei X15/Y10 auf dem Kreisumfang. Sie enthält keinen gezeichneten Weg über den Mittelpunkt und keine Z-Bewegung. In einer späteren Fahrt des [USB-Rohmitschnitts](../XpertLINK-Daten/XP-20261216-151018-201.pcapng) ging die XY-Bahn bei konstantem Z-Zähler 7230 tatsächlich durch das Kreisinnere. Zwischen Frame 225523 und 225611 verringerte sich der Abstand zum aus der Kreisfahrt ermittelten Zentrum von rund 5,03 mm auf 0,31 mm. Das belegt die Bewegung in den Controllerzählern. Die Einstellung oder Funktion in XpertMILL, die die zusätzliche Anfahrt erzeugte, bleibt offen. Der tatsächliche Stiftkontakt während der Anfahrt wurde nicht unabhängig gemessen.

## Ablauf in HolzCNC

1. **Rohteil und Nullpunkt**. Unter **Elemente → Rohteil einrichten** die tatsächliche Plattendicke eingeben und bei direkter Auflage die Option **Rohteil liegt auf den Spannschienen** wählen. Die absolute Oberkante ist Z8 mm plus Plattendicke. Unter **Maschine → Nullpunkt erstellen** X/Y setzen und **Rohteiloberfläche übernehmen** für Z wählen. Bei 12 mm Dicke ergibt sich absolut Z20 mm. Den Wert speichern. Mit **Spannmittel** lassen sich zusätzliche Körper für die Aufspannung zeigen.
2. **Kontur importieren** öffnet geschlossene XY-Konturen aus NC-Dateien als Elemente. Die Z-Höhe ist anfangs die vorhandene Rohteiloberkante oder im Projekt ohne Rohteil Z0. Der orange Punkt in der Draufsicht markiert den Konturstart. **Kontur platzieren** setzt Koordinaten für den Start, die Mitte oder die linke untere Ecke der Konturgrenzen und dreht um den gewählten Bezugspunkt. Fertige NC-Programme können weiterhin über **NC öffnen** geladen werden.
3. **Bearbeitung erstellen**. Für den Papierkreis **Zeichnen auf der Oberfläche** wählen und Freihöhe und Vorschübe einstellen. Die Bahn senkt am Konturstart senkrecht ab und hebt nach dem Umlauf wieder an. Die Ansichten **XY** und **XZ/YZ** zeigen den Verlauf. Der Prüfbericht vergleicht die Werkzeugspitzenbahn mit den modellierten Spannmitteln.
4. **Für XpertMILL bereitstellen** speichert die NC-Bahn und zeigt den geplanten Beginn des ersten XY-Vorschubs sowie den gewählten Projekt-Nullpunkt für den Abgleich. Das HolzCNC-Projekt speichert den gewählten Nullpunktplatz. Die XYZ-Position ist projektübergreifend verfügbar. Ob eine XpertMILL-Datei ihn zusammen mit der Bahn tragen kann, steht zur Prüfung aus.

## Abgleich in XpertMILL

Der Export vergleicht die Bewegungen mit dem eigenen Parser. Ob XpertMILL Anfahrt und Höhen beim Import unverändert übernimmt, muss separat geprüft werden. Der 10-mm-Testkreis ist der Referenzfall für diesen Vergleich.

1. **Import.** Die XY-Kontur als platzierbares Element übernehmen, Größe und Startpunkt aus der Quelle anzeigen und den aktuellen Werkstücknullpunkt auswählen. Die Vorschau zeigt sofort, ob die Kontur auf die eingerichtete Fläche passt.
2. **Platzierung und Bahn.** Das Element auf der Fläche ablegen und seine Lage bei Bedarf numerisch anpassen. Für den Zeichenjob Anfahrhöhe und Zeichenhöhe sichtbar festlegen. Querfahrt auf freier Höhe, Absenken am Startpunkt auf der Kontur, Kreis schließen und am Ende anheben. Änderungen an Lage oder Einrichtung in der Jobvorschau aktualisieren.
3. **Übergabe prüfen.** Für eine kontrollierte Testdatei die HolzCNC-Bahn mit der Vorschau nach dem XpertMILL-Import vergleichen. Startpunkt, erste XY-Bewegung auf Zeichenhöhe und Rückzug einzeln prüfen. Falls XpertMILL trotz expliziter Anfahrt zusätzliche Bewegungen einfügt, das betreffende Makro im installierten Importfilter untersuchen, bevor die Übergabe automatisiert wird.

Der Durchgang gilt als gelungen, wenn der Bediener den Kreis ohne nachträgliches Verschieben in XpertMILL importieren kann, die erste XY-Bewegung auf Zeichenhöhe auf dem Umfang beginnt und beim Zeichentest kein Strich durch das Kreisinnere entsteht. Danach lässt sich derselbe Ablauf auf weitere Konturen und gespeicherte Werkstücknullpunkte ausweiten. Die Maschine bleibt bei den Importvergleichen unbeteiligt, bis die Bahn in der Vorschau geprüft ist.
