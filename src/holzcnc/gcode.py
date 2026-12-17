import re
from dataclasses import dataclass
from math import dist, isfinite, atan2, cos, sin, tau, hypot, ceil

Point = tuple[float, float, float]


@dataclass(frozen=True)
class Move:
    line: int
    start: Point
    end: Point
    rapid: bool
    seconds: float
    feed: float = 0
    rpm: float = 0
    tool: int | None = None
    dwell: bool = False
    stop: bool = False


def arc_points(start, end, i, j, clockwise, fail):
    """G17, incremental centre offsets. Limit angle and chord error."""
    cx, cy = start[0]+i, start[1]+j
    radius = hypot(i, j)
    if not 0 < radius <= 1e6:
        fail("I/J für gültigen Kreismittelpunkt erforderlich")
    if abs(hypot(end[0]-cx, end[1]-cy)-radius) > min(.01, radius*.001):
        fail("Kreisbogen: Start- und Endradius weichen ab")
    angle = atan2(-j, -i)
    direction = -1 if clockwise else 1
    delta = (direction*(atan2(end[1]-cy, end[0]-cx)-angle)) % tau
    if start[:2] == end[:2]:
        delta = tau
    if delta == 0:
        fail("Kreisbogen ohne Winkel")
    count = ceil(delta / min(tau/90, (.16/radius)**.5))
    for k in range(1, count):
        t = k/count
        a = angle + direction*delta*t
        yield (cx+radius*cos(a), cy+radius*sin(a), start[2]+t*(end[2]-start[2]))
    yield end


def block_code(raw: str) -> str:
    # Semicolons in parenthesized comments do not end a block.
    return re.sub(r"\([^()]*\)", " ", raw).partition(";")[0].strip()


def parse(source: str, *, initial_feed=None) -> list[Move]:
    pos = (0., 0., 0.)
    moves = []
    absolute, scale, mode, feed = True, 1., None, initial_feed
    ended = spindle = False
    speed = 0.
    selected = tool = None
    for line, raw in enumerate(source.splitlines(), 1):
        def fail(reason):
            raise ValueError(f"Zeile {line} · {reason}")

        code = block_code(raw).upper()
        if not code or code == "%":
            continue
        if ended:
            fail("Anweisung nach M30")
        words = {}
        groups = {}
        while code:
            token = re.match(r"([A-Z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))", code)
            if not token:
                fail(f"Ungültig bei {code[:24]}")
            key, number = token.groups()
            code = code[token.end():].lstrip()
            value = float(number)
            if not isfinite(value):
                fail("Zahl außerhalb des Bereichs")
            if key == "G":
                group = {0:"move", 1:"move", 2:"move", 3:"move", 90:"abs", 91:"abs",
                         20:"unit", 21:"unit", 17:"plane", 4:"dwell"}.get(value)
                if not group or group in groups:
                    fail(f"G{number} unbekannt oder widersprüchlich")
                groups[group] = value
            elif key in "XYZFNIJSTP" and key not in words:
                words[key] = value
            elif key == "M":
                group = {0:"stop",3:"spindle",5:"spindle",6:"change",30:"end"}.get(value)
                if not group or group in groups:
                    fail(f"M{number} unbekannt oder widersprüchlich")
                groups[group] = value
            else:
                fail(f"{key}{number} unbekannt oder doppelt")
        ended = "end" in groups
        if "T" in words:
            if not words["T"].is_integer() or not 0 <= words["T"] <= 99999:
                fail("Ungültige Werkzeugnummer")
            selected = int(words["T"])
        if "change" in groups:
            if selected is None:
                fail("M6 ohne Werkzeugnummer T")
            tool = selected
        speed = words.get("S",speed)
        if speed < 0:
            fail("Negative Drehzahl")
        if "spindle" in groups:
            spindle = groups["spindle"] == 3
        rpm = speed if spindle else 0
        if "unit" in groups:
            scale = 25.4 if groups["unit"] == 20 else 1.
        if "abs" in groups:
            absolute = groups["abs"] == 90
        mode = groups.get("move", mode)
        if "F" in words:
            feed = words["F"] * scale
            if not isfinite(feed) or feed <= 0:
                fail("Vorschub muss positiv sein")
        if "stop" in groups:
            if len(groups)>1 or words.keys()-{"N"}:
                fail("M0 als eigene Zeile angeben")
            if len(moves)>=100000:
                fail("Zu viele Segmente")
            moves.append(Move(line,pos,pos,False,0.,0,rpm,tool,True,True))
            continue
        if "dwell" in groups:
            if "move" in groups or words.keys() & set("XYZIJ") or words.get("P",0) <= 0:
                fail("G4 benötigt P in Sekunden und keine Bewegung")
            if len(moves) >= 100000:
                fail("Vorschau auf 100000 Segmente begrenzt")
            moves.append(Move(line,pos,pos,False,words["P"],0,rpm,tool,True))
            continue
        if "P" in words:
            fail("P nur mit G4")
        if not words.keys() & set("XYZIJ"):
            continue
        if mode is None or (mode != 0 and feed is None):
            fail("Bewegungsart oder Vorschub F fehlt")
        target = tuple(old if axis not in words else
                       words[axis]*scale + (0 if absolute else old)
                       for axis, old in zip("XYZ", pos))
        if max(map(abs, target)) > 1e6:
            fail("Ziel außerhalb des Darstellungsbereichs")
        if mode in (2, 3):
            points = arc_points(pos, target, words.get("I",0)*scale,
                                words.get("J",0)*scale, mode == 2, fail)
        elif "I" in words or "J" in words:
            fail("I/J nur bei G2 oder G3")
        else:
            points = [target]
        for point in points:
            length = dist(pos, point)
            if length:
                duration = length * 60 / (3000 if mode == 0 else feed)
                if not isfinite(duration) or duration <= 0 or max(map(abs, point)) > 1e6:
                    fail("Werte außerhalb des Darstellungsbereichs")
                if len(moves) >= 100000:
                    fail("Vorschau auf 100000 Segmente begrenzt")
                moves.append(Move(line, pos, point, mode == 0, duration,
                                  3000 if mode == 0 else feed, rpm, tool))
            pos = point
    if not isfinite(sum(m.seconds for m in moves)):
        raise ValueError("Programmdauer außerhalb des Darstellungsbereichs")
    if not any(not m.dwell for m in moves):
        raise ValueError("Keine Bewegung gefunden")
    return moves
