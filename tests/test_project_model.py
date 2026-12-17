from holzcnc.machine_model import MachineEnvelope
from holzcnc.project import line_job, job_state, dump_project, load_project
from holzcnc.tools import DEFAULTS
from holzcnc.jobs import assemble


def test_element_job_roundtrip_and_changes():
    n={'id':'one','kind':'line','name':'Kante','offset':[10.,20.,0.],'points':[[0,0,0],[12,0,0]]}
    j=line_job(n,DEFAULTS[0],depth=2)
    assert job_state(j,[n])=='ready'
    assert 'X22.0000 Y20.0000 Z-2.0000' in assemble([j])
    elements,jobs=load_project(dump_project([n],[j]))
    assert job_state(jobs[0],elements)=='ready'
    elements[0]['offset'][0]+=1
    assert job_state(jobs[0],elements)=='stale'
    assert job_state(jobs[0],[])=='missing'


def test_machine_envelope_is_not_verified():
    envelope=MachineEnvelope.from_profile({'vm':{'axes':{'travel_mm':[510,308,70]}}})
    assert envelope.travel==(510,308,70) and not envelope.verified

def test_geometry_change_disables_stale_simulation():
    from pathlib import Path
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    app=QApplication.instance() or QApplication([])
    win=Window(Path(__file__).resolve().parents[1])
    line={'id':'one','kind':'line','name':'Kante','offset':[0.,0.,0.],'points':[[0,0,0],[12,0,0]]}
    win.organizer.nodes=[line]
    job=line_job(line,DEFAULTS[0])
    win.apply_plan([job],assemble([job]))
    assert win.save_action.isEnabled()
    line['offset'][0]=5
    win.organizer.changed.emit()
    assert not win.save_action.isEnabled() and not win.play.isEnabled()
    win.navigation.button(3).click(); win.show(); app.processEvents()
    assert win.organizer.canvas.grab().width()>0
    win.close()

def test_changed_reference_updates_cut_height_and_job_browser():
    from pathlib import Path
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window

    app = QApplication.instance() or QApplication([])
    win = Window(Path(__file__).resolve().parents[1])
    node = dict(id='one', kind='line', name='Kante', offset=[0., 0., 0.],
                points=[[0., 0., 0.], [12., 0., 0.]])
    win.organizer.nodes = [node]
    win.organizer.refresh()
    job = line_job(node, DEFAULTS[0], depth=2)
    win.apply_plan([job], assemble([job]))
    node['offset'][2] = 7
    win.organizer.changed.emit()
    assert win.rebuild_timer.isActive()
    win.rebuild_timer.stop()
    win.rebuild_timer.timeout.emit()
    assert win.jobs[0].parameters == job.parameters
    assert win.program_jobs.topLevelItem(0).text(1) == 'Berechnet'
    assert win.program_jobs.topLevelItem(0).child(0).text(0) == 'Kante'
    assert (12., 0., 5.) in [move.end for move in win.sim.moves if not move.rapid]
    assert win.save_action.isEnabled() and win.play.isEnabled()
    win.close()


def test_project_stock_tracks_element_and_survives_reload():
    from pathlib import Path
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.material import Stock

    app = QApplication.instance() or QApplication([])
    root = Path(__file__).resolve().parents[1]
    win = Window(root)
    stock = Stock(14, 25, 100, 55, 18, 3, 192)
    win.organizer.set_stock(stock)
    assert win.view.removal.stock == stock

    stock_row = win.organizer.tree.currentItem()
    absolute_top = win.organizer.envelope.machine_coordinates((stock.x, stock.y, 5))[2]
    stock_row.setText(3, str(absolute_top))
    moved = Stock(14, 25, 100, 55, 18, 5, 192)
    assert win.view.removal.stock == moved

    nodes, jobs = load_project(dump_project(win.organizer.nodes, win.jobs))
    assert jobs == []
    win.organizer.nodes = nodes
    win.organizer.refresh()
    win.load(root / 'examples/DEMO_80x50.NC')
    assert win.view.removal.stock == moved

    win.navigation.button(3).click()
    win.show()
    app.processEvents()
    assert win.organizer.canvas.grab().width() > 0
    win.organizer.nodes.clear()
    win.organizer.refresh()
    win.organizer.changed.emit()
    assert win.view.removal.stock != moved
    win.close()

