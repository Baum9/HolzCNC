import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication
from holzcnc.gui import Window

if __name__ == "__main__":
    installed = getattr(sys, "frozen", False)
    if installed and sys.argv[1:2] == ["--configure-vm"]:
        from holzcnc.installed_vm import configure_from_setup

        sys.exit(configure_from_setup(Path(sys.argv[2])))

    app = QApplication(sys.argv)
    if installed and sys.argv[1:] == ["--open-xpertmill"]:
        from holzcnc.installed_vm import open_xpertmill

        open_xpertmill()
        sys.exit()

    if installed:
        from ctypes import windll

        windll.kernel32.CreateMutexW(None, False, "HolzCNC.Windows.App")

    window = Window(ROOT, installed=installed)
    window.show()
    sys.exit(app.exec())
