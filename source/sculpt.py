"""Cross sections in sculpt units. x points to the sitter's left and y points down.
The landmarks below are hand set. The generator never opens the photographs.
"""
from geometry import *

sections=np.array([
 [576,.12,769,770,771],[580,45,702,772,846],[591,91,633,780,913],
 [612,134,576,783,976],[650,179,523,793,1045],[703,218,480,803,1094],
 [766,248,442,811,1131],[832,268,416,818,1153],[875,277,403,821,1164],
 [901,279,398,822,1167],[934,278,394,827,1152],[976,275,393,832,1143],
 [1015,278,396,834,1148],[1056,278,402,836,1154],[1110,272,417,833,1152],
 [1168,264,441,825,1156],[1210,258,466,812,1173],[1250,250,488,806,1180],
 [1300,240,526,806,1177],[1360,224,575,818,1176],[1405,209,628,847,1182],
 [1460,180,714,896,1183],[1505,147,793,955,1174],[1540,101,877,991,1139],
 [1560,64,949,1015,1090],[1572,.12,1015,1016,1017]])
width,back,mid,front=[curve(list(zip(sections[:,0],v)),True) for v in sections.T[1:]]
# The crown is a pole. Interpolating the first stations in height compresses
# the rings unevenly and can put a flat along a three-quarter silhouette.
# The square-root parameter has a finite nonzero slope at the pole.
def cap(original,first,second,third=0):
 def sample_height(y):
  t=np.sqrt(np.clip(y-576.,0,200))
  dome=first+t*(second+third*t*t)
  return dome+(original(y)-dome)*s(611,694,y)
 return sample_height
width=cap(width,.12,23.15,-.0225)
front=cap(front,771,36.37,-.062)
back=cap(back,769,-34.17,.074)
mid=cap(mid,770,2.09,.0035)
nose=curve([(820,0),(880,10),(910,17),(952,21),(982,26),(1020,45),(1065,77),(1098,102),(1117,110),(1126,112),(1138,109),(1146,101),(1151,91),(1155,76),(1159,41),(1168,17),(1192,1)])
bridge=curve([(820,47),(920,54),(972,45),(1040,42),(1084,48),(1110,55),(1135,51),(1158,32),(1190,20)])
nostril=curve([(14,1155),(27,1146),(47,1139),(58,1138),(66,1140),(76,1150)])
brow=curve([(44,900),(72,891),(110,889),(148,888),(175,891),(200,900),(222,913),(244,931)],True)

def eye(x):
 # The outer canthi, lids and tear ducts follow separate arcs on each side.
 u=abs(x); sign=np.tanh(x/13.)
 q=(u-140.5-.7*sign)/(67-1.4*sign)
 f=sat(1-q*q)
 yc=977+4.7*q-1.6*sign+1.15*sin(x/26)
 top=yc-(17.24+sign*.78)*f**1.19-2.25*q*f-1.18*g(q-.44,.38)*f
 bottom=yc+(16.77+.66*sign)*f**1.24+1.29*q*f+2.6*g(q+.79,.17)*s(-1,-.8,q)
 return top,bottom,q

def lips(x):
 u=abs(x)
 f=sat(1-(u/112.5)**2)
 line=1293.7-2.1*g(x+32,35)+1.8*sin(x/33)+2*g(u-103,37)
 top=line-(10.85+5.9*g(u-41,25)-2.72*g(u,19))*f**1.22
 bot=line+(16.2+3.55*g(x-11,44))*f**1.28
 return top,bot,f

