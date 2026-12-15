"""Main window layout. All workspaces share one scene and one transport."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QListWidget, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSlider,
    QStackedWidget, QVBoxLayout, QWidget,
)
from .scene import View


STYLE = """
QWidget#main {background:#0d1620}
QFrame#card {background:#182633; border:1px solid #293c4c; border-radius:10px}
QFrame#card QLabel, QFrame#card QCheckBox {background:transparent}
QPushButton {padding:8px 12px}
QPushButton:pressed {background:#32485c}
QPushButton#nav {background:transparent; color:#b3c5d5; font-weight:600; padding:10px 20px}
QPushButton#nav:hover {background:#243647}
QPushButton#nav:checked {background:#204440; color:#70ecd2}
QPushButton#accent:disabled {background:#2c424a; color:#9bb2b8}
QPushButton#play {background:#5ce1c3;color:#0b302b;font-weight:bold}
QPushButton#play:disabled {background:#29434a;color:#aec4c6}
QLabel#brand {background:transparent; font:bold 18pt 'Segoe UI'}
QLabel#badge {background:#123a38; color:#69e8c9; font:bold 9pt 'Segoe UI'; padding:7px 12px;border-radius:6px}
QLabel#section {color:#99afc2; font:bold 9pt 'Segoe UI';letter-spacing:1px}
QLabel#muted {color:#aac0d2; font:10pt 'Segoe UI'}
QLabel#file {color:#f0f7ff;font:bold 12pt 'Segoe UI'}
QLabel#highlight {color:#63e1c3;font-weight:600}
QListWidget#sources {font:11pt 'Segoe UI';border-radius:6px}
QListWidget#sources::item {padding:8px}
QListWidget#code {font:10pt Consolas;border-radius:6px;padding:5px}
QListWidget#code::item {padding:3px}
QProgressBar#percentage {background:#243646; border-radius:5px;color:white}
QProgressBar#percentage::chunk {background:#226757;border-radius:5px}
QSlider#time::groove:horizontal {height:6px;background:#344b5c;border-radius:3px}
QSlider#time::sub-page:horizontal {background:#55dfbf;border-radius:3px}
QSlider#time::handle:horizontal {width:14px;background:#b8f5e6;border-radius:7px;margin:-4px 0}
"""


def row(layout):
    line = QHBoxLayout()
    line.setSpacing(8)
    layout.addLayout(line)
    return line


def button(layout,text,slot,style=""):
    b = QPushButton(text,objectName=style)
    b.clicked.connect(slot)
    b.setCursor(Qt.PointingHandCursor)
    layout.addWidget(b)
    return b


def label(layout,text="",style="muted"):
    value = QLabel(text,objectName=style)
    layout.addWidget(value)
    return value


def card(parent,stretch=0):
    frame = QFrame(objectName="card")
    parent.addWidget(frame,stretch)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14,12,14,12)
    layout.setSpacing(10)
    return layout


def page(win,scroll=False):
    widget = QWidget()
    if scroll:
        viewport = QScrollArea()
        viewport.setWidgetResizable(True)
        viewport.setFrameShape(QFrame.NoFrame)
        viewport.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        viewport.setWidget(widget)
        win.pages.addWidget(viewport)
    else:
        win.pages.addWidget(widget)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(2,2,2,2)
    layout.setSpacing(10)
    return layout


def machine(win):
    panel = page(win,scroll=True)
    panel.setSpacing(4)
    label(panel,"MASCHINENPROFIL","section")
    label(panel,win.profile["machine"]["name"],"file")
    if "vm" in win.profile:
        button(panel,"Maschinendaten",win.show_machine)
    label(panel,"POSITION   /   mm","section")
    win.coords = label(panel,"","coords")
    header = row(panel)
    label(header,"HANDBETRIEB","section")
    header.addStretch()
    win.step = QComboBox()
    win.step.addItems(["0,1 mm","1 mm","10 mm"])
    win.step.setCurrentIndex(1)
    header.addWidget(win.step)
    win.pad = QWidget()
    win.pad.setStyleSheet("QPushButton {padding:5px 12px}")
    grid = QGridLayout(win.pad)
    grid.setContentsMargins(0,0,0,0)
    grid.setSpacing(5)
    win.buttons = {}
    for i,axis in enumerate("XYZ"):
        for j,sign in enumerate((-1,1)):
            b = QPushButton(axis+(" −" if sign<0 else " +"))
            b.clicked.connect(lambda checked,a=axis,d=sign:win.jog(a,d))
            win.buttons[axis,sign] = b
            grid.addWidget(b,i,j)
    panel.addWidget(win.pad)
    win.jog_hint = label(panel)
    win.jog_hint.setWordWrap(True)
    panel.addStretch()
    button(panel,"Werkzeugbibliothek",win.edit_tools)


def models(win):
    panel = page(win)
    label(panel,"VORLAGEN HINZUFÜGEN","section")
    add = row(panel)
    button(add,"+ Bild",lambda:win.import_asset(False))
    button(add,"+ 3D-Modell",lambda:win.import_asset(True))
    win.source_title = label(panel,"VORLAGEN IM JOBPLAN","section")
    win.sources = QListWidget(objectName="sources")
    win.sources.setToolTip("Doppelklick zum Bearbeiten der Vorlage und ihrer Bahn")
    win.sources.itemDoubleClicked.connect(lambda _:win.edit_model())
    panel.addWidget(win.sources,1)
    win.empty = label(panel,"Noch keine Vorlagen. Beim Import entsteht ein neuer Job im Plan.")
    win.empty.setWordWrap(True)
    win.empty.setAlignment(Qt.AlignCenter)
    win.empty.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Expanding)
    win.edit_source = button(panel,"Vorlage bearbeiten",win.edit_model)
    panel.addSpacing(6)
    label(panel,"ROHTEIL   /   MATERIALABTRAG","section")
    win.stock_info = label(panel)
    win.stock_info.setWordWrap(True)
    win.setup_stock = button(panel,"Rohteil einrichten …",win.edit_stock)
    button(panel,"Abtragsdemo laden",win.material_demo)


def programming(win):
    panel = page(win)
    label(panel,"PROGRAMMIERUNG","section")
    win.plan_button = button(panel,"Jobplan öffnen",win.open_planner,"accent")
    actions = row(panel)
    button(actions,"NC öffnen …",win.choose)
    win.save_action = button(actions,"NC speichern …",win.save_simulation)
    win.save_action.setToolTip("Erzeugte Simulationsbahn speichern. Bearbeitbare Pläne im Jobplan speichern.")
    panel.addSpacing(5)
    head = row(panel)
    label(head,"G-CODE","section")
    head.addStretch()
    win.line_number = label(head)
    win.lines = QListWidget(objectName="code")
    win.lines.setFocusPolicy(Qt.NoFocus)
    win.lines.setSelectionMode(QListWidget.NoSelection)
    win.lines.setToolTip("Doppelklick springt zur nächsten Bewegung ab dieser Zeile")
    win.lines.itemDoubleClicked.connect(win.jump)
    panel.addWidget(win.lines,1)
    button(panel,"Prüfbericht",win.report)


def scene(win,layout):
    head = row(layout)
    win.filename = label(head,"","file")
    win.filename.setTextFormat(Qt.PlainText)
    win.filename.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    head.setStretch(0,1)
    win.mode = QComboBox()
    win.mode.addItems(["Werkzeugbahn","Materialabtrag"])
    win.mode.currentIndexChanged.connect(win.material_mode)
    head.addWidget(win.mode)
    win.planes = QComboBox()
    win.planes.addItems(["ISO","XY","XZ","YZ","Frei"])
    win.planes.currentTextChanged.connect(win.change_plane)
    head.addWidget(win.planes)
    win.view = View()
    win.view.setMinimumSize(410,255)
    win.view.rotated.connect(win.free_view)
    button(head,"Einpassen",win.view.fit)
    win.view.setToolTip("Links ziehen zum Drehen · Rechts ziehen zum Verschieben · Mausrad zum Zoomen · Doppelklick zum Einpassen")
    layout.addWidget(win.view,1)
    options = row(layout)
    win.legend = label(options,"<font color='#99ceff'>●</font> Bahn　<font color='#ffb85c'>●</font> Eilgang　<font color='#40e1bd'>●</font> Gefahren")
    win.finish_stock = button(options,"Endzustand",lambda:win.seek(win.total))
    win.finish_stock.hide()
    options.addStretch()
    for title,key in [("Modell","stock"),("Fräser","tool")]:
        box = QCheckBox(title)
        if key=="stock":
            win.model_check = box
        box.setChecked(True)
        box.toggled.connect(lambda value,k=key:win.visibility(k,value))
        options.addWidget(box)


def playback(win,layout):
    head = row(layout)
    win.current_job = label(head,"","highlight")
    win.current_job.setTextFormat(Qt.PlainText)
    win.current_job.setWordWrap(True)
    win.current_job.setMaximumWidth(300)
    win.details = label(head)
    win.details.setTextFormat(Qt.PlainText)
    win.details.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    head.setStretch(1,1)
    win.status = label(head,"","highlight")
    bar = row(layout)
    win.play = button(bar,"Start",win.toggle,"play")
    win.play.setMinimumWidth(94)
    button(bar,"Zurücksetzen",win.reset)
    win.speed = QComboBox()
    win.speed.addItems(["1×","5×","10×"])
    win.speed.setCurrentIndex(1)
    bar.addWidget(win.speed)
    win.timeline = QSlider(Qt.Horizontal,objectName="time")
    win.timeline.setRange(0,10000)
    win.timeline.setToolTip("Zeitpunkt wählen und pausieren")
    win.timeline.valueChanged.connect(win.scrub)
    bar.addWidget(win.timeline,1)
    win.progress = QProgressBar(objectName="percentage")
    win.progress.setFixedSize(66,26)
    bar.addWidget(win.progress)


def build(win):
    win.setObjectName("main")
    win.setStyleSheet(win.styleSheet()+STYLE)
    layout = QVBoxLayout(win)
    layout.setContentsMargins(16,12,16,14)
    layout.setSpacing(12)
    header = row(layout)
    label(header,"HolzCNC","brand")
    header.addStretch()
    win.navigation = QButtonGroup(win)
    win.pages = QStackedWidget()
    for i,title in enumerate(["Maschine","Modelle","Programmierung"]):
        tab = QPushButton(title,objectName="nav")
        tab.setCheckable(True)
        tab.setShortcut(f"Alt+{i+1}")
        tab.setToolTip(f"{title}  ·  Alt+{i+1}")
        tab.setCursor(Qt.PointingHandCursor)
        win.navigation.addButton(tab,i)
        header.addWidget(tab)
    header.addStretch()
    label(header,"●   SIMULATION","badge")
    body = row(layout)
    layout.setStretch(1,1)
    body.setSpacing(12)
    scene(win,card(body,1))
    sidebar = card(body)
    win.pages.setFixedWidth(max(302,win.fontMetrics().horizontalAdvance('M')*21))
    sidebar.addWidget(win.pages)
    machine(win)
    models(win)
    programming(win)
    win.navigation.idClicked.connect(win.pages.setCurrentIndex)
    win.pages.currentChanged.connect(lambda i: win.lines.scrollToItem(win.lines.currentItem())
                                     if i==2 and win.lines.currentItem() else None)
    win.navigation.button(2).setChecked(True)
    win.pages.setCurrentIndex(2)
    playback(win,card(layout))
