# Agent-Einstieg

## Projekt

HolzCNC ist ein Windows-Desktop-Simulator und CAM-Vorbereitungsprojekt für die STEP-FOUR Basic 540-16. Python 3.12+, PySide6 und NumPy sind die Basis; Paket- und Testkonfiguration stehen in `pyproject.toml`. Die Produktübersicht und Bedienung stehen in `README.md`.

## Orientierung

- `src/`: Anwendungscode
- `tests/`: automatisierte Tests
- `examples/`: Beispielprogramme und Geometrien
- `profiles/`: Maschinen- und Werkzeugprofile
- `XpertLINK.md`, `XpertMILL-Befunde.md`: bisherige Schnittstellen- und Softwarebefunde
- `Dokumentation/README.md`: Dokumentationsindex und Pfad zur ergänzenden Maschinenrecherche

Die ausführlichen Maschinenhandbücher, VM-Dateien und bisherigen Inbetriebnahme-Notizen liegen im separaten Benutzerordner `%USERPROFILE%\Documents\ChatGPT\Holz CNC Postprozessor`. Einstieg dort: `README.md`; Regeln und Arbeitsstand: `AGENTS.md` und `NAECHSTE_SESSION.md`.

## Arbeitsregeln

- Bestehende Nutzeränderungen erhalten; vor größeren Eingriffen zuerst den Git-Status lesen.
- Messwerte, beobachtete Softwareanzeigen und Handbuchwerte als solche kennzeichnen. Ungeprüfte Annahmen ausdrücklich offen lassen.
- Keine Maschinenbewegung, Parameterübertragung, Referenzfahrt oder Spindelsteuerung auslösen, wenn die Aufgabe nicht ausdrücklich einen beaufsichtigten Test vor Ort umfasst.
- Änderungen an Postprozessor-/Bahnlogik gegen die bekannten Beispielprogramme und dokumentierten Grenzen abgleichen.
- Keine Tests ausführen, sofern der Nutzer nicht um Prüfung gebeten hat.