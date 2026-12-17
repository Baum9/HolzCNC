"""Immutable simulation tools. NC snapshots remain independent of library edits."""
from dataclasses import dataclass, asdict
from math import tan, radians, isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import numpy as np

SHAPES = {"flat":"Schaftfräser", "ball":"Kugelfräser", "bull":"Torusfräser", "vee":"V-Fräser"}
PREFIX = "; HolzCNC-Werkzeug "


@dataclass(frozen=True)
class Tool:
    number: int
    name: str
    shape: str
    diameter: float
    corner: float = 0
    angle: float = 90

    def __post_init__(self):
        if type(self.number) is not int or not 1 <= self.number <= 999:
            raise ValueError("Werkzeugnummer 1 bis 999 wählen.")
        if not isinstance(self.name,str) or not self.name.strip() or len(self.name)>48 or not self.name.isprintable():
            raise ValueError("Werkzeugnamen mit 1 bis 48 Zeichen eingeben.")
        if not isinstance(self.shape,str) or self.shape not in SHAPES:
            raise ValueError("Unbekannte Werkzeugform.")
        if not all(type(v) in (float,int) and isfinite(v) for v in (self.diameter,self.corner,self.angle)):
            raise ValueError("Ungültige Werkzeugmaße.")
        if not .01 <= self.diameter <= 200 or not 1 <= self.angle <= 179 or not 0 <= self.corner <= 100:
            raise ValueError("Werkzeugmaße außerhalb des Eingabebereichs.")
        if self.shape=="bull" and not 0 < self.corner < self.radius:
            raise ValueError("Eckenradius muss größer als 0 und kleiner als der halbe Durchmesser sein.")

    @property
    def label(self):
        return f"T{self.number:02} · {self.name} · Ø {self.diameter:g}"

    @property
    def radius(self):
        return self.diameter/2

    @property
    def rounding(self):
        return self.radius if self.shape=="ball" else self.corner if self.shape=="bull" else 0

    @property
    def slope(self):
        return 1/tan(radians(self.angle/2))

    def height(self,r):
        """Height above the lowest point of the cutter, inside its footprint."""
        if self.shape=="vee":
            return r*self.slope
        b = self.rounding
        if not b:
            return np.zeros_like(r)
        t = np.maximum(0,r-(self.radius-b))
        return b-np.sqrt(np.maximum(0,b*b-t*t))

    def contact_radius(self,gradient):
        if self.shape=="vee":
            return np.where(gradient>self.slope,self.radius,0.)
        b = self.rounding
        return self.radius-b + b*gradient/np.hypot(1,gradient)

    def snapshot(self):
        return PREFIX+json.dumps(asdict(self),ensure_ascii=True)


DEFAULTS = (Tool(1,"Gerade","flat",6),Tool(2,"Kugel","ball",6),
            Tool(3,"Torus","bull",8,1),Tool(4,"Gravur","vee",10,0,60))


def from_source(source):
    for line in source.splitlines()[:5]:
        if line.startswith(PREFIX):
            try:
                return Tool(**json.loads(line[len(PREFIX):]))
            except (TypeError,ValueError,OverflowError) as error:
                raise ValueError("Ungültiges HolzCNC-Werkzeug im Dateikopf.") from error


def library(path, tools=None):
    if tools is None:
        if not path.exists():
            return list(DEFAULTS)
        try:
            tools = [Tool(**row) for row in json.loads(path.read_text(encoding="utf8"))]
        except (TypeError,ValueError,OverflowError) as error:
            raise ValueError(f"Werkzeugdatei prüfen: {error}") from error
        write = False
    else:
        write = True
    if not tools or len({t.number for t in tools})!=len(tools):
        raise ValueError("Mindestens ein Werkzeug und eindeutige T-Nummern erforderlich.")
    tools = sorted(tools,key=lambda t:t.number)
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps([asdict(tool) for tool in tools], ensure_ascii=False, indent=2)
        stream = NamedTemporaryFile(dir=path.parent, encoding='utf-8', mode='w', delete=False)
        temporary = Path(stream.name)
        try:
            with stream:
                stream.write(data)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return tools
