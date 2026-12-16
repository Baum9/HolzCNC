"""Display geometry of the Basic 540, based on the assembly manual cover.

The machine envelope supplies travel and origin. Housing and mount dimensions
are illustrative and are used only for drawing.
"""
from functools import lru_cache
from itertools import product
from math import cos, pi, sin, sqrt

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPen, QPolygonF


BLUE = "#1878bf"
ALUMINIUM = "#a9becb"
STEEL = "#849caf"
BLACK = "#303b47"
RUBBER = "#222c35"


def solid(faces, mesh, color):
    faces.extend((tuple(points), color) for points in mesh)


def prism(faces, ring, lo, hi, color, axis=2):
    def point(v, u):
        if axis == 0:
            return u, *v
        return (*v[:1], u, *v[1:]) if axis == 1 else (*v, u)

    bottom = [point(v, lo) for v in ring]
    top = [point(v, hi) for v in ring]
    if axis == 1:
        bottom.reverse()
        top.reverse()
    solid(faces, [bottom[::-1], top, *(
        (bottom[i-1], bottom[i], top[i], top[i-1]) for i in range(len(ring))
    )], color)


def box(faces, x, y, z, width, depth, height, color):
    prism(faces, ((x, y), (x+width, y), (x+width, y+depth), (x, y+depth)),
          z, z+height, color)


def tube(faces, center, lo, hi, radius, color, axis=2, sides=12):
    a, b = center
    ring = [(a+radius*cos(i*2*pi/sides), b+radius*sin(i*2*pi/sides)) for i in range(sides)]
    prism(faces, ring, lo, hi, color, axis)


@lru_cache(maxsize=24)
def machine_parts(bounds, bed):
    """Build the frame, X portal, Y carriage and Z spindle in their local coordinates."""
    (x0, x1), (y0, y1), _ = bounds
    left, right = y0-44, y1+44
    length, width = x1-x0+126, right-left
    start, end = x0-63, x1+63
    frame, portal, carriage, spindle = [], [], [], []

    for y in (left-10, right-30):
        box(frame, start, y, bed-56, length, 40, 13, ALUMINIUM)
        box(frame, start+7, y+6, bed-43, length-14, 28, 27, STEEL)
        box(frame, start, y+3, bed-19, length, 34, 30, BLUE)
        tube(frame, (y+19, bed-23), start+12, end-12, 4, ALUMINIUM, axis=0)
        for x in (start+7, end-31):
            box(frame, x, y+3, bed-66, 24, 34, 11, RUBBER)
            tube(frame, (x+12, y+20), bed+11, bed+13, 3.2, STEEL, sides=6)

    for x in (start, end-23):
        box(frame, x, left-6, bed-30, 23, width+12, 43, BLUE)
        box(frame, x+3, left-4, bed+13, 16, width+8, 2, "#3897d6")
    for fraction in (.18, .38, .62, .82):
        x = x0 + fraction*(x1-x0)
        box(frame, x-10, left+22, bed-20, 20, width-44, 20, ALUMINIUM)
        box(frame, x-4, left+25, bed, 8, width-50, .4, "#526b7d")
        for y in (left+33, right-33):
            tube(frame, (x, y), bed+.5, bed+6, 4.5, BLACK, sides=8)

    # Sloped portal plates, cross beam, guide shafts and drive covers.
    for y in (left+4, right-12):
        prism(portal, ((-21, bed-11), (69, bed-11), (66, bed+195), (39, bed+195)),
              y, y+8, ALUMINIUM, axis=1)
        box(portal, -19, y-3, bed-20, 84, 15, 23, STEEL)
        for x in (-5, 48):
            tube(portal, (x, y+4), bed+3, bed+6, 3.2, STEEL, sides=6)
    box(portal, 39, left+10, bed+55, 30, width-20, 45, BLUE)
    box(portal, 41, left+10, bed+100, 25, width-20, 3, "#3999d6")
    for z in (bed+73, bed+179):
        tube(portal, (42, z), left+10, right-10, 5, STEEL, axis=1)
    box(portal, 37, left-19, bed+4, 38, 22, 56, BLACK)
    box(portal, 40, left-21, bed+10, 31, 2, 26, STEEL)
    # Links on the side of the portal.
    for x in range(-65, 38, 9):
        box(portal, x, left-14, bed-10, 7, 11, 9, RUBBER)

    box(carriage, 40, -37, bed+61, 25, 74, 128, ALUMINIUM)
    box(carriage, 20, -35, bed+183, 60, 70, 30, BLACK)
    box(carriage, 23, -32, bed+213, 54, 64, 3, "#475969")
    for y in (-25, 25):
        tube(carriage, (30, y), bed+60, bed+188, 5, STEEL)

    # The spindle's local origin is the programmed tool tip.
    box(spindle, 18, -32, 32, 12, 64, 105, ALUMINIUM)
    box(spindle, -26, -28, 23, 49, 56, 13, STEEL)
    tube(spindle, (0, 0), 11, 36, 16, BLACK)
    tube(spindle, (0, 0), 35, 101, 22, RUBBER)
    for z in range(52, 94, 8):
        tube(spindle, (0, 0), z, z+3, 23, BLACK)
    tube(spindle, (0, 0), 101, 115, 15, BLACK)
    tube(spindle, (0, 0), 6, 12, 8, STEEL, sides=8)
    # Rotate the frame around the work area, and the moving assemblies around
    # their local axes so the spindle still lands on the programmed tool tip.
    offsets = ((x0+x1, y0+y1), (0, y0+y1), (0, 0), (0, 0))
    return tuple(
        tuple((tuple((ox-x, oy-y, z) for x, y, z in points), color) for points, color in mesh)
        for mesh, (ox, oy) in zip((frame, portal, carriage, spindle), offsets)
    )


