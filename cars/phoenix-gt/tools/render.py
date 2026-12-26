"""Reproducible studio proofs of the exported GLB triangles. No game required."""
import json
import struct
import numpy as np
from PIL import Image
from cabin import EYE
from identity import ROOT


def load(path,frame=0):
    raw = path.read_bytes()
    magic,version,size,jslen,kind = struct.unpack_from('<4sIIII',raw)
    assert (magic,version,size,kind)==(b'glTF',2,len(raw),0x4e4f534a)
    gltf = json.loads(raw[20:20+jslen])
    def values(index):
        acc = gltf['accessors'][index]
        view = gltf['bufferViews'][acc['bufferView']]
        count={'SCALAR':1,'VEC3':3,'VEC4':4}[acc['type']]
        return np.frombuffer(raw,'<f4',count=count*acc['count'],
                             offset=28+jslen+view['byteOffset']).reshape(-1,count)
    rotations={}
    for clip in gltf.get('animations',[]):
        for channel in clip['channels']:
            sampler=clip['samplers'][channel['sampler']]
            rotations[channel['target']['node']]=values(sampler['output'])[frame].astype(float)
    faces=[]
    colors=[]
    for i,node in enumerate(gltf['nodes']):
        for part in gltf['meshes'][node['mesh']]['primitives']:
            xyz=values(part['attributes']['POSITION'])
            if i in rotations:
                q=rotations[i]/np.linalg.norm(rotations[i])
                xyz=xyz+2*np.cross(q[:3],np.cross(q[:3],xyz)+q[3]*xyz)
            xyz=xyz+node['translation']
            tri=xyz[:,[2,0,1]].reshape(-1,3,3)
            faces.extend(tri)
            colors.extend([part['material']]*len(tri))
    return gltf,np.array(faces),np.array(colors)


def unit(a):
    return a/np.linalg.norm(a,axis=-1,keepdims=True)


def perspective(tri,materials,v,right,up,w,h):
    # Clip in camera space first. Reciprocal depth is linear in screen space.
    q=(tri-EYE)@np.stack([right,-up,-v],axis=1)
    near=.065
    inside=q[:,:,2]>=near
    whole=inside.all(1)
    pieces=[]
    owners=[]
    for i in np.flatnonzero(inside.any(1)&~whole):
        polygon=[]
        for j in range(3):
            a,b=q[i,j-1],q[i,j]
            if inside[i,j]!=inside[i,j-1]:
                polygon.append(a+(b-a)*((near-a[2])/(b[2]-a[2])))
            if inside[i,j]:
                polygon.append(b)
        for k in range(1,len(polygon)-1):
            pieces.append([polygon[0],polygon[k],polygon[k+1]])
            owners.append(i)
    q=np.concatenate([q[whole],np.asarray(pieces).reshape(-1,3,3)])
    indices=np.r_[np.flatnonzero(whole),np.asarray(owners,dtype=int)]
    q[:,:,2]=1/q[:,:,2]
    q[:,:,:2]=q[:,:,:2]*q[:,:,2:]*w*.39+[w/2,h/2]
    return q,tri[indices],materials[indices]


def render(path,eye,width=1440,frame=0,*,cockpit=False,height=None):
    data,tri,materials=load(path,frame)
    v=unit(np.array(eye))
    right=unit(np.cross([0,0,1],v))
    up=np.cross(v,right)
    w=width*2
    h=2*(height or width//2)
    if cockpit:
        q,tri,materials=perspective(tri,materials,v,right,up,w,h)
    else:
        q=tri@np.stack([right,-up,v],axis=1)
        high=q.max((0,1))
        low=q.min((0,1))
        scale=min(.864*w/(high[0]-low[0]),.795*h/(high[1]-low[1]))
        q[:,:,:2]=(q[:,:,:2]-(high[:2]+low[:2])/2)*scale+[w/2,h*.49]
    y,x=np.ogrid[:h,:w]
    shadow=((x/w-.495)/.402)**2+((y/h-.71)/.153)**2
    bg=(1-.30*np.exp(-shadow*1.4)-.06*y/h)
    image=(bg[:,:,None]*[241,239,231]).astype('uint8')
    z=np.full((h,w),-np.inf)
    normals=unit(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    normals[normals@v<0]*=-1
    light=unit(np.array([.45,.34,1.]))
    diffuse=.49+.46*np.maximum(0,normals@light)+.23*normals[:,2]
    shine=(np.maximum(0,normals@unit(light+v)))**15
    spec=(np.maximum(0,normals@unit(np.array([-.5,-.1,1])+v)))**100
    c=np.zeros((len(tri),3))
    for i,material in enumerate(data['materials']):
        mask=materials==i
        base=np.array(material['pbrMetallicRoughness']['baseColorFactor'][:3])
        rough=material['pbrMetallicRoughness']['roughnessFactor']
        c[mask]=base*diffuse[mask,None]+material['emissiveFactor']
        c[mask]+=(.29*shine[mask]+.6*spec[mask])[:,None]*(1-rough)**3
        if material['name']=='glass':
            c[mask]+=.08*np.maximum(0,normals[mask,2:])**.8
    c=(np.clip(c,0,1)**(1/2.3)*255).astype('uint8')
    opacity=np.array([m['pbrMetallicRoughness']['baseColorFactor'][3]
                      for m in data['materials']])[materials]
    # Opaque depth pass, followed by tinted glass from back to front.
    glass=np.flatnonzero(opacity<1)
    for idx in np.r_[np.flatnonzero(opacity==1),glass[np.argsort(q[glass,:,2].mean(1))]]:
        (u,v1,t),(a,b,d),(e,f,g)=q[idx]
        rgb=c[idx]
        x0,x1=max(0,int(min(u,a,e))),min(w,int(max(u,a,e))+1)
        y0,y1=max(0,int(min(v1,b,f))),min(h,int(max(v1,b,f))+1)
        if x1<=x0 or y1<=y0:
            continue
        a-=u
        e-=u
        b-=v1
        f-=v1
        det=a*f-b*e
        if abs(det)<1e-7:
            continue
        yy,xx=np.ogrid[y0:y1,x0:x1]
        dx=xx-u
        dy=yy-v1
        r=(dx*f-dy*e)/det
        s=(dy*a-dx*b)/det
        depth=t+(d-t)*r+(g-t)*s
        zpart=z[y0:y1,x0:x1]
        ok=(r>=-1e-7)&(s>=-1e-7)&(r+s<=1.0000001)&(depth>zpart)
        region=image[y0:y1,x0:x1]
        if opacity[idx]==1:
            zpart[ok]=depth[ok]
            region[ok]=rgb
        else:
            region[ok]=opacity[idx]*rgb+(1-opacity[idx])*region[ok]
    return Image.fromarray(image).resize((width,h//2),Image.Resampling.LANCZOS)


if __name__=='__main__':
    render(ROOT/'art'/'club.glb',[-1,.27,.39],cockpit=True,height=900).save(ROOT/'art'/'cockpit.png')
    for variant,eye in [('club',[.79,1,.36]),('factory',[-.78,1,.33]),('graphite',[.9,1,.31])]:
        render(ROOT/'art'/f'{variant}.glb',eye).save(ROOT/'art'/f'{variant}.png')
    for label,eye in [('inspection',[1.45,1,.78]),('trunk',[-1.24,1,.78])]:
        render(ROOT/'art'/'inspection.glb',eye,frame=1).save(ROOT/'art'/f'{label}.png')
