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
