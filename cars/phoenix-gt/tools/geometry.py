"""Small triangle and GLB writer. Author in metres, X forward, Y left, Z up."""
import json
import struct
from collections import defaultdict
from math import sin, cos, tau
import numpy as np


def linear(rgb):
    channels = (int(rgb[i:i+2],16)/255 for i in (1,3,5))
    return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]


def corner_normals(tri, angle=38):
    """Area-weighted per-corner normals. Faces meeting at more than `angle` degrees,
    or facing opposite ways, keep a hard edge."""
    tri = np.asarray(tri, dtype=float)
    cross = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    area = np.linalg.norm(cross, axis=1)
    unit = cross/np.maximum(area, 1e-30)[:,None]
    corners = tri.reshape(-1,3)
    _, vertex = np.unique(np.round(corners/1e-5).astype(np.int64), axis=0, return_inverse=True)
    vertex = vertex.ravel()
    face = np.repeat(np.arange(len(tri)), 3)
    order = np.argsort(vertex, kind="stable")
    sorted_v = vertex[order]
    starts = np.flatnonzero(np.r_[True, sorted_v[1:]!=sorted_v[:-1]])
    sizes = np.diff(np.r_[starts, len(order)])
    group_start = np.repeat(starts, sizes)
    group_size = np.repeat(sizes, sizes)
    limit = np.cos(np.radians(angle))
    total = np.zeros((len(order),3))
    mine = unit[face[order]]
    for k in range(sizes.max()):
        ok = k < group_size
        other = face[order[np.where(ok, group_start+k, 0)]]
        keep = ok & ((unit[other]*mine).sum(1) >= limit)
        total += np.where(keep[:,None], cross[other], 0)
    out = np.empty_like(total)
    out[order] = total
    length = np.linalg.norm(out, axis=1)
    out = np.where(length[:,None] > 1e-30, out/np.maximum(length,1e-30)[:,None], unit[face])
    return out.reshape(-1,3,3)


