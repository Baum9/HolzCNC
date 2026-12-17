from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]


def test_navigation_keeps_simulation_and_tools(monkeypatch):
    os.environ["QT_QPA_PLATFORM"]="offscreen"
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.jobs import assemble,restore
    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    win.show()
    app.processEvents()
    assert win.pages.currentIndex()==0
    assert [win.navigation.button(i).text() for i in range(3)] == ["Maschine", "Programmierung", "Simulation"]
    assert not win.pad.isVisible() and not win.setup_stock.isVisible()
    win.navigation.button(2).click()
    assert win.pad.isVisible() and not win.lines.isVisible()
    win.buttons["Z",1].click()
    win.navigation.button(1).click()
    assert win.sim.manual and win.sim.position[2]==1
    assert not win.program_tabs.isTabVisible(0) and not win.setup_stock.isVisible()
    win.reset()
    jobs = restore((ROOT/"examples/Beispiel.holzcnc").read_text(encoding="utf8"))
    win.apply_plan(jobs,assemble(jobs))
    assert win.sources.count()==2 and win.program_tabs.isTabVisible(0)
    win.program_tabs.setCurrentIndex(0)
    assert not win.empty.isVisible()
    selected = []
    monkeypatch.setattr(win,"import_asset",lambda model,index:selected.append((model,index)))
    win.sources.setCurrentRow(1)
    win.edit_source.click()
    assert selected==[(True,2)]
    win.mode.setCurrentIndex(1)
    win.seek(8)
    win.view.zoom=1.5
    volume = win.view.removal.volume
    assert volume>0
    before = win.sim.position
    for i in [0,2,1]:
        win.navigation.button(i).click()
        app.processEvents()
        assert win.pages.currentIndex()==i
        assert win.view.removal.volume==volume and win.view.zoom==1.5
        assert win.sim.position==before and win.sim.elapsed==8
        assert win.timeline.isVisible() == win.play.isVisible() == (i == 2)
    win.toggle()
    win.navigation.button(2).click()
    assert win.sim.running and win.timer.isActive()
    win.reset()
    win.close()

def test_programming_creates_job_for_selected_element(monkeypatch):
    from PySide6.QtWidgets import QApplication, QPushButton
    from holzcnc.gui import Window
    from holzcnc.planner import Planner
    from holzcnc import element_job_dialog

    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    node = {'id': 'selected', 'name': 'Kontur', 'kind': 'line',
            'offset': [12., 5., 0.], 'points': [[0., 0., 0.], [8., 0., 0.]]}
    win.organizer.add(node)
    win.navigation.button(3).click()

    def unexpected_picker(*args):
        raise AssertionError('The selected element should bypass the picker')

    def accept_plan(dialog):
        assert len(dialog.jobs) == 1
        dialog.apply()
        return dialog.result()

    settings = dict(x=0, y=0, z=0, depth=2, feed=400, plunge=120, rpm=10000,
                    clearance=5, entry=0, length=1, mode=0)
    monkeypatch.setattr(element_job_dialog, 'choose_elements', unexpected_picker)
    monkeypatch.setattr(element_job_dialog, 'contour_parameters',
                        lambda *args: ('Kontur', win.tools[0], settings))
    monkeypatch.setattr(Planner, 'exec', accept_plan)
    win.show()
    win.navigation.button(1).click()
    create_job = next(button for button in win.findChildren(QPushButton)
                      if button.text() == 'Fräsjob erstellen' and button.isVisible())
    create_job.click()
    assert win.pages.currentIndex() == 2
    assert win.jobs[0].element_id == 'selected'
    assert any(move.end == (20., 5., -2.) for move in win.sim.moves)
    win.close()

def test_programming_shares_workspace_and_preview_with_project_stock():
    from PySide6.QtWidgets import QApplication
    from holzcnc.gui import Window
    from holzcnc.material import Stock

    app = QApplication.instance() or QApplication([])
    win = Window(ROOT)
    stock = Stock(120, 35, 40, 25, 16, 8)
    win.organizer.set_stock(stock)
    win.show()
    win.navigation.button(3).click()
    canvas = win.organizer.canvas
    assert win.organizer.canvas_host.indexOf(canvas) >= 0

    win.navigation.button(1).click()
    assert win.program_view_host.indexOf(canvas) >= 0
    win.program_view.setCurrentIndex(1)
    assert win.program_view_host.indexOf(win.scene_card) >= 0
    assert win.organizer.canvas_host.indexOf(canvas) >= 0
    win.planes.setCurrentText('XY')
    app.processEvents()
    win.view.grab()
    assert win.view.cache_key is not None
    assert win.view.machine_stock == win.organizer.preview_stock == stock

    win.navigation.button(2).click()
    assert win.sim_scene_host.indexOf(win.scene_card) >= 0
    assert win.planes.currentText() == 'XY'
    win.mode.setCurrentIndex(1)
    assert win.view.removal.stock == stock
    win.load(ROOT / 'examples' / 'BOGEN.NC')
    assert win.view.removal.stock == stock
    win.close()
