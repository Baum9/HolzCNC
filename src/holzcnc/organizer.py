"""Independent geometry workspace: XY layout, groups and JSON persistence."""
import json
from math import isfinite
from pathlib import Path
from uuid import uuid4
from .material import Stock
from .machine_view import draw_machine, draw_reference, machine_bed, parked_position
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QTreeWidget, QAbstractItemView, QMenu,
    QTreeWidgetItem, QHeaderView, QFileDialog, QMessageBox, QInputDialog, QLabel, QDoubleSpinBox, QFormLayout)


def ident():
    return uuid4().hex


def children(nodes):
    for node in nodes:
        yield node
        yield from children(node.get('children', []))


def translate(node, dx, dy, dz):
    if node['kind'] == 'group':
        node['offset'] = [v + d for v, d in zip(node.get('offset', [0., 0., 0.]), (dx, dy, dz))]
        for child in node['children']:
            translate(child, dx, dy, dz)
    else:
        node['offset'] = [v + d for v, d in zip(node['offset'], (dx, dy, dz))]


def stock_element(stock, previous=None):
    return {
        'id': previous['id'] if previous else ident(),
        'kind': 'stock',
        'name': previous['name'] if previous else 'Rohteil',
        'offset': [stock.x, stock.y, stock.top],
        'size': [stock.width, stock.height, stock.thickness],
        'resolution': stock.resolution,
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
            if not isinstance(n, dict) or n.get('kind') not in ('group', 'line', 'model', 'stock', 'image', 'surface') or not isinstance(n.get('name'), str) or not n['name'].strip() or not isinstance(n.get('id'), str) or n['id'] in seen:
                raise ValueError('Ungültiges Objekt oder doppelte ID.')
            seen.add(n['id'])
            if n['kind'] == 'group':
                if not isinstance(n.get('children'), list): raise ValueError('Ungültige Gruppe.')
                walk(n['children'], depth+1)
            else:
                if not isinstance(n.get('offset'), list) or len(n['offset']) != 3 or not all(type(v) in (float,int) and isfinite(v) for v in n['offset']): raise ValueError('Ungültiger Versatz.')
                if n['kind'] == 'stock':
                    size = n.get('size')
                    if (has_stock or not isinstance(size, list) or len(size) != 3
                            or any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in size)
                            or type(n.get('resolution')) is not int or n['resolution'] not in (192, 384, 768)):
                        raise ValueError('Ein Rohteil mit positiven Abmessungen und g?ltiger Aufl?sung erforderlich.')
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
    def __init__(self, owner):
        super().__init__(); self.owner=owner; self.scale=2.; self.pan=QPointF(); self.last=None; self.start=None; self.auto_fit=True; self.setMinimumSize(400,300)
        self.show_machine = True
        self.setToolTip('XY-Draufsicht: Objekt auswählen und mit links verschieben; rechts Ansicht verschieben; Mausrad zoomt. Linie: zwei Punkte anklicken.')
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
            self.scale=max(.02,min((self.width()-60)/x,(self.height()-80)/y))
            (xmin, xmax), (ymin, ymax), _ = self.owner.envelope.bounds
            self.pan = QPointF(-(xmin+xmax)*self.scale/2, (ymin+ymax)*self.scale/2)
            self.update()
    def set_machine_visible(self, visible):
        self.show_machine = visible
        self.auto_fit = True
        self.fit_envelope()

    def stock_rect(self, node):
        x, y, _ = node['offset']
        width, height, _ = node['size']
        return QRectF(self.screen((x, y + height)), self.screen((x + width, y)))

    def paintEvent(self, event):
        p=QPainter(self); p.fillRect(self.rect(),QColor('#101a25')); p.setRenderHint(QPainter.Antialiasing)
        envelope = getattr(self.owner, 'envelope', None)
        if envelope and self.show_machine:
            bed = machine_bed(envelope)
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
        selected=set(n['id'] for n in children([self.owner.selected()]) if n) if self.owner.selected() else set()
        stock = self.owner.stock_node()
        if stock:
            rect = self.stock_rect(stock)
            p.fillRect(rect, QColor(151, 110, 67, 110))
            p.setPen(QPen(QColor('#59e4c2' if stock['id'] in selected else '#c79b6a'), 2))
            p.drawRect(rect)
        for n in children(self.owner.nodes):
            if n['kind'] in ('group', 'stock'): continue
            offset=n['offset']; pts=[self.screen((q[0]+offset[0],q[1]+offset[1])) for q in n['points']]
            p.setPen(QPen(QColor('#59e4c2' if n['id'] in selected else '#91bdec'),2 if n['id'] in selected else 1))
            if n['kind']=='line': p.drawLine(pts[0],pts[1])
            elif n['kind'] in ('image', 'surface'):
                from PySide6.QtGui import QPolygonF
                color = QColor('#59e4c2' if n['id'] in selected else '#91bdec')
                color.setAlpha(45)
                p.setBrush(color)
                p.drawPolygon(QPolygonF(pts))
                p.setBrush(Qt.NoBrush)
            else:
                for i in range(0,len(pts),3):
                    p.drawLine(pts[i],pts[i+1]); p.drawLine(pts[i+1],pts[i+2]); p.drawLine(pts[i+2],pts[i])
        if envelope:
            draw_reference(p, envelope, self.screen)
        # Keep the readout clear even when geometry crosses the top of the view.
        p.fillRect(0, 0, self.width(), 54, QColor('#162332'))
        p.setPen(QColor('#f0f7ff'))
        p.drawText(12, 22, 'XY-Draufsicht | mm')
        if envelope:
            x, y, z = envelope.travel
            status = 'Projektmodell' if envelope.work_origin is not None else 'schematisch'
            p.setPen(QColor('#e5ba75'))
            p.drawText(12, 43, f'Arbeitsraum {x:g} \u00d7 {y:g} \u00d7 {z:g} mm \u00b7 {status}')
        if self.start:
            p.setBrush(QColor('#ffbc67')); p.drawEllipse(self.screen(self.start),4,4)
    def mousePressEvent(self,e):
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
                self.owner.add({'id':ident(),'kind':'line','name':'Linie','offset':[*self.start,0.],'points':[[0.,0.,0.],[pt[0]-self.start[0],pt[1]-self.start[1],0.]]}); self.start=None; self.owner.drawing=False; self.owner.hint.setText('Objekt auswählen und verschieben.')
            self.update(); return
        if e.button()==Qt.LeftButton:
            # Select the nearest visible segment; an already selected group stays selected.
            def distance(a,b,q):
                d=b-a; length=d.x()*d.x()+d.y()*d.y()
                t=max(0.,min(1.,((q-a).x()*d.x()+(q-a).y()*d.y())/length)) if length else 0.
                v=q-(a+d*t); return (v.x()*v.x()+v.y()*v.y())**.5
            found=None; best=9.
            for n in children(self.owner.nodes):
                if n['kind'] in ('group', 'stock'): continue
                o=n['offset']; pts=[self.screen((q[0]+o[0],q[1]+o[1])) for q in n['points']]
                if n['kind'] == 'line':
                    edges = [(pts[0], pts[1])]
                elif n['kind'] in ('image', 'surface'):
                    edges = zip(pts, pts[1:] + pts[:1])
                else:
                    edges = ((pts[i+j], pts[i+(j+1)%3]) for i in range(0,len(pts),3) for j in range(3))
                for a,b in edges:
                    dist=distance(a,b,e.position())
                    if dist<best: best=dist; found=n
            stock = self.owner.stock_node()
            if found is None and stock and self.stock_rect(stock).contains(e.position()):
                found = stock
            selected=self.owner.selected()
            if found and not (selected and selected['kind']=='group' and found['id'] in {n['id'] for n in children([selected])}): self.owner.select_id(found['id'])
        self.last=e.position()
    def mouseMoveEvent(self,e):
        if self.last is None: return
        d=e.position()-self.last; self.last=e.position()
        if e.buttons() & Qt.RightButton:
            self.auto_fit = False
            self.pan += d
        elif e.buttons() & Qt.LeftButton and self.owner.selected():
            node=self.owner.selected(); container=self.owner.container(node['id'])
            if container is not self.owner.nodes:
                node=next(n for n in self.owner.nodes if n.get('children') is container)
            translate(node,d.x()/self.scale,-d.y()/self.scale,0); self.owner.sync_position(); self.owner.changed.emit()
        self.update()
    def mouseReleaseEvent(self,e): self.last=None
    def wheelEvent(self,e):
        self.auto_fit = False
        old=self.scale; self.scale=max(.02,min(100.,self.scale*1.15**(e.angleDelta().y()/120)))
        pos=e.position()-QPointF(self.width()/2,self.height()/2); self.pan=pos+(self.pan-pos)*(self.scale/old); self.update()