def machine_corners(envelope, bed):
    (x0, x1), (y0, y1), (_, z1) = envelope.bounds
    return product((x0-76, x1+67), (y0-56, y1+67), (bed-66, max(bed+216, z1+137)))


def parked_position(envelope, bed):
    (x0, x1), (y0, y1), (_, z1) = envelope.bounds
    return x0+.28*(x1-x0), (y0+y1)/2, max(bed+30, z1)


def machine_bed(envelope, stock=None):
    if envelope.work_origin is None and stock is not None:
        return stock.top-stock.thickness
    return envelope.bounds[2][0]-12


def draw_machine(painter, envelope, bed, position, screen, camera, parts=(0, 1, 2, 3)):
    """Paint outward-facing polygons from back to front in an orthographic view."""
    faces = machine_parts(envelope.bounds, bed)
    x, y, z = position
    offsets = ((0, 0, 0), (x, 0, 0), (x, y, 0), (x, y, z))
    layers = []
    for part in parts:
        dx, dy, dz = offsets[part]
        for points, color in faces[part]:
            nx, ny, nz = normal(points)
            if nx*camera[0] + ny*camera[1] + nz*camera[2] <= 1e-8:
                continue
            depth = sum((px+dx)*camera[0]+(py+dy)*camera[1]+(pz+dz)*camera[2]
                        for px, py, pz in points)/len(points)
            polygon = QPolygonF([screen((px+dx, py+dy, pz+dz)) for px, py, pz in points])
            light = .81 + .19*(-.48*nx-.36*ny+.8*nz)
            layers.append((depth, polygon, color, light))
    for _, polygon, color, light in sorted(layers, key=lambda face: face[0]):
        tone = QColor(color)
        tone.setRgbF(tone.redF()*light, tone.greenF()*light, tone.blueF()*light)
        painter.setBrush(tone)
        painter.setPen(QPen(tone.darker(114), .65))
        painter.drawPolygon(polygon)


def draw_reference(painter, envelope, screen):
    """Mark the Basic 540 profile reference, X− / Y+ / Z+."""
    (x, _), (_, y), (_, z) = envelope.bounds
    point = screen((x, y, z))
    color = QColor("#efbd71")
    painter.setPen(QPen(QColor("#101a25"), 1.5))
    painter.setBrush(color)
    painter.drawPolygon(QPolygonF([point + QPointF(dx, dy)
                                   for dx, dy in ((0, -5), (5, 0), (0, 5), (-5, 0))]))
    painter.setPen(color)
    title = "Referenz"
    text_width = painter.fontMetrics().horizontalAdvance(title)
    dx = 9 if point.x()+9+text_width < painter.viewport().right() else -9-text_width
    painter.drawText(point + QPointF(dx, 7 + painter.fontMetrics().ascent()), title)


@lru_cache(maxsize=4096)
def normal(points):
    a, b, c = points[:3]
    ux, uy, uz = (q-p for p,q in zip(a,b))
    vx, vy, vz = (q-p for p,q in zip(a,c))
    x, y, z = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    length = sqrt(x*x+y*y+z*z)
    return x/length, y/length, z/length

