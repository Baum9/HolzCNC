"""Editable operations and assembly of a single offline simulation."""
from dataclasses import dataclass,asdict
from math import hypot,ceil
import json
from .tools import from_source
from .gcode import parse


def contours(paths,radius,side,direction):
    from shapely.geometry import Polygon
    result = []
    for path in paths:
        poly = Polygon([(x,y) for x,y,z in path])
        if side:
            poly = poly.buffer(radius if side==2 else -radius)
            if poly.is_empty:
                raise ValueError("Innenversatz zu groß für mindestens eine Kontur.")
        for piece in getattr(poly,"geoms",[poly]):
            for ring in [piece.exterior,*piece.interiors]:
                points = [(x,y,path[0][2]) for x,y in ring.coords]
                if direction and ring.is_ccw!=(direction==2):
                    points.reverse()
                result.append(points)
    return result


def ramp(path,length):
    """Descend along the path and retrace the same prefix at cutting depth."""
    prefix = [path[0]]
    distances = [0.]
    for a,b in zip(path,path[1:]):
        span = hypot(b[0]-a[0],b[1]-a[1])
        if not span:
            continue
        t = min(1.,(length-distances[-1])/span)
        prefix.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
        distances.append(distances[-1]+span*t)
        if distances[-1]>=length-1e-8:
            break
    if distances[-1]<=0:
        raise ValueError("Rampe benötigt eine XY-Strecke.")
    down = [(x,y,z*d/distances[-1]) for (x,y,z),d in zip(prefix,distances)]
    return down+prefix[-2::-1]


def generate(paths,tool,corrected,settings):
    if not paths:
        raise ValueError("Keine Bahn gefunden.")
    x0,y0,z0 = (settings[k] for k in ("x","y","z"))
    feed,plunge = settings["feed"],settings["plunge"]
    clearance = max(0,z0)+settings["clearance"]
    lines = ["; HolzCNC - nur Simulation / "+("3D-Radiuskorrektur" if corrected else "ohne Korrektur"),
             tool.snapshot(),"G21 G90 G17",f"T{tool.number} M6"]
    if settings.get("draw"):
        lines.extend(["M5", f"G0 Z{clearance:.4f}"])
    else:
        lines.extend([f"G0 Z{clearance:.4f}", f"S{settings['rpm']} M3"])
    def move(pt,f):
        x,y,z = pt
        return f"G1 X{x+x0:.4f} Y{y+y0:.4f} Z{z+z0:.4f} F{f}"
    for path in paths:
        x,y,z = path[0]
        lines.append(f"G0 X{x+x0:.4f} Y{y+y0:.4f}")
        entry = settings["entry"]
        if entry==1:
            lines.extend(move(pt,plunge) for pt in ramp(path,settings["length"]))
        elif entry==2:
            steps = max(1,ceil(abs(z)/settings["length"]))
            if steps+len(lines)>95000:
                raise ValueError("Zu viele Eintauchschritte.")
            for i in range(1,steps+1):
                lines.append(move((x,y,z*i/steps),plunge))
                if i<steps:
                    lines.append("G4 P0.2")
        else:
            lines.append(move(path[0],plunge))
        lines.extend(move(pt,feed) for pt in path[1:])
        lines.append(f"G0 Z{clearance:.4f}")
        if len(lines)>95000:
            raise ValueError("Zu viele Bahnsätze. Raster oder Abstand vergrößern.")
    return "\n".join(lines+["M5","M30"])


@dataclass
class Job:
    name: str
    kind: str
    path: str = ""
    source: str = ""
    settings: dict | None = None
    seconds: float = 0
    element_id: str = ""
    element_signature: str = ""
    element_ids: list[str] | None = None
    parameters: dict | None = None


