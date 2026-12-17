"""Independent geometry workspace: XY layout, groups and JSON persistence."""
import json
from dataclasses import replace
from math import cos, isfinite, radians, sin
from pathlib import Path
from uuid import uuid4
from .material import Stock
from .machine_model import MachineEnvelope
from .machine_view import (FIXTURE_COLOR, STOCK_COLOR, draw_elements, draw_machine,
                           draw_reference, draw_work_origins, machine_bed, parked_position)
from PySide6.QtCore import Qt, QPointF, QRectF, QSignalBlocker, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QApplication, QTreeWidget, QAbstractItemView, QMenu,
    QTreeWidgetItem, QHeaderView, QFileDialog, QMessageBox, QInputDialog, QLabel, QDoubleSpinBox, QFormLayout, QComboBox, QDialog, QDialogButtonBox, QLineEdit, QToolButton)


def ident():
    return uuid4().hex


def children(nodes):
    for node in nodes:
        yield node
        yield from children(node.get('children', []))


def translate(node, dx, dy, dz, *, keep_stock_z=False):
    if node['kind'] == 'group':
        node['offset'] = [v + d for v, d in zip(node.get('offset', [0., 0., 0.]), (dx, dy, dz))]
        for child in node['children']:
            translate(child, dx, dy, dz, keep_stock_z=keep_stock_z)
    else:
        if node['kind'] == 'stock' and (keep_stock_z or node.get('on_rails')):
            dz = 0.
        node['offset'] = [v + d for v, d in zip(node['offset'], (dx, dy, dz))]


def stock_element(stock, previous=None, *, on_rails=False, reference_xy=None):
    if reference_xy is None and previous:
        reference_xy = previous.get('reference_xy')
    return {
        'id': previous['id'] if previous else ident(),
        'kind': 'stock',
        'name': previous['name'] if previous else 'Rohteil',
        'offset': [stock.x, stock.y, stock.top],
        'size': [stock.width, stock.height, stock.thickness],
        'resolution': stock.resolution,
        **({'on_rails': True} if on_rails else {}),
        **({'reference_xy': list(reference_xy)} if reference_xy is not None else {}),
    }


def stock_from_element(node):
    x, y, top = node['offset']
    width, height, thickness = node['size']
    return Stock(x, y, width, height, thickness, top, node['resolution'])



def validate(nodes):
    if not isinstance(nodes, list):
        raise ValueError('Objektliste fehlt.')
    seen = set()
    has_stock = False
    def walk(items, depth=0):
        nonlocal has_stock
        if depth > 30: raise ValueError('Gruppen sind zu tief verschachtelt.')
        for n in items:
            if not isinstance(n, dict) or n.get('kind') not in ('group', 'line', 'model', 'stock', 'fixture', 'image', 'surface') or not isinstance(n.get('name'), str) or not n['name'].strip() or not isinstance(n.get('id'), str) or n['id'] in seen:
                raise ValueError('Ungültiges Objekt oder doppelte ID.')
            seen.add(n['id'])
            if n['kind'] == 'group':
                if not isinstance(n.get('children'), list): raise ValueError('Ungültige Gruppe.')
                walk(n['children'], depth+1)
            else:
                if not isinstance(n.get('offset'), list) or len(n['offset']) != 3 or not all(type(v) in (float,int) and isfinite(v) for v in n['offset']): raise ValueError('Ungültiger Versatz.')
                if n['kind'] in ('stock', 'fixture'):
                    size = n.get('size')
                    if (not isinstance(size, list) or len(size) != 3
                            or any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in size)):
                        raise ValueError('Körper benötigen positive Abmessungen.')
                    if n['kind'] == 'stock':
                        if has_stock or type(n.get('resolution')) is not int or n['resolution'] not in (192, 384, 768):
                            raise ValueError('Ein Rohteil mit gültiger Auflösung erforderlich.')
                        if type(n.get('on_rails', False)) is not bool:
                            raise ValueError('Ungültige Rohteilauflage.')
                        reference = n.get('reference_xy', [0, 0])
                        if (not isinstance(reference, list) or len(reference) != 2
                                or any(type(axis) is not int or axis not in (0, 1, 2) for axis in reference)):
                            raise ValueError('Ungültiger Rohteil-Bezugspunkt.')
                        has_stock = True
                    continue
                pts=n.get('points')
                if not isinstance(pts,list) or not pts or any(not isinstance(p,list) or len(p)!=3 or any(type(v) not in (int,float) or not isfinite(v) for v in p) for p in pts): raise ValueError('Ungültige Geometrie.')
                if n['kind'] in ('image', 'surface') and len(pts) < 3:
                    raise ValueError('Ung\u00fcltige Fl\u00e4che.')
                if n['kind'] == 'image':
                    if len(pts) != 4 or pts[1][0] <= pts[0][0]:
                        raise ValueError('Ung\u00fcltige Bildbreite.')
                    from .element_geometry import image_data
                    image_data(n)
                if n['kind']=='line' and len(pts)!=2: raise ValueError('Eine Linie benötigt zwei Punkte.')
                if n['kind']=='model' and len(pts)%3: raise ValueError('Ungültiges Dreiecksnetz.')
    walk(nodes)


