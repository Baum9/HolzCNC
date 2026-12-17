"""Stock-referenced three-axis machining, in the model's actual workspace coordinates."""
from math import ceil, cos, pi

import numpy as np
from shapely import convex_hull, multipoints, union_all
from shapely.geometry import LineString, MultiPoint, box

from .cam import model_outline, relief
from .material import Stock


def stock_around(model, margins):
    points = np.asarray(model['points']) + model['offset']
    margins = np.asarray(margins, dtype=float)
    if margins.shape != (3,) or not np.isfinite(margins).all() or np.any(margins < 0):
        raise ValueError('Für jede Achse ein nichtnegatives Aufmaß in mm eingeben.')
    lo = points.min(axis=0) - margins
    hi = points.max(axis=0) + margins
    size = hi - lo
    if np.any(size <= 0):
        raise ValueError('Die Rohteilmaße müssen in allen drei Achsen positiv sein.')
    return Stock(*map(float, (lo[0], lo[1], *size, hi[2])))


def _protected(mesh, level, radius):
    """Project the portion above the cut plane, including edges of vertical faces."""
    heights = mesh[:, :, 2]
    above = heights > level
    full = mesh[above.all(axis=1), :, :2]
    faces = list(convex_hull(multipoints(full))) if len(full) else []
    for tri in mesh[above.any(axis=1) & ~above.all(axis=1)]:
        points = [p[:2] for p in tri if p[2] > level]
        for a, b in zip(tri, tri[[1, 2, 0]]):
            if (a[2] > level) != (b[2] > level):
                t = (level - a[2]) / (b[2] - a[2])
                points.append(a[:2] + t * (b[:2] - a[:2]))
        faces.append(MultiPoint(points).convex_hull)
    # Circumscribed offset accounts for polygonal approximation and NC rounding.
    return union_all(faces).buffer((radius + .0002) / cos(pi / 64), quad_segs=16)


def _parts(shape, kind):
    if shape.is_empty:
        return
    if shape.geom_type == kind:
        yield shape
    elif hasattr(shape, 'geoms'):
        for part in shape.geoms:
            yield from _parts(part, kind)


def rough_layers(mesh, stock, radius, step_z, step_xy, strategy):
    if step_z <= 0 or not 0 < step_xy <= 2 * radius:
        raise ValueError('Z-Zustellung positiv und XY-Zustellung höchstens Werkzeugdurchmesser wählen.')
    depth = stock.top - mesh[:, :, 2].min()
    layers = ceil(depth / step_z)
    # The centre may pass the stock edge to clear narrow margins beside the part.
    x, y = stock.x - radius, stock.y - radius
    right, back = stock.x + stock.width + radius, stock.y + stock.height + radius
    region = box(x, y, right, back)
    if layers > 4000 or layers * len(mesh) > 4000000:
        raise ValueError('Zu viele Schichten oder Dreiecke. Z-Zustellung erhöhen oder Modell vereinfachen.')
    paths = []
    count = 0
    for layer in range(layers):
        z = stock.top - min(depth, (layer + 1) * step_z)
        free = region.difference(_protected(mesh, z, radius))
        if free.is_empty:
            continue
        along_y = strategy == 1 or (strategy == 2 and layer % 2 == 1)
        n = ceil(((right - x) if along_y else (back - y)) / step_xy)
        if (n + 1) * layers > 90000:
            raise ValueError('Zu viele Rasterzeilen. XY- oder Z-Zustellung erhöhen.')
        layer_paths = []
        for i in range(n + 1):
            if along_y:
                v = x + (right - x) * i / n
                line = LineString([(v, y), (v, back)])
            else:
                v = y + (back - y) * i / n
                line = LineString([(x, v), (right, v)])
            pieces = sorted(_parts(line.intersection(free), 'LineString'),
                            key=lambda p: p.bounds[int(along_y)])
            for piece in (reversed(pieces) if i % 2 else pieces):
                coords = list(piece.coords)
                axis = int(along_y)
                if (coords[0][axis] > coords[-1][axis]) != bool(i % 2):
                    coords.reverse()
                layer_paths.append(coords)
        # Clear along the limits as well, including narrow accessible islands.
        for poly in _parts(free, 'Polygon'):
            layer_paths.extend(ring.coords for ring in [poly.exterior, *poly.interiors])
        for coords in layer_paths:
            count += len(coords) + 3
            if count > 90000:
                raise ValueError('Schruppbahn zu umfangreich. Zustellungen oder Modellauflösung anpassen.')
            paths.append([(px, py, z - stock.top) for px, py in coords])
    return paths


def stock_paths(model, stock, tool, settings):
    mesh = np.asarray(model['points'], dtype=float).reshape(-1, 3, 3) + model['offset']
    lo, hi = mesh.min(axis=(0, 1)), mesh.max(axis=(0, 1))
    sx, sy, sz = hi - lo
    bottom = stock.top - stock.thickness
    if np.any(hi - lo <= 0):
        raise ValueError('Ein räumliches Fertigteil auswählen.')
    if (np.any(lo < np.array([stock.x, stock.y, bottom]) - 1e-8) or
            np.any(hi > np.array([stock.x + stock.width, stock.y + stock.height, stock.top]) + 1e-8)):
        raise ValueError('Das Fertigteil liegt teilweise außerhalb des Rohteils. Position und Aufmaß prüfen.')
    operation = settings['stock_operation']
    if operation == 'rough':
        if tool.shape != 'flat':
            raise ValueError('Zum schichtweisen Planräumen einen Schaftfräser mit flacher Stirn wählen.')
        paths = rough_layers(mesh, stock, tool.radius, settings['step_z'], settings['step_xy'],
                             settings['strategy'])
        if not paths:
            raise ValueError('Keine zugängliche Schruppfläche. Rohteil, Werkzeug und Modellauswahl prüfen.')
        return paths
    if operation == 'outline':
        paths, _ = model_outline(mesh, sx, stock.thickness, settings['step_z'],
                                 settings['step_xy'], 0, (tool.radius + .0002) / cos(pi / 32))
        offset_z = 0.
    elif operation == 'finish':
        paths, _, _ = relief(mesh, sx, sz, settings['spacing'], 0, tool,
                             stepover=settings['step_xy'])
        offset_z = hi[2] - stock.top
    else:
        raise ValueError('Unbekannte Modellbearbeitung.')
    return [[(x + lo[0], y + lo[1], z + offset_z) for x, y, z in path] for path in paths]
