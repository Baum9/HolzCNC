from pathlib import Path
import os
import pytest
from holzcnc.jobs import assemble,Job,restore,serialize,generate,contours,ramp
from holzcnc.tools import DEFAULTS,Tool
from holzcnc.gcode import parse
from holzcnc.drivers import SimulatorDriver

ROOT = Path(__file__).resolve().parents[1]
CONFIG = dict(x=1,y=5,z=-1,feed=640,plunge=100,rpm=11500,clearance=6,entry=0,length=2,mode=0)
LINE = [(0,0,-3),(10,0,-3)]


def job(tool=DEFAULTS[0],**options):
    config = {**CONFIG,**options}
    return Job("Test","image","",generate([LINE],tool,False,config),config)


def test_job_values():
    moves = parse(assemble([job()]))
    plunge,cut = [m for m in moves if not m.rapid]
    assert plunge.end==(1,5,-4) and plunge.feed==100
    assert cut.end==(11,5,-4) and cut.feed==640
    assert cut.rpm==11500 and cut.tool==1
    assert moves[-1].end[2]==6


def test_stops_even_when_skipping_frames():
    pause = Job("Prüfen","stop")
    jobs = [pause,job(),pause,pause,Job("Warten","wait",seconds=3),job(DEFAULTS[1],x=20),pause]
    sim = SimulatorDriver(parse(assemble(jobs)))
    sim.connect()
    for x in (0,11,11,30):
        sim.toggle()
        sim.advance(10000)
        assert sim.stopped and not sim.running and sim.position[0]==x
    sim.toggle()
    assert sim.get_status()=="Fertig"
    sim.reset()
    assert not sim.stopped
    sim.seek(sim.total)
    assert sim.get_status()=="Fertig"


def test_delay():
    sim = SimulatorDriver(parse(assemble([Job("Warten","wait",seconds=3),job()])))
    sim.connect()
    sim.toggle()
    sim.advance(2.5)
    assert sim.running and sim.position==(0,0,0)
    sim.advance(.6)
    assert sim.position[2]>0


def test_plan_round_trip():
    original = [job(),Job("Prüfen","stop"),job(DEFAULTS[2],x=15)]
    assert restore(serialize(original))==original
    assert assemble(original).splitlines().count("M30")==1
    with pytest.raises(ValueError):
        assemble([job(),job(Tool(1,"Anderer","ball",3))])
    with pytest.raises(ValueError):
        assemble([])


def test_nc_jobs_independent():
    nc = Job("Zoll","nc",source="G20 G91 G1 X1 F2 S9000 M3\nM30")
    moves = parse(assemble([job(),nc,nc,job(x=40)]))
    cuts = [m for m in moves if m.feed==50.8]
    assert len(cuts)==2
    for m in cuts:
        assert m.end==(25.4,0,0) and m.rpm==9000
    assert moves[-1].end==(50,5,6)


def test_contour_offset_and_direction():
    path = [(0,0,-1),(10,0,-1),(10,10,-1),(0,10,-1),(0,0,-1)]
    for side,minimum in enumerate((0,1,-1)):
        for direction in (1,2):
            ring = contours([path],1,side,direction)[0]
            assert min(x for x,y,z in ring)==minimum
            area = sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]))
            assert (area>0)==(direction==2)
    with pytest.raises(ValueError):
        contours([path],6,1,1)


def test_entry():
    assert ramp(LINE,2)==[(0,0,0),(2,0,-3),(0,0,-3)]
    moves = parse(job(entry=1).source)
    assert any(m.end==(3,5,-4) and m.feed==100 for m in moves)
    moves = parse(job(entry=2,length=1).source)
    assert sum(m.dwell for m in moves)==2
    assert moves[-2].end==(11,5,-4)


def test_plan_ui(tmp_path,monkeypatch):
    os.environ["QT_QPA_PLATFORM"]="offscreen"
    from PySide6.QtWidgets import QApplication,QFileDialog
    from holzcnc.gui import Window
    from holzcnc.planner import Planner,ImportDialog
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    planner = Planner(win)
    d = ImportDialog(planner,ROOT/"examples/KREISE.png",False)
    d.parameters["x"].setValue(12)
    assert not d.apply.isEnabled()
    d.calculate()
    first = d.job()
    assert ImportDialog(planner,Path(first.path),False,first).job()==first
    planner.append(first)
    planner.append(Job("Kontrolle","stop"))
    planner.copy()
    planner.shift(-1)
    planner.remove()
    assert len(planner.jobs)==2
    saved = tmp_path/"jobs.holzcnc"
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *args:(str(saved),""))
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *args:(str(saved),""))
    planner.save_plan()
    planner.clear_plan()
    planner.open_plan()
    migrated = planner.jobs[0]
    assert migrated.source == first.source and migrated.kind == 'element'
    assert planner.nodes[0]['offset'] == [12, 0, 0]
    assert migrated.element_id == planner.nodes[0]['id']
    planner.apply()
    win.organizer.nodes = planner.nodes
    win.apply_plan(planner.jobs,planner.source)
    win.toggle()
    win.sim.advance(1000)
    win.refresh()
    assert win.play.text()=="Weiter" and "Kontrolle" in win.current_job.text()
    win.toggle()
    assert win.sim.get_status()=="Fertig"
    win.close()

def test_example():
    jobs = restore((ROOT/"examples/Beispiel.holzcnc").read_text(encoding="utf8"))
    sim = SimulatorDriver(parse(assemble(jobs)))
    sim.connect()
    sim.toggle()
    sim.advance(1e6)
    assert sim.get_status()=="Programmstopp"
    assert sim.position[0]<90
    sim.toggle()
    sim.advance(1e6)
    assert sim.get_status()=="Fertig"
    assert sim.position[0]>=95


def test_stepover():
    from holzcnc.cam import mesh,relief
    tri = mesh(ROOT/"examples/PYRAMIDE.obj")
    paths,h,_ = relief(tri,80,5,1,0,stepover=2)
    assert len(paths)==26 and len(paths[0])==81


def test_shared_clearance():
    moves = parse(assemble([job(z=10),job(z=-3)]))
    assert all(m.end[2]==16 for m in moves if m.rapid)
