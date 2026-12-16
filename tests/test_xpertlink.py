import hashlib
import json
from pathlib import Path
from struct import pack

import pytest

from holzcnc.usb_capture import read_capture
from holzcnc.xpertlink import Recording, archive, compare


def packet(data=b"abc", complete=False, device=5, control=False):
    return (pack("<HQIHBHHBBI", 27+control, 42, 0, 9, complete, 1, device, 0x81,
                 2 if control else 3, len(data)) + (b"\x03" if control else b"") + data)


def classic(*packets):
    return pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 249) + b"".join(
        pack("<IIII", 1, i, len(p), len(p)) + p for i, p in enumerate(packets))


def block(kind, data):
    data += bytes(-len(data) % 4)
    return pack("<II", kind, len(data)+12) + data + pack("<I", len(data)+12)


def modern(*packets):
    header = block(0x0a0d0d0a, pack("<IHHq", 0x1a2b3c4d, 1, 0, -1))
    interface = block(1, pack("<HHIHHB3xI", 249, 0, 65535, 9, 1, 9, 0))
    return header + interface + b"".join(
        block(6, pack("<IIIII", 0, 0, 10**9+i*1000, len(p), len(p))+p)
        for i, p in enumerate(packets))


def test_usb_comparison(tmp_path):
    a, b = tmp_path/"a.pcap", tmp_path/"b.pcapng"
    packets = [packet(b""), packet(device=9), packet(complete=True, control=True)]
    a.write_bytes(classic(*packets))
    b.write_bytes(modern(*packets))
    base, trial = Recording.load(a, 1, 5), Recording.load(b, 1, 5)
    assert base.events() == trial.events()
    start, end = trial.events()
    assert start.status is None and end.status == 0 and end.stage == 3
    assert end.frame == 3 and end.ns - start.ns == 2000 and end.payload == b"abc"
    assert "Paketfolge identisch" in compare(base, trial)
    b.write_bytes(modern(*reversed(packets)))
    changed = Recording.load(b, 1, 5)
    assert "Paketfolge verschieden" in compare(base, changed)
    assert "0 Unterschiede" in compare(base, changed)
    with pytest.raises(ValueError):
        Recording.load(a, 1, 42)
    export = tmp_path/"driver.bin"
    export.write_bytes(b"\x00\xff")
    case = archive(tmp_path, "Lesen", "Test", [("Treiber", export)],
                   {"A": base, "B": changed}, {})
    manifest = json.loads((case/"Versuch.json").read_text(encoding="utf8"))
    assert (case/"Vergleich.txt").exists()
    events = [json.loads(row) for row in (case/"A.jsonl").read_text(encoding="utf8").splitlines()]
    assert events[1]["request_frame"] == 1 and events[1]["usb_elapsed_ns"] == 2000
    entry = manifest["files"][-1]
    assert (case/entry["file"]).read_bytes() == export.read_bytes()
    assert entry["sha256"] == hashlib.sha256(export.read_bytes()).hexdigest()


@pytest.mark.parametrize("data", [classic(packet())[:-1], modern(packet())[:-1],
                                  classic(packet()[:-2]), b"invalid", classic()])
def test_incomplete_capture(tmp_path, data):
    file = tmp_path/"broken.pcap"
    file.write_bytes(data)
    with pytest.raises(ValueError):
        read_capture(file)


def test_dialog(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog
    from holzcnc.gui import Window
    from holzcnc.xpert_dialog import XpertDialog
    app = QApplication.instance() or QApplication([])
    win = Window(Path(__file__).resolve().parents[1])
    dialog = XpertDialog(win)
    file = tmp_path/"capture.pcapng"
    file.write_bytes(modern(packet(), packet(b"test", True)))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(file), ""))
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a: (a[3][0], True))
    monkeypatch.setattr(QInputDialog, "getText", lambda *a: ("", True))
    dialog.load("A")
    dialog.load("B")
    dialog.index.stepBy(1)
    assert "74 65 73 74" in dialog.packet.toPlainText()
    assert "identisch" in dialog.report.toPlainText()
    dialog.clear("B")
    assert not dialog.packet.toPlainText()
    dialog.close()
    win.close()


def test_vbox(tmp_path):
    file = tmp_path/"virtualbox.pcapng"
    def usbmon(event, data):
        return pack("<QcBBBHbb12xiII24x", 5, event, 3, 129, 4, 0, 45, 0, 0, 16, len(data)) + data
    a, b = usbmon(b"S", b""), usbmon(b"C", b"xyz")
    file.write_bytes(block(0x0a0d0d0a, pack("<IHHq", 0x1a2b3c4d, 1, 0, -1)) +
                     block(1, pack("<HHI", 220, 0, 0xffffffff)) +
                     block(6, pack("<IIIII", 0, 0, 1000, len(a), 80)+a) +
                     block(6, pack("<IIIII", 0, 0, 4000, len(b), len(b))+b))
    assert Recording.load(file, 0, 4, 0, 3).events()[0].event == "S"
    end, = Recording.load(file, 0, 4, 3, 4).events()
    assert end.payload == b"xyz" and end.status == 0
