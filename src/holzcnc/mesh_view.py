"""Orthographic inspection of the original mesh, independent of CAM scaling."""
import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter,QPolygonF,QColor
from PySide6.QtWidgets import QWidget


class MeshView(QWidget):
    def __init__(self,triangles):
        super().__init__()
        self.setFixedSize(460,360)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("Ziehen zum Drehen. Doppelklick stellt die Ansicht zurück.")
        self.points = triangles
        self.orient(0)

    def orient(self,index):
        order = [(0,1,2),(1,2,0),(2,0,1)][index]
        data = self.points[:,:,list(order)]
        low,high = data.min(axis=(0,1)),data.max(axis=(0,1))
        self.coords = (data-(low+high)/2)/max(np.linalg.norm(high-low),1e-12)
        self.reset()

    def reset(self):
        self.azimuth,self.elevation = -.55,.6
        self.update()

    def mousePressEvent(self,event):
        self.last = event.position()

    def mouseMoveEvent(self,event):
        delta = event.position()-self.last
        self.last = event.position()
        self.azimuth += delta.x()*.012
        self.elevation += delta.y()*.012
        self.update()

    def mouseDoubleClickEvent(self,event):
        self.reset()

    def paintEvent(self,event):
        p = QPainter(self)
        p.fillRect(self.rect(),QColor("#101a25"))
        p.setPen(Qt.NoPen)
        a,b = self.azimuth,self.elevation
        c,s,d,t = np.cos(a),np.sin(a),np.cos(b),np.sin(b)
        matrix = np.array([[c,s,0],[s*t,-c*t,-d],[s*d,-c*d,t]])
        points = self.coords @ matrix.T
        normals = np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
        light = abs(normals @ np.array([-.35,-.65,.67]))/np.maximum(np.linalg.norm(normals,axis=1),1e-15)
        palette = [QColor(30+i,82+i,95+i) for i in range(151)]
        xy = points[:,:,:2]*314 + [230,180]
        colors = np.clip(light*150,0,150).astype(int)
        for i in np.argsort(points[:,:,2].mean(axis=1)):
            p.setBrush(palette[colors[i]])
            p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in xy[i]]))
        p.setPen(QColor("#deebfa"))
        p.drawText(12,24,f"Original   /   {len(points)} Dreiecke")
        p.drawText(12,345,"Ziehen zum Drehen   ·   Doppelklick zum Zurücksetzen")
        p.end()
