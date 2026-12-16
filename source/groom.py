"""Rooted, tapered strand geometry for facial hair and scalp stubble."""
from sculpt import *
R=rng.uniform
G=rng.normal
def strands(label,p,n,d,length,span,thick,pale,curl,colors=(42,33,28),steps=7):
 count=len(p)
 d=norm(d-n*np.sum(d*n,axis=1,keepdims=True))
 cross=norm(np.cross(n,d))
 d=norm(d+cross*G(0,.20 if label=='Eyebrow' else .36,(count,1)))
 cross=norm(np.cross(n,d))
 t=np.linspace(0,1,steps)[None,:,None]
 base=p[:,None,:]
 phase=R(-pi,pi,(count,1,1))
 length=np.broadcast_to(length,(count,))[:,None,None]
 span=np.broadcast_to(span,(count,))[:,None,None]
 # Short hairs bend through only a fraction of a turn. A full angular
 # oscillation in a short shaft used to turn into a zigzag at the jaw.
 freq=R(2.35,7.4,(count,1,1))*(.37+.68*s(3,23,length))
 if label in ('Eyebrow','Lashes'):freq*=.49
 curl=np.minimum(np.broadcast_to(curl,(count,))[:,None,None]*R(.58,1.58,(count,1,1)),
                 (length+.35*span)*1.14/freq)
 d=d[:,None,:];cross=cross[:,None,:];n=n[:,None,:]
 f=(sin(phase+t*freq)-sin(phase))*curl
 h=(1-(1-t)**2)*span-.43+(cos(phase+t*freq)-cos(phase))*.55*curl*t
 h-=span*R(.0,.58,(count,1,1))*t**2
 center=base+d*length*t+cross*f+n*h
 tang=norm(np.gradient(center,axis=1))
 roll=R(-1.13,1.13,(count,1,1))
 w=norm(np.cross(n*cos(roll)+cross*sin(roll),tang))
 width=np.broadcast_to(thick,(count,))[:,None,None]*R(.64,1.47,(count,1,1))*(1-.93*t**R(1.18,2.8,(count,1,1)))
 pos=np.stack((center-width*w,center+width*w),axis=2)
 silver=R(0,1,count)<pale
 color=rgb(colors)+G(0,12,(count,1))
 grey=rgb([155,145,132])+G(0,25,(count,1))
 color=mix(color,grey,silver)
 color=color[:,None,:]*(.59+.47*sin(t*2.2)+.08*cos(phase+freq*t))
 normals=norm(n+cross*sin(phase+freq*t)*.24+d*.07)
 ix=(np.arange(count*steps)*2).reshape(count,steps)[:,:-1].ravel()
 ind=vec(ix,ix+1,ix+2,ix+2,ix+1,ix+3).reshape(-1,3)
 mesh(label,pos,color[:,:,None,:],.85,normal=np.broadcast_to(normals[:,:,None,:],pos.shape),indices=ind,double=True)
def fields(a,y):
 p=asymmetry(point(a,y))
 n=norm(np.cross(point(a+.003,y)-point(a-.003,y),point(a,y+1)-point(a,y-1)))
 return p,n
