"""Prepare plain NC for an import comparison with the installed XpertMILL filter."""
from dataclasses import replace
from datetime import datetime
import re
from uuid import uuid4

from .gcode import block_code, parse


def import_nc(source, *, loaded_moves=None):
    original = parse(source) if loaded_moves is None else loaded_moves
    lines = []
    for line in source.splitlines():
        code = block_code(line)
        if code:
            lines.append(code)
    text = "\r\n".join(lines) + "\r\n"
    decoded = parse(text)
    if len(decoded) != len(original) or any(
        replace(before, line=after.line) != after for before, after in zip(original, decoded)
    ):
        raise ValueError("Die exportierte Bahn weicht von der geladenen Bahn ab.")
    return text.encode("ascii")


def import_summary(moves):
    points = [moves[0].start, *(move.end for move in moves)]
    axes = [f"{axis} {min(values):.3f} bis {max(values):.3f} mm"
            for axis, values in zip("XYZ", zip(*points))]
    numbers = sorted({move.tool for move in moves if move.tool is not None})
    start = next((move for move in moves if not move.rapid and not move.dwell
                  and move.start[:2] != move.end[:2]), None)
    if start:
        x, y, z = start.start
        axes.append(f'Erster XY-Vorschub beginnt bei X {x:.3f} / Y {y:.3f} / Z {z:.3f} mm')
    axes.append("Werkzeuge: " + (", ".join(f"T{n}" for n in numbers) or "keine Angabe"))
    for label, vertical in (("Reine Z-Bewegungen", True), ("Bewegungen mit XY-Anteil", False)):
        feeds = [move.feed for move in moves if not move.rapid and not move.dwell
                 and (move.start[:2] == move.end[:2]) == vertical]
        if feeds:
            low, high = min(feeds), max(feeds)
            span = f"{low:g}" if low == high else f"{low:g} bis {high:g}"
            axes.append(f"{label} · Vorschub {span} mm/min")
    stops = sum(move.stop for move in moves)
    pauses = [move.seconds for move in moves if move.dwell and not move.stop]
    if stops:
        axes.append(f"Programmstopps (M0): {stops}")
    if pauses:
        axes.append(f"Verweilzeiten (G4): {len(pauses)}, zusammen {sum(pauses):g} s")
    return "\n".join(axes)


def publish_order(root, title, source, moves, setup):
    """Publish both finished files together, leaving previous revisions intact."""
    data = import_nc(source, loaded_moves=moves)
    inbox = root / "XpertMILL-Import"
    inbox.mkdir(exist_ok=True)
    created = datetime.now()
    slug = re.sub(r"[^\w-]+", "_", title)[:48].strip("_") or "Auftrag"
    base = f"{slug}_{created:%Y%m%d_%H%M%S}"
    report = "\n\n".join(filter(None, (
        f"HolzCNC · {title}\n{created:%d.%m.%Y %H:%M:%S}\nBahndatei: BAHN.NC",
        "Sollwerte der simulierten Bahn (Werkstückkoordinaten)\n" + import_summary(moves),
        setup, "Werkzeug, Nullpunkt und Vorschübe in XpertMILL abgleichen.",
    )))
    # A private TemporaryDirectory on Windows can leave the published order
    # readable only by the exporting account, even after the directory is moved.
    package = root / f".holzcnc-export-{uuid4().hex}"
    package.mkdir()
    try:
        (package / "BAHN.NC").write_bytes(data)
        (package / "AUFTRAG.TXT").write_text(report + "\n", encoding="utf-16", newline="\r\n")
        revision = 1
        while True:
            target = inbox / (base if revision == 1 else f"{base}_{revision}")
            try:
                package.rename(target)
                return target
            except FileExistsError:
                revision += 1
    finally:
        if package.exists():
            for name in ("BAHN.NC", "AUFTRAG.TXT"):
                (package / name).unlink(missing_ok=True)
            package.rmdir()
