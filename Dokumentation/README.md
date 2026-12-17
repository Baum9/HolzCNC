# Dokumentationsindex

## Dieses Repo

HolzCNC ist der Windows-Simulator. Die Produkt- und Bedienungsdokumentation liegt in [README.md](../README.md). Der Agent-Einstieg mit Projektstruktur und Arbeitsregeln steht in [AGENTS.md](../AGENTS.md).

## Maschinenrecherche und Originalunterlagen

Die vertiefte Recherche zur STEP-FOUR Basic 540-16, XpertMILL und XpertLINK liegt im separaten Projektordner:

`%USERPROFILE%\Documents\ChatGPT\Holz CNC Postprozessor`

Dort zuerst `README.md` und `AGENTS.md` lesen. Technische Details und offene Punkte stehen in `Dokumentation/Maschinendaten.md`; die Offline-Importversuche sind unter `Importtest/README.md` dokumentiert. Originalhandbücher liegen in `Dokumentation/PDFs/`.

## Befunde im HolzCNC-Repo

- [XpertLINK.md](../XpertLINK.md): bisherige USB-/Protokollanalyse und Messdaten
- [XpertMILL-Befunde.md](../XpertMILL-Befunde.md): Softwarebeobachtungen und offene Fragen
- [S4M-Versuchsplan](S4M-Versuchsplan.md): nächste Schritte für S4M-Aufträge und Werkzeugbahnen

## Aktueller Handbuchbefund: Werkzeug und Z-Nullpunkt

XpertMILL unterscheidet den Werkzeugdatensatz, den stationären Werkzeugtestschalter und den Werkstücknullpunkt. Die dokumentierte Schrittfolge mit Seitenangaben und Abgleich zu M06/P7100/P7200 steht im separaten Projekt unter `%USERPROFILE%\Documents\ChatGPT\Holz CNC Postprozessor\Dokumentation\Werkzeugtest.md`. Die ausgeführten Antastversuche stehen im Messprotokoll unten.
## Werkzeugtaster-Messprotokoll

Der [Ablauf für Werkzeugtaster und USB-Mitschnitt](Werkzeugtaster-Messprotokoll.md) enthält den Versuchsauftrag vom 16.12.2026 und die Zeitmarken für die Auswertung.

## Import und Einrichtung in HolzCNC

Die [Anforderungen aus dem Zeichentest](Import-und-Einrichtung.md) beschreiben den Ablauf von importierter Geometrie über Werkstücknullpunkt und Platzierung bis zur geprüften Bahnübergabe.
