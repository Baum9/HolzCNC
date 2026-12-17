"""Main window layout. All workspaces share one scene and one transport."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QListWidget, QProgressBar, QPushButton, QSizePolicy, QSlider,
    QStackedWidget, QTreeWidget, QTabWidget, QVBoxLayout, QWidget,
)
from .scene import View


STYLE = """
QWidget#main {background:#0d1620}
QFrame#card {background:#182633; border:1px solid #293c4c; border-radius:10px}
QFrame#card QLabel, QFrame#card QCheckBox {background:transparent}
QPushButton {padding:8px 12px}
QPushButton:pressed {background:#32485c}
QPushButton#nav {background:transparent; color:#b3c5d5; font-weight:600; padding:9px 14px}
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


def page(win):
    widget = QWidget()
    win.pages.addWidget(widget)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(2,2,2,2)
    layout.setSpacing(10)
    return layout


def machine(win):
    layout = page(win)
    body = row(layout)
    layout.setStretch(0, 1)
    model = card(body, 1)
    head = row(model)
    label(head, win.profile["machine"]["name"], "file")
    if "vm" in win.profile:
        button(head, "Maschinendaten …", win.show_machine)
    head.addStretch()
    win.machine_view = View(machine_only=True)
    setter = win.profile["machine"].get("tool_setter", {})
    if "xy_mm" in setter and "contact_z_mm" in setter:
        win.machine_view.tool_setter_position = (*setter["xy_mm"], setter["contact_z_mm"])
    win.machine_view.support_rail_z = win.support_rail_z
    view_controls(head, win.machine_view)
    model.addWidget(win.machine_view, 1)

    panel = card(body)
    panel.parentWidget().setFixedWidth(318)
    xpert = win.profile.get("hardware", {}).get("adapter") == "XpertLINK"
    label(panel, "LIVE-DATEN", "section")
    if xpert:
        from .live_monitor import LivePanel
        panel.addWidget(LivePanel(win))
    else:
        label(panel, "X —\nY —\nZ —", "coords")
    panel.addSpacing(8)
    label(panel, "EINGESPANNTES WERKZEUG", "section")
    win.machine_tool_combo = QComboBox()
    win.machine_tool_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    win.machine_tool_combo.currentIndexChanged.connect(win.show_machine_tool)
    panel.addWidget(win.machine_tool_combo)
    win.machine_tool_length = label(panel)
    tools = row(panel)
    button(tools, "Werkzeug erstellen …", win.create_tool)
    button(tools, "Bearbeiten …", win.edit_tools)
    panel.addSpacing(8)
    button(panel, "Rastergrundplatte erstellen …", win.create_fixture_plate)
    label(panel, "WERKSTÜCKNULLPUNKT", "section")
    win.machine_offset_combo = QComboBox()
    win.machine_offset_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    win.machine_offset_combo.setToolTip("Gespeicherte absolute Maschinenposition des Werkstücknullpunkts")
    win.machine_offset_combo.currentIndexChanged.connect(win.select_work_offset)
    panel.addWidget(win.machine_offset_combo)
    offsets = row(panel)
    button(offsets, "Nullpunkt erstellen …", win.create_work_offset)
    button(offsets, "Bearbeiten …", win.edit_work_offsets)
    panel.addStretch()

    details = row(panel)
    button(details, "Verfahrwege …", win.edit_machine_envelope)
    if xpert:
        from .xpert_dialog import XpertDialog
        button(details, "USB-Diagnose …", lambda: XpertDialog(win).exec())


def simulation(win):
    layout = page(win)
    body = row(layout)
    layout.setStretch(0,1)
    win.sim_scene_host = QVBoxLayout()
    body.addLayout(win.sim_scene_host, 1)
    win.scene_card = QFrame(objectName="card")
    win.sim_scene_host.addWidget(win.scene_card)
    scene_layout = QVBoxLayout(win.scene_card)
    scene_layout.setContentsMargins(14, 12, 14, 12)
    scene_layout.setSpacing(10)
    scene(win, scene_layout)
    win.view.support_rail_z = win.support_rail_z
    panel = card(body)
    if win.profile.get("hardware", {}).get("adapter") == "XpertLINK":
        from .luftlauf import LuftlaufDialog
        button(panel,"L07 · Luftlauf ansehen …",lambda: LuftlaufDialog(win).exec())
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
    button(panel, "Prüfbericht …", win.report)
    panel.addStretch()
    label(panel,"ROHTEIL   /   MATERIALABTRAG","section")
    win.stock_info = label(panel)
    win.stock_info.setWordWrap(True)
    win.setup_stock = button(panel,"Rohteil einrichten …",win.edit_stock)
    playback(win,card(layout))


def models(win,panel):
    win.source_title = label(panel,"VORLAGEN IM JOBPLAN","section")
    win.sources = QListWidget(objectName="sources")
    win.sources.setToolTip("Doppelklick zum Bearbeiten der Vorlage und ihrer Bahn")
    win.sources.itemDoubleClicked.connect(lambda _:win.edit_model())
    panel.addWidget(win.sources,1)
    win.empty = label(panel,"Keine alten Vorlagen im Jobplan.")
    win.empty.setWordWrap(True)
    win.empty.setAlignment(Qt.AlignCenter)
    win.empty.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Expanding)
    win.edit_source = button(panel,"Vorlage bearbeiten",win.edit_model)
    panel.addSpacing(6)


