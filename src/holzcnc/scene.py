from itertools import product
from math import cos, sin, radians
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import QWidget
from .machine_view import (FIXTURE_COLOR, STOCK_COLOR, draw_elements, draw_machine,
                           draw_position_marker, draw_reference, draw_setup_bodies, draw_tool_setter,
                           draw_work_origins, machine_bed, machine_corners, parked_position)
from .work_offsets import coordinates


class View(QWidget):
    cutter = None
    envelope = None
    machine_stock = None
    machine_origins = None
    tool_setter_position = None
    support_rail_z = None
    mounted_tool = None
    fixtures = ()
    elements = ()
    element_corners = ()
    show_envelope = False
    material_mode = False
    material_key = None
    rotated = Signal()
    presets = {"ISO": (-35, 32), "XY": (0, 90), "XZ": (0, 0), "YZ": (90, 0)}

    def __init__(self, machine_only=False):
        super().__init__()
        self.sim = None
        self.machine_only = machine_only
        self.show_machine = True
        self.stock = True
        self.tool = True
        self.set_plane("ISO")

    def set_plane(self, name):
        self.plane = name
        if name in self.presets:
            self.yaw, self.pitch = self.presets[name]
            self.fit()

    def fit(self):
        self.zoom = 1.
        self.pan = QPointF()
        self.update()

    def set_job(self, sim):
        self.cache_key = None
        self.sim = sim
        self.path = [sim.position] + [move.end for move in sim.moves]
        x, y, z = zip(*self.path)
        self.zrange = min(z), max(z)
        self.span = max(30, max(x)-min(x), max(y)-min(y), max(z)-min(z))
        self.bounds = (min(x), min(y), max(x), max(y))
        self.fit()

    def mousePressEvent(self, event):
        self.last = event.position()

    def mouseMoveEvent(self, event):
        delta = event.position() - self.last
        self.last = event.position()
        if event.buttons() & Qt.LeftButton:
            self.yaw = (self.yaw - delta.x()*.45) % 360
            self.pitch = min(90, max(0 if self.material_mode else -90, self.pitch + delta.y()*.45))
            self.plane = "Frei"
            self.rotated.emit()
        else:
            self.pan += delta
        self.update()

    def wheelEvent(self, event):
        old = self.zoom
        self.zoom = max(.1, min(30, old * 1.15**(event.angleDelta().y()/120)))
        offset = event.position() - QPointF(self.width()/2, self.height()/2)
        self.pan = offset + (self.pan-offset)*(self.zoom/old)
        self.update()

    def mouseDoubleClickEvent(self, event):
        self.fit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#101a25"))
        if self.machine_only and self.envelope:
            p.setRenderHint(QPainter.Antialiasing)
            bed = self.machine_bed_z(self.machine_stock)
            position = self.machine_position(bed)
            bodies = self.setup_bodies(self.machine_stock)
            corners = [*machine_corners(self.envelope, bed), *self.setup_corners(bodies),
                       *self.element_corners]
            screen, scale, camera = self.projection(corners)
            draw_machine(p, self.envelope, bed, position, screen, camera, parts=(0,))
            draw_setup_bodies(p, bodies, screen, camera)
            if self.tool_setter_position is not None:
                probe_tip = self.absolute_to_scene(self.tool_setter_position)
                draw_tool_setter(p, probe_tip, bed, screen, camera)
            draw_machine(p, self.envelope, bed, position, screen, camera, parts=(1, 2, 3))
            draw_reference(p, self.envelope, screen)
            if self.mounted_tool is not None:
                pitch = radians(self.pitch)
                self.draw_cutter(p, screen(position), scale, sin(pitch), cos(pitch),
                                 tool=self.mounted_tool, preview_length=12.)
                draw_position_marker(p, screen(position), f"T{self.mounted_tool.number:02}", "#8fd0ff")
            draw_elements(p, self.elements, screen)
            draw_work_origins(p, self.envelope, self.machine_origins or {}, screen)
            p.setPen(QColor("#cad9e8"))
            p.drawText(16, 25, f"{self.plane}   /   Maschinenmodell")
            if self.support_rail_z is not None:
                p.drawText(16, 67, f"Spannschienen · absolut Z{self.support_rail_z:g} mm")
            if self.envelope.work_origin is not None:
                name = self.envelope.active_origin or "Projekt-Nullpunkt"
                p.drawText(16, 46, f"{name}  ·  {coordinates(self.envelope.work_origin)} mm")
        elif self.material_mode and self.machine_stock is not None:
            from .material_view import draw_material
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            draw_material(self,p)
        elif self.sim:
            self.draw(p)
        p.end()

    def absolute_to_scene(self, position):
        return tuple(value + lower for value, (lower, _) in zip(position, self.envelope.bounds))

    def machine_bed_z(self, stock):
        return machine_bed(self.envelope, stock, support_rail_z=self.support_rail_z)

    def projection(self, corners):
        a, b = radians(self.yaw), radians(self.pitch)
        ca, sa, cb, sb = cos(a), sin(a), cos(b), sin(b)

        def project(pt):
            x, y, z = pt
            return QPointF(x*ca+y*sa, (x*sa-y*ca)*sb-z*cb)

        points = [project(pt) for pt in corners]
        xs, ys = [q.x() for q in points], [q.y() for q in points]
        scale = self.zoom * min((self.width()-60)/max(1, max(xs)-min(xs)),
                                (self.height()-80)/max(1, max(ys)-min(ys)))
        origin = QPointF(self.width()/2, self.height()/2) + self.pan
        origin -= QPointF((min(xs)+max(xs))/2, (min(ys)+max(ys))/2)*scale

        def screen(pt):
            return origin + project(pt)*scale

        return screen, scale, (sa*cb, -ca*cb, sb)

    def machine_position(self, bed):
        if self.sim and (self.sim.moves or self.sim.manual):
            return self.sim.position
        return parked_position(self.envelope, bed)

    def draw_envelope(self, painter, screen):
        pen = QPen(QColor("#d2a65e"), 1, Qt.DashLine)
        painter.setPen(pen)
        for axis in range(3):
            other = [i for i in range(3) if i != axis]
            for pair in product(*(self.envelope.bounds[i] for i in other)):
                a = [0., 0., 0.]
                for i, value in zip(other, pair):
                    a[i] = value
                b = a.copy()
                a[axis], b[axis] = self.envelope.bounds[axis]
                painter.drawLine(screen(a), screen(b))

    def setup_bodies(self, stock):
        fixtures = [(body, FIXTURE_COLOR) for body in self.fixtures]
        return ([(stock, STOCK_COLOR)] if stock else []) + fixtures

    @staticmethod
    def setup_corners(bodies):
        for body, _ in bodies:
            yield from product((body.x, body.x + body.width),
                               (body.y, body.y + body.height),
                               (body.top - body.thickness, body.top))

    def draw(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        a, b = radians(self.yaw), radians(self.pitch)
        ca, sa, cb, sb = cos(a), sin(a), cos(b), sin(b)
        x0, y0, x1, y1 = self.bounds
        u = self.span
        margin = .19*u
        zs = self.zrange
        corners = list(product((x0-margin, x1+margin), (y0-margin, y1+margin),
                               (min(-.2*u, min(zs)), max(zs)+.3*u)))
        stock = self.machine_stock if self.stock else None
        bodies = self.setup_bodies(stock)
        corners.extend(self.setup_corners(bodies))
        corners.extend(self.element_corners)
        envelope = self.envelope
        if envelope and envelope.work_origin is not None:
            corners.append((0., 0., 0.))
        model = envelope is not None and self.show_machine
        if self.show_envelope and envelope:
            corners.extend(product(*envelope.bounds))
        if model:
            bed = self.machine_bed_z(self.machine_stock)
            corners.extend(machine_corners(envelope, bed))
        screen, scale, camera = self.projection(corners)

        def line(a, b, color, width=1, dash=False):
            pen = QPen(QColor(color),width)
            if dash:
                pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.drawLine(a,b)

        key = (self.size(), self.yaw, self.pitch, self.zoom, self.pan.x(),
               self.pan.y(), self.stock, self.devicePixelRatioF(),
               self.show_envelope, self.show_machine, self.envelope,
               self.machine_stock if model else None, stock, self.fixtures)
        canvas = p
        if key != self.cache_key or self.painted > self.sim.index:
            ratio = self.devicePixelRatioF()
            self.layer = QPixmap(self.size()*ratio)
            self.layer.setDevicePixelRatio(ratio)
            self.layer.fill(QColor("#101a25"))
            p = QPainter(self.layer)
            p.setRenderHint(QPainter.Antialiasing)
            if model:
                draw_machine(p, envelope, bed, (0, 0, 0), screen, camera, parts=(0,))
            draw_setup_bodies(p, bodies, screen, camera)
            draw_elements(p, self.elements, screen)

            if envelope and self.show_envelope:
                self.draw_envelope(p, screen)
            self.pts = [screen(pt) for pt in self.path]
            for i, move in enumerate(self.sim.moves):
                line(self.pts[i],self.pts[i+1],"#ffb85c" if move.rapid else "#99ceff",2,move.rapid)
            p.end()
            self.cache_key = key
            self.painted = 0

        pts = self.pts
        if self.painted < self.sim.index:
            p = QPainter(self.layer)
            p.setRenderHint(QPainter.Antialiasing)
            for i in range(self.painted,self.sim.index):
                line(pts[i],pts[i+1],"#40e1bd",3)
            self.painted = self.sim.index
            p.end()
        p = canvas
        p.drawPixmap(0,0,self.layer)
        if model:
            # The translucent overlay keeps the toolpath readable through the portal.
            p.save()
            p.setOpacity(.84)
            position = self.machine_position(bed)
            draw_machine(p, envelope, bed, position, screen, camera, parts=(1, 2, 3))
            p.restore()
        if envelope and (model or self.show_envelope):
            draw_reference(p, envelope, screen)
        draw_work_origins(p, envelope, self.machine_origins or {}, screen)
        if not self.sim.moves and not self.sim.manual:
            return

        tip = screen(self.sim.position)
        if not self.sim.manual and self.sim.local:
            line(pts[self.sim.index],tip,"#40e1bd",3)
        if self.tool and self.cutter:
            self.draw_cutter(p,tip,scale,sb,cb)
        elif self.tool and model:
            x, y, z = self.sim.position
            line(tip, screen((x, y, z+13)), "#dce8f5", 2)
        elif self.tool:
            x,y,z = self.sim.position
            neck = screen((x,y,z+.13*u))
            end = screen((x,y,z+.26*u))
            line(tip, neck, "#dce8f5", max(3,scale*u*.024))
            line(neck, end, "#7792ab", max(8,scale*u*.095))
            line(neck, end, "#c2d5e5", max(3,scale*u*.044))
        p.setPen(QPen(QColor("white"),2))
        p.setBrush(QColor("#12ac98"))
        marker = 2 if self.tool and self.cutter else 5
        p.drawEllipse(tip,marker,marker)
        anchor = QPointF(53,self.height()-55)
        for axis, vector, color in zip("XYZ",[(1,0,0),(0,1,0),(0,0,1)],
                                       ["#ff907a","#55dfbf","#82bcff"]):
            d = (screen(vector) - screen((0, 0, 0))) / scale
            if d.manhattanLength() > .15:
                line(anchor,anchor+d*27,color,2)
                p.drawText(anchor+d*38+QPointF(-4,5),axis)
        p.setPen(QColor("#cad9e8"))
        p.drawText(16,25,f"{self.plane}   /   Bahn   {x1-x0:.2f} × {y1-y0:.2f} mm (XY)")

    def draw_cutter(self, p, tip, scale, sb, cb, *, tool=None, preview_length=0.):
        import numpy as np
        import cv2
        from PySide6.QtGui import QLinearGradient
        tool = tool or self.cutter
        r = tool.radius
        radii = np.linspace(0,r,32)
        h = tool.height(radii)
        radii = np.append(radii,r)[:,None]
        h = np.append(h, max(preview_length, h[-1] + 1.6*r))[:, None]
        angle = np.linspace(0,2*np.pi,48)
        x = radii*np.cos(angle)
        y = radii*np.sin(angle)*sb-h*cb
        points = np.column_stack((x.ravel(),y.ravel())).astype(np.float32)
        hull = cv2.convexHull(points).reshape(-1,2)
        gradient = QLinearGradient(tip.x()-r*scale,0,tip.x()+r*scale,0)
        for pos,color in [(0,"#406078"),(.36,"#dae9fa"),(1,"#517085")]:
            gradient.setColorAt(pos,QColor(color))
        p.setBrush(gradient)
        p.setPen(QPen(QColor("#55dfbf"),1))
        p.drawPolygon(QPolygonF([tip+QPointF(float(x)*scale,float(y)*scale) for x,y in hull]))
