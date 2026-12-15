"""Vertical drop-cutter on triangles. All inputs are in physical millimetres."""
import numpy as np


def edge_contact(a,b,tool):
    # Local q is distance along the projected edge from its closest point to the axis.
    v = b-a
    length = np.hypot(v[:,0],v[:,1])
    safe = np.where(length>0,length,1.)
    ux,uy = v[:,0]/safe,v[:,1]/safe
    d = abs(a[:,0]*uy-a[:,1]*ux)
    q0 = a[:,0]*ux+a[:,1]*uy
    vertical = length==0
    d = np.where(vertical,np.hypot(a[:,0],a[:,1]),d)
    reach = np.sqrt(np.maximum(0,tool.radius**2-d*d))
    lo,hi = np.maximum(-reach,q0),np.minimum(reach,q0+length)
    slope = v[:,2]/safe
    q = np.where(slope>=0,hi,lo)
    if tool.shape=="ball":
        q = reach*slope/np.hypot(1,slope)
    elif tool.shape=="vee":
        k = tool.slope
        q = np.where(abs(slope)<k,d*slope/np.sqrt(np.maximum(1e-30,k*k-slope*slope)),q)
    elif tool.shape=="bull":
        # The toroidal corner has a monotonic derivative along a straight edge.
        left,right = lo,hi
        for _ in range(32):
            mid = (left+right)*.5
            r = np.hypot(mid,d)
            t = np.maximum(0,r-tool.radius+tool.corner)
            rising = slope*np.maximum(r,1e-30)*np.sqrt(np.maximum(0,tool.corner**2-t*t)) > mid*t
            left,right = np.where(rising,mid,left),np.where(rising,right,mid)
        q = (left+right)*.5
    q = np.clip(q,lo,hi)
    z = np.where(vertical,np.maximum(a[:,2],b[:,2]),a[:,2]+slope*(q-q0))
    return np.where((d<=tool.radius+1e-10)&(lo<=hi+1e-10),z-tool.height(np.hypot(q,d)),-np.inf)


def contact(triangles,tool):
    a,b,c = triangles.transpose(1,0,2)
    u,v = b-a,c-a
    normal = np.cross(u,v)
    valid = abs(normal[:,2])>1e-14
    grad = -normal[:,:2]/np.where(valid,normal[:,2],1.)[:,None]
    mag = np.hypot(*grad.T)
    radius = tool.contact_radius(mag)
    xy = grad*(radius/np.where(mag>0,mag,1))[:,None]
    dx,dy = (xy-a[:,:2]).T
    det = np.where(valid,normal[:,2],1.)
    s = (dx*v[:,1]-dy*v[:,0])/det
    t = (dy*u[:,0]-dx*u[:,1])/det
    inside = valid&(s>=-1e-10)&(t>=-1e-10)&(s+t<=1+1e-10)
    result = np.where(inside,a[:,2]+s*u[:,2]+t*v[:,2]-tool.height(radius),-np.inf)
    # When the plane optimum lies outside the triangle, inspect all three edges.
    missing = ~inside
    if missing.any():
        x,y,z = a[missing],b[missing],c[missing]
        result[missing] = np.maximum.reduce([edge_contact(x,y,tool),edge_contact(y,z,tool),
                                             edge_contact(z,x,tool)])
    return result


def compensate(triangles,z,dx,dy,tool):
    # Enumerate candidate point/triangle pairs in bounded batches.
    ny,nx = z.shape
    xy = triangles[:,:,:2]
    lo = np.ceil((xy.min(axis=1)-tool.radius)/[dx,dy]-1e-8).clip(0,[nx-1,ny-1]).astype(int)
    hi = np.floor((xy.max(axis=1)+tool.radius)/[dx,dy]+1e-8).clip(0,[nx-1,ny-1]).astype(int)
    size = hi-lo+1
    ends = np.cumsum(np.prod(size,axis=1))
    if ends[-1]>3500000:
        raise ValueError("Zu viele Werkzeugkontakte. Raster vergrößern oder Modell vereinfachen.")
    result = z.copy()
    for start in range(0,int(ends[-1]),50000):
        ids = np.arange(start,min(start+50000,ends[-1]))
        tri = np.searchsorted(ends,ids,side="right")
        offset = ids-(ends[tri]-size[tri,0]*size[tri,1])
        x = lo[tri,0]+offset%size[tri,0]
        y = lo[tri,1]+offset//size[tri,0]
        keep = np.isfinite(z[y,x])
        if not keep.any():
            continue
        x,y = x[keep],y[keep]
        local = triangles[tri[keep]].copy()
        local[:,:,0] -= (x*dx)[:,None]
        local[:,:,1] -= (y*dy)[:,None]
        np.maximum.at(result,(y,x),contact(local,tool))
    return result
