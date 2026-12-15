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
    assert win.pages.currentIndex()==2 and win.lines.isVisible()
    assert not win.pad.isVisible() and not win.setup_stock.isVisible()
    win.navigation.button(0).click()
    assert win.pad.isVisible() and not win.lines.isVisible()
    win.buttons["Z",1].click()
    win.navigation.button(1).click()
    assert win.sim.manual and win.sim.position[2]==1
    assert win.empty.isVisible() and win.setup_stock.isVisible()
    win.reset()
    jobs = restore((ROOT/"examples/Beispiel.holzcnc").read_text(encoding="utf8"))
    win.apply_plan(jobs,assemble(jobs))
    assert win.sources.count()==2 and not win.empty.isVisible()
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
        assert win.timeline.isVisible() and win.play.isVisible()
    win.toggle()
    win.navigation.button(2).click()
    assert win.sim.running and win.timer.isActive()
    win.reset()
    win.close()
