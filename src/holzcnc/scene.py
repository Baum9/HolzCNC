from math import cos, sin, radians
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import QWidget


class View(QWidget):
    cutter = None
    material_mode = False
    material_key = None
    rotated = Signal()
    presets = {"ISO": (-35, 32), "XY": (0, 90), "XZ": (0, 0), "YZ": (90, 0)}

    def __init__(self):
        super().__init__()
        self.sim = None
        self.stock = True
        self.tool = True
        self.set_plane("ISO")

    def set_plane(self, name):
        if name in self.presets:
            self.yaw, self.pitch = self.presets[name]
        self.plane = name
        self.fit()

    def fit(self):
        self.zoom = 1.
        self.pan = QPointF()
        self.update()

    def set_job(self, sim):
        self.cache_key = None
        self.sim = sim
        self.path = [sim.moves[0].start] + [move.end for move in sim.moves]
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
        if self.material_mode:
            from .material_view import draw_material
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            draw_material(self,p)
        elif self.sim:
            self.draw(p)
        p.end()

    def draw(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        a, b = radians(self.yaw), radians(self.pitch)
        ca, sa, cb, sb = cos(a), sin(a), cos(b), sin(b)
        x0, y0, x1, y1 = self.bounds
        u = self.span


        def project(pt):
            x, y, z = pt
            return QPointF(x*ca+y*sa, (x*sa-y*ca)*sb-z*cb)

        # Fit a bounding box that includes the stock, table and cutter.
        margin = .19*u
        zs = self.zrange
        corners = [project((x,y,z)) for x in (x0-margin,x1+margin)
                   for y in (y0-margin,y1+margin)
                   for z in (min(-.2*u,min(zs)),max(zs)+.3*u)]
        xs, ys = [q.x() for q in corners], [q.y() for q in corners]
        scale = self.zoom * min((self.width()-60)/(max(xs)-min(xs)),
                                (self.height()-80)/(max(ys)-min(ys)))
        origin = QPointF(self.width()/2,self.height()/2) + self.pan
        origin -= QPointF((min(xs)+max(xs))/2,(min(ys)+max(ys))/2)*scale

        def screen(pt):
            return origin + project(pt)*scale

        def line(a, b, color, width=1, dash=False):
            pen = QPen(QColor(color),width)
            if dash:
                pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.drawLine(a,b)

        def slab(pad, top, bottom, colors):
            ring = [(x0-pad,y0-pad),(x1+pad,y0-pad),(x1+pad,y1+pad),(x0-pad,y1+pad)]
            def face(points, color):
                p.setPen(QPen(QColor("#162536"),1))
                p.setBrush(QColor(color))
                p.drawPolygon(QPolygonF([screen(pt) for pt in points]))
            for i, visible in enumerate((ca,sa,-ca,-sa)):
                if visible > 0:
                    v, w = ring[i], ring[(i+1)%4]
                    face([(*v,top),(*w,top),(*w,bottom),(*v,bottom)],colors[1+i%2])
            face([(*v,top if sb >= 0 else bottom) for v in ring],colors[0])

        key = (self.size(), self.yaw, self.pitch, self.zoom, self.pan.x(),
               self.pan.y(), self.stock, self.devicePixelRatioF())
        canvas = p
        if key != self.cache_key or self.painted > self.sim.index:
            ratio = self.devicePixelRatioF()
            self.layer = QPixmap(self.size()*ratio)
            self.layer.setDevicePixelRatio(ratio)
            self.layer.fill(QColor("#101a25"))
            p = QPainter(self.layer)
            p.setRenderHint(QPainter.Antialiasing)
            if self.stock:
                slab(margin,-.14*u,-.2*u,("#354c60","#263849","#213143"))
                if sb > 0:
                    for k in range(1,14):
                        x = x0-margin+(x1-x0+2*margin)*k/14
                        line(screen((x,y0-margin,-.14*u)),screen((x,y1+margin,-.14*u)),"#1d3042",2)
                slab(.075*u,0,-.14*u,("#785a40","#58402e","#463426"))
    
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
        tip = screen(self.sim.position)
        if not self.sim.manual and self.sim.local:
            line(pts[self.sim.index],tip,"#40e1bd",3)
        if self.tool and self.cutter:
            self.draw_cutter(p,tip,scale,sb,cb)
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
            d = project(vector)
            if d.manhattanLength() > .15:
                line(anchor,anchor+d*27,color,2)
                p.drawText(anchor+d*38+QPointF(-4,5),axis)
        p.setPen(QColor("#cad9e8"))
        p.drawText(16,25,f"{self.plane}   /   Bahn   {x1-x0:.2f} × {y1-y0:.2f} mm (XY)")

    def draw_cutter(self,p,tip,scale,sb,cb):
        import numpy as np
        import cv2
        from PySide6.QtGui import QLinearGradient
        tool = self.cutter
        r = tool.radius
        radii = np.linspace(0,r,32)
        h = tool.height(radii)
        radii = np.append(radii,r)[:,None]
        h = np.append(h,h[-1]+1.6*r)[:,None]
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