class Canvas(QWidget):
    machine_visibility_changed = Signal(bool)

    def __init__(self, owner):
        super().__init__(); self.owner=owner; self.scale=2.; self.pan=QPointF(); self.last=None; self.start=None; self.auto_fit=True; self.setMinimumSize(400,300)
        self.show_machine = True
        self.right_press = None
        self.setFocusPolicy(Qt.ClickFocus)
        self.setToolTip('Linksklick wählt aus, Ziehen verschiebt das Element. '
                        'Rechtsklick öffnet das Menü, Ziehen mit rechts verschiebt die Ansicht. '
                        'Das Mausrad zoomt.')

    def screen(self, p):
        return QPointF(self.width()/2+self.pan.x()+p[0]*self.scale,self.height()/2+self.pan.y()-p[1]*self.scale)
    def world(self, p):
        return [(p.x()-self.width()/2-self.pan.x())/self.scale, -(p.y()-self.height()/2-self.pan.y())/self.scale]
    def resizeEvent(self, event):
        self.fit_envelope()
        super().resizeEvent(event)

    def showEvent(self, event):
        self.fit_envelope()
        super().showEvent(event)

    def fit_envelope(self):
        if self.width() > 60 and self.height() > 80 and self.auto_fit and getattr(self.owner,'envelope',None):
            x,y,_=self.owner.envelope.travel
            if self.show_machine:
                x, y = x+145, y+125
            self.scale=max(.02,min((self.width()-60)/x,(self.height()-110)/y))
            (xmin, xmax), (ymin, ymax), _ = self.owner.envelope.bounds
            self.pan = QPointF(-(xmin+xmax)*self.scale/2, (ymin+ymax)*self.scale/2 + 20)
            self.update()
    def fit_selection(self):
        node = self.owner.selected()
        if not node:
            return
        coords = []
        for element in children([node]):
            if element['kind'] == 'group':
                continue
            x, y, _ = element['offset']
            if 'size' in element:
                width, height, _ = element['size']
                coords.extend(((x, y), (x + width, y + height)))
            else:
                coords.extend((x + a, y + b) for a, b, _ in element['points'])
        if not coords:
            return
        xs, ys = zip(*coords)
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        self.scale = max(.02, min((self.width() - 70) / max(1., max(xs) - min(xs)),
                                  (self.height() - 130) / max(1., max(ys) - min(ys))))
        self.pan = QPointF(-cx * self.scale, cy * self.scale + 24)
        self.auto_fit = False
        self.update()

    def set_machine_visible(self, visible):
        if visible == self.show_machine:
            return
        self.show_machine = visible
        self.auto_fit = True
        self.fit_envelope()
        self.machine_visibility_changed.emit(visible)

    def stock_rect(self, node):
        x, y, _ = node['offset']
        width, height, _ = node['size']
        return QRectF(self.screen((x, y + height)), self.screen((x + width, y)))

    def paintEvent(self, event):
        p=QPainter(self); p.fillRect(self.rect(),QColor('#101a25')); p.setRenderHint(QPainter.Antialiasing)
        envelope = getattr(self.owner, 'envelope', None)
        if envelope and self.show_machine:
            bed = machine_bed(envelope, self.owner.preview_stock, support_rail_z=self.owner.support_rail_z)
            p.save()
            p.setOpacity(.45)
            draw_machine(p, envelope, bed, parked_position(envelope, bed), self.screen, (0, 0, 1))
            p.restore()
        origin = self.screen((0, 0))
        p.setPen(QPen(QColor('#344958'), 1))
        p.drawLine(QPointF(0, origin.y()), QPointF(self.width(), origin.y()))
        p.drawLine(QPointF(origin.x(), 0), QPointF(origin.x(), self.height()))
        if envelope:
            (xmin, xmax), (ymin, ymax), _ = envelope.bounds
            a = self.screen((xmin, ymin))
            b = self.screen((xmax, ymax))
            p.setPen(QPen(QColor('#d2a65e'),2,Qt.DashLine)); p.drawRect(QRectF(a.x(),b.y(),b.x()-a.x(),a.y()-b.y()))
        selection = self.owner.selected()
        selected = {node['id'] for node in children([selection])} if selection else set()
        nodes = list(children(self.owner.nodes))
        stock = self.owner.stock_node()
        automatic = self.owner.preview_stock
        if stock is None and automatic is not None:
            stock = {'id': None, 'kind': 'stock', 'offset': (automatic.x, automatic.y, automatic.top),
                     'size': (automatic.width, automatic.height, automatic.thickness)}
        bodies = self.owner.fixtures()
        if stock:
            bodies.append(stock)
        for node in bodies:
            rect = self.stock_rect(node)
            color = QColor(STOCK_COLOR if node['kind'] == 'stock' else FIXTURE_COLOR)
            fill = QColor(color)
            fill.setAlpha(110)
            p.fillRect(rect, fill)
            outline = QColor('#59e4c2') if node['id'] in selected else color.lighter(125)
            p.setPen(QPen(outline, 2))
            p.drawRect(rect)

        draw_elements(p, (node for node in nodes if node['kind'] in ('line', 'image', 'surface', 'model')),
                      self.screen, selected)
        if envelope:
            draw_reference(p, envelope, self.screen)
            draw_work_origins(p, envelope, self.owner.work_offsets, self.screen)
        # Keep the readout clear even when geometry crosses the top of the view.
        p.fillRect(0, 0, self.width(), 54, QColor('#162332'))
        p.setPen(QColor('#f0f7ff'))
        p.drawText(12, 22, 'XY-Draufsicht · mm')
        if envelope:
            x, y, z = envelope.travel
            status = 'Projektmodell' if envelope.work_origin is not None else 'schematisch'
            p.setPen(QColor('#e5ba75'))
            p.drawText(12, 43, f'Arbeitsraum {x:g} \u00d7 {y:g} \u00d7 {z:g} mm \u00b7 {status}')
        if self.start:
            p.setBrush(QColor('#ffbc67')); p.drawEllipse(self.screen(self.start),4,4)
    def mousePressEvent(self,e):
        if e.button() == Qt.RightButton:
            self.right_press = e.position()
            self.last = self.right_press
            return
        if e.button()==Qt.LeftButton and self.owner.drawing:
            pt = self.world(e.position())
            limit = 8. / self.scale
            best = limit
            for node in children(self.owner.nodes):
                if node['kind'] != 'line':
                    continue
                ox, oy, oz = node['offset']
                for x, y, z in node['points']:
                    if abs(z + oz) > 1e-6:
                        continue
                    candidate = [x + ox, y + oy]
                    distance = ((candidate[0] - pt[0])**2 + (candidate[1] - pt[1])**2)**.5
                    if distance < best:
                        best, snapped = distance, candidate
            if best < limit:
                pt = snapped
            if self.start is None: self.start=pt
            else:
                self.owner.add({'id':ident(),'kind':'line','name':'Linie','offset':[*self.start,0.],'points':[[0.,0.,0.],[pt[0]-self.start[0],pt[1]-self.start[1],0.]]}); self.owner.cancel_line()
            self.update(); return
        if e.button() == Qt.LeftButton:
            self.last = e.position() if self.select_at(e.position()) else None

    def select_at(self, position):
        # Select the nearest visible segment; an already selected group stays selected.
        def distance(a,b,q):
            d=b-a; length=d.x()*d.x()+d.y()*d.y()
            t=max(0.,min(1.,((q-a).x()*d.x()+(q-a).y()*d.y())/length)) if length else 0.
            v=q-(a+d*t); return (v.x()*v.x()+v.y()*v.y())**.5
        found=None; best=9.
        for n in children(self.owner.nodes):
            if n['kind'] in ('group', 'stock'):
                continue
            if n['kind'] == 'fixture':
                if self.stock_rect(n).contains(position):
                    found, best = n, 0.
                continue
            o=n['offset']; pts=[self.screen((q[0]+o[0],q[1]+o[1])) for q in n['points']]
            if n['kind'] == 'line':
                edges = [(pts[0], pts[1])]
            elif n['kind'] in ('image', 'surface'):
                edges = zip(pts, pts[1:] + pts[:1])
            else:
                edges = ((pts[i+j], pts[i+(j+1)%3]) for i in range(0,len(pts),3) for j in range(3))
            for a,b in edges:
                dist=distance(a,b,position)
                if dist<best: best=dist; found=n
        stock = self.owner.stock_node()
        if found is None and stock and self.stock_rect(stock).contains(position):
            found = stock
        if found is None:
            return False
        selected = self.owner.selected()
        if not (selected and selected['kind'] == 'group'
                and any(node['id'] == found['id'] for node in children([selected]))):
            self.owner.select_id(found['id'])
        return True

    def mouseMoveEvent(self,e):
        if self.last is None: return
        if e.buttons() & Qt.RightButton and self.right_press is not None:
            if (e.position() - self.right_press).manhattanLength() < QApplication.startDragDistance():
                return
            self.right_press = None
        d=e.position()-self.last; self.last=e.position()
        if e.buttons() & Qt.RightButton:
            self.auto_fit = False
            self.pan += d
        elif e.buttons() & Qt.LeftButton and self.owner.selected():
            node=self.owner.selected(); container=self.owner.container(node['id'])
            if container is not self.owner.nodes:
                node = next(root for root in self.owner.nodes
                            if any(child is node for child in children([root])))
            translate(node, d.x() / self.scale, -d.y() / self.scale, 0)
            self.owner.update_absolute_positions(node)
            self.owner.changed.emit()
        self.update()
    def mouseReleaseEvent(self, e):
        self.last = None
        if e.button() == Qt.RightButton:
            start = self.right_press
            self.right_press = None
            if (start is not None and self.parentWidget() is self.owner
                    and (e.position() - start).manhattanLength() < QApplication.startDragDistance()):
                if not self.owner.drawing:
                    self.select_at(e.position())
                self.owner.show_menu(e.globalPosition().toPoint())

    def contextMenuEvent(self, event):
        if event.reason() == QContextMenuEvent.Keyboard and self.parentWidget() is self.owner:
            self.owner.show_menu(event.globalPos())
        event.accept()

    def wheelEvent(self,e):
        self.auto_fit = False
        old=self.scale; self.scale=max(.02,min(100.,self.scale*1.15**(e.angleDelta().y()/120)))
        pos=e.position()-QPointF(self.width()/2,self.height()/2); self.pan=pos+(self.pan-pos)*(self.scale/old); self.update()


