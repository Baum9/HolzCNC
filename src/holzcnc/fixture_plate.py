"""Offline production plan for a rail-mounted, numbered fixture plate."""
from dataclasses import dataclass
from math import acos, ceil, cos, floor, isfinite, pi, sin, tau

from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

from .jobs import Job, assemble
from .material import Stock
from .organizer import ident, stock_element
from .work_offsets import BASE_PLATE, BASE_PLATE_THICKNESS


@dataclass(frozen=True)
class Plate:
    pitch: int = 25
    grid_width: int = 500
    grid_height: int = 300
    hole_pitch: int = 100
    margin: float = 6.
    diameter: float = 4.5
    depth: float = 12.
    lead: float = 1.
    corner: bool = False
    corner_x: float = 25.
    corner_y: float = 25.
    feed: float = 300.
    plunge: float = 100.
    engrave_feed: float = 250.
    rpm: int = 10000


_SEGMENTS = (((0, 2), (1, 2)), ((1, 2), (1, 1)), ((1, 1), (1, 0)),
             ((0, 0), (1, 0)), ((0, 1), (0, 0)), ((0, 2), (0, 1)), ((0, 1), (1, 1)))
_DIGITS = ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgecd', 'abc',
           'abcdefg', 'abcdfg')


def _number(value, x, y):
    for index, digit in enumerate(str(value)):
        for code in _DIGITS[int(digit)]:
            yield [(x + index * 3.5 + 2.4 * a, y + 2.4 * b)
                   for a, b in _SEGMENTS[ord(code) - ord('a')]]


def _lines(shape):
    if shape.is_empty:
        return
    if shape.geom_type == 'LineString':
        yield list(shape.coords)
    elif hasattr(shape, 'geoms'):
        for geom in shape.geoms:
            yield from _lines(geom)


class _Program:
    def __init__(self, tool, forbidden, travel, rpm):
        self.tool = tool
        self.forbidden = forbidden
        self.travel = travel
        self.xy = (0., 0.)
        self.lines = [tool.snapshot(), 'G21 G90 G17', f'T{tool.number} M6', 'G0 Z5',
                      f'S{rpm} M3']

    def position(self, target):
        self.lines.append('G0 Z5')
        x, y = self.xy
        w, _ = self.travel
        for via in ([], [(x, 0), (target[0], 0)], [(w, y), (w, target[1])]):
            route = [self.xy, *via, target]
            if any(self.forbidden.intersects(LineString([a, b])) for a, b in zip(route, route[1:]) if a != b):
                continue
            for px, py in route[1:]:
                self.lines.append(f'G0 X{px:.4f} Y{py:.4f}')
            self.xy = target
            return
        raise ValueError('Keine freie Positionierung um die Tasteraussparung gefunden.')

    def job(self, title):
        self.position((0., 0.))
        return Job(title, 'plate', source='\n'.join(self.lines + ['M5', 'M30']),
                   settings={'z': 0., 'clearance': 5.})