def nc_block(source,clearance):
    """Resolve modal NC moves in isolation before concatenation."""
    moves = parse(source)
    lines = ["G21 G90 G17", "M5", f"G0 Z{clearance:.4f}", "G0 X0 Y0", "G0 Z0"]
    last_tool = last_rpm = None
    for move in moves:
        number = move.tool if move.tool is not None else 0
        if number!=last_tool:
            lines.append(f"T{number} M6")
            last_tool = number
        if move.rpm!=last_rpm:
            lines.append(f"S{move.rpm:.6f} M3" if move.rpm else "M5")
            last_rpm = move.rpm
        if move.stop:
            lines.append("M0")
        elif move.dwell:
            lines.append(f"G4 P{move.seconds:.9f}")
        else:
            x,y,z = move.end
            xyz = f"X{x:.9f} Y{y:.9f} Z{z:.9f}"
            lines.append("G0 "+xyz if move.rapid else f"G1 {xyz} F{move.feed:.9f}")
    return lines+["M5",f"G0 Z{clearance:.4f}"]


def assemble(jobs):
    if not jobs:
        raise ValueError("Noch keine Jobs vorhanden.")
    tools = {}
    clearance = max([.1]+[max(0,j.settings["z"])+j.settings["clearance"]
                            for j in jobs if j.kind in ("model","image","element","plate")]+[5. for j in jobs if j.kind=="nc"])
    lines = ["; HolzCNC - Jobplan / nur Simulation"]
    for i,job in enumerate(jobs,1):
        if not isinstance(job.name,str) or not job.name.strip() or not job.name.isprintable():
            raise ValueError("Ungültiger Jobname")
        lines.append(f"; Job {i} | {job.name}")
        if job.kind=="stop":
            lines.append("M0")
        elif job.kind=="wait":
            if not 0<job.seconds<=86400:
                raise ValueError("Ungültige Wartezeit")
            lines.append(f"G4 P{job.seconds:.3f}")
        elif job.kind=="nc":
            for line in job.source.splitlines():
                if line.startswith("; HolzCNC-Werkzeug "):
                    tool = from_source(line)
                    if tool.number in tools and tools[tool.number]!=tool:
                        raise ValueError(f"T{tool.number} ist mehrfach unterschiedlich definiert.")
                    tools[tool.number] = tool
                    lines.append(line)
            lines.extend(nc_block(job.source,clearance))
        elif job.kind in ("model","image","element","plate"):
            tool = from_source(job.source)
            if tool is None or not job.source.endswith("\nM30"):
                raise ValueError("Ungültige Bearbeitung")
            if tool.number in tools and tools[tool.number]!=tool:
                raise ValueError(f"T{tool.number} hat unterschiedliche Geometrien. Jobs mit derselben Werkzeugversion neu berechnen.")
            tools[tool.number] = tool
            # Use a common transfer level even if local Z offsets differ.
            for line in job.source.splitlines()[:-1]:
                lines.append(f"G0 Z{clearance:.4f}" if line.startswith("G0 Z") else line)
        else:
            raise ValueError("Unbekannter Jobtyp")
    source = "\n".join(lines+["M30"])
    parse(source)
    return source


def serialize(jobs):
    return json.dumps({"version":1,"jobs":[asdict(job) for job in jobs]},ensure_ascii=False,indent=2)


def restore(text):
    data = json.loads(text)
    if not isinstance(data,dict) or data.get("version")!=1 or not isinstance(data.get("jobs"),list):
        raise ValueError("Unbekanntes Jobformat")
    jobs = [Job(**j) for j in data["jobs"]]
    for j in jobs:
        if not isinstance(j.source,str) or not isinstance(j.path,str):
            raise ValueError("Ungültige Quelle")
        if j.kind in ("image","model") and (not isinstance(j.settings,dict)
                or not {"z","clearance","feed","rpm","mode"}.issubset(j.settings)
                or not all(type(v) in (float,int,bool) for v in j.settings.values())
                or not isinstance(j.source,str) or not isinstance(j.path,str)):
            raise ValueError("Fehlende Jobeinstellungen")
    assemble(jobs)
    return jobs
