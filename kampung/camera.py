"""Stable yaw-camera over a real shared ground plane; no roll or camera noise."""
from dataclasses import dataclass
from math import hypot
from .motion import sample, mix

@dataclass(frozen=True)
class Camera:
    width: int
    height: int
    eye: tuple
    look: tuple
    lens: float
    anchor: float
    near: float=.19
    center_x: float=.5

    @classmethod
    def at(cls,w,h,keys,t):
        return cls(w,h,tuple(sample(keys,t,'eye')),tuple(sample(keys,t,'look')),
                   sample(keys,t,'lens'),sample(keys,t,'anchor',.47))

    @property
    def basis(self):
        dx,dz=self.look[0]-self.eye[0],self.look[2]-self.eye[2]
        s=hypot(dx,dz)
        if s<.0001:raise ValueError("camera eye and look cannot have the same ground projection")
        return dx/s,dz/s,s

    @property
    def horizon(self):
        return self.height*(self.anchor+self.lens*(self.look[1]-self.eye[1])/self.basis[2])

    def coordinates(self,p):
        x,y,z=p; dx,dz,_=self.basis
        rx,rz=x-self.eye[0],z-self.eye[2]
        return rx*dz-rz*dx,y-self.eye[1],rx*dx+rz*dz

    def depth(self,p):return self.coordinates(p)[2]

    def from_camera(self,p):
        x,y,z=p
        f=self.height*self.lens/z
        return self.width*self.center_x+x*f,self.horizon-y*f

    def point(self,p):
        q=self.coordinates(p)
        if q[2]<self.near:return None
        return self.from_camera(q)

    def pixels(self,p):
        z=self.depth(p)
        return None if z<self.near else self.height*self.lens/z

    def polygon(self,points):
        """Clip geometry at the near plane instead of pinning behind-camera points."""
        pts=[self.coordinates(p) for p in points]
        cut=[]
        for a,b in zip(pts[-1:]+pts[:-1],pts):
            if (a[2]>=self.near)!=(b[2]>=self.near):
                u=(self.near-a[2])/(b[2]-a[2])
                cut.append((mix(a[0],b[0],u),mix(a[1],b[1],u),self.near))
            if b[2]>=self.near:cut.append(b)
        return [self.from_camera(p) for p in cut]
