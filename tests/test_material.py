import os
from math import pi
from pathlib import Path
import numpy as np
import pytest
from holzcnc.material import Stock,Removal
from holzcnc.tools import DEFAULTS
from holzcnc.drivers import SimulatorDriver
from holzcnc.gcode import parse

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {t.number:t for t in DEFAULTS}


def simulate(source,stock=Stock(-5,-5,20,10,resolution=200)):
    sim = SimulatorDriver(parse(source))
    sim.connect()
    rem = Removal(stock,TOOLS,DEFAULTS[0])
    sim.seek(sim.total)
    rem.sync(sim)
    return sim,rem


def test_volume_and_recuts():
    _,rem = simulate("G1 Z-2 F60\nX10\nX0")
    assert rem.volume==pytest.approx(2*(pi*9+60),rel=.005)
    assert rem.depth.max()==2


@pytest.mark.parametrize("tool",DEFAULTS)
def test_shape(tool):
    _,rem = simulate(f"T{tool.number} M6\nG1 Z-4 F60",Stock(-6,-6,12,12,resolution=121))
    for j in (60,70,88,100,115):
        distance = abs(rem.x[j])
        expected = max(0,4-tool.height(distance)) if distance<=tool.radius else 0
        assert rem.depth[60,j]==pytest.approx(expected,abs=1e-6)


def test_no_cut():
    _,rem = simulate("G0 Z-5\nG4 P1\nG0 Z1\nG1 X10 F60\nZ0")
    assert rem.volume==0


def test_boundaries():
    _,rem = simulate("G1 Z-10 F60\nX10",Stock(3,-1,4,2,3,top=1))
    assert rem.volume==pytest.approx(24)
    _,rem = simulate("G1 Z-10 F60",Stock(10,10,5,5))
    assert rem.volume==0


def test_tool_change_and_fallback():
    _,rem = simulate("T99 M6\nG1 Z-2 F60\nG0 Z2\nX10\nT2 M6\nG1 Z-2")
    assert rem.depth[50,70]==2
    assert 0<rem.depth[50,170]<2


@pytest.mark.parametrize("tool",DEFAULTS)
def test_ramp_and_scrub(tool):
    sim,rem = simulate(f"T{tool.number} M6\nG1 X10 Z-4 F60")
    final = rem.depth.copy()
    # Independent reference at one point along the sloping segment.
    t = np.linspace(0,1,100001)
    d = np.hypot(rem.x[100]-10*t,rem.y[50])
    expected = np.max(np.where(d<=tool.radius,4*t-tool.height(d),0))
    assert final[50,100]==pytest.approx(expected,abs=.0001)
    sim.seek(sim.total*.32)
    rem.sync(sim)
    earlier = rem.depth.copy()
    for fraction in (.9,.1,.32):
        sim.seek(sim.total*fraction)
        rem.sync(sim)
    assert np.array_equal(rem.depth,earlier)
    sim.seek(sim.total)
    rem.sync(sim)
    assert np.array_equal(rem.depth,final)
    sim.reset()
    rem.sync(sim)
    assert rem.volume==0


def test_checkpoint_and_manual():
    sim,rem = simulate((ROOT/"examples/ABTRAG.NC").read_text())
    final = rem.depth.copy()
    assert rem.snapshots
    sim.reset()
    sim.jog("Z",-1)
    rem.sync(sim)
    assert rem.volume==0
    sim.reset()
    sim.seek(sim.total)
    rem.sync(sim)
    assert np.array_equal(rem.depth,final)


def test_window_material():
    os.environ["QT_QPA_PLATFORM"]="offscreen"
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.stock_dialog import StockDialog
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    win.load(ROOT / "examples/ABTRAG.NC")
    win.show_material_removal()
    setup = StockDialog(win)
    setup.on_rails.setChecked(False)
    setup.auto()
    assert setup.stock() == win.view.removal.stock

    setup.on_rails.setChecked(True)
    stock = setup.stock()
    absolute_top = win.organizer.envelope.machine_coordinates((stock.x, stock.y, stock.top))[2]
    assert absolute_top == win.support_rail_z + stock.thickness
    win.finish_stock.click()
    assert win.view.removal.volume>0
    for name in ("ISO","XY","XZ","YZ"):
        win.planes.setCurrentText(name)
        assert not win.grab().isNull()
    win.reset()
    assert win.view.removal.volume==0
    win.mode.setCurrentIndex(0)
    win.seek(win.total/2)
    win.mode.setCurrentIndex(1)
    assert win.view.removal.volume>0
    win.close()

def test_corrected_relief():
    from holzcnc.cam import mesh,relief,program
    ball = DEFAULTS[1]
    paths,_,_ = relief(mesh(ROOT/"examples/PYRAMIDE.obj"),80,5,1,0,ball)
    sim,rem = simulate(program(paths,ball,True),Stock(-5,-5,90,60,resolution=181))
    assert 4.8<rem.depth.max()<=5
    assert rem.depth[rem.depth.shape[0]//2,rem.depth.shape[1]//2]<.1
    assert 15000<rem.volume<18000
