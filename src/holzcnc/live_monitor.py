"""Passiver Monitor für die adaptergebundene VirtualBox-Aufnahme."""
from struct import unpack_from
from time import time_ns

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QCheckBox, QWidget, QLabel, QVBoxLayout

from .usb_capture import _pcapng, _virtualbox, SECTION

STATUS = bytes.fromhex("c0a0120001001800")
SERIAL = bytes.fromhex("c0a0140010000800")


class LiveCapture:
    def __init__(self, path):
        self.path = path
        self.offset = 0
        self.header = b""
        self.order = None
        self.previous = None
        self.position = None
        self.serial_time = None
        self.device = None

    def poll(self):
        with self.path.open("rb") as stream:
            end = stream.seek(0, 2)
            if end < self.offset:
                self.__init__(self.path)
            stream.seek(self.offset)
            for _ in range(4096):
                prefix = stream.read(12)
                if len(prefix) < 12:
                    break
                if prefix[:4] == SECTION:
                    self.order = {bytes.fromhex("4d3c2b1a"): "<",
                                  bytes.fromhex("1a2b3c4d"): ">"}.get(prefix[8:])
                    self.header = b""
                    self.previous = self.position = self.serial_time = self.device = None
                if self.order is None:
                    raise ValueError("PCAPNG-Kopf fehlt")
                kind, size = unpack_from(self.order + "II", prefix)
                if not 12 <= size <= 1048576 or size % 4:
                    raise ValueError("Ungültige Blockgröße")
                block = prefix + stream.read(size - 12)
                if len(block) < size:
                    break
                self.offset += size
                if kind in (0x0a0d0d0a, 1):
                    self.header += block
                    list(_pcapng(self.header))
                elif kind == 6:
                    for ns, link, order, packet in _pcapng(self.header + block):
                        if link != 220:
                            raise ValueError("VirtualBox-Aufnahme erforderlich")
                        self.observe(_virtualbox(0, ns, order, packet))
            return self.offset >= end - 11

    def observe(self, packet):
        req = self.previous
        self.previous = packet
        if not (req and req.event == "S" and packet.event == "C" and packet.status == 0
                and req.kind == packet.kind == 2 and req.endpoint == packet.endpoint == 128
                and (req.irp, req.bus, req.device) == (packet.irp, packet.bus, packet.device)):
            return
        if req.setup not in (STATUS, SERIAL):
            return
        address = (packet.bus, packet.device)
        if self.device != address:
            self.position = self.serial_time = None
            self.device = address
        if req.setup == STATUS and len(packet.payload) == 24:
            self.position = (packet.ns, unpack_from("<iii", packet.payload),
                             unpack_from("<H", packet.payload, 16)[0],
                             bool(packet.payload[21] & 0x40))
        elif req.setup == SERIAL:
            self.serial_time = packet.ns if packet.payload.strip(b"\0 ") == b"5154" else None


class LivePanel(QWidget):
    def __init__(self, win):
        super().__init__(win)
        self.setWindowTitle("XpertLINK · Live-Monitor")
        self.folder = win.root / "XpertLINK-Daten"
        self.travel = win.profile["vm"]["axes"]["travel_mm"]
        self.capture = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.coords = QLabel(objectName="coords")
        self.detail = QLabel(objectName="muted")
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        self.reference = QCheckBox("Maschinenbezug bestätigt")
        self.reference.setToolTip("X-min / Y-max / Z-max für diese Sitzung bestätigen")
        for widget in (self.coords, self.detail, self.status, self.reference):
            layout.addWidget(widget)
        self.clear_values()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.setInterval(250)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        self.reference.setChecked(False)
        super().hideEvent(event)

    def clear_values(self):
        self.coords.setText("X        —\nY        —\nZ        —")
        self.detail.setText("Vorschubfeld — · WTAST-IN —")

    def refresh(self):
        try:
            path = max(self.folder.glob("XP-*.pcapng"), default=None)
            if path is None:
                raise ValueError("Warte auf die XpertLINK-Aufnahme der XP-VM")
            if self.capture is None or self.capture.path != path:
                self.capture = LiveCapture(path)
                self.reference.setChecked(False)
            self.status.setToolTip(path.name)
            caught_up = self.capture.poll()
            now = time_ns()
            sample = self.capture.position
            if not caught_up or not sample or not 0 <= now - sample[0] <= 2_000_000_000:
                self.status.setText("Keine frische Statusantwort · Steuerungszustand unbekannt")
                self.clear_values()
                self.reference.setChecked(False)
                return
            serial = self.capture.serial_time
            identified = serial is not None and 0 <= now - serial <= 2_000_000_000
            x, y, z = sample[1]
            feed, probing = sample[2:]
            values = (x / 133.377792, self.travel[1] - y / 133.333328,
                      self.travel[2] - z / 133.333328)
            self.coords.setText("\n".join(f"{axis}  {value:8.3f} mm".replace(".", ",")
                                           for axis, value in zip("XYZ", values)))
            contact = "gesetzt" if probing else "frei"
            self.detail.setText(f"Vorschubfeld {feed} · WTAST-IN {contact}")
            controller = "SF-C2 5154" if identified else "XpertLINK"
            reference = "Maschinenkoordinaten" if self.reference.isChecked() else "Maschinenbezug unbestätigt"
            self.status.setText(f"{controller} · {reference}")
        except (OSError, ValueError) as error:
            self.status.setText(str(error))
            self.clear_values()
            self.status.setToolTip('')
            self.reference.setChecked(False)
            self.capture = None