class ElementTree(QTreeWidget):
    def __init__(self, owner):
        super().__init__(); self.owner=owner
        self.setColumnCount(4); self.setHeaderLabels(['Element', 'X (mm)', 'Y (mm)', 'Z (mm)'])
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)
        for column in range(1, 4):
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
        menu=QMenu(self)
        selected = self.owner.selected()
        if selected and selected['kind'] == 'image':
            menu.addAction('Bildbreite einstellen', self.owner.resize_image)
        for title, action in [('Gruppe erstellen',self.owner.group),('Aus Gruppe l?sen',self.owner.ungroup),('Umbenennen',self.owner.rename),('L?schen',self.owner.remove)]:
            menu.addAction(title,action)
        menu.exec(self.viewport().mapToGlobal(pos))


class Organizer(QWidget):
    changed = Signal()
    def __init__(self,parent=None):
        super().__init__(parent); self.nodes=[]; self.drawing=False
        root = QHBoxLayout(self)
        self.canvas = Canvas(self)
        self.canvas_host = QVBoxLayout()
        root.addLayout(self.canvas_host, 1)
        self.canvas_host.addWidget(self.canvas)
        side=QVBoxLayout(); root.addLayout(side); self.actions=QVBoxLayout()
        side.addLayout(self.actions)
        self.tree=ElementTree(self); self.tree.setMinimumWidth(400); side.addWidget(self.tree,1)
        self.tree.currentItemChanged.connect(self.sync_position); self.tree.itemChanged.connect(self.table_changed)
        self.hint=QLabel('Rechtsklick f\u00fcr Gruppen \u00b7 Doppelklick auf XYZ zum Bearbeiten')
        self.hint.setWordWrap(True); side.addWidget(self.hint)
        self.sync_position()
    def stock_node(self):
        return next((node for node in children(self.nodes) if node['kind'] == 'stock'), None)

    def set_stock(self, stock):
        previous = self.stock_node()
        node = stock_element(stock, previous)
        validate([node])
        if previous is None:
            self.add(node)
        else:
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
                position=n.get('offset',[0.,0.,0.]); values=[] if parent else [f'{v:.3f}' for v in position]
                icon = {'group': '\u25be', 'line': '\u2571', 'model': '\u25c7', 'stock': '\u25b0', 'surface': '\u25b1', 'image': '\u25a7'}[n['kind']]
                item = QTreeWidgetItem([f"{icon} {n['name']}", *values])
                item.setData(0,Qt.UserRole,n['id']); item.setFlags(item.flags() | Qt.ItemIsEditable)
                parent.addChild(item) if parent else self.tree.addTopLevelItem(item)
                if n['id']==key: self.tree.setCurrentItem(item)
                add(n.get('children',[]),item)
        add(self.nodes,None); self.tree.expandAll(); self.tree.blockSignals(False); self.canvas.update()
    def table_changed(self,item,column):
        key=item.data(0,Qt.UserRole)
        node=next((n for n in children(self.nodes) if n['id']==key),None)
        if not node: return
        if column == 0:
            self.refresh(key); return
        if item.parent():
            self.refresh(key); return
        try:
            import math
            value=float(item.text(column).replace(',', '.'))
            if not isfinite(value) or abs(value)>1000000: raise ValueError()
            delta=[0.,0.,0.]; delta[column-1]=value-node.get('offset',[0.,0.,0.])[column-1]
            translate(node,*delta)
            self.changed.emit()
        except ValueError:
            pass
        self.refresh(key)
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
    def add(self,n): self.nodes.append(n); self.refresh(n['id']); self.changed.emit()
    def line(self): self.drawing=True; self.canvas.start=None; self.hint.setText('Zwei Punkte in der XY-Ansicht anklicken.'); self.canvas.update()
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
    def sync_position(self,*args):
        item=self.tree.currentItem()
        if item:
            node=self.selected()
            if item.parent(): item=item.parent(); node=next((n for n in self.nodes if n['id']==item.data(0,Qt.UserRole)),None)
            if node:
                self.tree.blockSignals(True)
                for i,v in enumerate(node.get('offset',[0.,0.,0.]),1): item.setText(i,f'{v:.3f}')
                self.tree.blockSignals(False)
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
                validate(data.get('objects')); self.nodes=data['objects']; self.drawing=False; self.canvas.start=None; self.refresh(); self.changed.emit()
            except (OSError,ValueError,TypeError,AttributeError,RecursionError) as e: QMessageBox.warning(self,'Öffnen fehlgeschlagen',str(e))