class ElementTree(QTreeWidget):
    origin_column = 4

    def __init__(self, owner):
        super().__init__(); self.owner=owner
        self.setColumnCount(self.origin_column + 1)
        self.setHeaderLabels(['Element', 'X abs. (mm)', 'Y abs. (mm)', 'Z abs. (mm)', 'Nullpunkt'])
        for column in range(1, 4):
            self.headerItem().setToolTip(column, 'Absolute Position ab Maschinenminimum')
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)
        for column in range(1, self.columnCount()):
            self.header().setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.setStyleSheet("""
            QTreeWidget {background:#101a25; color:#e3edf8}
            QTreeWidget::item {padding:5px}
            QTreeWidget::item:selected {background:#265568; color:white}
            QHeaderView::section {background:#293e54; color:#f0f7ff;
                padding:8px; border:0; border-right:1px solid #405872}
        """)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setDragEnabled(True); self.setAcceptDrops(True); self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)

    def add_origin_button(self, item, node):
        button = QToolButton()
        button.setText('→')
        button.setAccessibleName(f"{node['name']} zum aktiven Nullpunkt verschieben")
        button.clicked.connect(lambda: self.owner.move_to_origin(node))
        self.setItemWidget(item, self.origin_column, button)
        self.update_origin_button(item)

    def update_origin_button(self, item):
        envelope = self.owner.envelope
        available = envelope is not None and envelope.work_origin is not None
        button = self.itemWidget(item, self.origin_column)
        button.setEnabled(available)
        button.setToolTip('Zum aktiven Werkstücknullpunkt verschieben' if available
                          else 'Unter Maschine einen Werkstücknullpunkt auswählen.')

    def dropEvent(self, event):
        source=self.owner.selected(); target_item=self.itemAt(event.position().toPoint())
        target_id=target_item.data(0,Qt.UserRole) if target_item else None
        target=next((n for n in self.owner.nodes if n['id']==target_id and n['kind']=='group'),None)
        if target is None and target_item and target_item.parent():
            group_id=target_item.parent().data(0,Qt.UserRole)
            target=next((n for n in self.owner.nodes if n['id']==group_id),None)
        if source and source['kind']!='group' and target is not source:
            self.owner.move_to(source, target); event.acceptProposedAction()
        else: event.ignore()
    def menu(self, pos):
        item = self.itemAt(pos)
        if item is not None:
            self.setCurrentItem(item)
        self.owner.show_menu(self.viewport().mapToGlobal(pos))


