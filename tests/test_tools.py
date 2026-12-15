from pathlib import Path
import os
import numpy as np
import pytest
from holzcnc.cam import mesh,relief,program
from holzcnc.compensation import contact,edge_contact,compensate
from holzcnc.tools import Tool,DEFAULTS,library,from_source
from holzcnc.gcode import parse

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("tool,lift",[
    (DEFAULTS[0],1.5),
    (DEFAULTS[1],3*(np.sqrt(1.25)-1)),
    (DEFAULTS[2],1.5+np.sqrt(1.25)-1),
    (DEFAULTS[3],0),
    (Tool(5,"Breiter V","vee",10,0,150),5*(.5-np.tan(np.pi/12))),
])
def test_inclined_plane(tool,lift):
    xy = np.array([[-40,-40],[40,-40],[0,40]],float)
    for degrees in [0,45,105,180]:
        angle = np.deg2rad(degrees)
        z = xy@np.array([np.cos(angle),np.sin(angle)])*.5
        tri = np.column_stack((xy,z))
        for t in (tri,tri[::-1]):
            assert contact(t[None],tool)[0]==pytest.approx(lift,abs=1e-8)


@pytest.mark.parametrize("tool",DEFAULTS)
def test_vertical_edge(tool):
    a,b = np.array([[1.,0,0]]),np.array([[1.,0,4]])
    assert edge_contact(a,b,tool)[0]==pytest.approx(4-tool.height(1.))
    assert edge_contact(a+10,b+10,tool)[0]==-np.inf


@pytest.mark.parametrize("tool",DEFAULTS)
def test_edges_against_independent_dense_sampling(tool):
    rng = np.random.default_rng(42)
    a = rng.uniform(-1,1,(20,3))
    b = rng.uniform(-6,6,(20,3))
    values = edge_contact(a,b,tool)
    for start,end,value in zip(a,b,values):
        sample = np.linspace(start,end,50001)
        r = np.linalg.norm(sample[:,:2],axis=1)
        valid = r<=tool.radius
        expected = np.max(sample[valid,2]-tool.height(r[valid]))
        assert expected-1e-7<=value<=expected+.0003


def test_subgrid_peak_and_gap():
    # The apex lies between the grid samples. Nearest-neighbour dilation misses it.
    tri = np.array([[[.4,0,0],[.6,0,0],[.5,.1,3]]])
    z = np.array([[0.,0.,-np.inf,0.]])
    out = compensate(tri,z,1.,1.,Tool(8,"Test","flat",1.2))
    assert np.array_equal(out,[[3,3,-np.inf,0]])


def test_pyramid():
    tri = mesh(ROOT/"examples/PYRAMIDE.obj")
    raw = relief(tri,80,5,1,0)[0]
    for tool,expected in zip(DEFAULTS,[.6,3*(np.sqrt(1.04)-1),.6+np.sqrt(1.04)-1,0]):
        stats = {}
        paths = relief(tri,80,5,1,0,tool,stats)[0]
        assert stats["max_lift"]==pytest.approx(expected,abs=1e-7)
        assert np.all(np.asarray(paths)[:,:,2]>=np.asarray(raw)[:,:,2]-1e-9)
        assert np.allclose(np.asarray(paths)[:,:,:2],np.asarray(raw)[:,:,:2])


def test_library_and_program(tmp_path):
    path = tmp_path/"tools.json"
    assert library(path)==list(DEFAULTS)
    t = Tool(23,"Kugel Ø 4","ball",4)
    library(path,[t])
    assert library(path)==[t]
    source = program([[(0,0,0),(1,1,0)]],t,True)
    library(path,DEFAULTS)
    assert from_source(source)==t and parse(source)[0].tool==23
    with pytest.raises(ValueError):
        library(path,[t,t])
    assert library(path)==list(DEFAULTS)


@pytest.mark.parametrize("params",[
    (1,"","flat",4),(0,"Test","ball",1),(1,"Test","bull",4,2),
    (1,"x","vee",5,0,180),(1,"Test","flat",float("nan"))
])
def test_invalid_tool(params):
    with pytest.raises(ValueError):
        Tool(*params)


def test_editor_and_correction(tmp_path):
    os.environ["QT_QPA_PLATFORM"]="offscreen"
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.tool_editor import ToolEditor
    from holzcnc.import_dialog import ImportDialog
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    win.tools = list(DEFAULTS)
    win.tool_path = tmp_path/"tools.json"
    editor = ToolEditor(win)
    editor.copy()
    editor.number.setValue(1)
    assert not editor.save.isEnabled()
    editor.number.setValue(9)
    editor.name.setText("Testfräser")
    editor.commit()
    assert library(win.tool_path)[-1].name=="Testfräser"
    path = ROOT/"examples/PYRAMIDE.obj"
    d = ImportDialog(win,path,True)
    assert d.correct.isChecked() and "3D-Radiuskorrektur" in d.source
    win.load_source(path,d.source,True)
    assert win.view.cutter == DEFAULTS[1]
    assert d.tabs.isTabEnabled(2)
    assert d.lift.delta.shape==(51,81)
    assert "3D-Radiuskorrektur" in win.job_description
    saved = tmp_path/"reload.nc"
    saved.write_text(win.generated,encoding="utf8")
    before = win.sim.moves
    win.tools = [Tool(2,"Geändert","flat",18)]
    win.load(saved)
    assert win.view.cutter==DEFAULTS[1]
    assert win.sim.moves==before
    d.correct.setChecked(False)
    assert d.source is None and not d.tabs.isTabEnabled(2)
    d.calculate()
    assert "ohne Korrektur" in d.source
    assert saved.read_text(encoding='utf8')!=d.source
    d.close()
    win.close()
