# Oberflächen- und Funktionsvergleich: hyperCAD-S und HolzCNC

Stand: 16.12.2026. Grundlage sind öffentlich zugängliche Herstellerbeschreibungen und die HolzCNC-README, keine praktische Bedienprüfung von hyperCAD-S. Funktionsumfang und Anordnung können sich je nach Version und Lizenz unterscheiden. Seit Version 2024 führt OPEN MIND die früheren hyperCAD-S-CAD-Funktionen unter dem Namen hyperMILL ([Hersteller, Neuerungen 2024](https://www.openmind-technologies.com.cn/fileadmin/user_upload/pdf/cam/whats-new/2024/bro-whats-new-2024-en.pdf)).

## Was am Vergleichssystem auffällt

- **CAD für die Fertigung:** Geometrie vorbereiten und daraus CAM-Bearbeitungen erzeugen gehören zu einem zusammenhängenden Ablauf. Das vorhandene Modell bleibt Bezugspunkt der Programmierung. [OPEN MIND: CAD in hyperMILL](https://www.openmind-tech.com/en-us/cad/)
- **Große Arbeitsfläche und zentrale Werkzeuge:** Die Herstellerbroschüre zeigt eine 3D-Ansicht mit Werkzeugleisten und seitlicher Struktur. Für Geometriefunktionen werden zentrale Dialoge mit großen Symbolen beschrieben. Die konkrete Anordnung ist versionsabhängig. [OPEN MIND: Broschüre, S. 4](https://www.openmind-tech.com/fileadmin/user_upload/pdf/cad/bro-hypercad-s-en.pdf#page=4)
- **Auswahl und Ordnung:** Geometrie lässt sich laut Hersteller nach Eigenschaften, beispielsweise Ebene, Farbe oder Radius, filtern; Tags unterstützen das Wiederfinden. [OPEN MIND: CAD-Funktionen](https://www.openmind-tech.com/en-us/cad/)
- **Joborientiertes CAM:** Eine öffentlich zugängliche ältere Dokumentation beschreibt Bearbeitungsschritte als Jobs in Joblisten auf Grundlage eines geöffneten CAD-Modells. Das ist eine Aussage über diese dokumentierte Version, keine Zusicherung für jede aktuelle Oberfläche. [hyperMILL-Dokumentation, S. 14](https://crm-supply.com/wp-content/uploads/2016/12/hyperMILL_2D_3D.pdf#page=14)
- **Breite Geometrieunterstützung:** Der Hersteller nennt unter anderem Kurven, Flächen, Solids und Polygonnetze sowie zahlreiche Austauschformate. Umfang und Verfügbarkeit hängen von Produkt und Schnittstellen ab. [OPEN MIND: CAD-Funktionen](https://www.openmind-tech.com/en-us/cad/)

## Ausgangslage HolzCNC

Laut [README](README.md) existieren bereits die Bereiche Maschine, Modelle und Programmierung; die 3D-Ansicht und Wiedergabe bleiben beim Wechsel erhalten. Es gibt einen Jobplan für Bildkonturen, 3D-Reliefs und NC sowie Stopps und Pausen, Werkzeugbibliothek, Simulation und eine vereinfachte Materialabtragsansicht. Der Jobplan wird aktuell in einem eigenen Dialog bearbeitet; Rohteileinstellungen sind nicht Bestandteil der gespeicherten Plandatei. Die Simulation ist offline und keine Maschinenfreigabe. Die README beschreibt Einschränkungen bei NC-Befehlen und Materialsimulation.

## Vorschlag für HolzCNC

Ziel ist ein übersichtlicher Arbeitsablauf für Holzarbeiten: **Modell → Rohteil und Nullpunkt → Werkzeug → Bearbeitungen → Simulation und Prüfung → NC-Ausgabe/Übergabe an XpertMILL**. Das ist eine Entwurfsrichtung, keine Behauptung über bereits vorhandene Funktionen.

### Oberfläche

1. **Dauerhafte Projektübersicht** neben der 3D-Ansicht: Modellquellen, Rohteil, Werkzeuge und Jobliste mit Sichtbarkeit und erkennbarem Berechnungszustand. Auswahl in der Liste hebt das betreffende Objekt bzw. die Bahn in der Ansicht hervor. Nur tatsächlich implementierte Zustände anzeigen.
2. **Kontextbezogene Eigenschaften:** Der ausgewählte Job zeigt Geometrie, Werkzeug, Tiefen und Vorschübe in klaren Gruppen. Änderungen zunächst in einer Vorschau zeigen und bewusst übernehmen; vorhandene Abbrechen-Semantik erhalten.
3. **Zentrale Aktionen:** Importieren, Job hinzufügen, berechnen, simulieren und NC speichern an vorhersehbaren Stellen. Text und Symbole kombinieren; häufige Funktionen nicht ausschließlich hinter Symbolen verstecken.
4. **3D-Ansicht als gemeinsamer Bezugspunkt:** feste Ansichtssteuerung, ein-/ausblendbare Modelle, Bahnen und Rohteil sowie sichtbare Kennzeichnung von Einheiten und Koordinatenbezug. Die vorhandene Wiedergabeleiste weiterverwenden.
5. **Status und Fehler verständlich machen:** erkennen lassen, ob Quelle fehlt, ein Job neu berechnet werden muss oder eine Simulation nur eine Näherung ist. Keine Maschinenbereitschaft aus Offline-Daten ableiten.

### Funktionen und Priorität

| Priorität | Vorschlag | Nutzen und Voraussetzung |
|---|---|---|
| 1 | XpertMILL-kompatible NC-Ausgabe und Import prüfen | Bekannter kleiner Test mit dokumentierten Maßen und Tiefen; tatsächlichen Import und Verhalten in XpertMILL bestätigen. |
| 2 | Jobliste und Eigenschaften zugänglicher machen | Bestehende Jobplanlogik schrittweise in eine dauerhafte Übersicht überführen, ohne gespeicherte Pläne zu verlieren. |
| 3 | Projektzustand vervollständigen | Rohteil, Quellen, Werkzeuge und Nullpunkt eindeutig speichern bzw. wiederherstellen; bestehende Dateiversionen berücksichtigen. |
| 4 | Auswahl und Geometrievorbereitung verbessern | Zuerst für tatsächlich unterstützte Bilder, Konturen und Netze; Filter nach Typ oder Sichtbarkeit vor komplexen Geometrie-Tags. |
| 5 | Prüfung und Simulation ausbauen | Verständliche Prüfung von Koordinaten und Bahnen, klare Grenzen der Materialsimulation; tatsächliche Kollisionsprüfung nur nach eigener Umsetzung behaupten. |
| Später | Erweiterte CAD- und CAM-Funktionen | Solids, Flächenbearbeitung und komplexe Strategien erst nach Bedarf und technischer Machbarkeit bewerten. |

## Konkreter erster Umsetzungsschritt

Die bestehende Oberfläche und Jobplandatenstruktur prüfen, dann eine kleine, dauerhafte Jobübersicht mit Auswahl, Sichtbarkeit und Zugriff auf die vorhandene Bearbeitung entwerfen. Vor einer größeren Umstellung einen Ablauf mit einem Bildjob, einem Reliefjob und einem NC-Job durchspielen: hinzufügen, bearbeiten, Reihenfolge ändern, speichern, erneut öffnen und simulieren. Parallel einen eigenständigen Importtest für XpertMILL vorbereiten. Eine direkte XpertLINK-Ansteuerung ist für diese Oberflächenarbeit keine Voraussetzung.

## Offene Entscheidungen

Welche Arbeitsabläufe und Funktionen der Nutzer an hyperCAD-S besonders schätzt, ist noch nicht bekannt. Position und Breite der Seitenleiste sowie der Umfang eines möglichen CAD-Editors sollten anhand konkreter Anwendungsfälle entschieden werden. Die hier beschriebenen Herstellerfunktionen sind ein Vergleich, keine Zusage, sie vollständig nachzubauen.
