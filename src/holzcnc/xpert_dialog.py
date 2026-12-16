"""Compare one XpertMILL action against an idle or repeat recording."""
from collections import Counter
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog, QLabel,
    QListWidget, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTabWidget,
    QVBoxLayout, QWidget,
)

from .usb_capture import read_capture
from .xpertlink import Recording, archive, compare, controller_info_summary


class XpertDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.profile = win.profile
        self.folder = win.root / "XpertLINK-Daten"
        self.files = []
        self.recordings = {}
        self.setWindowTitle("XpertLINK   /   Offline-Analyse")
        self.resize(860, 590)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("XpertMILL   /   Eine Funktion pro Versuch", objectName="brand"))
        layout.addWidget(QLabel("Nur Dateien · keine Maschinenverbindung · keine Befehlsausgabe",
                                objectName="highlight"))
        self.function = QComboBox()
        self.function.setEditable(True)
        self.function.addItems(["Leerlauf", "Common properties – new request", "Fehlerstatistik",
                                "Treiberparameter", "Rampen", "Maschinenprofil", "Positionsanzeige"])
        layout.addWidget(self.function)
        tabs = QTabWidget()
        layout.addWidget(tabs)
        info, usb = QWidget(), QWidget()
        tabs.addTab(info, "Beobachtung und Exporte")
        tabs.addTab(usb, "USB-Aufnahmen vergleichen")
        form = QVBoxLayout(info)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Ausgangszustand und Versionen (VM, XpertLINK, SF-C2)\n"
                                       "Aktion und Zeitpunkt in Aufnahme B\n"
                                       "Anzeige vorher und nachher, Meldungen, offene Fragen")
        form.addWidget(self.notes)
        attach = QHBoxLayout()
        form.addLayout(attach)
        self.role = QComboBox()
        self.role.addItems(["Treiber", "Rampen", "Maschine", "Screenshot", "Protokoll", "Sonstiges"])
        attach.addWidget(self.role)
        self.phase = QComboBox()
        self.phase.addItems(["vorher", "nachher", "ohne Zuordnung"])
        attach.addWidget(self.phase)
        attach.addWidget(QPushButton("Dateien hinzufügen …", clicked=self.add_files))
        attach.addWidget(QPushButton("Aus Liste entfernen", clicked=self.remove_file))
        self.listing = QListWidget()
        form.addWidget(self.listing)
        trace = QVBoxLayout(usb)
        self.labels = {}
        for key, name in (("A", "A · Referenz"), ("B", "B · Versuch")):
            bar = QHBoxLayout()
            trace.addLayout(bar)
            bar.addWidget(QPushButton(name+" …", clicked=lambda checked=False, k=key: self.load(k)))
            self.labels[key] = QLabel("Keine Aufnahme")
            self.labels[key].setTextFormat(Qt.PlainText)
            self.labels[key].setWordWrap(True)
            bar.addWidget(self.labels[key], 1)
            bar.addWidget(QPushButton("Entfernen", clicked=lambda checked=False, k=key: self.clear(k)))
        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setLineWrapMode(QPlainTextEdit.NoWrap)
        trace.addWidget(self.report, 2)
        nav = QHBoxLayout()
        trace.addLayout(nav)
        self.source = QComboBox()
        self.source.addItems(["A", "B"])
        self.source.currentTextChanged.connect(self.refresh)
        nav.addWidget(self.source)
        nav.addWidget(QLabel("Paket im gewählten Gerät"))
        self.index = QSpinBox()
        self.index.setRange(1, 1)
        self.index.valueChanged.connect(self.show_packet)
        nav.addWidget(self.index)
        for title, step in (("Zurück", -1), ("Weiter", 1)):
            nav.addWidget(QPushButton(title, clicked=lambda checked=False, s=step: self.index.stepBy(s)))
        nav.addStretch()
        self.packet = QPlainTextEdit()
        self.packet.setReadOnly(True)
        trace.addWidget(self.packet, 1)
        footer = QHBoxLayout()
        layout.addLayout(footer)
        footer.addWidget(QLabel("Speicherung als neuer Ordner mit Originalkopien und SHA-256"))
        footer.addStretch()
        footer.addWidget(QPushButton("Versuch sichern …", objectName="accent", clicked=self.save))
        footer.addWidget(QPushButton("Schließen", clicked=self.close))
        self.refresh()

    def add_files(self):
        names, _ = QFileDialog.getOpenFileNames(self, "Originaldateien auswählen")
        for name in names:
            role = f"{self.role.currentText()} · {self.phase.currentText()}"
            self.files.append((role, Path(name)))
            self.listing.addItem(f"{role}    {name}")

    def remove_file(self):
        row = self.listing.currentRow()
        if row >= 0:
            self.files.pop(row)
            self.listing.takeItem(row)

    def clear(self, key):
        self.recordings.pop(key, None)
        self.labels[key].setText("Keine Aufnahme")
        self.refresh()

    def load(self, key):
        name, _ = QFileDialog.getOpenFileName(self, "USB-Aufzeichnung", "",
                                              "VirtualBox und USBPcap (*.pcap *.pcapng *.cap)")
        if not name:
            return
        try:
            packets = read_capture(Path(name))
            counts = Counter((p.bus, p.device) for p in packets)
            options = {f"Bus {bus} · Gerät {device} · {n} Pakete": (bus, device)
                       for (bus, device), n in counts.items()}
            choice, ok = QInputDialog.getItem(
                self, "XpertLINK zuordnen", "Adresse aus der Aufnahme für 03EB:0921 wählen.\n"
                "Bei unklarer Zuordnung abbrechen. Die gesamte Datei wird archiviert.",
                list(options), 0, False)
            if not ok:
                return
            window, ok = QInputDialog.getText(self, "Zeitfenster",
                "Start und Ende in ms ab Dateibeginn (z. B. 5000-10000).\n"
                "Leer für die gesamte Aufnahme. Das Ende ist exklusiv.")
            if ok:
                start = end = 0
                if window.strip():
                    import re
                    match = re.fullmatch(r" *(\d{1,12}) *- *(\d{1,12}) *", window)
                    if not match or int(match[2]) <= int(match[1]):
                        raise ValueError("Bitte einen Bereich wie 5000-10000 angeben.")
                    start, end = map(int, match.groups())
                rec = Recording.select(Path(name), packets, *options[choice], start, end)
                self.recordings[key] = rec
                self.labels[key].setText(rec.summary())
                self.source.setCurrentText(key)
                self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Aufnahme nicht geladen", str(error))

    def refresh(self):
        a, b = self.recordings.get("A"), self.recordings.get("B")
        self.report.setPlainText(compare(a, b) if a and b else
                                 "A und B laden, um die Häufigkeit und Reihenfolge zu vergleichen.\n"
                                 "Einzelne Pakete unten durchblättern. Zeiten ab erstem Gerätepaket.")
        rec = self.recordings.get(self.source.currentText())
        if rec and (summary := controller_info_summary(rec)):
            self.report.setPlainText(summary + "\n\n" + self.report.toPlainText())
        self.index.setMaximum(len(rec.events()) if rec else 1)
        self.index.setValue(1)
        self.show_packet()

    def show_packet(self):
        rec = self.recordings.get(self.source.currentText())
        if not rec:
            self.packet.clear()
            return
        p = rec.events()[self.index.value()-1]
        ms = (p.ns - rec.events()[0].ns) / 1e6
        status = "offen" if p.status is None else str(p.status)
        self.packet.setPlainText(
            f"Frame {p.frame} · {ms:.3f} ms · {p.channel}\n"
            f"IRP {p.irp:016X} · USB-Status {status} · {len(p.payload)} Byte\n"
            + (f"Setup {p.setup.hex(' ')}\n" if p.setup else "")
            + p.payload[:4096].hex(" ") + (" …" if len(p.payload) > 4096 else ""))

    def save(self):
        folder = QFileDialog.getExistingDirectory(self, "Zielordner für neuen Versuch", str(
            self.folder if self.folder.exists() else self.folder.parent))
        if not folder:
            return
        try:
            case = archive(Path(folder), self.function.currentText(), self.notes.toPlainText(),
                           self.files, self.recordings, self.profile)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Versuch unvollständig", str(error))
            return
        QMessageBox.information(self, "Versuch gesichert", str(case))
        self.accept()