def traits(x,y):
 u=sq(x*x+9);sg=np.tanh(x/9.)
 et,eb,q=eye(x)
 br=brow(u)-2.3*sg
 lt,lb,lf=lips(x)
 fold=91+.70*(y-1140)-.00125*(y-1140)**2
 # Temples, cheek fat and zygomatic arch.
 h=17*g(u-170,83)*g(y-1064,85)-11*g(u-239,47)*g(y-940,57)
 h+=7*g(u-228,38)*g(y-1049,46)-4*g(u-218,50)*g(y-1178,80)
 h+=2.3*sg*g(u-176,67)*g(y-1071,88)
 h+=8.6*g(u-132,96)*g(y-br,40)+5.9*g(u-81,59)*g(y-br,33)
 h-=22*g(u-128,79)*g(y-964,50)+11*g(u-76,42)*g(y-987,32)
 h+=4.4*g(u-144,55)*g(y-eb-15,14)
 h-=2.3*g(u-126,70)*g(y-eb-28,7)
 h-=3.3*g(u-164,61)*g(y-et+20,5)
 h-=3.6*g(u-98,42)*g(y-1022+.32*(u-130),10)
 # Bridge, tip, alae, soft triangular facets and recessed nostril floors.
 sn=x-3.3*g(y-1103,93)+1.58*g(y-992,61)
 un=sq(sn*sn+6.)
 h+=nose(y)*np.exp(-(un/bridge(y))**(2.02+.37*g(y-1123,36)))
 h+=10.1*(g(sn-26,35)+g(sn+26,35))*g(y-1053,73)
 h+=36*g(un-77,24)*g(y-1146+sg*1.6,26)+19*g(un-69,33)*g(y-1130,35)
 h+=7*g(un-84,15)*g(y-1145,17)+6*(g(sn-15,24)+g(sn+15,24))*g(y-1114,28)
 h-=8*g(un-100+.26*(y-1135),7)*g(y-1136,26)
 h-=8*g(y-1165+.002*(un-54)**2,6)*g(un-66,31)
 h-=23*g(y-nostril(un)+x*.027-4.2,8.2)*s(12,35,un)*s(77,58,un)
 h+=9*g(un-18,11)*g(y-1188,30)-4*g(x,13)*g(y-1190,28)
 h-=6*g(u-fold+sg*2,11)*g(y-1212,84)+6*g(u-131,22)*g(y-1298,27)
 h+=9*g(u-97,61)*g(y-1220,90)
 # Lip lobes, mouth opening, modiolus and sublabial hollow.
 h+=11*g(x,119)*g(y-1291,108)
 h+=29*g(y-lt+18,44)*s(148,15,u)**.87+29*g(y-lb-25,44)*s(147,18,u)**.85
 h+=3.3*g(y-lt+14,14)*g(x-12,32)+3.2*g(y-lb-29,23)*g(x+8,51)
 h+=7.7*g(y-lb-37,31)*lf+3.2*g(u-38,31)*g(y-lt+20,25)
 d=np.maximum(lt-y,y-lb)
 oral=curve([(-11,78),(-6,71),(-3,59),(-1,42),(0,34),(2,15),(5,6),(9,2),(14,.8),(21,0)])(d)
 h-=oral*s(.012,.62,lf)
 h+=8.4*g(y-1202,46)*g(x,95)
 h-=7*g(y-1393,23)*g(x,88)+7*g(u-114,14)*g(y-1294,15)
 h+=10*g(u-49,56)*g(y-1477,61)
 # Relief deliberately stops short of the temples.
 for yc,span in [(746,148),(786,164),(829,101)]:
  h-=.9*g(y-yc+.00035*x*x-1.5*sin(x/23),2.1)*g(x,span)
 h-=.53*g(u-16-.21*(873-y),6)*g(y-866,27)
 return h

def eyeZ(x,y):
 u=abs(x)
 # Elliptic corneal dome set into the forward sclera.
 r2=(x-139.2*np.sign(x)-1.5)**2+(y-972+np.sign(x)*1.8)**2
 return 1101.9-.241*(u-140)-.0084*(u-140)**2-.00745*(y-976)**2+6.35*np.exp(-r2/612)