def programming(win):
    layout = page(win)
    body = row(layout)
    left = card(body, 1)
    controls = row(left)
    win.program_view = QComboBox()
    win.program_view.addItems(["Geometrie (XY)", "Programmvorschau"])
    controls.addWidget(win.program_view)
    controls.addStretch()
    win.program_canvas_machine = QCheckBox("Maschine")
    win.program_canvas_machine.setChecked(True)
    controls.addWidget(win.program_canvas_machine)
    win.program_view_host = QVBoxLayout()
    left.addLayout(win.program_view_host, 1)
    win.program_view.currentIndexChanged.connect(win.place_workspace_views)
    panel = card(body)
    tabs = win.program_tabs = QTabWidget()
    panel.addWidget(tabs)
    assets = QWidget()
    tabs.addTab(assets,"Alte Vorlagen")
    models(win,QVBoxLayout(assets))
    program = QWidget()
    win.nc_tab = program
    tabs.addTab(program,"NC-Programm")
    job_panel = QWidget()
    tabs.insertTab(1, job_panel, "Fräsjobs")
    job_layout = QVBoxLayout(job_panel)
    win.program_jobs = QTreeWidget()
    win.program_jobs.setHeaderLabels(["Fräsjob / Element", "Status", "X abs.", "Y abs.", "Z abs."])
    win.program_jobs.header().setStretchLastSection(False)
    win.program_jobs.header().setSectionResizeMode(QHeaderView.ResizeToContents)
    win.program_jobs.setContextMenuPolicy(Qt.CustomContextMenu)
    win.program_jobs.customContextMenuRequested.connect(win.job_context_menu)
    win.program_jobs.setMinimumWidth(280)
    win.program_jobs.itemDoubleClicked.connect(win.open_selected_job)
    job_layout.addWidget(win.program_jobs, 1)
    win.program_jobs_hint = label(job_layout, "Noch keine Fräsjobs.")
    win.program_jobs_hint.setWordWrap(True)
    button(job_layout, "Fräsjob erstellen", win.create_element_job, "accent")
    button(job_layout, "Modell aus Rohteil bearbeiten …", win.create_model_jobs)
    win.plan_button = button(job_layout, "Jobliste (0)", win.open_planner)
    button(job_layout, "Werkzeuge bearbeiten …", win.edit_tools)
    tabs.setCurrentWidget(job_panel)
    panel = QVBoxLayout(program)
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
    button(panel, "NC öffnen …", win.choose)
    win.save_action = button(panel, "Berechnete Bahn speichern …", win.save_simulation)
    win.order_action = button(panel, "Auftrag an XP übergeben", win.publish_xp_order)
    win.transfer_action = button(panel, "Einzelne NC-Datei exportieren …", win.export_xpertmill)
    win.s4m_action = button(panel, "S4M-Geometrie exportieren …", win.export_s4m_geometry)
    if win.installed:
        from .installed_vm import open_xpertmill

        button(panel, "XpertMILL öffnen", lambda: open_xpertmill(win))
    win.s4m_action.setEnabled(False)
    win.save_action.setEnabled(False)
    win.transfer_action.setEnabled(False)