class Organizer(QWidget):
    changed = Signal()
    stock_requested = Signal()
    job_requested = Signal()
    model_jobs_requested = Signal()
    support_rail_z = None
    envelope: MachineEnvelope | None = None
    base_plate = None

    def __init__(self,parent=None):
        super().__init__(parent); self.nodes=[]; self.drawing=False
        root = QHBoxLayout(self)
        self.preview_stock = None
        self.work_offsets = {}
        self.canvas = Canvas(self)
        self.canvas_host = QVBoxLayout()
        root.addLayout(self.canvas_host, 1)
        self.canvas_host.addWidget(self.canvas)
        side = QVBoxLayout()
        root.addLayout(side)
        self.tree=ElementTree(self); self.tree.setMinimumWidth(400); side.addWidget(self.tree,1)
        self.tree.currentItemChanged.connect(self.sync_position); self.tree.itemChanged.connect(self.table_changed)
        self.hint = QLabel()
        self.hint.setWordWrap(True); side.addWidget(self.hint)
        self.sync_position()

    def show_menu(self, position):
        menu = QMenu(self)
        selected = self.selected()
        kind = selected['kind'] if selected else None

        lines = menu.addMenu('Linien')
        lines.addAction('Linie zeichnen', self.line)
        lines.addAction('Linien verbinden …', self.combine)
        if self.drawing:
            lines.addAction('Zeichnen abbrechen', self.cancel_line)

        contours = menu.addMenu('Konturen')
        contours.addAction('Kontur importieren …', self.load_contours)
        if kind in ('line', 'surface'):
            target = lines if kind == 'line' else contours
            target.addAction('Position und Drehung …', self.place_selected)

        images = menu.addMenu('Bilder')
        images.addAction('Bild laden …', lambda: self.import_asset(False))
        if kind == 'image':
            images.addAction('Bildbreite einstellen …', self.resize_image)

        models = menu.addMenu('3D-Modelle')
        models.addAction('3D-Modell laden …', self.model)

        stock = menu.addMenu('Rohteil')
        title = 'Rohteil bearbeiten …' if self.stock_node() else 'Rohteil erstellen …'
        stock.addAction(title, lambda: self.stock_requested.emit())
        if kind == 'model':
            stock.addAction('Rohteil mit Aufmaß um Modell …', lambda: self.model_stock(selected))

        fixtures = menu.addMenu('Spannmittel')
        fixtures.addAction('Spannmittel hinzufügen …', lambda: self.edit_fixture())
        if kind == 'fixture':
            fixtures.addAction('Spannmittel bearbeiten …', lambda: self.edit_fixture(selected))

        menu.addSeparator()
        groups = menu.addMenu('Gruppen')
        groups.addAction('Gruppe erstellen', self.group)
        if selected and self.container(selected['id']) is not self.nodes:
            groups.addAction('Aus Gruppe lösen', self.ungroup)

        if selected:
            selection = menu.addMenu('Auswahl')
            selection.addAction('Umbenennen …', self.rename)
            selection.addAction('Löschen …', self.remove)

        machining = menu.addMenu('Bearbeitung')
        machining.addAction('Bearbeitung erstellen …', lambda: self.job_requested.emit())

        if kind in ('model', 'group'):
            machining.addAction('Modell aus Rohteil bearbeiten …', lambda: self.model_jobs_requested.emit())

        view = menu.addMenu('Ansicht')
        if selected:
            view.addAction('Auswahl einpassen', self.canvas.fit_selection)
        machine = view.addAction('Maschine anzeigen')
        machine.setCheckable(True)
        machine.setChecked(self.canvas.show_machine)
        machine.toggled.connect(self.canvas.set_machine_visible)
        menu.exec(position)
        menu.deleteLater()

    def model_stock(self, model):
        from .element_job_dialog import buttons
        from .stock_cam import stock_around

        previous = self.stock_node()
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Rohteil um {model['name']}")
        form = QFormLayout(dialog)
        form.addRow(QLabel("Aufmaß je Seite in Modellkoordinaten"))
        fields = []
        for axis in "XYZ":
            field = QDoubleSpinBox()
            field.setRange(0, 1000)
            field.setDecimals(3)
            field.setSuffix(" mm")
            field.setValue(2.)
            form.addRow(f"Aufmaß {axis}", field)
            fields.append(field)
        note = QLabel()
        form.addRow(note)

        def proposed_stock():
            stock = stock_around(model, [field.value() for field in fields])
            return replace(stock, top=stock.thickness) if self.base_plate else stock

        def preview():
            try:
                stock = proposed_stock()
                note.setText(f"Rohteil   {stock.width:g} × {stock.height:g} × {stock.thickness:g} mm"
                             f"\nUnterseite Z {stock.top-stock.thickness:g} · Oberseite Z {stock.top:g} mm")
            except ValueError as error:
                note.setText(str(error))
        for field in fields:
            field.valueChanged.connect(preview)
        preview()
        if previous:
            form.addRow(QLabel("Übernehmen ersetzt die Maße und Position des vorhandenen Rohteils."))
            if previous.get('on_rails'):
                form.addRow(QLabel("Die bisherige Bindung an die Spannschienen wird dabei gelöst."))
        buttons(dialog, form)
        if not dialog.exec():
            return False
        try:
            stock = proposed_stock()
            blank = stock_element(stock, previous)
            blank.pop('reference_xy', None)
            if previous:
                blank['resolution'] = previous['resolution']
            validate([blank])
        except ValueError as error:
            QMessageBox.warning(self, "Rohteil erstellen", str(error))
            return False
        items = self.container(model['id'])
        if self.base_plate:
            model['offset'][2] = fields[2].value() - min(p[2] for p in model['points'])
        paired = previous is not None and items is not self.nodes and len(items) == 2 and previous in items
        if previous:
            self.container(previous['id']).remove(previous)
        if paired:
            items.append(blank)
        else:
            group = dict(id=ident(), kind='group', name=model['name'] + ' mit Rohteil',
                         offset=list(model['offset']), children=[model, blank])
            items[items.index(model)] = group
        self.refresh(model['id'])
        self.changed.emit()
        return True

    def stock_node(self):
        return next((node for node in children(self.nodes) if node['kind'] == 'stock'), None)

    def fixtures(self):
        fixtures = [node for node in children(self.nodes) if node['kind'] == 'fixture']
        return [self.base_plate, *fixtures] if self.base_plate else fixtures

    def place_models_on_base_plate(self, nodes):
        if not self.base_plate:
            return
        models = [node for node in children(nodes) if node['kind'] == 'model']
        if not models:
            return
        blank = self.stock_node()
        siblings = self.container(blank['id']) if blank else self.nodes
        for model in models:
            bottom = min(point[2] for point in model['points'])
            if blank and siblings is not self.nodes and any(node is model for node in siblings):
                blank_bottom = blank['offset'][2] - blank['size'][2]
                model['offset'][2] = max(-bottom, model['offset'][2] - blank_bottom)
            else:
                model['offset'][2] = -bottom

    def supported_stock_top(self):
        node = self.stock_node()
        if self.base_plate and node:
            return self.envelope.work_origin[2] + node['size'][2]
        if self.support_rail_z is not None and node and node.get('on_rails'):
            return self.support_rail_z + node['size'][2]
        return None

    def align_stock_to_support(self):
        top = self.supported_stock_top()
        if top is None:
            return False
        node = self.stock_node()
        relative_z = node['size'][2] if self.base_plate else top + self.envelope.bounds[2][0]
        if abs(relative_z - node['offset'][2]) < 1e-8:
            return False
        node['offset'][2] = relative_z
        return True

    def set_stock(self, stock, *, on_rails=False, reference_xy=None):
        if self.base_plate:
            stock = replace(stock, top=stock.thickness)
            on_rails = False
        previous = self.stock_node()
        node = stock_element(stock, previous, on_rails=on_rails, reference_xy=reference_xy)
        validate([node])
        if previous is None:
            self.add(node)
        else:
            previous.pop('on_rails', None)
            previous.update(node)
            self.refresh(node['id'])
            self.changed.emit()

    def selected(self):
        item=self.tree.currentItem(); key=item.data(0,Qt.UserRole) if item else None
        return next((n for n in children(self.nodes) if n['id']==key),None)
    def refresh(self,key=None):
        self.tree.blockSignals(True); self.tree.clear()
        def add(items,parent):
            for n in items:
                values = [f'{value:.3f}' for value in self.machine_position(n)]
                icon = {'group': '\u25be', 'line': '\u2571', 'model': '\u25c7', 'stock': '\u25b0', 'fixture': '\u25a0', 'surface': '\u25b1', 'image': '\u25a7'}[n['kind']]
                item = QTreeWidgetItem([f"{icon} {n['name']}", *values])
                item.setData(0, Qt.UserRole, n['id'])
                if parent is None:
                    item.setFlags(item.flags() | Qt.ItemIsEditable)
                parent.addChild(item) if parent else self.tree.addTopLevelItem(item)
                self.tree.add_origin_button(item, n)
                if n['id']==key: self.tree.setCurrentItem(item)
                add(n.get('children',[]),item)
        add(self.nodes,None); self.tree.expandAll(); self.tree.blockSignals(False); self.sync_position()
    def table_changed(self,item,column):
        if column == self.tree.origin_column:
            return
        key=item.data(0,Qt.UserRole)
        node=next((n for n in children(self.nodes) if n['id']==key),None)
        if not node: return
        if column == 0:
            self.refresh(key); return
        if item.parent() or (column == 3 and node['kind'] == 'stock'
                             and (self.base_plate or node.get('on_rails'))):
            self.refresh(key); return
        try:
            import math
            value=float(item.text(column).replace(',', '.'))
            if not isfinite(value) or abs(value)>1000000: raise ValueError()
            axis = column - 1
            delta = [0., 0., 0.]
            delta[axis] = value - self.machine_position(node)[axis]
            translate(node, *delta, keep_stock_z=bool(self.base_plate))
            self.changed.emit()
        except ValueError:
            pass
        self.refresh(key)

    def move_to_origin(self, node):
        if self.envelope is None or self.envelope.work_origin is None:
            return

        x, y, z = node.get('offset', (0., 0., 0.))
        if node['kind'] == 'stock':
            ref_x, ref_y = node.get('reference_xy', (0, 0))
            width, height, _ = node['size']
            x += ref_x * width / 2
            y += ref_y * height / 2
            if self.base_plate or node.get('on_rails'):
                z = 0.
        elif node['kind'] == 'model' and self.base_plate:
            z += min(point[2] for point in node['points'])

        self.select_id(node['id'])
        if x or y or z:
            translate(node, -x, -y, -z, keep_stock_z=bool(self.base_plate))
            self.update_absolute_positions()
            self.changed.emit()

    def move_to(self,node,target):
        if node['kind']=='group' or (target is not None and target['kind']!='group'): return
        old=self.container(node['id']); old.remove(node)
        (target['children'] if target else self.nodes).append(node); self.refresh(node['id']); self.changed.emit()
    def select_id(self,key):
        def visit(item):
            if item.data(0,Qt.UserRole)==key: self.tree.setCurrentItem(item); return True
            return any(visit(item.child(i)) for i in range(item.childCount()))
        for i in range(self.tree.topLevelItemCount()):
            if visit(self.tree.topLevelItem(i)): break
    def add(self, node):
        self.place_models_on_base_plate([node])
        self.nodes.append(node)
        self.refresh(node['id'])
        self.changed.emit()
    def line(self):
        self.drawing = True
        self.canvas.start = None
        self.sync_position()

    def cancel_line(self):
        self.drawing = False
        self.canvas.start = None
        self.sync_position()

    def model(self):
        self.import_asset(True)

    def import_asset(self, model):
        from .element_geometry import import_element
        pattern = '3D-Modelle (*.stl *.obj)' if model else 'Bilder (*.png *.jpg *.jpeg *.bmp *.webp)'
        name, _ = QFileDialog.getOpenFileName(self, 'Element laden', '', pattern)
        if name:
            try:
                node = import_element(name, model)
                validate([node])
                self.add(node)
            except (OSError, ValueError, ImportError) as error:
                QMessageBox.warning(self, 'Import fehlgeschlagen', str(error))

    def load_contours(self):
        from .element_geometry import import_contours

        root = getattr(self.window(), 'root', Path.cwd())
        folder = root / 'XpertMILL-Import'
        name, _ = QFileDialog.getOpenFileName(self, 'XY-Kontur importieren',
                                              str(folder if folder.is_dir() else root),
                                              'NC-Konturen (*.nc *.s4g *.gcode)')
        if not name:
            return
        try:
            nodes = import_contours(name)
            stock = self.stock_node()
            if stock:
                for node in nodes:
                    node['offset'][2] = stock['offset'][2]
            validate(nodes)
            if len(nodes) == 1:
                selected = nodes[0]
            else:
                selected = {'id': ident(), 'kind': 'group', 'name': Path(name).stem,
                            'offset': [0., 0., 0.], 'children': nodes}
            self.add(selected)
            self.canvas.fit_selection()
        except (OSError, ValueError, ImportError) as error:
            QMessageBox.warning(self, 'Konturimport fehlgeschlagen', str(error))

    def place_selected(self):
        from .element_job_dialog import buttons

        node = self.selected()
        if not node or node['kind'] not in ('surface', 'line'):
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f"{node['name']} · Position und Drehung")
        form = QFormLayout(dialog)
        xs, ys, _ = zip(*node['points'])
        references = (tuple(node['points'][0]),
                      ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0.),
                      (min(xs), min(ys), 0.))
        anchor = QComboBox()
        anchor.addItems(['Konturstart', 'Mitte der Konturgrenzen', 'Linke untere Ecke der Konturgrenzen'])
        form.addRow('Bezugspunkt', anchor)
        fields = []
        for axis in 'XYZ':
            field = QDoubleSpinBox()
            field.setRange(-1e6, 1e6)
            field.setDecimals(4)
            form.addRow(f'{axis} des Bezugspunkts (mm)', field)
            fields.append(field)

        def load_position(index):
            for field, offset, reference in zip(fields, node['offset'], references[index]):
                field.setValue(offset + reference)

        load_position(0)
        anchor.currentIndexChanged.connect(load_position)
        angle = QDoubleSpinBox()
        angle.setRange(-360., 360.)
        angle.setDecimals(2)
        form.addRow('Um Bezugspunkt drehen (°)', angle)
        buttons(dialog, form)
        if not dialog.exec():
            return
        ax, ay, az = references[anchor.currentIndex()]
        node['offset'] = [field.value() - reference for field, reference in zip(fields, (ax, ay, az))]
        if angle.value():
            a = radians(angle.value())
            c, s = cos(a), sin(a)
            rotated = [[ax + c*(x-ax) - s*(y-ay), ay + s*(x-ax) + c*(y-ay), z]
                       for x, y, z in node['points']]
            start = rotated[0]
            node['offset'] = [offset + value for offset, value in zip(node['offset'], start)]
            node['points'] = [[value - zero for value, zero in zip(point, start)] for point in rotated]
        self.refresh(node['id'])
        self.canvas.fit_selection()
        self.changed.emit()

    def edit_fixture(self, node=None):
        from .element_job_dialog import buttons

        stock = self.stock_node()
        stock_z = stock['offset'][2] if stock else 0.
        offset = node['offset'] if node else [0., 0., stock_z + 10.]
        size = node['size'] if node else [25., 15., 10.]
        dialog = QDialog(self)
        dialog.setWindowTitle('Spannmittel einrichten')
        form = QFormLayout(dialog)
        name = QLineEdit(node['name'] if node else 'Spannmittel')
        form.addRow('Name', name)
        fields = []
        for index, (label, value) in enumerate(zip(
                ('Linke Kante X', 'Untere Kante Y', 'Oberkante Z', 'Breite X', 'Länge Y', 'Höhe'),
                offset + size)):
            field = QDoubleSpinBox()
            field.setRange(.001 if index >= 3 else -1e6, 1e6)
            field.setDecimals(3)
            field.setSuffix(' mm')
            field.setValue(value)
            form.addRow(label, field)
            fields.append(field)
        controls = buttons(dialog, form)
        name.textChanged.connect(lambda text: controls.button(QDialogButtonBox.Ok).setEnabled(bool(text.strip())))
        if not dialog.exec():
            return
        values = [field.value() for field in fields]
        fixture = {'id': node['id'] if node else ident(), 'kind': 'fixture',
                   'name': name.text().strip(), 'offset': values[:3], 'size': values[3:]}
        validate([fixture])
        if node is None:
            self.add(fixture)
        else:
            node.update(fixture)
            self.refresh(node['id'])
            self.changed.emit()

    def resize_image(self):
        node = self.selected()
        if not node or node['kind'] != 'image':
            return
        old_width = node['points'][1][0] - node['points'][0][0]
        width, accepted = QInputDialog.getDouble(self, 'Bildbreite', 'Breite in mm',
                                                old_width, .01, 2000, 3)
        if accepted:
            scale = width / old_width
            node['points'] = [[x * scale, y * scale, z] for x, y, z in node['points']]
            self.canvas.update()
            self.changed.emit()

    def combine(self):
        from .element_geometry import closed_surface
        lines = [node for node in children(self.nodes) if node['kind'] == 'line']
        if len(lines) < 3:
            QMessageBox.information(self, 'Linien verbinden', 'Mindestens drei Linien anlegen.')
            return
        from .element_job_dialog import choose_elements
        selected = choose_elements(self, lines, [], 'Linien zu Fl\u00e4che verbinden')
        if selected:
            try:
                self.add(closed_surface(selected))
            except ValueError as error:
                QMessageBox.warning(self, 'Linien verbinden', str(error))

    def group(self): self.add({'id':ident(),'kind':'group','name':'Gruppe','offset':[0.,0.,0.],'children':[]})
    def container(self,key,items=None):
        items=self.nodes if items is None else items
        for n in items:
            if n['id']==key: return items
            result=self.container(key,n.get('children',[]))
            if result is not None: return result
        return None
    def reparent(self):
        node=self.selected()
        if not node or node['kind']=='group': return
        blocked={n['id'] for n in children([node])}; groups=[n for n in children(self.nodes) if n['kind']=='group' and n['id'] not in blocked]
        if not groups: QMessageBox.information(self,'Gruppieren','Zuerst eine weitere Gruppe anlegen.'); return
        names=[f"{n['name']}  ·  {n['id'][:6]}" for n in groups]; choice,ok=QInputDialog.getItem(self,'Gruppieren','Zielgruppe:',names,0,False)
        if ok:
            self.container(node['id']).remove(node); groups[names.index(choice)]['children'].append(node); self.refresh(node['id'])
    def ungroup(self):
        n=self.selected()
        if not n: return
        container=self.container(n['id'])
        if container is not self.nodes: container.remove(n); self.nodes.append(n); self.refresh(n['id']); self.changed.emit()
    def rename(self):
        n=self.selected()
        if n:
            name,ok=QInputDialog.getText(self,'Umbenennen','Name:',text=n['name'])
            if ok and name.strip(): n['name']=name.strip(); self.refresh(n['id'])
    def remove(self):
        n=self.selected()
        if n and QMessageBox.question(self,'Löschen',f"„{n['name']}“ einschließlich Inhalt löschen?")==QMessageBox.Yes: self.container(n['id']).remove(n); self.refresh(); self.changed.emit()
    def machine_position(self, node):
        position = node.get('offset', (0., 0., 0.))
        return self.envelope.machine_coordinates(position) if self.envelope else position

    def update_absolute_positions(self, moved=None):
        def update_row(item, node):
            for column, value in enumerate(self.machine_position(node), 1):
                item.setText(column, f'{value:.3f}')
            self.tree.update_origin_button(item)
            for index, child in enumerate(node.get('children', ())):
                update_row(item.child(index), child)

        with QSignalBlocker(self.tree):
            if moved is None:
                for index, node in enumerate(self.nodes):
                    update_row(self.tree.topLevelItem(index), node)
            else:
                update_row(self.tree.topLevelItem(self.nodes.index(moved)), moved)
        self.sync_position()

    def sync_position(self, *_):
        selected = self.selected()
        if self.drawing:
            self.hint.setText('Zwei Punkte in der XY-Ansicht anklicken.')
        elif selected and selected['kind'] == 'surface':
            x, y, z = (offset + point for offset, point in zip(self.machine_position(selected), selected['points'][0]))
            xs, ys, _ = zip(*selected['points'])
            self.hint.setText(f'Kontur {max(xs) - min(xs):.3f} × {max(ys) - min(ys):.3f} mm · '
                              f'Start absolut X {x:.3f} / Y {y:.3f} / Z {z:.3f}')
        else:
            self.hint.setText('Rechtsklick für Werkzeuge · Doppelklick zum Ändern der XYZ-Position')
        self.canvas.update()

    def save(self):
        name,_=QFileDialog.getSaveFileName(self,'Arbeitsraum speichern','','HolzCNC-Geometrie (*.holzgeo)')
        if name:
            try: Path(name).write_text(json.dumps({'version':1,'objects':self.nodes},ensure_ascii=False,indent=2),encoding='utf-8')
            except OSError as e: QMessageBox.warning(self,'Speichern fehlgeschlagen',str(e))
    def load(self):
        name,_=QFileDialog.getOpenFileName(self,'Arbeitsraum öffnen','','HolzCNC-Geometrie (*.holzgeo)')
        if name:
            if self.nodes and QMessageBox.question(self,'Arbeitsraum ?ffnen','Aktuellen Arbeitsraum ersetzen? Ungespeicherte ?nderungen gehen verloren.') != QMessageBox.Yes: return
            try:
                data=json.loads(Path(name).read_text(encoding='utf-8-sig'))
                if data.get('version')!=1: raise ValueError('Unbekanntes Format.')
                validate(data.get('objects'))
                self.nodes = data['objects']
                self.place_models_on_base_plate(self.nodes)
                self.align_stock_to_support()
                self.drawing = False
                self.canvas.start = None
                self.refresh()
                self.changed.emit()
            except (OSError,ValueError,TypeError,AttributeError,RecursionError) as e: QMessageBox.warning(self,'Öffnen fehlgeschlagen',str(e))