def hair():
 # clumps distributed on the actual sculpt surface
 for typ,count,ar,yr in [('Beard',48100,2.16,(1012,1565)),('Moustache',7050,.76,(1164,1317)),('Scalp',57800,pi,(600,1220))]:
  a=R(-ar,ar,count);y=R(*yr,count)
  x,y,z=point(a,y).T
  if typ=='Beard':density=beard(x,y,z)*s(1571,1490,y)**.32
  if typ=='Moustache':density=whisker(x,y,z)
  if typ=='Scalp':
   density=scalp(x,y,z)*s(618,719,y)
   # Isolated grey roots continue beyond the thinning hairline.
   density+=.024*s(1134,848,z)*s(801,667,y)*s(591,633,y)
   density+=.074*s(856,1093,y)*s(1211,1099,y)*s(605,510,z)
   density*=.9+.24*cos(.045*z-.027*y)+.19*sin(.09*z+.064*y+.014*x)
  mask=R(0,1,count)<density
  print(typ,mask.sum())
  a=a[mask];y=y[mask]
  # Neighboring follicles form loose pairs and tufts. Their direction
  # and curl follow a continuous field across the skin.
  if typ!='Scalp':
   j=np.where(R(0,1,len(a))<(.19 if typ=='Beard' else .14))[0]
   a=np.r_[a,a[j]+G(.001,.006,len(j))]
   y=np.clip(np.r_[y,y[j]+G(.1,1.92,len(j))],590,1567)
  p,n=fields(a,y);x,y,z=p.T
  k=len(p);u=abs(x);sg=np.sign(x)
  if typ=='Beard':
   heavy=s(1203,1420,y)*s(657,828,z)
   pale=(.018+.395*g(x+16,133)*g(y-1493,71)+.07*g(y-1475,78))*s(1120,1280,y)
   pale*=.89+.35*sin(x*.081+y*.042)+.24*sin(x*.04-y*.1)
   d=vec(-sg*.47+sin(x/17)*.38+sin(y*.127+x*.043)*.21,1,-.48+cos(y*.035)*.28)
   length=R(5.5,31,k)*(.26+.88*heavy)*(.94+.215*sin(.049*x+.064*y)+.12*cos(.082*y))
   length=length*(.83+.67*R(0,1,k)**3)
   strands(typ,p,n,d,length,R(3.6,16,k)*(.31+heavy*1.16),.158+.165*heavy,pale,
           .61+2.73*heavy,(43,32,24),11)
  if typ=='Moustache':
   d=vec(sg*(.44+.47*g(u-90,39)),1,-.31)
   strands(typ,p,n,d,R(12,30,k),R(4,13,k),.202,.05+.056*g(x,65),1.89,(47,36,32),9)
  if typ=='Scalp':
   d=vec(sg*.54+.29*sin(.034*z+.012*x),.84+.24*sin(.043*x+.024*y),
         -.54+.31*sin(.013*x+.019*y)+.19*cos(.025*y-.046*z))
   silver=.112+.69*s(765,600,y)+.092*sin(.04*y+.05*x)*sin(.047*z)
   strands('Close-cropped hair',p,n,d,R(7.1,23,k),R(2,9,k),.214,silver,R(.5,1.72,k),(48,39,34),8)
 for side in [-1,1]:
  u=R(49,225,879);x=side*u
  y=brow(u)+G(0,8.4,len(x))-side*2
  k=R(0,1,len(x))<s(47,92,u)*s(242,145,u)
  x=x[k];y=y[k];u=u[k]
  p,n=fields(np.arcsin(x/width(y)),y)
  d=vec(side*(.66+s(45,110,u)*.56),-.9+1.56*s(64,215,u),-.38)
  strands('Eyebrow',p,n,d,R(11,26,len(x)),R(2,7,len(x)),.184,.084,1.45,(45,37,32),7)
  u=R(88,207,84);x=side*u
  y=eye(x)[0]
  p=asymmetry(vec(x,y,eyeZ(x,y)+4))
  strands('Lashes',p,vec(0,0*y,1),vec(side*.67,-1,0),R(3,9,len(x)),R(9,21,len(x)),.266,.0,.43,(39,28,24),6)
  u=R(99,203,61);x=side*u
  y=eye(x)[1]+R(1.6,3.65,len(x))
  p,n=fields(np.arcsin(x/width(y)),y)
  strands('Lashes',p,vec(0,0*y,1),vec(side*(u-140)/72,1,.44),R(4,12,len(x)),R(4,12,len(x)),.264,.0,.25,(55,32,24),6)
 # Very fine short vellus fibers on scalp and cheek silhouettes.
 a=R(-pi,pi,26700);y=R(592,1440,len(a))
 x,y,z=point(a,y).T
 keep=R(0,1,len(a))<(.37+.4*s(1160,937,z))*s(1420,1190,y)*np.maximum(s(120,198,abs(x)),s(860,682,y))
 p,n=fields(a[keep],y[keep])
 strands('Vellus',p,n,vec(p[:,0]*.0004,1,-.5),R(1.4,6.5,len(p)),R(1.5,5.3,len(p)),.154,.05,.34,(148,112,92),4)