def relief(x,y,z):
 et,eb,q=eye(x)
 h=z+traits(x,y)
 dist=np.maximum(et-y,y-eb)
 upper=s(981,968,y)
 # The outer third of the upper lid folds down over the orbital rim.
 # The crease is shallower and slightly swept back toward the temple.
 fold=19.3+2.1*np.tanh(q*3)+1.7*sin(x*.073)
 rim=eyeZ(x,y)+1.4+(3.5+upper*1.47)*g(dist-5.5,8.5)+4.8*g(dist-13,16)
 rim-=3.4*g(dist-fold,4.3)*upper+8.0*s(2.3,-3,dist)
 rim-=1.7*g(q-.67,.34)*upper*g(dist-9,10)
 blend=s(1.26,.84,abs(q))*s(33+upper*13,4,dist)
 return h+(rim-h)*blend

def point(a,y):
 x=width(y)*sin(a);m=mid(y);co=cos(a)
 # Round off the change of curvature at the side of the cranium.
 z=m+np.where(co>0,front(y)-m,m-back(y))*co*((co*co+.008)/1.008)**(-.10)
 z+=s(.02,.42,co)*(relief(x,y,z)-z)
 # The root of the ear sits inside a shallow hollow in the temporal bone.
 # Indent the head here so it no longer covers the concha and tragus.
 x-=np.sign(x)*s(180,231,abs(x))*g(y-1098,85)*g(z-673,65)*17.8
 return vec(x,y,z)

def asymmetry(p):
 # Small offsets of the jaw, skull axis, cheek fullness and corners of the mouth.
 x,y,z=np.moveaxis(p,-1,0)
 u=abs(x)
 dx=(-7.3*g(y-649,196)+2.6*g(y-997,118)+6.3*g(y-1480,143)
      +2.36*sin(.019*y+.008*z)*s(106,269,u)-3.1*g(y-1177,83)*g(x+235,66))
 dy=3.2*sin(.012*z-.007*x)*s(148,261,u)+.005*x+3*g(x+109,51)*g(y-1300,91)
 dy-=1.7*g(x-120,68)*g(y-882,50)
 dy+=2.51*g(x+128,62)*g(y-892,61)-2.41*g(x-133,47)*g(y-1284,50)
 dy+=s(764,607,y)*(2.3*sin(.017*x+.005*z)+.52*sin(.039*x+.013*z))
 dz=2.6*sin(.018*y+.022*x)*s(853,558,z)+2.3*sin(x*.018)*g(y-957,186)
 dz+=3.5*g(x+159,57)*g(y-1058,64)-4.1*g(x-100,63)*g(y-1228,59)
 dz+=2.1*sin(.032*x+.01*y)*g(y-1370,108)*s(843,1051,z)
 # Asymmetric crown, jaw and nasal cartilages. Blend the tip down over
 # the columella, then return the lower lip toward the labiomental fold.
 dz+=2.5*g(y-853,57)*g(x-91,139)*s(1022,1107,z)
 dz-=3.8*g(y-1158,33)*g(x-4,29)*s(1163,1232,z)
 dz+=3.7*g(y-1354,22)*g(x+2,69)*s(1162,1212,z)
 dy+=3.45*g(y-1130,28)*g(x-2,39)*s(1199,1240,z)
 dy+=(-2.55*g(z-765,122)+2.46*g(z-920,116)+.46*sin(.043*z+.028*x))*s(705,586,y)
 dy+=(-1.21*g(z-649,57)*g(x-33,84)+1.36*g(z-899,79)*g(x+75,81)
      +.28*sin(x*.124-.083*z)*sin(.04*z)+.19*cos(.21*x-.069*z))*s(745,618,y)
 # Subtle unevenness in the scalp silhouette and cheek tissue.
 dx+=.7*sin(y*.106+z*.021)*s(169,271,u)
 dy+=.42*sin(.085*x+.015*z)*s(750,585,y)
 dy+=3.7*g(x-66,57)*g(y-1149,65)-1.8*g(x+74,58)*g(y-1121,38)
 # Roll the nose tip over its underside. The lateral ala tucks under
 # the nostril rim at a different height to the central columella.
 dy+=(4.5*g(x-3,35)*g(y-1143,30)-3.6*g(u-47,20)*g(y-1143,16)
      +7.5*g(u-79,23)*g(y-1150,24))*s(1111,1195,z)
 # Round off the thin tissue of the nostril wall as it folds under.
 dy+=(-3.8*g(u-24,12)*g(y-1151,7)+1.4*g(u-36,13)*g(y-1135,6))*s(1153,1218,z)
 dy+=5.6*g(x+53,81)*g(y-1402,62)
 dy+=6.2*s(1224,1468,y)*s(1136,938,z)*s(709,909,z)
 return vec(x+dx,y+dy,z+dz)