def view_controls(layout, view):
    planes = QComboBox()
    planes.addItems(["ISO", "XY", "XZ", "YZ", "Frei"])
    planes.currentTextChanged.connect(view.set_plane)
    view.rotated.connect(lambda: planes.setCurrentText("Frei"))
    layout.addWidget(planes)
    button(layout, "Einpassen", view.fit)
    view.setToolTip("Links ziehen zum Drehen · Rechts ziehen zum Verschieben · Mausrad zum Zoomen · Doppelklick zum Einpassen")
    return planes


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
    win.view = View()
    win.view.setMinimumSize(410, 255)
    win.planes = view_controls(head, win.view)
    layout.addWidget(win.view, 1)
    options = row(layout)
    win.legend = label(options,"<font color='#99ceff'>●</font> Bahn　<font color='#ffb85c'>●</font> Eilgang　<font color='#40e1bd'>●</font> Gefahren")
    win.finish_stock = button(options, "Endzustand", lambda:win.seek(win.total))
    win.finish_stock.hide()
    options.addStretch()
    for title, key in [("Maschine", "show_machine"), ("Arbeitsraum", "show_envelope"),
                       ("Rohteil", "stock"), ("Fräser", "tool")]:
        box = QCheckBox(title)
        if key == "stock":
            win.model_check = box
        box.setChecked(key != "show_envelope")
        if key == "show_machine":
            box.setToolTip("Maschinenmodell einblenden oder zur Nahansicht wechseln")
        box.toggled.connect(lambda value, k=key:win.visibility(k, value))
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


def elements(win):
    from .organizer import Organizer

    win.organizer = Organizer(win)
    win.organizer.support_rail_z = win.support_rail_z
    win.organizer.stock_requested.connect(lambda: win.edit_stock(show_material=False))
    win.organizer.job_requested.connect(win.create_element_job)
    win.organizer.model_jobs_requested.connect(win.create_model_jobs)
    canvas = win.organizer.canvas
    win.program_canvas_machine.toggled.connect(canvas.set_machine_visible)
    canvas.machine_visibility_changed.connect(win.program_canvas_machine.setChecked)
    win.pages.addWidget(win.organizer)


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
    order = ((0, "Maschine"), (3, "Elemente"), (1, "Programmierung"), (2, "Simulation"))
    for shortcut, (page_id, title) in enumerate(order, 1):
        tab = QPushButton(title, objectName="nav")
        tab.setCheckable(True)
        tab.setShortcut(f"Alt+{shortcut}")
        tab.setToolTip(f"{title}  ·  Alt+{shortcut}")
        tab.setCursor(Qt.PointingHandCursor)
        win.navigation.addButton(tab, page_id)
        header.addWidget(tab)
    header.addStretch()
    button(header, "Projekt öffnen …", win.open_project).setShortcut("Ctrl+O")
    button(header, "Speichern …", win.save_project).setShortcut("Ctrl+S")
    layout.addWidget(win.pages,1)
    machine(win)
    programming(win)
    simulation(win)
    elements(win)
    from .machine_model import MachineEnvelope
    win.set_machine_envelope(MachineEnvelope.from_profile(win.profile))
    win.pages.currentChanged.connect(win.place_workspace_views)
    win.navigation.idClicked.connect(win.pages.setCurrentIndex)
    win.navigation.button(0).setChecked(True)
    win.pages.setCurrentIndex(0)
