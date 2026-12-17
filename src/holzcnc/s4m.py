"""Single-contour geometry export for the recorded S4WMF V2.5/V2R0 files."""
from hashlib import sha256
from math import isfinite
from pathlib import Path
import struct

# G20_Z and G19_RECHT after saving in XpertMILL. Only these layouts are supported.
_TEMPLATES = {
    False: ("G20_Z.s4m", "4fe42f31f1a31fb9eca7981f634692dd532ca3ea38b6d28ea06625c8009240ef"),
    True: ("G19_RECHT.s4m", "af6bab5ed604805c0a0ff5de4aa556dfde1bf7b71e7f19070e0d8834cce13513"),
}
_FACTORS = (133.377792, 133.333328, 133.333328)
_POINT = struct.Struct("<3f4s")
_U32 = struct.Struct("<I")
# All absolute end references in the common suffix, relative to EBGH.
_SUFFIX_HEADERS = (
    (0, b"EBGH"), (101, b"WFGH"), (149, b"WSGH"), (258, b"WFGH"),
    (336, b"WFGH"), (414, b"WFGH"), (492, b"WFGH"), (570, b"WFGH"),
    (648, b"WFGH"), (726, b"MDGH"), (778, b"WFGH"), (826, b"MSGH"),
    (900, b"VPGH"),
)


def export_s4m(moves, template_dir: Path, *, absolute_origin, job_starts=()):
    """Export feed paths as separate line objects, using source job markers for layers."""
    from bisect import bisect_right

    objects = []
    layers = {}
    points = None
    last_job = None
    for move in moves:
        if move.dwell or move.stop:
            raise ValueError("Pausen und Stopps werden vom Geometrieexport nicht unterstützt.")
        if move.rapid:
            points = None
            continue
        job = bisect_right(job_starts, move.line)
        if points is None or job != last_job or points[-1] != move.start:
            points = [move.start]
            layer = layers.setdefault(job, len(layers) + 1)
            objects.append((layer, points))
        points.append(move.end)
        last_job = job
    if not objects:
        raise ValueError("Keine Vorschubbewegungen für den S4M-Export.")
    if len(objects) >= 0x7fff or len(layers) > 255:
        raise ValueError("Zu viele Konturen oder Ebenen für die unterstützte S4M-Vorlage.")
    if len(objects) == 1:
        return _single(objects[0][1], template_dir, absolute_origin)
    return _multiple(objects, len(layers), template_dir, absolute_origin)


def _single(points, template_dir, absolute_origin):
    closed = points[0] == points[-1]
    name, digest = _TEMPLATES[closed]
    template = (template_dir / name).read_bytes()
    if sha256(template).hexdigest() != digest:
        raise ValueError(f"S4M-Vorlage {name} stimmt nicht mit der Referenz überein.")

    if len(absolute_origin) != 3 or not all(isfinite(v) and abs(v) <= 1e6 for v in absolute_origin):
        raise ValueError("Drei gültige absolute Nullpunktkoordinaten in mm angeben.")
    ticks = tuple(round(v * factor) for v, factor in zip(absolute_origin, _FACTORS))
    obj = template.index(b"CLineElement3D") + len(b"CLineElement3D")
    count_at = obj + 9
    first = count_at + 4
    old_count, = _U32.unpack_from(template, count_at)
    old_suffix = first + old_count * _POINT.size + 20
    flags = template[first + 12:first + 16]
    data = bytearray(template[:first])
    struct.pack_into("<3i", data, template.index(b"NPGH") + 8, *ticks)
    _U32.pack_into(data, count_at, len(points) + 1)
    previous = None
    for point in points:
        record = _POINT.pack(*point, flags)
        if previous == record:
            raise ValueError("Zwei aufeinanderfolgende Punkte fallen im S4M-float32-Format zusammen.")
        data.extend(record)
        previous = record
    if not closed and data[first:first + 12] == data[-16:-4]:
        raise ValueError("Anfang und Ende fallen im S4M-float32-Format zusammen.")
    # Both reference files repeat the last point, then store a single positioning point.
    data.extend(data[-16:])
    data.extend(_U32.pack(1))
    data.extend(_POINT.pack(*points[0], bytes(4)))
    suffix = len(data)
    delta = suffix - old_suffix
    data.extend(template[old_suffix:])
    for offset, tag in _SUFFIX_HEADERS:
        header = suffix + offset
        if data[header:header + 4] != tag:
            raise ValueError("Unerwartete S4M-Datensatzfolge.")
        end, = _U32.unpack_from(data, header + 4)
        _U32.pack_into(data, header + 4, end + delta)
    return bytes(data)


def _multiple(objects, layer_count, template_dir, absolute_origin):
    # G25/G27 store further CLineElement3D objects using MFC class reference 0x8003.
    # Start with the one-layer template, including its validated coordinates and origin.
    base = _single(objects[0][1], template_dir, absolute_origin)
    obj = base.index(b"CLineElement3D") + len(b"CLineElement3D")
    first = obj + 13
    end = first + _U32.unpack_from(base, obj + 9)[0] * 16 + 20
    data = bytearray(base[:end])
    struct.pack_into("<H", data, base.index(b"CGroup") + 6, len(objects))
    flags = base[first + 12:first + 16]
    for number, (layer, points) in enumerate(objects[1:], 2):
        data.extend(struct.pack("<HH", 0x8003, number))
        closed = points[0] == points[-1]
        data.extend(struct.pack("<IHB I", 0x10000034 if closed else 0x10000014,
                                layer, 0, len(points) + 1))
        previous = None
        for point in points:
            record = _POINT.pack(*point, flags)
            if previous == record:
                raise ValueError("Aufeinanderfolgende S4M-Punkte fallen im float32-Format zusammen.")
            data.extend(record)
            previous = record
        data.extend(previous)
        data.extend(_U32.pack(1))
        data.extend(_POINT.pack(*points[0], bytes(4)))
    suffix = len(data)
    data.extend(base[end:end + 12])
    _U32.pack_into(data, suffix + 8, layer_count)
    for layer in range(1, layer_count + 1):
        # Layer record and nested WFGH follow the layouts in G20 and G27.
        name = f"Ebene {layer}".encode("ascii")
        start = len(data)
        data.extend(base[end + 12:end + 20])
        struct.pack_into("<H", data, start, layer)
        data.append(len(name))
        data.extend(name)
        data.extend(base[end + 28:end + 149])
        _U32.pack_into(data, start + 93 + len(name) - 7, len(data))
    _U32.pack_into(data, suffix + 4, len(data))
    delta = len(data) - (end + 149)
    data.extend(base[end + 149:])
    for offset, tag in _SUFFIX_HEADERS[2:]:
        header = end + offset + delta
        if data[header:header + 4] != tag:
            raise ValueError("Unerwartete S4M-Datensatzfolge.")
        address, = _U32.unpack_from(data, header + 4)
        _U32.pack_into(data, header + 4, address + delta)
    return bytes(data)
