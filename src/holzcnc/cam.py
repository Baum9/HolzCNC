"""Generate centre lines for the offline viewer. Coordinates in mm."""
import io
import cv2
import numpy as np
from PySide6.QtGui import QImageReader, QImage
from PySide6.QtCore import Qt


def read_image(path):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.width()*size.height() > 40000000:
        raise ValueError("Bild zu groß (maximal 40 Megapixel)")
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    if max(image.width(), image.height()) > 1600:
        image = image.scaled(1600, 1600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    image = image.convertToFormat(QImage.Format_RGBA8888)
    rgba = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.width(), 4)
    return cv2.cvtColor(rgba, cv2.COLOR_RGBA2GRAY), rgba[:,:,3].copy()


def picture(data, width, depth, threshold, invert, spacing, hatch):
    gray, alpha = data
    h, w = gray.shape
    scale = width/w
    mask = ((gray > threshold if invert else gray <= threshold) & (alpha >= 128))
    if hatch:
        rows = max(1, int(np.ceil(h*scale/spacing)))
        if rows > 2000:
            raise ValueError("Zeilenabstand vergrößern (maximal 2000 Zeilen)")
        ys = (h*scale - (rows-1)*spacing)/2 + np.arange(rows)*spacing
        paths = []
        for n,y in enumerate(ys):
            row = mask[h-1-int(y/scale)]
            edges = np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2)
            for a,b in (edges[::-1,::-1] if n%2 else edges):
                paths.append([(a*scale,y,-depth),(b*scale,y,-depth)])
            if len(paths)>12000:
                raise ValueError("Zu viele Teilbahnen. Abstand oder Schwellwert ändern.")
    else:
        # Double each pixel so even single-pixel islands have a closed boundary.
        expanded = np.repeat(np.repeat(mask.astype(np.uint8),2,0),2,1)
        contours,_ = cv2.findContours(expanded,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        if len(contours)>12000:
            raise ValueError("Zu viele Konturen. Schwellwert ändern oder Bild vereinfachen.")
        paths = []
        for c in contours:
            pts = cv2.approxPolyDP(c, .65, True).reshape(-1,2)
            if len(pts)<3:
                continue
            path = [((x+.5)*scale/2, (h-(y+.5)/2)*scale, -depth) for x,y in pts]
            paths.append(path+[path[0]])
    return paths, h*scale, np.where(mask, 55, 215).astype(np.uint8)


def mesh(path):
    import trimesh
    if path.stat().st_size > 25000000:
        raise ValueError("Modell zu groß (maximal 25 MB)")
    kind = path.suffix[1:].lower()
    if kind not in ("stl","obj"):
        raise ValueError("Nur STL und OBJ")
    try:
        model = trimesh.load_mesh(io.BytesIO(path.read_bytes()),file_type=kind,
                                  process=False,skip_materials=True)
        triangles = np.asarray(model.triangles)
    except Exception as exc:
        raise ValueError("Modell konnte nicht gelesen werden") from exc
    if not len(triangles) or not np.isfinite(triangles).all():
        raise ValueError("Keine gültigen Dreiecke gefunden")
    if len(triangles)>100000:
        raise ValueError("Modell vereinfachen (maximal 100000 Dreiecke)")
    return triangles


def relief(triangles, width, depth, spacing, orientation, tool=None, stats=None, stepover=None):
    # Right-handed coordinate frames seen from the positive viewing axis.
    order = [(0,1,2),(1,2,0),(2,0,1)][orientation]
    points = triangles[:,:,list(order)].copy()
    points -= points.min(axis=(0,1))
    sx,sy,sz = points.max(axis=(0,1))
    if min(sx,sy,sz)<=0:
        raise ValueError("Für Reliefs muss das Modell in allen drei Achsen ausgedehnt sein.")
    height = width*sy/sx
    nx,ny = np.ceil(np.array([width,height])/[spacing,stepover if stepover is not None else spacing])+1
    if nx*ny>60000:
        raise ValueError("Raster zu fein. Abstand erhöhen (maximal 60000 Punkte).")
    nx,ny = int(nx),int(ny)
    points *= [(nx-1)/sx,(ny-1)/sy,depth/sz]
    z = np.full((ny,nx),-np.inf)
    low = np.ceil(points[:,:,:2].min(axis=1)-1e-8).astype(int).clip(0,[nx-1,ny-1])
    high = np.floor(points[:,:,:2].max(axis=1)+1e-8).astype(int).clip(0,[nx-1,ny-1])
    if np.prod(high-low+1,axis=1).sum()>15000000:
        raise ValueError("Zu viele Überlagerungen. Gröberes Raster wählen.")
    for (a,b,c),(x0,y0),(x1,y1) in zip(points,low,high):
        if x1<x0 or y1<y0:
            continue
        u,v = b-a,c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1e-12:
            continue
        y,x = np.ogrid[y0:y1+1,x0:x1+1]
        s = ((x-a[0])*v[1]-(y-a[1])*v[0])/det
        t = ((y-a[1])*u[0]-(x-a[0])*u[1])/det
        inside = (s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
        block = z[y0:y1+1,x0:x1+1]
        np.maximum(block,a[2]+s*u[2]+t*v[2],out=block,where=inside)
    if tool is not None:
        from .compensation import compensate
        dx,dy = width/(nx-1),height/(ny-1)
        corrected = compensate(points*[dx,dy,1],z,dx,dy,tool)
        if stats is not None:
            mask = np.isfinite(z)
            lift = corrected[mask]-z[mask]
            delta = np.full_like(z,np.nan)
            delta[mask] = lift
            stats["delta"] = delta
            stats.update(max_lift=float(lift.max(initial=0)),changed=int((lift>1e-5).sum()))
        z = corrected
    paths = []
    for j,row in enumerate(z):
        edges = np.flatnonzero(np.diff(np.r_[False,np.isfinite(row),False])).reshape(-1,2)
        for start,end in edges:
            if end-start<2:
                continue
            line = [(i*width/(nx-1),j*height/(ny-1),row[i]-depth) for i in range(start,end)]
            paths.append(line[::-1] if j%2 else line)
    gray = np.where(np.isfinite(z),50+z/depth*165,15)
    return paths,height,gray[::-1].astype(np.uint8)


def program(paths,tool=None,corrected=False):
    if not paths:
        raise ValueError("Keine Bahn gefunden. Parameter ändern.")
    if sum(len(p)+2 for p in paths)>80000:
        raise ValueError("Zu viele Segmente. Vorlage vereinfachen oder Abstand erhöhen.")
    lines = ["; HolzCNC - nur Simulation / keine Werkzeugkorrektur","G21 G90 G17","G0 Z5"]
    if tool:
        lines[0] = "; HolzCNC - nur Simulation / "+("3D-Radiuskorrektur" if corrected else "ohne Korrektur")
        lines.insert(1,tool.snapshot())
        lines.insert(3,f"T{tool.number} M6")
    for path in paths:
        x,y,z = path[0]
        lines.extend([f"G0 X{x:.4f} Y{y:.4f}",f"G1 Z{z:.4f} F150"])
        lines.extend(f"G1 X{x:.4f} Y{y:.4f} Z{z:.4f} F500" for x,y,z in path[1:])
        lines.append("G0 Z5")
    return "\n".join(lines+["M30"])

def model_outline(triangles, width, depth, step_z, step_xy, allowance, radius, clockwise=False):
    """Trace the outside of the projected model, at each depth from outside in."""
    from math import ceil, isfinite
    from shapely import area, polygons, union_all
    from shapely.geometry.polygon import orient

    if (not all(isfinite(value) for value in (width, depth, step_z, step_xy, allowance, radius))
            or min(width, depth, step_z, step_xy, radius) <= 0 or allowance < 0):
        raise ValueError("Positive Abmessungen und Zustellungen eingeben.")
    xy = triangles[:, :, :2].copy()
    xy -= xy.min(axis=(0, 1))
    sx, sy = xy.max(axis=(0, 1))
    if min(sx, sy) <= 0:
        raise ValueError("Das Modell braucht eine Ausdehnung in X und Y.")
    xy *= width / sx
    faces = polygons(xy)
    footprint = union_all(faces[area(faces) > 1e-12])
    if footprint.is_empty:
        raise ValueError("Keine geschlossene Modellkontur in der Draufsicht gefunden.")
    if footprint.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("Die Draufsicht enthält keine eindeutige Außenkontur.")

    z_passes = ceil(depth / step_z)
    xy_passes = ceil(allowance / step_xy)
    if z_passes * (xy_passes + 1) > 4000:
        raise ValueError("Zu viele Zustellungen. Breite, Tiefe oder Zustellungen anpassen.")

    # Remove holes before buffering: this strategy machines only the outer boundary.
    from shapely.geometry import Polygon
    parts = footprint.geoms if footprint.geom_type == "MultiPolygon" else [footprint]
    outside = union_all([Polygon(part.exterior) for part in parts])
    rings = []
    for index in range(xy_passes + 1):
        extra = max(0., allowance - index * step_xy)
        expanded = outside.buffer(radius + extra, quad_segs=8)
        pieces = expanded.geoms if expanded.geom_type == "MultiPolygon" else [expanded]
        rings.extend(list(orient(piece, sign=-1. if clockwise else 1.).exterior.coords)
                     for piece in pieces)
    if sum(map(len, rings)) * z_passes > 90000:
        raise ValueError("Zu viele Bahnpunkte. Modell oder Zustellungen vereinfachen.")
    paths = [[(x, y, -min(depth, (layer + 1) * step_z)) for x, y in ring]
             for layer in range(z_passes) for ring in rings]
    return paths, width * sy / sx
