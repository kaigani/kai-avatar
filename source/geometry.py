"""Small parametric mesh builder. Sculpt coordinates run down from the crown. Units ~0.235 mm."""
import json,struct,time
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator as Pchip, CubicSpline
from scipy.ndimage import gaussian_filter
rng=np.random.default_rng(4986)
pi=np.pi
sin,cos,sq,abs=np.sin,np.cos,np.sqrt,np.abs
def vec(*a): return np.stack(np.broadcast_arrays(*a),-1)
def norm(a): return a/np.maximum(1e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def sat(a):return np.clip(a,0,1)
def s(a,b,v):
 t=sat((v-a)/(b-a));return t*t*(3-2*t)
def g(x,w):return np.exp(-(x/w)**2)
def rgb(c):return np.array(c,dtype=float)
def mix(a,b,f):return a+(np.array(b)-a)*np.asarray(f)[...,None]
def curve(points,smooth=False):
 xs,ys=np.array(points).T
 fn=(CubicSpline if smooth else Pchip)(xs,ys)
 return lambda x:fn(np.clip(x,xs[0],xs[-1]))
def grid(u,v,n,m):return np.meshgrid(np.linspace(*u,n),np.linspace(*v,m))
def surface(p):
 return norm(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
def noise(shape,d):
 a=gaussian_filter(rng.normal(size=shape),d)
 return a/a.std()
meshes=[]
surfaces={}
def uv_grid(p):
 h,w=p.shape[:2]
 return vec(*grid((0,1),(0,1),w,h)).astype('<f')
def mesh(name,p,color,rough=.62,flip=False,normal=None,indices=None,double=False,metal=0,albedo=None,uv=None):
 if indices is None:
  a=np.arange(p.shape[0]*p.shape[1]).reshape(p.shape[:2])[:-1,:-1].ravel()
  b=a+p.shape[1]
  indices=vec(a,a+1,b,b,a+1,b+1).reshape(-1,3)
 if normal is None: normal=surface(p)
 if flip:normal=-normal;indices=indices[:,::-1]
 # reflect downwards image coordinates into Three.js
 pos=((p.reshape(-1,3)-[0,1120,810])*[.000235,-.000235,.000235]).astype('<f')
 n=(normal.reshape(-1,3)*[1,-1,1]).astype('<f')
 col=np.broadcast_to(color,p.shape).reshape(-1,3)
 lin=sat(col/255)
 lin=np.where(lin<.04045,lin/12.92,((lin+.055)/1.055)**2.4)
 col=np.round(lin*65535).astype('<H')
 if albedo is not None:
  if uv is None: uv=uv_grid(p)
  surfaces[len(meshes)]=(uv.reshape(-1,2).astype('<f'),albedo)
 meshes.append((name,pos,n,col,indices[:,::-1].copy(),rough,double,metal))
def blob(name,center,radius,c,rough=.6,exp=1,tilt=0,yaw=0,N=40):
 a,b=grid((-pi,pi),(-pi/2+.0001,pi/2-.0001),N,25)
 pw=lambda d:np.sign(d)*abs(d)**exp
 x=radius[0]*pw(sin(a)*cos(b));y=radius[1]*pw(sin(b));z=radius[2]*pw(cos(a)*cos(b))
 x,y=x*cos(tilt)-y*sin(tilt),x*sin(tilt)+y*cos(tilt)
 x,z=x*cos(yaw)+z*sin(yaw),z*cos(yaw)-x*sin(yaw)
 mesh(name,vec(x,y,z)+center,c,rough)
def write(path):
 gl={'asset':{'version':'2.0','generator':'Kai | Parametric portrait'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'accessors':[],'bufferViews':[],'materials':[]}
 buf=bytearray()
 def append(k,data):
  i=len(gl[k]);gl[k].append(data);return i
 def put(arr,kind,typ,normal=False,bounds=False):
  off=len(buf);buf.extend(arr.tobytes());buf.extend(bytes(-len(buf)%4))
  view=append('bufferViews',dict(buffer=0,byteOffset=off,byteLength=arr.nbytes,target=34963 if typ=='SCALAR' else 34962))
  a=dict(bufferView=view,componentType=kind,count=len(arr),type=typ)
  if normal:a['normalized']=True
  if bounds:a.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
  return append('accessors',a)
 textures={}
 def texture(key):
  if key in textures:return textures[key]
  src=Path('cache',key+'.jpg')
  data=src.read_bytes()
  off=len(buf);buf.extend(data);buf.extend(bytes(-len(buf)%4))
  view=append('bufferViews',dict(buffer=0,byteOffset=off,byteLength=len(data)))
  gl.setdefault('images',[]);gl.setdefault('textures',[])
  img=append('images',dict(name=key,bufferView=view,mimeType='image/jpeg'))
  textures[key]=append('textures',dict(source=img,sampler=1 if key=='jersey' else 0))
  gl['samplers']=[dict(magFilter=9729,minFilter=9987,wrapS=m,wrapT=m) for m in (33071,10497)]
  return textures[key]
 for mi,(name,p,n,c,ind,r,d,m) in enumerate(meshes):
  assert np.isfinite(p).all() and np.isfinite(n).all(),name
  # pack three 16-bit color components with an opaque fourth component for vertex alignment
  c=np.column_stack((c,np.full(len(c),65535,dtype='<H')))
  attr=dict(POSITION=put(p,5126,'VEC3',bounds=True),NORMAL=put(n,5126,'VEC3'),COLOR_0=put(c,5123,'VEC4',True))
  idx=put(ind.ravel().astype('<I' if len(p)>65535 else '<H'),5125 if len(p)>65535 else 5123,'SCALAR')
  pbr=dict(metallicFactor=m,roughnessFactor=r)
  if mi in surfaces:
   uv,tex=surfaces[mi]
   assert len(uv)==len(p) and np.isfinite(uv).all()
   attr['TEXCOORD_0']=put(uv,5126,'VEC2')
   pbr['baseColorTexture']=dict(index=texture(tex))
  mat=append('materials',dict(name=name,doubleSided=d,pbrMetallicRoughness=pbr))
  geom=append('meshes',dict(name=name,primitives=[dict(attributes=attr,indices=idx,material=mat)]))
  gl['scenes'][0]['nodes'].append(append('nodes',dict(name=name,mesh=geom)))
 gl['buffers']=[dict(byteLength=len(buf))]
 h=json.dumps(gl,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
 Path(path).write_bytes(struct.pack('<4sIIII',b'glTF',2,len(h)+len(buf)+28,len(h),0x4e4f534a)+h+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
 print(path,len(buf),sum(len(m[4]) for m in meshes),'triangles')
