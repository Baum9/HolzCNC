import os
from pathlib import Path
import pytest
from holzcnc.gcode import parse
from holzcnc.drivers import SimulatorDriver

ROOT = Path(__file__).resolve().parents[1]


def test_demo():
    sim = SimulatorDriver(parse((ROOT/"examples/DEMO_80x50.NC").read_text()))
    assert [m.end for m in sim.moves[2:6]] == [(80,0,0),(80,50,0),(0,50,0),(0,0,0)]
    sim.connect()
    sim.toggle()
    sim.advance(5.32)
    assert sim.position == pytest.approx((40,0,0))
    sim.toggle()
    sim.advance(100)
    assert sim.position == pytest.approx((40,0,0))
    sim.toggle()
    sim.advance(100)
    assert sim.position == (0,0,6)
    assert sim.get_status() == "Fertig"


def test_modes():
    assert parse("G20G91G0X1\nX1\nG21G90Y2")[-1].end == (50.8,2,0)


@pytest.mark.parametrize("word", ["G99", "M99", "X1X2", "G1X3", "G90G91"])
def test_error(word):
    with pytest.raises(ValueError, match="Zeile 2"):
        parse("G0X1\n"+word)


def test_window(tmp_path):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    win.show()
    app.processEvents()
    assert win.sim.moves == [] and not win.play.isEnabled()
    win.load(ROOT / "examples/DEMO_80x50.NC")
    win.play.click()
    assert win.timer.isActive()
    for plane in ("ISO","XY","XZ","YZ"):
        win.change_plane(plane)
        assert not win.grab().isNull()
    win.reset()
    assert win.progress.value() == 0
    legacy = tmp_path/"alt.nc"
    legacy.write_bytes("(Fräsen; Test) G0 X5".encode("cp1252"))
    win.load(legacy)
    assert win.sim.moves[-1].end == (5,0,0)
    previous = win.sim
    legacy.write_text("G99")
    with pytest.raises(ValueError):
        win.load(legacy)
    assert win.sim is previous and previous.connected
    win.load(ROOT/"examples/BOGEN.NC")
    assert not previous.connected
    win.buttons["X",1].click()
    assert win.sim.position == (1,0,0)
    assert not win.play.isEnabled()
    win.reset()
    win.play.click()
    assert not win.pad.isEnabled()
    win.sim.advance(1000)
    win.refresh()
    assert win.progress.value() == 100
    win.timeline.setValue(5000)
    assert win.sim.elapsed == pytest.approx(win.total/2)
    assert not win.sim.running
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt, QPoint
    win.lines.scrollToTop()
    app.processEvents()
    point = win.lines.visualItemRect(win.lines.item(0)).center()
    QTest.mouseClick(win.lines.viewport(),Qt.LeftButton,pos=point)
    QTest.mouseDClick(win.lines.viewport(),Qt.LeftButton,pos=point)
    assert win.sim.elapsed == 0
    QTest.mousePress(win.view,Qt.LeftButton,pos=QPoint(100,100))
    QTest.mouseMove(win.view,QPoint(160,150))
    QTest.mouseRelease(win.view,Qt.LeftButton,pos=QPoint(160,150))
    assert win.view.plane == "Frei"
    assert not win.grab().isNull()
    win.close()


@pytest.mark.parametrize("mode,sign", [(2,1),(3,-1)])
def test_semicircle(mode,sign):
    moves = parse(f"G{mode} X20 I10 F600")
    assert moves[-1].end == (20,0,0)
    assert max(sign*m.end[1] for m in moves) == pytest.approx(10, abs=.02)
    assert sum(m.seconds for m in moves) == pytest.approx(3.14159,abs=.002)


def test_full_circle():
    moves = parse("G3 I10 Z2 F600")
    assert moves[-1].end == (0,0,2)
    assert len(moves) >= 90


@pytest.mark.parametrize("line", ["G2 X12 I4", "G3 X12", "G1 X12 J5"])
def test_bad_arc(line):
    with pytest.raises(ValueError,match="Zeile 1"):
        parse(line+" F600")


def test_jog():
    sim = SimulatorDriver(parse("G0X2"))
    sim.connect()
    sim.jog("Z",-.1)
    sim.toggle()
    assert not sim.running
    sim.reset()
    sim.toggle()
    with pytest.raises(RuntimeError):
        sim.jog("X",1)

def test_process_state():
    moves = parse("T2 M6 S8000 M3\nG4 P2\nG1 X5 F60\nM5\nY1")
    assert moves[0].dwell and moves[0].seconds == 2
    assert moves[1].tool == 2 and moves[1].rpm == 8000 and moves[1].feed == 60
    assert moves[-1].rpm == 0
    sim = SimulatorDriver(moves)
    sim.connect()
    sim.toggle()
    sim.advance(1)
    assert sim.position == (0,0,0)
    sim.advance(2)
    assert sim.position == (1,0,0)


@pytest.mark.parametrize("line", ["M6", "T1.2", "M3M5", "G4", "G4 P-1", "S-5"])
def test_bad_process(line):
    with pytest.raises(ValueError,match="Zeile 2"):
        parse("G0 X2\n"+line)


def test_seek():
    sim = SimulatorDriver(parse("G1 X10 F60\nY20"))
    sim.connect()
    sim.toggle()
    sim.seek(15)
    assert not sim.running and sim.position == (10,5,0)
    sim.seek(10)
    assert sim.index == 1 and sim.local == 0
    sim.seek(99)
    assert sim.get_status() == "Fertig"
    sim.seek(-1)
    assert sim.get_status() == "Bereit"


def test_report():
    from holzcnc.report import program_report
    result = program_report(parse("G0X5\nG1X10F600"), {"limits":{"X":[0,8],"Y":[-1,1]}})
    assert "außerhalb ab Zeile 2" in result
    assert "innerhalb der Profilgrenzen" in result
    assert "Grenzen unbekannt" in result
    assert "Vorschubweg   5.00 mm" in result


def test_comment_does_not_concatenate_numbers():
    with pytest.raises(ValueError):
        parse("G0 X1(comment)2")
    assert parse("G0 (note; note) X2 ; stop")[0].end == (2,0,0)
