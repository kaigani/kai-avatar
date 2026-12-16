"""Bake surface-space pigment fields for the GLB from synthetic material guides.

All texture data is evaluated in object space. The portraits used for shape
reference are never opened. Only the named synthetic assets in materials/ are
accepted as donors. No view switching or camera projection at run time.
"""
from functools import lru_cache
from scipy.interpolate import RBFInterpolator
import cv2
import os
from sculpt import *

cache=Path("cache")
cache.mkdir(exist_ok=True)
cached='--cached' in __import__('sys').argv
@lru_cache(None)
def guide(name):
 assert name in ['natural','profile','rear','gaze','fabric','daylight','window','whiskers',
                 'sunroom','bite','temple','left','right','side-left','side-right',
                 'hair-growth','short-stubble','inner-ear','neck-skin']
 path=Path('materials',name+'.png')
 data=cv2.imread(str(path))
 if data is None:raise FileNotFoundError(path)
 return data[:,:,::-1].copy()

def sample(name,u,v):
 # Linear interpolation, pixel units in the annotated guide.
 tex=guide(name)
 return cv2.remap(tex,np.ascontiguousarray(u,dtype='f'),np.ascontiguousarray(v,dtype='f'),
                  cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')

def exists(key):
 return cached and (cache/(key+'.jpg')).is_file()

def encode(key,color):
 # One self-contained base color texture per parameterization.
 data=np.clip(np.rint(color),0,255).astype('B')
 path=cache/(key+'.jpg')
 ok=cv2.imwrite(str(path),np.ascontiguousarray(data[:,:,::-1]),
    [cv2.IMWRITE_JPEG_QUALITY,97,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
 assert ok
 return key

# Match uv to texel centers. Increase front sampling density with angular reparameterization.
W,H=4096,2048
def atlas_uv(t,y):
 return vec((t/(2*pi)+.5)*(1-1/W)+.5/W, (y-576)/996*(1-1/H)+.5/H)

def eye_landmarks():
 # Guide samples run from tear duct to lateral commissure.
 return { -1: [(472,522,522),(457,517,526),(443,512,530),(420,506,536),
           (400,505,537.7),(380,507,537),(360,512,533),(343,519,529),(330,525,525)],
           1: [(630,519,519),(643,513,523),(657,507,527),(680,503,533),
           (699,502,535),(721,505,535),(740,510,533),(756,518,529),(768,526,526)] }

def face_anchors():
 # Correspondences are stored as surface landmarks then synthetic material coordinates.
 pairs=[(0,576,548,101),(0,630,545,149),(0,740,547,265),(0,825,549,355),
 (0,898,548,432),(0,952,549,491),(0,1005,549,549),(0,1050,547,596),
 (0,1111,548,660),(1,1158,550,722),(0,1173,548,732),(0,1239,550,805),
 (0,1377,549,938),(0,1397,548,958),(0,1446,549,1006),(0,1523,547,1099),
 (0,1572,554,1130)]
 for side in [-1,1]:
  for y in (608,658,742,817,870,940,1060,1160,1250,1364,1420,1476,1516,1553):
   for t in (.86,1.0):
    x=width(y)*side*t
    u=549+x*(1.046-.028*s(1380,1515,y))
    v=89+1.066*(y-576)-s(1490,1570,y)*16
    pairs.append((x,y,u,v))
  for u,yy,a,b in [(48,903,56,447),(89,893,100,430),(153,888,160,424),
           (196,897,207,440),(227,918,247,471),(65,932,70,477),
           (173,946,183,486),(134,1020,143,565),(180,1045,192,594),
           (139,1070,149,618),(40,1078,44,613),(94,1133,108,689),
           (28,1147,27,706),(52,1139,54,696),(72,1144,78,702),
           (75,1163,81,725),(103,1157,112,713),(55,1177,57,741),
           (113,1207,123,771),(147,1250,158,819),(164,1303,177,883),
           (97,1327,100,892),(62,1363,64,922),(113,1402,129,959),
           (147,1450,156,1017),(83,1498,91,1062),(95,772,105,299)]:
   pairs.append((u*side,yy,549+side*a,b+side*1.1))
  for j,(px,py,pb) in enumerate(eye_landmarks()[side]):
   x=side*(140.5+.7*side+(j*.25-1)*(67-1.4*side))
   t,b,q=eye(x)
   pairs.append((x,t,px,py))
   if j and j<8:pairs.append((x,b,px,pb))
  for x,px,py,pb in [(20,23,847,877),(41,46,845,874),(61,68,850,871),(82,90,854,867),(110,114,860,860)]:
   t,b,_=lips(x*side)
   pairs.append((x*side,t,550+side*px,py+side*.5))
   if b-t>2:pairs.append((x*side,b,550+side*px,pb+side*.8))
 t,b,_=lips(0.)
 pairs.extend([(0,t,550,849),(0,b,550,878)])
 return np.array(pairs)

class Field:
 """Smoothly register low-resolution landmark displacements once, then interpolate."""
 def __init__(self,pairs,xbound=(-300,300),ybound=(564,1584),step=3,soft=1.9):
  self.xy=np.array([xbound[0],ybound[0]])
  self.step=step
  fit=RBFInterpolator(pairs[:,:2],pairs[:,2:],smoothing=soft,kernel='thin_plate_spline')
  q=vec(*np.meshgrid(np.arange(xbound[0],xbound[1]+step,step),
                     np.arange(ybound[0],ybound[1]+step,step)))
  self.points=fit(q.reshape(-1,2)).reshape(q.shape).astype('f')
 def __call__(self,x,y):
  f=cv2.remap(self.points,((x-self.xy[0])/self.step).astype('f'),
    ((y-self.xy[1])/self.step).astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
  return f[:,:,0],f[:,:,1]

@lru_cache(None)
def frontField():return Field(face_anchors())
def front_pigment(x,y):
 u,v=frontField()(x,y)
 return sample('natural',u,v)

# Local parameterizations follow the two upper and lower lids and the wet line.
# In the inter-lid region v is a fraction of the aperture. Outside, the
# coordinate continues into the facial tissue at a fixed scale.
_left=np.array([(760,485,485),(690,452,503),(625,426,518),(560,410,530),
 (498,405,536),(431,410,531),(365,428,518),(305,464,503),(239,491,491)])
_right=np.array([(1349,480,480),(1414,449,495),(1476,425,510),(1541,404,524),
 (1603,399,529),(1668,404,528),(1736,429,516),(1798,457,499),(1858,484,484)])
_lid=[Pchip(np.linspace(-1,1,9),guide_pts,axis=0) for guide_pts in [_left,_right]]
def ocular_uv(x,y):
 t,b,q=eye(x)
 qa=np.clip(q,-1,1)
 u,up,lo=np.moveaxis(np.where((x<0)[...,None],_lid[0](qa),_lid[1](qa)),-1,0)
 u+=np.sign(x)*252*(q-qa)
 v=(y-t)/np.maximum(.05,b-t)
 vert=up+sat(v)*(lo-up)+np.minimum(0,y-t)*3.67+np.maximum(0,y-b)*3.48
 return u,vert

_oral=np.array([
 (390,522,522),(438,519,525),(483,507,526),(526,491,529),
 (573,476,534),(622,466,540),(671,457,546),(732,464,554),
 (784,472,560),(838,469,555),(893,460,549),(943,461,543),
 (990,477,537),(1035,492,528),(1077,506,523),(1121,513,517),(1172,513,513)])
_oralmap=Pchip(np.linspace(-112.5,112.5,17),_oral,axis=0)
def mouth_uv(x,y):
 t,b,f=lips(x)
 u,ut,ub=np.moveaxis(_oralmap(np.clip(x,-112.5,112.5)),-1,0)
 u+=3.38*(x-np.clip(x,-112.5,112.5))
 lo=ub+np.maximum(0,y-b)*3.67
 hi=ut+np.minimum(0,y-t)*3.28
 return u,hi+sat((y-t)/np.maximum(.04,b-t))*(lo-hi)

def facial_detail(c,x,y):
 u=abs(x)
 around=(y>1168)&(y<1443)&(u<196)
 if around.any():
  # cv2 uses signed short coordinates. Pack on a grid, strip at a time.
  sl=np.s_[:,np.where(np.any(around,axis=0))[0]]
  xx=x[sl];yy=y[sl]
  U,V=mouth_uv(xx,yy)
  detail=sample('bite',U,V)*rgb([1.056,1.101,1.107])
  weight=s(1167,1211,yy)*s(1430,1364,yy)*s(189,116,abs(xx))
  fade=.97+.03*g(yy-1300,61)
  c[sl]=mix(c[sl],detail,weight*fade)
 near=(y>852)&(y<1070)&(u<255)&(u>24)
 if near.any():
  sl=np.s_[:,np.where(np.any(near,axis=0))[0]]
  xx=x[sl];yy=y[sl]
  U,V=ocular_uv(xx,yy)
  detail=sample('gaze',U,V)*rgb([.99,.963,1.025])
  amount=s(39,83,abs(xx))*s(242,192,abs(xx))*s(856,943,yy)*s(1054,1006,yy)
  amount*=s(23,98,V)*s(750,673,V)
  c[sl]=mix(c[sl],detail,amount*.97)
 return c

@lru_cache(None)
def sun_field():
 # Register the overcast guide independently. Use it for the irregularities
 # in the scalp, brow hairs, cheeks, temples and the salt and pepper chin.
 p=[(0,576,547,137),(0,705,540,238),(0,793,544,319),(0,905,550,433),
    (0,990,551,526),(0,1105,548,651),(0,1159,551,710),
    (0,1173,550,719),(0,1233,550,786),(0,1284,551,837),
    (0,1312,551,865),(0,1377,551,929),(0,1403,552,955),
    (0,1450,551,1003),(0,1518,551,1068),(0,1572,550,1105)]
 for side in [-1,1]:
  for sy in (649,744,849,965,1065,1185,1294,1388,1467,1526):
   x=width(sy)*side
   p.append((x,sy,550+.967*x,134+.984*(sy-576)+side*6))
  for xx,yy,left,right in [
       (48,907,(498,431),(601,432)),(120,891,(419,419),(683,423)),
       (183,892,(364,430),(736,417)),(220,913,(312,460),(782,446)),
       (141,945,(406,483),(703,483)),(74,975,(480,515),(636,517)),
       (141,975,(414,514),(704,515)),(206,982,(343,524),(775,525)),
       (145,1015,(398,563),(706,557)),(103,1043,(444,594),(661,585)),
       (186,1063,(359,610),(745,614)),(230,1105,(319,658),(794,656)),
       (57,1141,(492,687),(607,689)),(92,1145,(456,685),(647,688)),
       (92,1168,(454,710),(648,705)),(63,1184,(480,731),(613,723)),
       (90,1246,(456,802),(639,801)),(108,1294,(427,850),(666,851)),
       (104,1338,(438,895),(661,894)),(163,1295,(375,855),(719,854)),
       (135,1373,(405,944),(695,930)),(83,1427,(465,986),(638,982)),
       (181,1467,(359,1017),(746,1022)),(100,1508,(440,1074),(648,1069))]:
   p.append((side*xx,yy,*(left if side<0 else right)))
 return Field(np.array(p),soft=4.)

def dermal_layers(c,x,y):
 u=abs(x)
 du,dv=sun_field()(x,y)
 skin=sample('daylight',du,dv)
 atten=(.902+.235*s(-208,199,x)+.029*g(x-204,51))*s(1377,1010,y)
 skin*= (1+(atten-s(1377,1010,y))*.92)[...,None]
 skin*=rgb([.992,1.016,1.023])
 # Feather by anatomy rather than cutting along a viewing direction.
 scalp=s(594,687,y)*s(911,841,y)*.71
 eyebrows=s(841,887,y)*s(958,912,y)*s(21,77,u)*.8
 cheek=s(994,1048,y)*s(1269,1177,y)*s(78,157,u)*.67
 jaw=s(1317,1395,y)*s(1571,1513,y)*np.maximum(s(23,101,u),s(1379,1421,y))*.82
 jaw=np.maximum(jaw,s(131,200,u)*s(1140,1332,y)*s(1571,1513,y)*.83)
 mask=np.maximum.reduce([scalp,eyebrows,cheek,jaw])
 return mix(c,skin,mask)

@lru_cache(None)
def warm_field():
 # A softly illuminated material pass, registered to the nose edges and
 # both eyelids. It supplies sparse brow hair, folds and patchy stubble.
 p=[(0,576,530,191),(0,673,525,261),(0,776,523,347),(0,888,527,445),
    (0,971,529,529),(0,1020,530,571),(0,1078,526,620),
    (0,1111,523,654),(0,1159,529,710),(0,1176,530,719),
    (0,1239,534,788),(0,1285,535,839),(0,1310,535,855),
    (0,1377,538,921),(0,1406,540,957),(0,1450,539,995),
    (0,1518,540,1059),(0,1572,540,1097)]
 for side in [-1,1]:
  for sy in (652,763,878,957,1042,1124,1226,1318,1415,1496):
   x=width(sy)*side*.945
   p.append((x,sy,530+x*.929,188+.919*(sy-576)))
  for xx,yy,left,right in [
     (52,902,(477,460),(580,451)),(100,891,(435,449),(630,441)),
     (156,889,(382,448),(678,439)),(201,897,(338,453),(736,453)),
     (225,923,(308,484),(766,470)),(75,938,(456,493),(600,493)),
     (143,939,(395,496),(663,491)),(212,956,(329,505),(744,506)),
     (119,1014,(420,571),(653,568)),(182,1021,(352,578),(700,571)),
     (147,1053,(390,610),(673,600)),(212,1095,(327,645),(733,642)),
     (109,1091,(427,636),(637,635)),(52,1139,(482,686),(577,688)),
     (24,1148,(505,696),(550,699)),(76,1144,(456,692),(607,694)),
     (99,1149,(434,688),(625,689)),(71,1167,(466,715),(597,708)),
     (104,1174,(430,712),(634,713)),(55,1182,(477,721),(583,725)),
     (130,1233,(397,784),(664,773)),(98,1261,(435,807),(633,803)),
     (111,1294,(416,845),(647,841)),(173,1287,(366,847),(695,841)),
     (144,1330,(379,881),(682,876)),(179,1351,(356,887),(718,907)),
     (105,1373,(425,923),(646,921)),(142,1430,(397,971),(677,968)),
     (84,1506,(458,1045),(617,1048))]:
   p.append((side*xx,yy,*(left if side<0 else right)))
  guide_pts=[(464,532,532),(448,524,541),(430,517,546),(413,515,550),
      (395,514,551),(377,517,550),(360,524,548),(344,535,547),(333,545,545)] if side<0 else [
      (604,531,531),(619,524,535),(636,518,540),(653,513,544),(671,512,546),
      (690,513,546),(706,519,545),(723,529,543),(739,540,540)]
  for j,(u,top,bottom) in enumerate(guide_pts):
   x=side*(140.5+.7*side+(j*.25-1)*(67-1.4*side))
   t,b,q=eye(x)
   p.append((x,t,u,top))
   if 0<j<8:p.append((x,b,u,bottom))
 return Field(np.array(p),soft=3.)

def surface_variation(c,x,y):
 u=abs(x)
 U,V=warm_field()(x,y)
 diffuse=sample('window',U,V)
 compensate=.862+.355*s(-213,176,x)
 compensate*=1.02-.131*g(y-760,147)*g(x+188,69)
 diffuse*=compensate[...,None]*rgb([.988,1.027,1.115])
 brow=s(802,875,y)*s(941,909,y)*s(29,72,u)
 around_lids=s(911,949,y)*s(1069,1004,y)*s(45,102,u)
 scalp=s(618,708,y)*s(887,786,y)
 face=s(958,1027,y)*s(1234,1153,y)
 high_cheek=s(61,179,u)*s(1005,1084,y)*s(1377,1245,y)
 gain=np.maximum.reduce([brow*.83,around_lids*.62,scalp*.35,face*.83,high_cheek*.68])
 gain*=s(277,226,u)
 c=mix(c,diffuse,gain)
 # Keep the surface soft between the two brows.
 c=mix(c,sample('daylight',551+.97*x,313+(y-868)*.8),.59*g(x,35)*g(y-863,40))
 # The lower chin has two separate directions of growth and a recess
 # under the lip. The new field follows the turning surface under the jaw.
 if np.max(y)>1350:
  tx=797+2.96*x+.062*(y-1417)
  ty=191+3.54*(y-1377)+.0013*x*x
  chin=sample('whiskers',tx,ty)*rgb([1.065,1.125,1.14])
  ww=s(1368,1413,y)*s(1562,1523,y)*s(227,145,u)
  c=mix(c,chin,ww*.82)
  edge=s(110,165,u)*s(224,196,u)*s(1332,1382,y)*s(1504,1456,y)
  c=mix(c,diffuse,edge*.53)
 return c

@lru_cache(None)
def living_field():
 # Anchor creases to the sculpt, then follow the actual lid arcs instead
 # of scaling a rectangular eye patch. No eye or tooth color is carried
 # by the head in the open interval between the lids or the lips.
 p=[(0,576,511,158),(0,627,511,193),(0,704,511,252),
  (0,798,511,337),(0,885,515,421),(0,967,517,503),
  (0,1030,519,562),(0,1109,520,631),(0,1159,524,681),
  (0,1174,524,686),(0,1233,524,753),(0,1285,530,801),
  (0,1312,530,827),(0,1374,528,891),(0,1411,528,923),
  (0,1468,534,978),(0,1532,542,1039),(0,1572,542,1071)]
 for sg in [-1,1]:
  for yy,c,w,v in [(645,511,124,219),(711,509,172,266),
       (810,514,219,352),(904,516,240,439),(983,519,246,512),
       (1061,522,245,585),(1150,525,239,669),(1246,527,228,768),
       (1347,531,207,859),(1404,534,191,914),(1483,537,151,979),(1530,538,114,1022)]:
   p.append((sg*width(yy)*.964,yy,c+sg*w,v))
  for xx,yy,l,r in [
     (40,902,(476,440),(559,433)),(85,890,(431,424),(605,417)),
     (134,886,(385,421),(653,412)),(177,890,(343,433),(699,426)),
     (211,907,(310,452),(734,444)),(220,944,(309,482),(737,476)),
     (143,940,(389,476),(655,469)),(98,947,(430,485),(612,476)),
     (90,1007,(429,542),(606,531)),(150,1015,(380,552),(660,543)),
     (195,1020,(331,557),(709,545)),(140,1052,(380,588),(659,581)),
     (187,1069,(334,603),(700,599)),(225,1099,(302,628),(734,623)),
     (126,1109,(398,636),(642,625)),(76,1107,(449,632),(592,624)),
     (94,1142,(430,657),(613,649)),(51,1139,(472,653),(574,653)),
     (24,1147,(500,665),(546,664)),(69,1162,(455,686),(596,684)),
     (101,1160,(418,678),(624,675)),(70,1185,(455,706),(594,700)),
     (95,1231,(432,748),(626,748)),(135,1250,(393,768),(665,761)),
     (111,1295,(417,812),(640,806)),(170,1289,(356,809),(701,802)),
     (115,1348,(408,865),(641,860)),(84,1394,(444,909),(612,906)),
     (139,1428,(391,927),(670,928)),(84,1494,(456,1000),(621,993))]:
   p.append((sg*xx,yy,*(l if sg<0 else r)))
  pts=[(453,511,511),(438,505,517),(423,502,521),(404,500,526),(386,499,531),
      (369,501,531),(352,506,529),(338,514,526),(326,526,526)] if sg<0 else [
      (592,504,504),(608,497,511),(621,492,515),(639,489,519),(655,488,522),
      (673,490,522),(690,495,518),(705,501,515),(719,512,512)]
  for j,(u,v,b) in enumerate(pts):
   x=sg*(140.5+.7*sg+(j*.25-1)*(67-1.4*sg))
   t,btm,_=eye(x)
   p.append((x,t,u,v))
   if 0<j<8:p.append((x,btm,u,b))
 return Field(np.array(p),soft=2.2)

def living_skin(c,x,y):
 # Mostly remove the broad illumination in this guide. Keep its fine
 # color and high frequency shadowing, especially around eyelashes.
 u=abs(x)
 U,V=living_field()(x,y)
 warm=sample('sunroom',U,V)
 w=.88+.28*s(-185,214,x)
 w*=1-.144*g(x+147,71)*g(y-707,85)
 w+=.087*g(x-60,62)*g(y-1040,96)
 warm*=w[...,None]*rgb([1.019,1.044,1.106])
 forehead=s(607,702,y)*s(875,817,y)
 upper=s(796,861,y)*s(1004,980,y)
 lateral=s(111,196,u)*s(785,899,y)*s(1356,1234,y)
 cheeks=s(942,990,y)*s(1261,1168,y)
 chin=s(1375,1439,y)*s(1573,1523,y)
 parting=s(1157,1184,y)*s(1381,1336,y)*s(191,101,u)
 w=np.maximum.reduce([forehead*.84,upper*.94,lateral*.84,cheeks*.90,chin*.52])
 w*=s(1,.90,u/width(y))*(1-parting)
 # Cross the lateral face at the temples. Preserve the natural wisps
 # instead of mixing together several different brow hair directions.
 c=mix(c,warm,w)
 c*=1+.18*(g(u-129,91)*g(y-889,27))[...,None]
 return c

def profile_uv(z,y):
 # A little extra space at crown and chin, away from the silhouettes of the guides.
 u=102+(z-393)*1.032-3*sin(y*.017)
 v=86+1.015*(y-576)+3*sin(z*.007)
 return u,v

def side_pigment(x,y,z):
 u,v=profile_uv(z,y)
 # The helix is a separate mesh. Use the adjacent temple field under the ear.
 occ=s(1.57,.98,sq(((u-353-.31*(v-619))/99)**2+((v-625)/132)**2))
 d=12*sin(y*.018+z*.034)+9*sin(y*.037-z*.01)
 uu=u+np.where(x>0,d,0)
 vv=v+np.where(x>0,8*sin(.033*z+.003*y)+2*sin(.051*z),0)
 c=sample('profile',uu,vv)
 other=sample('rear',558+.89*(u-371),739+.94*(v-601))
 other=mix(other,sample('profile',525+.65*(u-425)+.75*d,565+.97*(v-620)),s(363,469,u))
 c=mix(c,other,occ)
 c=mix(c,other,.89*s(390,245,u)*s(541,771,v)*s(939,879,v))
 # Low-frequency compensation for grazing-angle light in the material references.
 c*= (1+.07*s(450,112,u)+.04*s(326,90,v))[...,None]
 # Blend a separately registered profile material at the temples,
 # jaw and the junction between the shaven crown and hair.
 U=149+.953*(z-393)+6*sin(y*.018)
 V=170+.91*(y-576)+5*sin(z*.017)
 U+=np.where(x>0,8*sin(y*.021+z*.05),0)
 V+=np.where(x>0,8*sin(z*.031-y*.008),0)
 patch=sample('temple',U,V)
 mask=s(.97,1.33,sq(((U-400-.25*(V-635))/112)**2+((V-639)/136)**2))
 mask*=s(177,233,U)*s(188,261,V)*s(1064,983,V)
 mask*=s(792,688,U)*s(755,824,z+450)
 patch*=rgb([1.0,1.032,1.031])
 c=mix(c,patch,mask*.96)
 # Follow the short hairs down the mastoid. This small field stays to
 # the rear of the helix even under the ear, with no folded coordinates.
 q=252+.94*(z-514)+4*sin(y*.033+x*.01)
 k=548+.886*(y-978)+3.8*sin(.027*z+.015*x)
 texture=sample('temple',q,k)
 transition=s(425,479,z)*s(599,550,z)*s(856,989,y)*s(1299,1162,y)
 c=mix(c,texture*rgb([1.045,1.092,1.09]),transition*.965)
 return c

@lru_cache(None)
def quarter_field(side):
 # Landmark correspondences from the unmodified mesh to the two cropped
 # synthetic three-quarter studies. The near and far sides have different
 # eyelid heights, ear placement and spacing of the cheek marks.
 if side<0:
  anchors=[
   (458,288,486,71),(380,317,355,117),(566,314,661,112),
   (316,390,247,214),(411,394,412,230),(490,405,521,253),
   (291,453,196,326),(354,440,322,302),(418,434,433,310),
   (588,422,714,287),(620,442,781,331),
   (414,504,442,456),(447,503,492,434),(480,490,547,402),
   (532,482,626,383),(577,482,690,386),(607,487,745,399),
   (529,524,631,455),(479,550,546,493),(534,535,632,468),
   (566,546,685,482),(535,563,632,508),(504,573,583,520),
   (455,578,485,533),(388,563,366,522),(338,546,310,464),
   (309,572,277,530),(330,625,309,615),(357,599,353,560),
   (401,609,423,575),(464,613,518,588),(529,596,615,552),
   (566,612,670,578),(579,668,703,675),(556,672,662,682),
   (503,678,578,681),(447,689,472,704),(378,710,363,737),
   (323,708,281,731),(342,763,320,807),(421,761,444,810),
   (483,759,550,815),(510,753,593,805),(554,729,677,757),
   (564,779,690,847),(515,813,616,892),(480,811,554,884),
   (433,803,469,878),(357,794,337,866),(404,855,431,957),
   (480,864,567,972),(539,850,655,935),(492,899,586,1034),
   (570,914,713,1067),(594,955,735,1130),(652,874,839,1001)]
 else:
  anchors=[
   (504,291,537,71),(580,320,677,111),(389,321,361,128),
   (643,385,785,211),(555,381,636,197),(473,383,500,224),
   (674,445,829,304),(613,442,760,297),(560,442,652,308),
   (403,436,414,298),(343,448,310,345),
   (554,519,685,461),(527,503,631,442),(497,493,574,411),
   (456,481,499,391),(420,479,437,387),(376,483,382,390),
   (358,485,358,403),(441,522,478,450),(407,544,414,489),
   (442,532,478,469),(500,549,572,494),(444,557,485,515),
   (480,570,534,532),(518,570,600,532),(584,566,711,522),
   (629,549,766,487),(666,594,826,573),(639,632,803,653),
   (607,593,744,562),(556,610,666,606),(498,610,563,594),
   (443,595,480,564),(395,611,399,595),(395,675,403,689),
   (424,675,455,695),(479,677,547,700),(538,677,654,704),
   (615,696,769,739),(657,711,837,781),(627,764,791,854),
   (541,754,651,826),(483,749,552,821),(459,753,518,821),
   (409,730,435,777),(412,779,439,867),(457,812,507,919),
   (501,812,590,923),(561,796,698,902),(625,795,782,905),
   (574,849,723,1004),(482,864,571,1013),(416,855,458,976),
   (477,899,570,1083),(405,924,451,1121),(353,956,372,1178),
   (316,881,255,1022)]
 return Field(np.array(anchors),xbound=(201,771),ybound=(264,990),step=2.5,soft=39.)

def study_coordinates(x,y,z,side):
 # Fixed acquisition geometry in sculpt coordinates. Only used while baking
 # a single color atlas, never to select a layer when the user rotates.
 a=np.radians(-36*side)
 co=cos(a);sn=sin(a)
 xx=x*cos(.01*co)+(y-1120)*sin(.01*co)
 yy=-(y-1120)*cos(.01*co)+x*sin(.01*co)
 zz=(z-810)*co-sn*xx
 k=.000235*.77*640/.231/(.77-.000235*(zz+.003*co*yy))
 px=480+k*(xx*co+(z-810)*sn+.003*co/.000235)
 py=640-k*(yy-.003*co*zz-.003/.000235)
 return quarter_field(side)(px,py)

def quarter_pigment(c,a,x,y,z):
 # Each cheek has a single dominant source of high-frequency detail.
 # Avoid prominent features, far-side occlusion and the roots of the ears.
 if np.max(y)<622 or np.min(y)>1521:return c
 for side in [-1,1]:
  m=np.where((a[0]*side>.245)&(a[0]*side<1.787))[0]
  sl=np.s_[:,m[0]:m[-1]+1]
  xx=x[sl]; yy=y[sl]; zz=z[sl]
  az=a[sl]*side
  px,py,pz=np.moveaxis(asymmetry(vec(xx,yy,zz+traits(xx,yy)*s(.02,.42,cos(az)))),-1,0)
  u,v=study_coordinates(px,py,pz,side)
  patch=sample('right' if side<0 else 'left',u,v)
  # Reduce the lighting gradient already present in each material so the
  # moving key and bounce in the viewer can shade the cheek coherently.
  if side<0:
   light=1.013-.086*g(u-559,151)*s(541,318,v)+.055*g(u-317,129)*s(244,445,v)
   light+=.06*g(u-450,102)*g(v-802,177)
   patch*=light[...,None]*rgb([.974,1.006,1.036])
  else:
   light=1.014+.224*g(u-577,126)*s(571,339,v)+.155*g(u-569,134)*g(v-675,188)
   light+=.077*s(710,564,u)*g(v-841,147)
   patch*=light[...,None]*rgb([1.012,1.045,1.072])
  ax=abs(xx)
  hairline=s(599,689,yy)*s(951,826,yy)*s(.246,.68,az)*s(1.69,1.321,az)
  upper=s(790,858,yy)*s(959,930,yy)*s(35,90,ax)*s(1.54,1.26,az)
  outer=s(184,226,ax)*s(839,921,yy)*s(1162,1082,yy)*s(1.45,1.01,az)
  cheek=s(987,1043,yy)*s(89,144,ax)*s(1344,1230,yy)*s(1.72,1.41,az)
  jaw=s(1189,1324,yy)*s(1517,1437,yy)*s(97,165,ax)*s(1.72,1.24,az)
  w=np.maximum.reduce([hairline*.82,upper*.84,outer*.91,cheek*.91,jaw*.93])
  # Exclude lip color, eyes and lashes. The ear has a full local chart.
  w*=s(.245,.4,az)*s(253,170,yy-1300)*s(622,654,yy)
  # Let the side view supply the sideburns and their transition into
  # the cheek. The three-quarter chart loses area near its silhouette.
  w*=1-.96*s(1.035,1.379,az)*s(679,894,yy)*s(1437,1200,yy)
  w*=1-s(1159,1250,yy)*s(1394,1334,yy)*s(192,146,ax)
  w*=1-s(92,116,ax)*s(224,192,ax)*s(922,953,yy)*s(1023,1001,yy)
  c[sl]=mix(c[sl],patch,w)
 return c

def brows(c,x,y,a):
 # Use the close-up study on an arc-length chart. Projecting x from the
 # front had stretched the last individual hairs sideways at the temples.
 if np.min(y)>982 or np.max(y)<810:return c
 u=abs(x); az=abs(a)
 arc=u+.0000028*u**3
 carrier=brow(u)-2.3*np.sign(x)
 d=y-carrier
 U=np.where(x<0,950-3.27*arc,1113+3.27*arc)
 V=145+3.92*d+62*s(154,230,u)+13*s(95,49,u)
 raw=sample('gaze',U,V)*rgb([1.053,1.082,1.144])
 w=s(27,72,u)*s(246,211,u)*s(45,20,abs(d))*s(1.24,.92,az)
 outer=s(189,231,u)*s(1.39,1.,az)*s(48,24,abs(d))
 safe=sample('gaze',np.where(x<0,114,1955)+np.sign(x)*(u-225)*1.62,242+3.1*d)
 raw=raw*rgb([1.083,1.077,1.06])+rgb([4,3,2])
 return mix(mix(c,raw,.93*w),safe*rgb([1.,1.06,1.12]),.45*outer)

@lru_cache(None)
def profile_field(side):
 # This is the angle of the acquisition study, in a fixed object-space
 # parameterization. The output is one continuous atlas shared by all poses.
 if side<0:
  pairs=[
    (430,221,457,237),(328,243,351,261),(245,299,251,327),
    (167,432,185,467),(138,557,153,597),(166,669,184,713),
    (217,706,237,787),(222,824,256,897),(233,933,271,1004),
    (228,536,251,590),(267,444,301,497),(338,390,375,415),
    (414,330,461,362),(489,303,545,320),(620,297,679,316),
    (684,348,752,381),(733,444,813,472),(675,460,745,495),
    (621,479,682,516),(541,509,600,550),(493,478,551,517),
    (441,535,484,581),(397,576,454,627),(383,651,430,711),
    (370,700,406,773),(276,694,312,763),(286,754,307,827),
    (435,701,488,766),(497,618,549,682),(460,570,516,623),
    (557,595,611,655),(619,581,694,643),(655,535,733,580),
    (697,521,774,579),(700,547,782,603),(604,618,671,681),
    (515,716,569,797),(586,683,659,751),(636,713,707,783),
    (719,656,811,723),(778,652,872,718),(814,648,913,706),
    (398,810,457,880),(464,834,524,912),(552,850,618,924),
    (616,816,691,883),(684,812,771,889),(729,782,822,854),
    (766,851,850,925),(482,915,535,1007),(604,966,665,1054),
    (676,978,753,1079),(742,943,838,1030),(589,878,662,966)]
 else:
  pairs=[
    (515,218,577,236),(618,239,702,270),(710,298,805,334),
    (784,421,884,478),(822,539,916,607),(790,677,887,750),
    (751,745,836,817),(735,836,826,922),(744,936,850,1032),
    (725,523,796,583),(688,458,779,512),(621,394,699,429),
    (557,343,633,377),(473,294,539,329),(342,295,373,326),
    (282,349,307,383),(231,450,256,494),(292,462,324,505),
    (347,477,385,525),(417,503,462,557),(465,480,525,536),
    (517,543,572,600),(564,599,618,663),(572,664,636,740),
    (599,717,657,795),(679,703,743,785),(684,755,764,833),
    (520,691,571,762),(471,606,509,665),(489,570,543,627),
    (405,613,440,684),(352,575,395,636),(303,532,341,582),
    (261,528,294,576),(266,551,296,603),(360,620,396,680),
    (473,716,511,786),(391,683,437,754),(331,710,364,777),
    (236,661,254,718),(181,658,199,719),(142,651,160,708),
    (574,803,635,880),(497,833,539,919),(410,847,443,918),
    (349,822,387,890),(270,808,301,888),(208,784,238,852),
    (201,852,215,920),(474,916,515,1004),(356,969,391,1061),
    (293,982,317,1080),(229,946,249,1024),(375,882,409,963)]
 return Field(np.array(pairs),xbound=(90,876),ybound=(195,1050),step=3,soft=134)

def lateral_chart(c,a,x,y,z):
 for side in (-1,1):
  columns=np.where((a[0]*side>.39)&(a[0]*side<2.794))[0]
  sl=np.s_[:,columns[0]:columns[-1]+1]
  yy=y[sl];xx=x[sl];zz=z[sl];az=a[sl]*side
  # Use a smooth cheek surface under follicle-level detail. A crease in
  # the depth map would otherwise duplicate hairs on the two slopes.
  zz=zz+traits(xx,yy)*s(.065,.42,cos(az))*s(123,202,abs(xx))
  px,py,pz=np.moveaxis(asymmetry(vec(xx,yy,zz)),-1,0)
  factor=.000235*.77*640/.196/(.77-.000235*(side*px-.021*side*(py-1120)))
  U=480-side*factor*(pz-835.53)
  V=640+factor*(py-1120+4.255+side*px*.023+px*.021)
  u,v=profile_field(side)(U,V)
  patch=sample('side-right' if side<0 else 'side-left',u,v)
  # Minimize the second set of high-contrast, baked-in shafts where
  # actual fibers now cover the scalp. Keep the base follicle variation.
  if yy.min()<1200:
   hair=s(953,766,zz)*s(1160,985,yy)*s(596,661,yy)*s(.78,1.32,az)
   undercoat=cv2.GaussianBlur(guide('side-right' if side<0 else 'side-left'),(0,0),1.68)
   soft=cv2.remap(undercoat,u.astype('f'),v.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
   patch=mix(patch,soft*rgb([.97,.976,.986]),hair*.67)
  if side<0:
   patch*=rgb([.988,1.017,1.054])
   patch*=(1.045-.105*g(u-649,173)*g(v-359,158))[...,None]
   ear=sq(((u-352-.209*(v-672))/92)**2+((v-675)/113)**2)
  else:
   patch*=rgb([1.013,1.031,1.045])
   patch*=(1.035+.081*g(u-558,149)*g(v-478,272)-.04*g(u-382,121)*g(v-604,260))[...,None]
   ear=sq(((u-717+.21*(v-694))/93)**2+((v-694)/125)**2)
  # Reduce the diffuse/specular crossover near the bald area. Avoid the
  # helix, mouth and eyelid, each of which has its own surface.
  forehead=s(.536,1.061,az)*s(2.74,2.288,az)*s(585,683,yy)*s(941,837,yy)
  sideburn=s(.943,1.23,az)*s(2.638,2.28,az)*s(738,837,yy)*s(1376,1212,yy)
  cheek=s(.49,.975,az)*s(1.49,1.15,az)*s(993,1066,yy)*s(1324,1168,yy)
  jaw=s(.66,.99,az)*s(2.31,1.843,az)*s(1154,1282,yy)*s(1570,1475,yy)
  w=np.maximum.reduce([forehead*.91,sideburn*.98,cheek*.76,jaw*.91])
  w*=s(.924,1.182,ear)*s(442,504,zz)
  w*=1-s(1182,1262,yy)*s(1390,1320,yy)*s(199,153,abs(xx))
  w*=1-s(814,893,yy)*s(1045,956,yy)*s(1.17,.985,az)
  c[sl]=mix(c[sl],patch,w)
 return c

@lru_cache(None)
def growth_detail(key):
 # Isolate short shafts from the large illumination gradient in the
 # synthetic follicle material. Keep local variation in the resting tone.
 im=guide(key).astype('f')
 return im-cv2.GaussianBlur(im,(0,0),8.7)*.84-cv2.GaussianBlur(im,(0,0),31.)*.16

def hairline_chart(c,x,y,z,a):
 # Each strip runs from behind the ear toward the temple with a
 # different growth direction on either side of the cranium.
 if y.min()>1232:return c
 side=np.sign(x)
 az=abs(a)
 u=78+2.27*(z-402)+.26*(y-833)+33*sin(.011*y+.003*x)+.115*x
 v=104+1.61*(y-639)+.171*(z-707)+.074*x+26*sin(.016*z+.002*x)
 v+=.21*(z-694)*side
 d=cv2.remap(growth_detail('hair-growth'),u.astype('f'),v.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
 uu=147+1.96*(z-461)+.53*(y-899)+.195*x+32*sin(.023*y+.012*x)
 vv=50+1.64*(y-612)-.526*(z-781)+.196*x+18*sin(.038*z+.002*y)
 short=cv2.remap(growth_detail('short-stubble'),uu.astype('f'),vv.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
 start=648+82*s(689,895,z)+75*s(815,941,z)+119*s(619,405,z)
 start+=13*sin(.018*z+.017*x)+7*sin(.045*z+.014*x)
 end=1156-174*s(454,658,z)+66*s(690,832,z)
 end+=19*sin(.022*z-.013*x)+6*cos(.052*z+.024*x)
 w=s(start-37,start+69,y)*s(927,807,z)*s(end+34,end-28,y)
 w*=s(.717,1.28,az)*s(2.967,2.376,az)
 # Gradually fade the undercoat, leaving individual surface hairs across
 # the boundary. Do not replicate the whole guide across the atlas.
 recessed=rgb([126,98,86])+rgb([.77,.68,.61])*(c-rgb([127,98,86]))
 density=.51+.133*sin(.044*z-.008*y)+.11*sin(.036*y+.026*x)+.07*sin(.077*y+.087*z)
 density*=s(888,685,z)*s(start-4,start+98,y)
 target=recessed+(d*density[...,None]+short*(1.41-.54*density)[...,None])*rgb([1.14,1.1,1.05])
 c=mix(c,target,w*.86)
 return c

def back_pigment(x,y):
 u=551-1.047*x
 v=70+1.024*(y-576)
 # The former nonlinear compression at the edge of this patch reached
 # near-zero derivative behind the ear, smearing hair into straight lines.
 u=551+(u-551)*(1-.078*s(944,1074,y))
 v+=3.2*sin(x*.027+y*.009)
 c=sample('rear',u,v)
 return c*rgb([.96,.995,1.026])

def cheek_follicles(out):
 # The short hair on the sides of the face has a different grain to the
 # thick curly beard below it. Separate the overall patchy skin color from
 # the fine shafts, using a continuous chart across the jaw and sideburn.
 soften=cv2.GaussianBlur(out,(0,0),5.4)
 t=np.linspace(-pi,pi,W)
 a=t-.495*sin(t)
 m0,m1=np.where((a>.586)&(a<2.049))[0][[0,-1]]
 for side in [-1,1]:
  block=np.s_[728:1712,m0:m1+1] if side>0 else np.s_[728:1712,W-m1-1:W-m0]
  aa,y=np.meshgrid(a[block[1]],np.linspace(576,1572,H)[block[0]])
  x,y,z=np.moveaxis(point(aa,y),-1,0)
  az=abs(aa)
  start=985+71*s(835,980,z)+32*s(958,1076,z)+11*sin(.045*z+.017*x)
  end=1296+36*s(811,1002,z)+17*sin(.034*z+.018*x)
  w=s(start-57,start+45,y)*s(end+70,end-37,y)*s(656,766,z)*s(1116,992,z)
  w*=s(.586,.918,az)*s(2.048,1.789,az)
  # Orient the short stubble with the downward slope of the cheek.
  u=165+2.25*(z-651)+.36*(y-1170)-.17*x+13*sin(.023*y+.014*x)
  v=211+1.85*(y-981)-.45*(z-902)+.24*x+17*cos(.026*z+.01*y)
  primary=cv2.remap(growth_detail('short-stubble'),u.astype('f'),v.astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
  # Preserve darker moles and the slightly heavier streak at the sideburn.
  burn=g(z-814-.046*(y-1183),38)*g(y-1137,139)
  c=out[block].astype('f')
  base=soften[block].astype('f')
  detail=primary*(.87+.56*burn+.15*sin(.09*y-.034*z))[...,None]
  patch=base*(1-.128*burn)[...,None]+detail
  w*=1-.6*s(44,91,base[:,:,0]-c[:,:,0])
  out[block]=np.clip(mix(c,patch,w*.91),0,255)
 return out

def head_map():
 if exists('dermis'):return
 base=cache/'skin-base.npy'
 if '--cached-base' in __import__('sys').argv and base.exists():
  encode('dermis',cheek_follicles(np.load(base)))
  return
 out=np.empty((H,W,3),'B')
 # The output is a closed cylindrical UV atlas. Evaluate the material on
 # contiguous strips of the surface to keep the working set small.
 for start in range(0,H,64):
  xx,yy=np.meshgrid(np.linspace(-pi,pi,W),np.linspace(576,1572,H)[start:start+64])
  a=xx-.495*sin(xx)
  x=width(yy)*sin(a)
  co=cos(a)
  z=mid(yy)+np.where(co>0,front(yy)-mid(yy),mid(yy)-back(yy))*co*((co*co+.008)/1.008)**(-.1)
  y=yy
  u=abs(x)
  c=dermal_layers(facial_detail(front_pigment(x,y),x,y),x,y)
  c=surface_variation(c,x,y)
  c=living_skin(c,x,y)
  # Only the socket and oral cavity belong to the head. The glossy corneas
  # and tooth rows are separate, curved meshes with their own materials.
  et,eb,eq=eye(x)
  lt,lb,lf=lips(x)
  holes=g(y-nostril(u)+x*.024-4.2,6.9)*s(14,38,u)*s(73,53,u)*s(1080,1130,z)
  c=mix(c,[46,26,23],holes*.94)
  c=mix(c,[74,34,30],s(.35,2.25,np.minimum(y-et,eb-y))*s(1,.88,abs(eq)))
  c=mix(c,[97,49,43],s(-.9,.95,np.minimum(y-lt,lb-y))*s(111,87,u))
  cheek=s(1005,1084,y)*s(1330,1192,y)
  az=abs(a)
  blend=s(.872-.16*cheek+.12*g(y-904,88),1.43-.14*cheek,az)
  blend=np.maximum(blend,s(1488,1563,y)*s(.60,1.63,az))
  side=side_pigment(x,y,z)
  c=mix(c,side,blend)
  c=quarter_pigment(c,a,x,y,z)
  c=brows(c,x,y,a)
  nape=sample('rear',542+.76*x+.15*(z-672),816+.39*(y-1305)+12*sin(.034*z))
  c=mix(c,nape,.88*s(620,538,z)*s(1110,1240,y))
  rear=back_pigment(x,y)
  backmix=s(2.03+.13*s(920,1020,y),2.66,az)*s(1390,1175,y)
  c=mix(c,rear,backmix)
  c=lateral_chart(c,a,x,y,z)
  # The naturally uneven beard rises along the forward edge of the ear.
  # Extend it around the angle of the mandible rather than cutting it
  # across the cheeks. Rooted strands add the silhouette at grazing angles.
  if np.max(y)>1190:
   line=702+.078*(y-1308)+10*sin(y*.028)+4*sin(.09*y+.057*x)
   mass=s(line-65,line+76,z)*s(973,837,z)*s(1191+.075*(z-789),1409,y)*s(1528,1392,y)
   uu=510+.77*(z-620)+17*sin(.024*y+.01*x)+.09*(y-1263)
   vv=801+.811*(y-1220)+7*sin(.017*z+.02*x)
   jaw_follicles=sample('temple',uu,vv)*rgb([1.016,1.058,1.087])
   c=mix(c,jaw_follicles,.83*mass)
  # Projecting a steep pole would sample the negative space around the skull.
  # Use a tangent patch on the crown and a shadowed submental patch instead.
  patch=sample('rear',560+x*1.14,164+(z-770)*.36)
  c=mix(c,patch,s(625,584,y))
  c=hairline_chart(c,x,y,z,a)
  underside=s(1465,1549,y)*s(1153,1073,z)
  # A tangent plane under the beard avoids fanning or parallel bands
  # from the pole of the cylindrical chart near the tip of the chin.
  # Rotate the underside chart along the natural growth direction. Taper
  # down the silver near the throat so it stays separate from the chin.
  under=sample('whiskers',824+1.58*x+1.74*(z-1017),651-1.09*x+.81*(y-1519)-.77*(z-994))
  side_beard=sample('temple',737+.83*(z-1050)+.19*x,969+.64*(y-1510)+.24*x)
  under=mix(under,side_beard*rgb([1.,1.02,1.046]),.93*s(1100,995,z)*s(882,953,z)*s(1415,1528,y))
  c=mix(c,under,np.maximum(underside,s(1545,1571,y)))
  c*=1+.042*s(.64,1.32,az)[...,None]*s(1.77,1.24,az)[...,None]
  # Remove the strongest light and shading from the source materials.
  c*= (1-.083*g(x+33,161)*g(y-780,169)*s(1.45,.68,az)
          -.076*g(x,53)*g(y-1102,31)*s(1.3,.9,az)
          +.052*g(u-150,90)*g(y-986,68)*s(1.3,.91,az))[...,None]
  c=mix(c,c*rgb([.92,.944,.978])+rgb([6,3,2]),s(70,159,c[:,:,0])*.75)
  c*=rgb([1,.975,1.01])
  out[start:start+len(xx)]=np.clip(c,0,255)
 out[:,0]=out[:,-1]=np.mean(out[:,[0,-1]],axis=1)
 np.save(base,out)
 encode('dermis',cheek_follicles(out))
