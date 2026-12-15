import os
from pathlib import Path
import numpy as np
import pytest
from holzcnc.cam import mesh, relief, read_image, picture, program
from holzcnc.gcode import parse

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT/"examples/KREISE.png"
MODEL = ROOT/"examples/PYRAMIDE.obj"


def test_contours():
    paths,h,_ = picture(read_image(IMAGE),80,1,128,False,1,False)
    assert h == 48 and len(paths)==6
    assert all(p[0]==p[-1] for p in paths)
    moves = parse(program(paths))
    assert min(m.end[2] for m in moves)==-1
    assert all(m.end[2]==5 for m in moves if m.rapid)


@pytest.mark.parametrize("invert", [True,False])
def test_mask(invert):
    gray = np.array([[0,255,255],[255,0,0]],np.uint8)
    alpha = np.array([[255,255,0],[255,255,0]],np.uint8)
    paths,h,_ = picture((gray,alpha),3,2,100,invert,1,True)
    assert len(paths)==2 and h==2
    assert paths[0][0] == (0 if invert else 1,.5,-2)
    assert paths[1][0] == (2 if invert else 1,1.5,-2)


def test_empty():
    with pytest.raises(ValueError):
        program([])


@pytest.mark.parametrize("axis",[0,1,2])
def test_relief(axis):
    paths,height,_ = relief(mesh(MODEL),80,5,1,axis)
    assert paths and parse(program(paths))
    if axis==0:
        assert height==50 and len(paths)==51
        assert paths[25][40]==pytest.approx((40,25,0))
        assert paths[0][0]==pytest.approx((0,0,-5))


def test_stl(tmp_path):
    import trimesh
    path = tmp_path/"würfel.stl"
    trimesh.creation.box().export(path)
    paths,h,_ = relief(mesh(path),10,2,1,0)
    assert h==10 and len(paths)==11
    assert all(pt[2]==0 for path in paths for pt in path)


def test_bad_files(tmp_path):
    path = tmp_path/"kaputt.stl"
    path.write_bytes(b"abc")
    with pytest.raises(ValueError):
        mesh(path)
    with pytest.raises(ValueError):
        read_image(path)
    with pytest.raises(ValueError):
        relief(mesh(MODEL),100,1,.01,0)


def test_dialog(tmp_path,monkeypatch):
    os.environ["QT_QPA_PLATFORM"]="offscreen"
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.import_dialog import ImportDialog
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    for path, model in [(IMAGE,False),(MODEL,True)]:
        dialog = ImportDialog(win,path,model)
        assert dialog.apply.isEnabled() and dialog.source
        assert not dialog.grab().isNull()
        dialog.mode.setCurrentIndex(1)
        assert not dialog.apply.isEnabled() and dialog.source is None
        dialog.calculate()
        win.load_source(path,dialog.source,generated=True)
        from PySide6.QtWidgets import QFileDialog
        out = tmp_path/"test.nc"
        monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *args:(str(out),""))
        win.save_simulation()
        moves = win.sim.moves
        win.load(out)
        assert not win.save_action.isEnabled()
        assert win.sim.moves == moves
        win.seek(win.total)
        assert win.sim.get_status()=="Fertig"
        dialog.close()
    win.close()
