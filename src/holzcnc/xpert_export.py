"""Prepare plain NC for an import comparison with the installed XpertMILL filter."""
import re
from dataclasses import replace

from .gcode import parse


def import_nc(source):
    original = parse(source)
    lines = []
    for line in source.splitlines():
        code = re.sub(r"\([^()]*\)", " ", line).partition(";")[0].strip()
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
    return "\n".join([*axes, "Werkzeuge: " + (", ".join(f"T{n}" for n in numbers) or "keine Angabe")])