def face(x,y):
 return point(np.arcsin(np.clip(x/width(y),-1,1)),y)

def whisker(x,y,z):
 u=abs(x)
 top=1173+.00245*u**2+4*g(x,15)
 bot=1236+.0026*u**2-8*g(u-69,31)+19*s(117,165,u)
 st=s(top-10,top+13,y)*s(bot+8,bot-10,y)*s(183,148,u)*(1-.42*g(x,10))*s(950,1080,z)
 return st
def beard(x,y,z):
 u=abs(x)
 frontness=s(930,1130,z)
 # jawline and feathered cheek line
 edge=1383-35*s(84,194,u)-72*s(189,254,u)+13*sin(0.04*z+.017*x)+9*sin(x*.083+z*.022)
 jaw=s(edge-61,edge+107,y)*s(591+27*sin(y*.033)+16*sin(y*.082),832,z)
 jaw*=1-.74*g(x,95)*g(y-1423,46)
 jaw+=.56*g(y-1394,15)*g(x,78)*frontness
 cheek=.052*s(1040,1220,y)*s(728,887,z)*s(142,236,u)
 burn=.32*g(z-815,41)*s(972,1054,y)*s(1250,1150,y)
 cluster=.88+.19*sin(x*.068+z*.057)+.22*sin(z*.12+y*.16)+.12*sin(x*.2-y*.069)
 # Follow the jaw up toward the earlobe. Keep the neck clean behind it.
 line=669+.29*(y-1279)+15*sin(y*.042+x*.018)+7*cos(x*.05-z*.04)
 jaw*=s(line-62,line+60,z)
 jaw+=.53*s(1176,1315,y)*s(1501,1371,y)*s(line-53,line+62,z)*s(948,817,z)
 return sat((jaw+cheek+burn)*cluster)*np.maximum(s(90,165,u),s(1378,1398,y))
def scalp(x,y,z):
 u=abs(x)
 start=650+122*s(687,861,z)+167*s(790,946,z)+98*s(620,417,z)
 end=1127-169*s(440,665,z)+89*s(690,822,z)
 return s(start-58,start+57,y)*s(901,758,z)*s(end+31,end-30,y)*(.76+.2*sin(y/120))

def head():
 from material import head_map, atlas_uv
 t=np.linspace(-pi,pi,701)
 a=t-.495*sin(t)
 y=np.unique(np.r_[576+np.linspace(0,np.sqrt(46),88,endpoint=False)**2,np.arange(622,860,2.1),np.arange(860,1412,1.48),np.arange(1412,1569,2.8),1570,1571.6,1572])
 a,y=np.meshgrid(a,y)
 p=point(a,y)
 uv=atlas_uv(np.broadcast_to(t,a.shape),y)
 head_map()
 p=asymmetry(p)
 n=surface(p);n[:,0]=n[:,-1]=norm(n[:,0]+n[:,-1])
 # Darken the recessed interior, including the portion turning away
 # from the front of the face, independent of the cylindrical UVs.
 x,y,z=np.moveaxis(p,-1,0)
 cavity=s(1202,1219,z)*s(1255,1237,z)*g(y-1151+.006*(z-1225)**2,6.7)
 cavity*=s(5,19,abs(x))*s(51,28,abs(x))
 mesh('Head • sculpt',p,mix([255,255,255],[53,58,65],cavity),.55,normal=n,uv=uv,albedo='dermis')
