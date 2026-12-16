from geometry import *
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

def posture():
 # Turn the shoulders and follow the movement through the trapezius.
 # The skull and all facial details remain in the same reference frame.
 for name,p,n,*_ in meshes:
  x,y,z=(p/.000235*[1,-1,1]+[0,1120,810]).T
  # Widen the temple and ear silhouette together after registration of
  # the material guides. The eyes and the bridge keep their measured span.
  if name not in ('Rib knit','Cotton jersey','Neck','Stubble'):
   u=sat((abs(x)-148)/119)
   w=(6.4+2.1*s(864,689,z))*s(1536,1361,y)
   p[:,0]+=.000235*np.sign(x)*u*u*(3-2*u)*w
   n[:,0]/=1.+6*u*(1-u)*w/119
   n[:]=norm(n)
  if name not in ('Rib knit','Cotton jersey'):continue
  follow=s(1347,1699,y)
  lean=.081
  co,si=cos(lean),sin(lean)
  xx=x*co+(z-727)*si
  zz=727+(z-727)*co-x*si
  # Slightly dropped right shoulder, level jaw and forward head carriage.
  yy=y+xx*(follow*.002)
  p[:]=(vec(xx,yy,zz)-[0,1120,810])*[.000235,-.000235,.000235]
  nx,ny,nz=n.T
  n[:]=norm(vec(nx*co+nz*si+ny*.002*follow,ny-nx*.002*follow,nz*co-nx*si))

def blendneck():
 import cv2
 _,p,n,c,*_=meshes[0]
 _,q,m,d,*_=next(k for k in meshes if k[0]=='Neck')
 def area(v):
  x,y,z=(v/.000235*[1,-1,1]+[0,1120,810]).T
  return np.where((y>1070)&(y<1640)&(z<1031))[0]
 a,b=area(p),area(q)
 def transition(p,n,c,q,m,d,a,b):
  dd,ix=cKDTree(q[b]).query(p[a],k=4)
  near=b[ix]
  target=norm(m[near].mean(axis=1))
  z=p[a,2]/.000235+810
  dy=1120-p[a,1]/.000235
  w=.51*s(93,5,dd[:,0]/.000235)*s(912,752,z)
  # Never brighten the pigmented head past the atlas color. Instead
  # extend that pigment onto the throat as the jaw turns under the chin.
  if p is not meshes[0][1]:
   join=s(1194,1347,dy)*s(1590,1530,dy)*s(612,736,z)
   w=np.maximum(w,.61*join*s(34,2.,dd[:,0]/.000235))
  return norm(mix(n[a],target,w)),mix(c[a],d[near].mean(axis=1),w)
 # The head encodes pigment in UV space, the neck in linear vertex colors.
 # Compare the two actual surface colors instead of their multipliers.
 uv,tex=surfaces[0]
 im=cv2.imread('cache/'+tex+'.jpg')
 xy=np.rint(uv*(im.shape[1],im.shape[0])-.5).astype(int)
 diffuse=im[xy[:,1],xy[:,0],::-1].astype('f')/255
 lin=((diffuse+.055)/1.055)**2.4*65535
 nn,cc=transition(p,n,lin,q,m,d,a,b)
 # Carry the beard's diffuse color over the boundary without stretching
 # individual hairs perpendicular to the edge on the neighboring surface.
 blurred=cv2.GaussianBlur(im,(0,0),6.7)
 brush=blurred[xy[:,1],xy[:,0],::-1].astype('f')/255
 soft=((brush+.055)/1.055)**2.4*65535
 m[b],d[b]=transition(q,m,d,p,n,soft,b,a)
 n[a]=nn;c[a]=np.clip(cc/np.maximum(1,lin[a])*65535,0,65535)
 # Follow the attached edge of the pinna into the temporal skin. The
 # free helix and the back of the ear keep their cartilage contour.
 for name,r,h,col,*_ in meshes:
  if not name.startswith('Ear'):continue
  side=np.sign(r[0,0])
  x,y,z=(p/.000235*[1,-1,1]+[0,1120,810]).T
  ids=np.where((side*x>195)&(y>930)&(y<1280)&(z>530)&(z<800))[0]
  du,ii=cKDTree(p[ids]).query(r)
  near=ids[ii]
  ez=r[:,2]/.000235+810
  root=s(571,708,ez)*s(16,0,du/.000235)
  h[:]=norm(mix(h,n[near],.75*root))
  col[:]=np.clip(mix(col,soft[near],.78*root),0,65535)
def occlusion():
 # Cosine-weighted local occlusion. Include the individual groom strands
 # in the acceleration structure to cast shadows onto surrounding skin.
 solid=[m for m in meshes if m[0] not in ('Beard','Moustache','Close-cropped hair','Eyebrow','Lashes','Stubble','Vellus')]
 scene=rtcore_scene.EmbreeScene()
 refs=[TriangleMesh(scene,m[1],m[4].astype('i')) for m in meshes]
 rand=np.random.default_rng(42)
 for name,p,n,c,ind,*_ in solid:
  ori=(p+n*.00009).astype('f')
  dark=0
  for i in range(28):
   d=norm(n+norm(rand.standard_normal(p.shape,dtype=np.float32))).astype('f')
   dist=scene.run(ori,d,query='DISTANCE')
   dark+=s(.046,.001,np.minimum(dist,.046))/28
  idx=ind.ravel();nxt=np.roll(ind,1,axis=1).ravel()
  avg=csr_matrix((np.ones(len(idx)),(idx,nxt)),shape=(len(p),len(p)))
  avg=avg+avg.T
  weights=1/np.maximum(1,avg@np.ones(len(p)))
  unfiltered=dark.copy()
  for _ in range(5):dark=.33*dark+.67*weights*(avg@dark)
  if name.startswith(('Head','Neck')):
   z=p[:,2]/.000235+810
   y=1120-p[:,1]/.000235
   # The overlapping volumes of the head and throat should have shared
   # ambient illumination, including along the steep underside of the jaw.
   dark*=1-s(1010,840,z)*s(1070,1220,y)
   if name=='Neck':
    # The jaw and throat overlap in the bind pose. Do not bake this
    # hidden-contact shadow into the mobile skin lower on the neck.
    dark*=1-.94*s(1217,1353,y)
  v=.95
  if name.startswith('Head'):
   v=.55
   dark+=.33*(unfiltered-dark)*s(920,1080,z)
  if name.startswith('Ear'):v=.39
  if name=='Enamel':v=.23
  if name in ('Cornea','Tear line'):v=.23
  c[:]=np.rint(c*np.clip(1-dark[:,None]*v*rgb([.87,.98,1.]),.21,1.))
 for name,p,n,c,*_ in meshes:
  if name not in ('Moustache','Beard','Eyebrow','Stubble','Close-cropped hair'):continue
  # Adjacent vertices form the two edges of a tapered fiber.
  root=p[::2]*.5+p[1::2]*.5
  vecs=n[::2]
  ori=(root+vecs*.00015).astype('f')
  occ=0
  for _ in range(6):
   d=norm(vecs+norm(rand.standard_normal(root.shape,dtype=np.float32))).astype('f')
   occ+=s(.006,.00025,np.minimum(.006,scene.run(ori,d,query='DISTANCE')))/6
  c[:]=np.rint(c*(1-.61*np.repeat(occ,2))[:,None])