class Model:
    # Per-triangle refinement tags for the Blender pass (tools/refine.py):
    # 0 = smooth surface, r > 0 = box bevelled with radius r, r < 0 = soft cushion
    # (bevel |r|, then subdivided).
    def __init__(self):
        self.faces = defaultdict(lambda: defaultdict(list))
        self.tags = defaultdict(lambda: defaultdict(list))
        self.normals = {}
        self.materials = {}
        self.pivots = {}
        self.tag = 0.

    def material(self, name, color, metal=.05, rough=.5, glow=0, strength=None):
        rgb = linear(color)
        pbr = dict(baseColorFactor=rgb+[1], metallicFactor=metal, roughnessFactor=rough)
        self.materials[name] = dict(name=name, pbrMetallicRoughness=pbr,
                                    emissiveFactor=[v*glow for v in rgb], doubleSided=True)
        if strength is not None:
            # Vehicle Forge writes this into the lamp shader's emissive multiplier.
            self.materials[name]['extensions'] = {
                'KHR_materials_emissive_strength': {'emissiveStrength': strength}}

    def part(self, name, pivot=(0,0,0), axis=None):
        self.part_name = name
        self.pivots[name] = (np.array(pivot), axis)

    def panel(self, mat, points, outward=None):
        for i in range(1, len(points)-1):
            tri = np.array([points[0], points[i], points[i+1]], dtype=float)
            n = np.cross(tri[1]-tri[0], tri[2]-tri[0])
            if np.linalg.norm(n)<1e-10:
                continue
            if outward is not None and np.dot(n, outward)<0:
                tri = tri[::-1]
            self.faces[self.part_name][mat].append(tri)
            self.tags[self.part_name][mat].append(self.tag)

    def strip(self, mat, a, b, outward=None):
        assert len(a)==len(b)
        for i in range(len(a)-1):
            self.panel(mat, [a[i], a[i+1], b[i+1], b[i]], outward)

    def box(self, mat, center, dims, angle=0, axis=1, round=None, soft=False):
        # Rotate about the requested local axis. Edges are bevelled by the refine pass:
        # `round` metres, by default a fifth of the thinnest side up to 12 mm.
        r = min(.2*min(dims), .012) if round is None else round
        previous, self.tag = self.tag, (-r if soft else r)
        rot = np.eye(3)
        i,j = (axis+1)%3,(axis+2)%3
        rot[i,i]=rot[j,j]=cos(angle)
        rot[i,j],rot[j,i]=-sin(angle),sin(angle)
        half = np.array(dims)/2
        for k in range(3):
            for d in (-1,1):
                normal = rot[:,k]*d
                points=[]
                for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                    points.append(center + rot @ (np.roll([d,a,b],k)*half))
                self.panel(mat,points,normal)
        self.tag = previous

    def slab(self, mat, a, b, width, thick, up, round=None):
        """Box from a to b; `thick` along `up` (made perpendicular), `width` across."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = (b-a)/np.linalg.norm(b-a)
        u = np.asarray(up, float)-np.dot(up, t)*t
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        r = min(.2*min(width, thick), .012) if round is None else round
        previous, self.tag = self.tag, r
        corner = {(i,j,k): (b if i else a)+u*thick/2*j+v*width/2*k
                  for i in (0,1) for j in (-1,1) for k in (-1,1)}
        middle = (a+b)/2
        for quad in [[(0,-1,-1),(0,1,-1),(0,1,1),(0,-1,1)],[(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)],
                     [(0,-1,-1),(1,-1,-1),(1,-1,1),(0,-1,1)],[(0,1,-1),(1,1,-1),(1,1,1),(0,1,1)],
                     [(0,-1,-1),(1,-1,-1),(1,1,-1),(0,1,-1)],[(0,-1,1),(1,-1,1),(1,1,1),(0,1,1)]]:
            pts = [corner[c] for c in quad]
            self.panel(mat, pts, np.mean(pts, axis=0)-middle)
        self.tag = previous

    def sweep(self, mat, path, profile, up=(0,0,1), caps=True):
        """Sweep a closed convex profile [(across, up)] along a polyline. `across` points
        away from the path's left side (cross(tangent, up))."""
        path = np.asarray(path, float)
        tangent = np.gradient(path, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:,None]
        upv = np.asarray(up, float)
        side = np.cross(tangent, upv)
        side /= np.linalg.norm(side, axis=1)[:,None]
        lift = np.cross(side, tangent)
        rings = [[p+s*a+l*b for a,b in profile] for p,s,l in zip(path, side, lift)]
        for i in range(len(path)-1):
            ra, rb = rings[i], rings[i+1]
            mid = (path[i]+path[i+1])/2
            for j in range(len(profile)):
                quad = [ra[j], ra[j-1], rb[j-1], rb[j]]
                self.panel(mat, quad, np.mean(quad, axis=0)-mid)
        if caps:
            for ring, p, t in ((rings[0], path[0], -tangent[0]), (rings[-1], path[-1], tangent[-1])):
                self.panel(mat, ring, t)

    def lathe(self, mat, center, axis, profile, steps=32):
        # Closed ring bands, each profile point is (axial coordinate, radius).
        unit = np.eye(3)[axis]
        def ring(t,r):
            return [center + unit*t + r*np.roll([0,cos(i*tau/steps),sin(i*tau/steps)],axis)
                    for i in range(steps+1)]
        for (t,r),(s,q) in zip(profile,profile[1:]):
            self.strip(mat, ring(t,r),ring(s,q))

    def cylinder(self,mat,center,axis,radius,length,steps=32):
        h=length/2
        self.lathe(mat,center,axis,[(-h,0),(-h,radius),(h,radius),(h,0)],steps)

    def beam(self,mat,a,b,r):
        a,b=np.array(a),np.array(b)
        direction=(b-a)/np.linalg.norm(b-a)
        x=np.cross(direction,np.eye(3)[np.argmin(abs(direction))])
        x=x/np.linalg.norm(x)
        y=np.cross(direction,x)
        offsets=[r*(cos(i*tau/8)*x+sin(i*tau/8)*y) for i in range(9)]
        self.strip(mat,a+offsets,b+offsets)

    def export(self,path,info,motion=None):
        data=bytearray()
        views,accessors,nodes,meshes=[],[],[],[]
        materials = {k:v for k,v in self.materials.items() if any(k in g for g in self.faces.values())}
        def attribute(a,kind='VEC3'):
            a=np.ascontiguousarray(a,dtype='<f4')
            views.append(dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes))
            if kind=='VEC3':
                a=np.ascontiguousarray(a[:,[1,2,0]])
                views[-1]['target']=34962
            data.extend(a.tobytes())
            accessors.append(dict(bufferView=len(views)-1,componentType=5126,count=len(a),
                                  type=kind,min=a.min(0).tolist(),max=a.max(0).tolist()))
            return len(accessors)-1
        for name,groups in self.faces.items():
            origin,axis=self.pivots[name]
            primitives=[]
            for mat,faces in groups.items():
                tri=np.asarray(faces)
                n=self.normals.get((name,mat))
                if n is None:
                    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                    n=(n/np.linalg.norm(n,axis=1)[:,None]).repeat(3,axis=0)
                attrs=dict(POSITION=attribute(tri.reshape(-1,3)-origin),
                           NORMAL=attribute(np.asarray(n).reshape(-1,3)))
                primitives.append(dict(attributes=attrs, material=list(materials).index(mat)))
            node=dict(name=name,mesh=len(meshes),translation=origin[[1,2,0]].tolist())
            if axis:
                node['extras']={'motionAxis':axis}
            nodes.append(node)
            meshes.append(dict(name=name,primitives=primitives))
        triangles=len(data)//72
        used=sorted({k for m in materials.values() for k in m.get('extensions',{})})
        doc=dict(asset=dict(version='2.0',generator='Phoenix GT workshop'),scene=0,
                 scenes=[dict(nodes=list(range(len(nodes))),extras=info)],nodes=nodes,meshes=meshes,
                 buffers=[dict(byteLength=len(data))],bufferViews=views,accessors=accessors,
                 materials=list(materials.values()))
        if used:
            doc['extensionsUsed']=used
        if motion:
            # Closed, open, hold, close. Use GLB-local hinge axes and unit quaternions.
            frames=attribute([[0],[1.5],[3],[4.5]],'SCALAR')
            channels,samplers=[],[]
            for name,degrees in motion.items():
                i=next(i for i,node in enumerate(nodes) if node['name']==name)
                axis='XYZ'.index(nodes[i]['extras']['motionAxis'])
                turn=np.deg2rad(degrees)/2
                rotation=[0,0,0,cos(turn)]
                rotation[axis]=sin(turn)
                rest=[0,0,0,1]
                values=attribute([rest,rotation,rotation,rest],'VEC4')
                channels.append(dict(sampler=len(samplers),target=dict(node=i,path='rotation')))
                samplers.append(dict(input=frames,output=values,interpolation='LINEAR'))
            doc['animations']=[dict(name='Panel inspection',channels=channels,samplers=samplers)]
            doc['buffers'][0]['byteLength']=len(data)
        meta=json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
        meta+=b' '*(-len(meta)%4)
        path.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(data),len(meta),0x4e4f534a)
                         +meta+struct.pack('<I4s',len(data),b'BIN\0')+data)
        print(path.name,len(nodes),'parts',triangles,'triangles')
