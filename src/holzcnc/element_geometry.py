"""Source geometry stored in the workspace coordinate system."""
from base64 import b64decode, b64encode
from pathlib import Path
from uuid import uuid4
import zlib

import numpy as np

from .cam import mesh, read_image


def import_element(path, model, width=None):
    path = Path(path)
    node = {'id': uuid4().hex, 'name': path.stem, 'offset': [0., 0., 0.]}
    if model:
        points = mesh(path).reshape(-1, 3)
        points = points - points.min(axis=0)
        node.update(kind='model', points=points.tolist())
    else:
        gray, alpha = read_image(path)
        height, columns = gray.shape
        width = 80. if width is None else width
        length = width * height / columns
        payload = zlib.compress(gray.tobytes() + alpha.tobytes())
        node.update(kind='image', pixels=b64encode(payload).decode('ascii'),
                    shape=[height, columns],
                    points=[[0., 0., 0.], [width, 0., 0.],
                            [width, length, 0.], [0., length, 0.]])
    return node


def import_contours(path):
    """Extract closed planar feed paths. Rapids mark boundaries between contours."""
    from math import dist
    from shapely.geometry import Polygon
    from .gcode import parse

    path = Path(path)
    with path.open('rb') as stream:
        raw = stream.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError('Konturdatei ist größer als 4 MiB.')
    try:
        source = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        source = raw.decode('cp1252')
    paths = []
    for move in parse(source, initial_feed=1.):
        if move.dwell:
            continue
        if move.rapid or move.end[:2] == move.start[:2]:
            if paths and paths[-1]:
                paths.append([])
            continue
        if abs(move.start[2] - move.end[2]) > 1e-6:
            raise ValueError('Die Konturen müssen in XY-Ebenen liegen. Fertige Bahnen über NC öffnen laden.')
        if not paths:
            paths.append([])
        if not paths[-1]:
            paths[-1].append(move.start)
        paths[-1].append(move.end)

    elements = []
    for points in filter(None, paths):
        if (len(points) < 4 or dist(points[0], points[-1]) > 1e-6
                or not Polygon([point[:2] for point in points]).is_valid):
            raise ValueError('Die Datei muss geschlossene, kreuzungsfreie XY-Konturen enthalten.')
        origin = points[0]
        elements.append({'id': uuid4().hex, 'kind': 'surface',
                         'name': f'{path.stem} · {len(elements) + 1}',
                         'offset': [origin[0], origin[1], 0.],
                         'points': [[x - origin[0], y - origin[1], 0.] for x, y, _ in points[:-1]]})
    if not elements:
        raise ValueError('Keine geschlossene XY-Kontur gefunden.')
    if len(elements) == 1:
        elements[0]['name'] = path.stem
    return elements


def image_data(node):
    shape = node.get('shape')
    if (not isinstance(shape, list) or len(shape) != 2
            or any(type(v) is not int or not 1 <= v <= 1600 for v in shape)):
        raise ValueError('Ungültige Bildgröße.')
    size = 2 * shape[0] * shape[1]
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(b64decode(node['pixels'], validate=True), size + 1)
    except (ValueError, KeyError, TypeError, zlib.error) as error:
        raise ValueError('Ungültige Bilddaten.') from error
    if len(raw) != size or not decoder.eof or decoder.unused_data:
        raise ValueError('Ungültige Bilddaten.')
    gray, alpha = np.frombuffer(raw, np.uint8).reshape((2, *shape))
    return gray, alpha


def closed_surface(lines):
    from shapely.geometry import Polygon

    if len(lines) < 3 or any(node['kind'] != 'line' for node in lines):
        raise ValueError('Mindestens drei Linien auswählen.')
    segments = [[tuple(round(a + b, 6) for a, b in zip(point, node['offset']))
                 for point in node['points']] for node in lines]
    chain = segments.pop(0)
    while segments:
        for index, (start, end) in enumerate(segments):
            if chain[-1] in (start, end):
                chain.append(end if start == chain[-1] else start)
                segments.pop(index)
                break
        else:
            raise ValueError('Die Linien müssen eine einzige geschlossene Kontur bilden.')
    if (chain[-1] != chain[0] or len({p[2] for p in chain}) != 1
            or not Polygon([p[:2] for p in chain]).is_valid):
        raise ValueError('Die Kontur muss geschlossen, eben und ohne Kreuzungen sein.')
    origin = chain[0]
    return {'id': uuid4().hex, 'kind': 'surface', 'name': 'Fläche', 'offset': list(origin),
            'points': [[a - b for a, b in zip(p, origin)] for p in chain[:-1]]}