def plate_project(profile, cfg, mill, engraver):
    travel = tuple(profile['vm']['axes']['travel_mm'])
    w, h, z_travel = travel
    machine = profile['machine']
    top = machine['support_rail_z_mm'] + BASE_PLATE_THICKNESS
    setter = Point(machine['tool_setter']['xy_mm'])
    if not (mill.shape == 'flat' and engraver.shape == 'vee' and engraver.angle == 90
            and engraver.radius >= 1 and mill.number != engraver.number):
        raise ValueError('Zwei unterschiedliche Werkzeuge wählen: Schaftfräser und 90°-Stichel ab Ø 2 mm.')
    if not (mill.diameter < cfg.diameter <= 2 * mill.diameter and 0 < cfg.lead <= cfg.depth <= 12):
        raise ValueError('Bohrung größer als Fräser und höchstens doppelter Fräserdurchmesser. '
                         'Helixzustellung und Tiefe positiv, Tiefe höchstens 12 mm.')
    if (not isinstance(cfg.pitch, int) or cfg.pitch < 12 or cfg.margin < cfg.diameter / 2
            or not all(isfinite(v) and v > 0 for v in (cfg.margin, cfg.feed, cfg.plunge, cfg.engrave_feed, cfg.rpm))
            or top + 5 > z_travel):
        raise ValueError('Raster, Randabstand, Bearbeitungswerte und Profilgrenzen prüfen.')
    width, height = cfg.grid_width, cfg.grid_height
    if (not all(type(v) is int and v > 0 for v in (width, height, cfg.hole_pitch))
            or width > w or height > h
            or width % cfg.pitch or height % cfg.pitch or min(width, height) < cfg.pitch):
        raise ValueError('Das zentrierte Gravierraster muss ins Profil passen. '
                         'Breite und Höhe müssen Vielfache des Rasterabstands sein.')
    left, bottom = (w - width) / 2, (h - height) / 2
    right, top_y = left + width, bottom + height
    # Circumscribed polygon contains the entire requested circle, even between vertices.
    protected = setter.buffer(20 / cos(pi / 128), quad_segs=32)
    if cfg.corner:
        cut = box(0, h - cfg.corner_y, cfg.corner_x, h)
        if not (0 < cfg.corner_x < w and 0 < cfg.corner_y < h
                and cut.covers(protected.intersection(box(0, 0, w, h)))):
            raise ValueError('Der Eckauschnitt muss den gesamten Tasterfreiraum auf der Platte umfassen.')
        protected = protected.union(cut)
    def keepout(tool):
        return protected.buffer((tool.radius + .001) / cos(pi / 64), quad_segs=16)
    drill = _Program(mill, keepout(mill), (w, h), cfg.rpm)
    engrave = _Program(engraver, keepout(engraver), (w, h), cfg.rpm)
    def hole_axis(size, offset, travel_length):
        # Centre the largest array that fits inside the grid and the plate's edge margin.
        half = min(size / 2 - cfg.diameter / 2,
                   travel_length / 2 - cfg.margin)
        if half < 0:
            return []
        intervals = floor(2 * half / cfg.hole_pitch)
        return [offset + size / 2 + (i - intervals / 2) * cfg.hole_pitch
                for i in range(intervals + 1)]

    xs = hole_axis(width, left, w)
    ys = hole_axis(height, bottom, h)
    if not xs or not ys or len(xs) * len(ys) > 4000:
        raise ValueError('Raster und Rand ergeben kein unterstütztes Lochbild.')
    orbit = (cfg.diameter - mill.diameter) / 2
    centres = [(x, y) for j, y in enumerate(ys) for x in (reversed(xs) if j % 2 else xs)
               if protected.distance(Point(x, y)) > cfg.diameter / 2 + .002]
    levels = ceil(cfg.depth / cfg.lead)
    # Linear segments retain continuous Z interpolation even in the NC import path.
    segments = max(12, ceil(pi / acos(max(0., 1 - .01 / orbit))))
    if not centres or len(centres) * ((levels + 1) * segments + 8) > 93000:
        raise ValueError('Lochbild leer oder zu viele Simulationssegmente. Raster und Helixzustellung prüfen.')
    for x, y in centres:
        start = (x + orbit, y)
        drill.position(start)
        drill.lines.append(f'G1 Z0 F{cfg.plunge:g}')
        for layer in range(levels + 1):
            begin = min(cfg.depth, layer * cfg.lead)
            end = min(cfg.depth, (layer + 1) * cfg.lead)
            for i in range(1, segments + 1):
                angle = tau * i / segments
                px, py = x + orbit * cos(angle), y + orbit * sin(angle)
                z = -(begin + (end - begin) * i / segments)
                drill.lines.append(f'G1 X{px:.4f} Y{py:.4f} Z{z:.4f} F{cfg.feed:g}')
    holes = unary_union([Point(p).buffer(cfg.diameter / 2 + 1.05) for p in centres])
    excluded = engrave.forbidden.buffer(.003).union(holes)
    def stroke(points):
        engrave.position(points[0])
        engrave.lines.append(f'G1 Z-1 F{cfg.plunge:g}')
        for px, py in points[1:]:
            engrave.lines.append(f'G1 X{px:.4f} Y{py:.4f} F{cfg.engrave_feed:g}')
        engrave.xy = points[-1]
    grid = box(left, bottom, right, top_y)
    usable = grid.buffer(-1.01, join_style='mitre')
    x_values = range(0, width + 1, cfg.pitch)
    y_values = range(0, height + 1, cfg.pitch)
    labels = []
    for value in x_values:
        text_width = (len(str(value)) - 1) * 3.5 + 2.4
        x = max(left + 1.5, min(left + value - text_width / 2, right - text_width - 1.5))
        labels.append((value, [(x, bottom + 2), (x, top_y - 7)]))
    for value in y_values:
        text_width = (len(str(value)) - 1) * 3.5 + 2.4
        y = max(bottom + 10, min(bottom + value - 2.4, top_y - 12))
        labels.append((value, [(left + 2, y), (right - text_width - 2, y)]))

    label_strokes = []
    label_spaces = []
    for value, placements in labels:
        for x, y in placements:
            strokes = list(_number(value, x, y))
            text_width = (len(str(value)) - 1) * 3.5 + 2.4
            area = box(x - 1.1, y - 1.1, x + text_width + 1.1, y + 5.9)
            if (all(usable.covers(LineString(s)) and excluded.disjoint(LineString(s)) for s in strokes)
                    and all(not area.intersects(other) for other in label_spaces)):
                label_strokes.extend(strokes)
                label_spaces.append(area)
                break
        else:
            raise ValueError(f'Kein Platz für die Randbeschriftung {value}. Raster oder Randabstand ändern.')

    grid_exclusions = unary_union([excluded, *label_spaces])
    lines = ([[(left + v, bottom), (left + v, top_y)] for v in x_values] +
             [[(left, bottom + v), (right, bottom + v)] for v in y_values])
    for path in lines:
        for piece in _lines(LineString(path).difference(grid_exclusions)):
            if LineString(piece).length > .01:
                stroke(piece)
    for segment in label_strokes:
        stroke(segment)
    jobs = [drill.job('Helixbohrungen'), engrave.job('Millimeterraster und Zahlen')]
    assemble(jobs)
    blank = stock_element(Stock(0., 0., w, h, BASE_PLATE_THICKNESS, 0.), on_rails=True)
    blank['name'] = 'Rastergrundplatte 12 mm'
    boundary = protected.intersection(box(0, 0, w, h)).exterior.coords
    edges = [dict(kind='line', id=ident(), name='Freiraumkante', offset=[0., 0., 0.],
                  points=[[a[0], a[1], 0.], [b[0], b[1], 0.]]) for a, b in zip(boundary, list(boundary)[1:])]
    nodes = [blank, dict(kind='group', id=ident(), name='Tasterfreiraum · vorbereitet',
                         offset=[0., 0., 0.], children=edges)]
    origin = [0., 0., top]
    setup = {'envelope': {'travel': travel, 'work_origins': {BASE_PLATE: origin},
                          'active_origin': BASE_PLATE}, 'work_offset': 'project'}
    return nodes, jobs, setup, len(centres)
