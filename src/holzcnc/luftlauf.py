"""Wiedergabe der beim Luftlauf aufgezeichneten Controllerpositionen."""
from bisect import bisect_right
from struct import unpack_from
from time import monotonic

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QSlider, QVBoxLayout, QWidget)

from .usb_capture import read_capture


class Bahn(QWidget):
    def __init__(self, samples, travel):
        super().__init__()
        self.samples = samples
        self.travel = travel
        self.index = 0
        self.setMinimumSize(500, 300)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        margin = 35
        available = self.rect().adjusted(margin, margin, -margin, -margin)
        scale = min(available.width() / self.travel[0], available.height() / self.travel[1])
        width, height = self.travel[0] * scale, self.travel[1] * scale
        left = (self.width() - width) / 2
        top = (self.height() - height) / 2
        area = QRectF(left, top, width, height)

        painter.fillRect(self.rect(), QColor("#fff2f2"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor("#c14a4a"), Qt.BDiagPattern))
        painter.drawRect(self.rect())
        painter.fillRect(area, QColor("#f8faf9"))
        painter.setPen(QPen(QColor("#b43333"), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(area)

        def point(sample):
            return QPointF(left + sample[1] * scale,
                           top + (self.travel[1] - sample[2]) * scale)

        painter.save()
        painter.setClipRect(area)
        painter.setPen(QPen(QColor("#25988e"), 1.5))
        painter.drawPolyline(QPolygonF([point(s) for s in self.samples[:self.index + 1]]))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#dc6d36"))
        painter.drawEllipse(point(self.samples[self.index]), 5, 5)
        painter.restore()
        painter.setPen(QColor("#303c40"))
        painter.drawText(QRectF(left, top + height + 5, width, 22),
                         Qt.AlignCenter, f"X  0 ? {self.travel[0]} mm")
        painter.save()
        painter.translate(left - 8, top + height / 2)
        painter.rotate(-90)
        painter.drawText(QRectF(-height / 2, -22, height, 20),
                         Qt.AlignCenter, f"Y  0 ? {self.travel[1]} mm")
        painter.restore()



class LuftlaufDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.setWindowTitle("L07 · Luftlauf-Wiedergabe")
        self.resize(900, 650)
        self.travel = win.profile["vm"]["axes"]["travel_mm"]
        path = win.root / "XpertLINK-Daten" / "L07-Luftlauf-Ausschnitt.pcapng"
        packets = read_capture(path)
        self.samples = []
        for p in packets:
            if p.device == 2 and p.endpoint == 128 and p.event == "C" and p.status == 0 and len(p.payload) == 24:
                x, y, z = unpack_from("<III", p.payload)
                feed = unpack_from("<H", p.payload, 16)[0]
                self.samples.append((p.ns / 1e9, x / 133.377792,
                                     self.travel[1] - y / 133.333328,
                                     self.travel[2] - z / 133.333328, feed))
        if not self.samples:
            raise ValueError("Keine passenden Statusantworten im Mitschnitt.")
        start = self.samples[0][0]
        self.samples = [(t-start, x, y, z, f) for t, x, y, z, f in self.samples]
        self.times = [s[0] for s in self.samples]
        self.started = None
        self.origin = 0.0
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Aufgezeichnete Controllerposition · USB-Mitschnitt mit möglichen Lücken"))
        self.canvas = Bahn(self.samples, self.travel)
        layout.addWidget(self.canvas, 1)
        self.info = QLabel()
        layout.addWidget(self.info)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, len(self.samples)-1)
        self.slider.valueChanged.connect(self.update_position)
        layout.addWidget(self.slider)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.play = QPushButton("Start")
        self.play.clicked.connect(self.toggle)
        bar.addWidget(self.play)
        bar.addWidget(QLabel("Geschwindigkeit"))
        self.speed = QComboBox()
        self.speed.addItems(["1×", "5×", "20×", "60×"])
        self.speed.currentIndexChanged.connect(self.speed_changed)
        bar.addWidget(self.speed)
        bar.addStretch()
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.tick)
        self.update_position(0)

    def update_position(self, index):
        self.canvas.index = index
        self.canvas.update()
        t, x, y, z, feed = self.samples[index]
        self.info.setText(f"{t/60:.2f} min  ·  X {x:.3f}  Y {y:.3f}  Z {z:.3f} mm"
                          f"  ·  Vorschubfeld {feed}  ·  Verfahrweg {self.travel[0]} × {self.travel[1]} × {self.travel[2]} mm")
        if self.started is not None:
            self.origin = t
            self.started = monotonic()

    def toggle(self):
        if self.started is None:
            if self.slider.value() == self.slider.maximum():
                self.slider.setValue(0)
            self.origin = self.samples[self.slider.value()][0]
            self.started = monotonic()
            self.timer.start()
            self.play.setText("Pause")
        else:
            self.started = None
            self.timer.stop()
            self.play.setText("Start")

    def speed_changed(self):
        if self.started is not None:
            self.origin = self.samples[self.slider.value()][0]
            self.started = monotonic()

    def tick(self):
        speed = (1, 5, 20, 60)[self.speed.currentIndex()]
        target = self.origin + (monotonic() - self.started) * speed
        index = min(bisect_right(self.times, target)-1, len(self.samples)-1)
        self.slider.blockSignals(True)
        self.slider.setValue(index)
        self.slider.blockSignals(False)
        self.canvas.index = index
        self.canvas.update()
        t, x, y, z, feed = self.samples[index]
        self.info.setText(f"{t/60:.2f} min  ·  X {x:.3f}  Y {y:.3f}  Z {z:.3f} mm"
                          f"  ·  Vorschubfeld {feed}  ·  Verfahrweg {self.travel[0]} × {self.travel[1]} × {self.travel[2]} mm")
        if index == len(self.samples)-1:
            self.toggle()
