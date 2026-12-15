"""Height field of remaining material. XY cells are sampled at their centres."""
from dataclasses import dataclass
from math import ceil
import numpy as np
from .compensation import edge_contact


@dataclass(frozen=True)
class Stock:
    x: float
    y: float
    width: float
    height: float
    thickness: float = 12.
    top: float = 0.
    resolution: int = 384

    @classmethod
    def around(cls, moves, margin):
        points = [p for m in moves if not m.rapid and not m.dwell for p in (m.start,m.end)]
        if not points:
            points = [m.end for m in moves]
        x,y,z = zip(*points)
        return cls(min(x)-margin,min(y)-margin,max(x)-min(x)+2*margin,
                   max(y)-min(y)+2*margin,max(12,ceil(-min(z)+2)))


class Removal:
    def __init__(self,stock,tools,fallback):
        self.stock = stock
        self.tools = tools
        self.fallback = fallback
        pitch = max(stock.width,stock.height)/stock.resolution
        nx,ny = max(2,ceil(stock.width/pitch)),max(2,ceil(stock.height/pitch))
        self.dx,self.dy = stock.width/nx,stock.height/ny
        self.x = stock.x+(np.arange(nx)+.5)*self.dx
        self.y = stock.y+(np.arange(ny)+.5)*self.dy
        self.depth = np.zeros((ny,nx),np.float32)
        self.index = 0
        self.partial = None
        self.snapshots = {}
        self.undo = None
        self.revision = 0

    def cutter(self,move):
        return self.tools.get(move.tool,self.fallback)

    def cut(self,start,end,tool,temporary=False):
        top = self.stock.top
        if min(start[2],end[2])>=top:
            return
        r = tool.radius
        i,j = np.searchsorted(self.x,[min(start[0],end[0])-r-1e-10,max(start[0],end[0])+r+1e-10])
        k,l = np.searchsorted(self.y,[min(start[1],end[1])-r-1e-10,max(start[1],end[1])+r+1e-10])
        if i>=j or k>=l:
            return
        x,y = self.x[None,i:j]-start[0],self.y[k:l,None]-start[1]
        vx,vy = end[0]-start[0],end[1]-start[1]
        block = self.depth[k:l,i:j]
        if temporary:
            self.undo = (block,block.copy())
        # Horizontal and vertical sweeps have a direct nearest-point solution.
        if start[2]==end[2] or (vx==0 and vy==0):
            t = np.clip((x*vx+y*vy)/(vx*vx+vy*vy),0,1) if vx or vy else 0
            distance = np.hypot(x-vx*t,y-vy*t)
            removed = np.where(distance<=r,top-min(start[2],end[2])-tool.height(distance),0)
        else:
            # Mirror Z to reuse the drop-cutter edge maximum for a ramp.
            a = np.empty((block.size,3))
            a[:,0] = np.broadcast_to(-x,block.shape).ravel()
            a[:,1] = np.broadcast_to(-y,block.shape).ravel()
            a[:,2] = top-start[2]
            b = a+[vx,vy,start[2]-end[2]]
            removed = edge_contact(a,b,tool).reshape(block.shape)
        np.maximum(block,np.minimum(removed,self.stock.thickness),out=block)
        self.revision += 1

    def sync(self,sim):
        target = sim.index
        stride = max(100,ceil(len(sim.moves)/12))
        if target==self.index and self.partial==sim.local:
            return
        # A partial cut is only a preview. Restore the exact previous cells so
        # the final surface never depends on frame timing or playback speed.
        if self.undo is not None:
            block,original = self.undo
            block[:] = original
            self.undo = None
            self.revision += 1
        self.partial = None
        checkpoint = max((i for i in self.snapshots if i<=target),default=0)
        if self.index>target or checkpoint>self.index:
            self.index = checkpoint
            if self.index:
                self.depth[:] = self.snapshots[self.index]
            else:
                self.depth.fill(0)
            self.revision += 1
        while self.index<target:
            move = sim.moves[self.index]
            if not move.rapid and not move.dwell:
                self.cut(move.start,move.end,self.cutter(move))
            self.index += 1
            if self.index%stride==0 and self.index not in self.snapshots:
                self.snapshots[self.index] = self.depth.copy()
        if sim.local and not sim.manual:
            move = sim.moves[target]
            if not move.rapid and not move.dwell:
                self.cut(move.start,sim.position,self.cutter(move),temporary=True)
            self.partial = sim.local

    @property
    def volume(self):
        return float(self.depth.sum(dtype=np.float64))*self.dx*self.dy
