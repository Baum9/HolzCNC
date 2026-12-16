"""Orthographic stock view. Each depth sample represents a vertical material column."""
from math import sin,cos,radians
import cv2
import numpy as np
from PySide6.QtCore import QPointF,QRectF
from PySide6.QtGui import QImage,QColor
from itertools import product
from .machine_view import draw_machine, draw_reference, machine_bed, machine_corners


def surface(rem,ca,sa,cb,sb,scale,w,h):
    s = rem.stock
    depth = rem.depth
    # Resample in camera coordinates, far row first.
    cols = np.arange(w,dtype=np.float32)[None,:]-(w-1)/2
    n = max(2,int((abs(sa)*s.width+abs(ca)*s.height)*scale*1.25)+1)
    rows = (np.arange(n,dtype=np.float32)[:,None]-(n-1)/2)/1.25
    x = (cols*ca+rows*sa)/scale
    y = (cols*sa-rows*ca)/scale
    valid = (abs(x)<=s.width/2)&(abs(y)<=s.height/2)
    d = cv2.remap(depth,(x+s.width/2)/rem.dx-.5,(y+s.height/2)/rem.dy-.5,
                  cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    valid &= d<s.thickness-1e-5
    # Project the top edge of each column and retain the nearest visible material.
    top = np.rint(h/2+rows*sb+(d-s.thickness/2)*scale*cb).astype(np.int32)
    top[~valid] = h
    index = np.full((h+1,w),-1,np.int32)
    col = np.arange(w)[None,:]
    np.maximum.at(index,(np.clip(top,0,h),col),np.arange(n)[:,None])
    hit = np.maximum.accumulate(index[:-1],axis=0)
    py = np.arange(h)[:,None]
    visible = (hit>=0)&(py<=h/2+rows[:,0][hit]*sb+scale*s.thickness*.5*cb+.5)
    side = py>top[hit,col]+1
    # Normal lighting plus subtle grain in workpiece coordinates.
    dr,dc = np.gradient(d)
    gx,gy = dc*scale,dr*(1.25*scale)
    light = (.83-.36*gx-.44*gy)/np.sqrt(1+gx*gx+gy*gy)
    grain = .035*np.sin(y*5+np.sin(x*.16)+np.sin(y*1.8))+.018*np.sin(y*13+x*.18)
    tone = np.clip(.32+.83*light+grain,.32,1.15)[hit,col]
    tone[side] = .57
    cut = d[hit,col]>.0001
    rgba = np.empty((h,w,4),np.uint8)
    for k,(base,fresh) in enumerate([(193,239),(133,190),(77,115)]):
        rgba[:,:,k] = np.minimum(255,tone*np.where(cut,fresh,base))
    rgba[:,:,3] = visible*255
    return QImage(rgba.data,w,h,w*4,QImage.Format_RGBA8888).copy()


def draw_material(view,p):
    rem = view.removal
    s = rem.stock
    a,b = radians(view.yaw),radians(max(0,view.pitch))
    ca,sa,cb,sb = cos(a),sin(a),cos(b),sin(b)
    width = abs(ca)*s.width+abs(sa)*s.height
    height = (abs(sa)*s.width+abs(ca)*s.height)*sb+s.thickness*cb
    center_xyz = s.x+s.width/2, s.y+s.height/2, s.top-s.thickness/2
    envelope = view.envelope
    model = envelope is not None and view.show_machine
    if model or (envelope and view.show_envelope):
        corners = list(product((s.x, s.x+s.width), (s.y, s.y+s.height),
                               (s.top-s.thickness, s.top)))
        if model:
            bed = machine_bed(envelope, s)
            corners.extend(machine_corners(envelope, bed))
        if view.show_envelope:
            corners.extend(product(*envelope.bounds))
        screen, scale, camera = view.projection(corners)
        center = screen(center_xyz)
        if model:
            draw_machine(p, envelope, bed, (0, 0, 0), screen, camera, parts=(0,))
    else:
        scale = min((view.width()-70)/width,(view.height()-106)/height)*view.zoom
        center = QPointF(view.width()/2,view.height()/2+5)+view.pan

    density = min(scale,720/max(width,height,s.width,s.height))
    w,h = int(width*density)+4,int(height*density)+4
    key = (rem.revision,view.yaw,view.pitch,w,h,density)
    if view.material_key!=key:
        view.material_image = surface(rem,ca,sa,cb,sb,density,w,h)
        view.material_key = key
        view.removed = rem.volume
        view.deepest = float(rem.depth.max())
    factor = scale/density
    p.drawImage(QRectF(center.x()-w*factor/2,center.y()-h*factor/2,w*factor,h*factor),view.material_image)
    if envelope and view.show_envelope:
        view.draw_envelope(p, screen)
    if model:
        p.save()
        p.setOpacity(.84)
        draw_machine(p, envelope, bed, view.machine_position(bed), screen, camera, parts=(1, 2, 3))
        p.restore()
    if view.tool and view.cutter and view.sim.index<len(view.sim.moves):
        x,y,z = view.sim.position
        x -= s.x+s.width/2
        y -= s.y+s.height/2
        z -= s.top-s.thickness/2
        tip = center+QPointF(x*ca+y*sa,(x*sa-y*ca)*sb-z*cb)*scale
        view.draw_cutter(p,tip,scale,sb,cb)
    if envelope and (model or view.show_envelope):
        draw_reference(p, envelope, screen)
    p.setPen(QColor("#deebfa"))
    p.drawText(14,24,f"Rohteil   {s.width:g} × {s.height:g} × {s.thickness:g} mm    ·    Raster {max(rem.dx,rem.dy):.3f} mm")
    p.setPen(QColor("#55dfbf"))
    p.drawText(14,view.height()-15,f"Abtrag ≈ {view.removed/1000:.3f} cm³    ·    Tiefe {view.deepest:.3f} mm")