def test_referenced_images_and_models_recompute_from_embedded_geometry():
    from pathlib import Path
    from holzcnc.element_geometry import import_element
    from holzcnc.project import element_job
    from holzcnc.gcode import parse

    root = Path(__file__).resolve().parents[1] / 'examples'
    first = import_element(root / 'KREISE.png', False, 60)
    second = import_element(root / 'KREISE.png', False, 40)
    second['offset'] = [100., 0., 0.]
    settings = {'x': 0., 'y': 0., 'z': 0., 'depth': 1., 'feed': 450., 'plunge': 150.,
                'rpm': 10000, 'clearance': 5., 'entry': 0, 'length': 1., 'mode': 0,
                'width': 60., 'spacing': 2.}
    job = element_job([first, second], DEFAULTS[0], settings, 'Bilder')
    assert max(move.end[0] for move in parse(assemble([job]))) > 100
    nodes, jobs = load_project(dump_project([first, second], [job]))
    nodes[1]['offset'][0] += 20
    assert job_state(jobs[0], nodes) == 'stale'
    rebuilt = element_job(nodes, DEFAULTS[0], settings, jobs[0].name)
    assert job_state(rebuilt, nodes) == 'ready'
    assert max(move.end[0] for move in parse(assemble([rebuilt]))) > 120

    model = import_element(root / 'PYRAMIDE.obj', True)
    relief = element_job([model], DEFAULTS[1], settings, 'Relief')
    assert min(move.end[2] for move in parse(assemble([relief]))) < 0


def test_surface_and_project_machine_limits():
    from holzcnc.element_geometry import closed_surface
    from holzcnc.gcode import parse
    from holzcnc.project import element_job

    corners = [[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0]]
    lines = [{'kind': 'line', 'offset': [5, 6, 2], 'points': [a, b]}
             for a, b in zip(corners, corners[1:] + corners[:1])]
    surface = closed_surface([lines[2], lines[0], lines[3], lines[1]])
    assert surface['offset'][2] == 2
    settings = dict(x=0, y=0, z=0, depth=1, feed=450, plunge=150, rpm=10000,
                    clearance=5, entry=0, length=1, mode=0)
    moves = parse(assemble([element_job([surface], DEFAULTS[0], settings, 'Kontur')]))
    assert MachineEnvelope((30, 30, 30), (0, 0, 10)).findings(moves).count('innerhalb') == 3
    assert 'au\u00dferhalb ab Zeile' in MachineEnvelope((10, 10, 30), (0, 0, 10)).findings(moves)
    assert 'Werkst\u00fccknullpunkt offen' in MachineEnvelope((30, 30, 30)).findings(moves)

def test_outline_job_separates_radial_and_vertical_passes():
    from pathlib import Path
    from holzcnc.cam import model_outline
    from holzcnc.element_geometry import import_element
    from holzcnc.project import asset_data, element_job
    from holzcnc.gcode import parse
    from holzcnc.drivers import SimulatorDriver
    from holzcnc.material import Removal, Stock

    root = Path(__file__).resolve().parents[1]
    model = import_element(root / 'examples' / 'PYRAMIDE.obj', True)
    tool = DEFAULTS[0]
    paths, _ = model_outline(asset_data(model), 30, 1, .4, 3, 5, tool.radius)
    assert len(paths) == 9
    assert [path[0][2] for path in paths[::3]] == [-.4, -.8, -1]
    assert [round(min(x for x, y, z in path), 3) for path in paths[:3]] == [-8, -5, -3]
    settings = {'x': 0., 'y': 0., 'z': 0., 'depth': 1., 'feed': 450., 'plunge': 150.,
                'rpm': 10000, 'clearance': 5., 'entry': 0, 'length': 1., 'mode': 0,
                'width': 30., 'spacing': 2., 'model_operation': 1, 'allowance': 5.,
                'step_xy': 3., 'step_z': .4}
    job = element_job([model], tool, settings, 'Au\u00dfenkontur')
    sim = SimulatorDriver(parse(assemble([job])))
    sim.seek(sim.total)
    removal = Removal(Stock(-12, -12, 60, 60), {tool.number: tool}, tool)
    removal.sync(sim)
    assert removal.volume > 0
    assert abs(float(removal.depth.max()) - 1.) < 1e-5


def test_model_editor_switches_to_outline():
    from pathlib import Path
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.import_dialog import ImportDialog

    app = QApplication.instance() or QApplication([])
    root = Path(__file__).resolve().parents[1]
    win = Window(root)
    dialog = ImportDialog(win, root / 'examples' / 'PYRAMIDE.obj', True)
    dialog.operation.setCurrentIndex(1)
    dialog.parameters['allowance'].setValue(3)
    dialog.parameters['step_xy'].setValue(2)
    dialog.parameters['step_z'].setValue(.5)
    dialog.depth.setValue(1)
    dialog.calculate()
    assert dialog.apply.isEnabled() and dialog.settings['model_operation'] == 1
    assert '6 Konturbahnen' in dialog.note.text()
    assert not dialog.tabs.isTabEnabled(2)
    dialog.close()
    win.close()
