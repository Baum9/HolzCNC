import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication
from holzcnc.gui import Window

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Window(ROOT)
    window.show()
    sys.exit(app.exec())
