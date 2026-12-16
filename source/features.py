"""Details in front of the face and the adjoining neckline."""
from sculpt import *
from material import front_pigment,sample,encode,exists,ocular_uv,mouth_uv

def eyes():
 for side in [-1,1]:
  q,v=grid((-.999,.999),(-.057,1.058),281,95)
  x=side*(140.5+.7*side+q*(67-1.4*side))
  t,b,_=eye(x);y=t+v*(b-t)
  U,V=ocular_uv(x,y)
  # Slight decentration of the irises. Keep the shape of the limbus as it
  # passes beneath the lids. Dynamic reflection is applied by the viewer.
  dx=x-side*138.68+.95;dy=y-973.75+side*1.63
  irisU=498 if side<0 else 1602
  irisV=446 if side<0 else 438
  r=sq(dx*dx+dy*dy)
  z=eyeZ(x,y)+1.68+2.23*g(q+.78,.114)*g(v-.5,.31)+.74*g(v-.934,.074)
  U=U+(irisU+dx*(3.63-.057*side)-U)*s(45,20,r)
  V=V+(irisV+dy*3.71-V)*s(36,18,r)*s(.012,.18,v)*s(.982,.83,v)
  c=sample('gaze',U,V)
  # Fill the footprint of the donor's window glint with low-luminance
  # fibers from the lower iris. The new glint follows the camera.
  pupil=sq(((U-irisU)*1.04)**2+((V-irisV)*.95)**2)
  patch=sample('gaze',irisU+.89*(U-irisU),irisV+abs(V-irisV)*.9+5)
  patch=mix(patch,[13,12,13],s(39,26,pupil))
  c=mix(c,patch,s(45,29,abs(U-irisU))*s(irisV+9,irisV-10,V)*s(.012,.135,v))
  c*=rgb([1.013,.991,.987])
  # The lower sclera is translucent. Carry some of the lid color into
  # it and leave an uneven, thin band of shade under the upper lashes.
  c*= (1-.19*s(.52,.993,abs(q))-.215*g(v-.035,.27)-.078*g(v-.94,.13))[...,None]
  c=mix(c,[139,78,60],.18*s(93,156,c[:,:,1])*s(.45,.92,abs(q)))
  c=mix(c,c*rgb([.95,.97,.98]),s(.42,.91,abs(q)))
  mesh('Cornea',asymmetry(vec(x,y,z)),c,.275,side<0)
  # Small tear meniscus, widening near the medial canthus.
  q,v=grid((-.969,.96),(0,1),196,10)
  x=side*(140.5+.7*side+q*(67-1.4*side))
  t,b,_=eye(x)
  y=b+(v*2.3-1.57)*(1-q**4)
  z=eyeZ(x,y)+2.86+(1.12*sin(v*pi)+v*2.89)*(1-q**4)
  c=sample('gaze',*ocular_uv(x,y+.58))
  c+=rgb([39,41,44])*(g(v-.50,.16)*(.49+.26*sin(1.57*x)+.25*sin(.351*x)))[...,None]
  mesh('Tear line',asymmetry(vec(x,y,z)),c,.25,double=True,flip=side<0)

def mouth():
 # A gingival surface and two curved enamel bands meet in an irregular bite.
 # Vertex parameters follow individual crowns so there are no dark gaps
 # or intersections from stacked tooth primitives.
 for upper in (True,False):
  x,v=grid((-99,99),(-.12,1.12),461,70)
  t,b,f=lips(x)
  u=abs(x)
  border=curve([(-100,.45),(-79,.47),(-66,.56),(-50,.48),(-38,.44),
        (-33,.66),(-30,.70),(-12,.658),(-3,.62),(.7,.451),(4,.61),(13,.687),
        (26,.747),(32,.684),(36,.524),(43,.607),(54,.53),(66,.55),(79,.48),(100,.5)])(x)
  frac=v*border if upper else border+v*(1-border)
  y=t+frac*(b-t)
  # The lower row shows through the relaxed upper lip. Use more of the
  # lower arch near the incisors, preserving the jagged contact line.
  fraction=frac+.153*g(frac-.563,.318)*g(x,82)
  U,V=mouth_uv(x,t+fraction*(b-t))
  c=sample('bite',U,V)
  enamel=s(39,104,c[:,:,1])
  c=mix(c,c*rgb([1.023,1.038,1.052])+rgb([5,6,7]),enamel)
  if not upper:
   c=mix(c,c*rgb([1.085,1.117,1.12])+rgb([12,14,17]),s(42,91,c[:,:,1]))
  c*=(1-.12*g(v+.03,.25)-.17*s(31,84,u))[...,None]
  c=mix(c,[122,83,71],.24*s(76,13,c[:,:,1]))
  # The wet junction overlaps beneath the upper arch at the contact edge.
  c=mix(c,[61,29,28],s(87,96,u))
  grooves=[.74,-33.7,34.4,-61.5,60,-81,80] if upper else [1.4,-21.5,23,-43,49,-64,68]
  crease=sum(g(x-a-.72*sin(y*.25+a),1.85) for a in grooves)
  depth=1195.3 if upper else 1190.55
  z=depth-.004*x*x-crease*1.13-1.51*(1-enamel)
  z-=1.65*g(v-(1 if upper else 0),.18)+.96*g(v-(0 if upper else 1),.5)
  z+=.42*sin(x*.206+y*.023)-.44*cos(x*.24+y*.042)
  if upper:
   z+=1.55*g(x+19,14)+.74*g(x-21,13)-3.2*g(x+46,9)+s(-21,17,x)*.9
  else:z+=1.12*g(x+12,12)-1.6*g(x-19,8)
  z-=s(78,98,u)*10
  if upper:z-=s(.984,1.12,v)*7.3
  else:z-=s(.05,-.12,v)*7
  mesh('Enamel',asymmetry(vec(x,y,z)),c,.27,double=True)

def ears():
 # Both pinnae follow independently scaled anatomical cross sections.
 # The back, edge and bowl use a shared perimeter with tangent continuity.
 from scipy.spatial import cKDTree
 boundary=np.array([(1020,650),(998,808),(992,976),(950,1132),(864,1231),
     (736,1276),(596,1262),(459,1189),(329,1070),(216,913),(135,724),
     (100,530),(125,362),(207,223),(339,125),(483,91),(621,106),
     (739,155),(844,228),(947,357),(1000,517),(1020,650)])
 outline=CubicSpline(np.linspace(0,1,len(boundary)),boundary,bc_type='periodic')
 a,t=grid((0,1),(.0003,pi/2),437,171)
 r=sin(t)
 u,v=np.moveaxis(outline(a),-1,0)
 u=545+(u-545)*r; v=645+(v-645)*r
 def ridge(points,w):
  line=CubicSpline(np.arange(len(points)),points)(np.linspace(0,len(points)-1,480))
  dist=cKDTree(line).query(vec(u,v).reshape(-1,2))[0].reshape(u.shape)
  return g(dist,w)
 helix=ridge([(755,498),(766,357),(709,233),(591,155),(448,151),
        (296,220),(189,376),(168,547),(203,731),(311,951),(414,1072)],79)
 sulcus=ridge([(669,277),(570,219),(440,224),(297,320),(229,489),
         (264,697),(347,883)],40)
 anti=ridge([(391,328),(348,484),(362,636),(395,752),(471,864),(641,910),(796,954)],77)
 fork=ridge([(351,634),(455,506),(602,434),(721,347)],52)
 crest=ridge([(485,752),(603,687),(737,562),(806,457)],49)
 lobule=g(u-678,204)*g(v-1120,151)
 bowl=g(u-590,142)*g(v-570,116)+g(u-701,177)*g(v-792,117)
 canal=g(u-755+.15*(v-682),56)*g(v-682,83)
 tragus=g(u-861+.046*(v-703),66)*g(v-725,105)
 antitragus=g(u-643,107)*g(v-892,53)
 H=(15.9*helix-7.4*sulcus+8.7*anti+7.6*fork+9*crest+13*lobule
      +10.5*tragus+6.6*antitragus-14*bowl-25*canal)
 for side in [-1,1]:
  z=544+(u-91)*(.21+.002*side)+side*(2.1+1.7*sin(v*.009))
  y=981+(v-82)*(.195+.0035*side)+side*(4.9+1.2*sin(.012*u))
  z+=(v-630)*.009+1.1*sin(u*.013+v*.006)*r
  y+=.69*sin(u*.016+v*.006+side*2)*r
  # A shallower upper fold and a small bend in the rim on one side.
  z+=(2.9*side*g(v-489,170)+1.73*sin(.019*v)+.51*sin(.042*v+.2*side))*s(346,149,u)
  y+=(-1.61*g(u-431,106)+1.92*side*g(u-624,182))*s(340,159,v)
  # The anterior roots, including the upper crus, run inside the cranium.
  H0=282-.292*(z-641)-.044*(y-1088)+side*1.7
  root=s(795,977,u)
  H0-=14*root+15*s(788,455,v)*root
  H0+=6*g(v-975,233)*g(u-433,285)-8*s(865,996,u)
  H0+=8.3*g(v-1104,186)*g(u-682,278)+.81*sin(v*.018+u*.007)
  roll=cos(t)
  x=side*(H0+30*roll+H*s(1,.91,r)*.71+5.2*g(u-204,133)*g(v-380,220)*s(1,.74,r))
  x+=side*(12.7*tragus+6.8*lobule-2.3*anti+1.6*fork)*s(1,.81,r)
  x+=side*(.9*sin(.027*u+.024*v)+.63*sin(.013*v-.023*u)+.32*sin(.061*v))*s(1,.83,r)
  drape=3.5*anti-7*helix-6.2*bowl+7*lobule
  xx=side*(H0-29*roll+drape*s(1,.842,r))
  xx[-1]=x[-1]
  # Keep the landmarks and pigment in one cartilage parameterization.
  # Compress only the last few millimeters at the attachment and lobule.
  eu=u+side*4*sin(v*.017)-35*s(867,994,u)*s(941,1120,v)
  ev=v+side*5*sin(.012*u)+14*s(907,1247,v)*g(u-689,184)
  c=sample('inner-ear',eu,ev)
  c*=rgb([.934,.993,1.057])
  c+=rgb([12,8,6])*(lobule+.4*anti+.39*tragus)[...,None]
  # Tiny patches of surface pigment and transmission are asymmetric.
  c*=1+(.038*sin(.021*v+.016*side*u)*sin(.016*u-.006*side*v))[...,None]*rgb([.72,1.25,1.43])
  c-=rgb([21,18,12])*(g(u-802+26*side,9)*g(v-1034-80*side,9)
       +g(u-518-104*side,6)*g(v-182,5)+.62*g(u-287,9)*g(v-344-85*side,10))[...,None]
  c=mix(c,[166,104,78],s(874,1010,u)*.63)
  c*=(1-.097*canal-.074*sulcus-.071*g(v-878,65)*g(u-854,53))[...,None]
  base=vec(x,y,z)
  mesh('Ear • pinna',asymmetry(base),c,.57,flip=side<0,double=True)
  b=sample('rear',549-side*(323-.085*(u-430)-.018*(v-651)),608+(v-645)*.151)
  b=mix(b,[174,97,76],.57)
  b*= (.91+.136*helix-.169*sulcus-.17*g(u-477,116)*g(v-641,437))[...,None]
  b=mix(b,c,s(.69,1,r))
  mesh('Ear • reverse',asymmetry(vec(xx,y,z)),b,.61,flip=side>0,double=True)
  m1,m2=meshes[-2],meshes[-1]
  n1=m1[2].reshape(base.shape);n2=m2[2].reshape(base.shape)
  n1[-1]=n2[-1]=norm(n1[-2]+n2[-2])
  for n in (n1,n2):
   n[:,0]=n[:,-1]=norm(n[:,0]+n[:,-1])
   n[0]=norm(np.broadcast_to(n[0].mean(0),n[0].shape))

def boundary(a):
 return (1594+155*cos(a)+17*cos(2*a)+9*sin(a+.42)+8*sin(3*a+.6)
        +3*sin(6*a+1.5)+1.42*sin(a*13))

def neck(a,y):
 w=curve([(1100,196),(1250,211),(1440,221),(1530,229),(1630,249),(1810,316)],True)(y)
 rear=curve([(1100,479),(1150,456),(1180,454),(1212,466),(1250,482),(1290,493),(1355,500),(1400,498),(1465,487),(1530,461),(1690,338),(1850,245)],True)(y)
 chin=curve([(1100,896),(1430,969),(1496,995),(1530,992),(1570,970),(1620,956),(1660,955),(1780,971),(1850,977)],True)(y)
 b=9.4*g(abs(a)-1.73+.00238*(y-1170),.277)+8.4*g(a-.02,.23)*g(y-1634,54)
 b-=9*g(abs(a)-1.43+.00242*(y-1170),.111)*s(1320,1654,y)
 b-=1.54*g(y-1650+28*sin(a+.4),8.5)+1.56*g(y-1602-18*sin(a-.3),11)
 x=(w+b)*sin(a)
 z=(chin+rear)/2+((chin-rear)/2+b)*cos(a)
 z+=1.46*sin(3*a+.033*y)*s(1140,1380,y)+.38*sin(5*a+.11*y)
 # The mobile neckline slips over a nearly circular lower neck. Continue
 # the skin under the jersey so it can move without pulling the upper jaw.
 radius=curve([(1100,210),(1380,225),(1447,232),(1504,239),(1560,244),
               (1615,241),(1669,237),(1720,242),(1779,246),(1810,228),(1850,204)],True)(y)
 f=s(1325,1468,y)
 r=radius+.44*b+1.48*sin(3*a+.037*y)+.68*sin(5*a+.016*y)
 r+=11*g(y-1517,68)*g(a,.83)
 # The neck is slightly flatter at the sides below the jaw.
 r-=7.5*g(abs(a)-1.55,.68)*g(y-1445,112)
 return vec((1-f)*x+f*r*sin(a),y,(1-f)*z+f*(727+r*cos(a)))

def bust():
 # A single shared neckline keeps the inner edge of the cloth on the skin.
 a,t=grid((-pi,pi),(0,1),721,371)
 y=1100+735*t
 P=neck(a,y)
 x,y,z=np.moveaxis(P,-1,0)
 c=sample('rear',548-202*sin(a),788+(y-1320)*.43)
 # The lateral neck stays within the clear section below the ear. Do
 # not pick up a second neckline or beard from a pigment chart.
 sideU=406+112*cos(a)+6*sin(.012*y)+7*sin(a)
 sideV=865+120*np.tanh((y-1392)*.0052)+3.3*sin(a*6)
 clear=sample('temple',sideU,sideV)
 c=mix(c,clear,s(2.66,1.99,abs(a)))
 # Carry the local room bounce into the neck, through to the clavicle.
 nu=553+x*.615
 nv=1145+.31*(y-1614)-.0009*x*x+4.5*sin(.037*x)
 nskin=sample('sunroom',nu,nv)
 c=mix(c,nskin,.78*s(1477,1637,y)*s(1.29,.64,abs(a)))
 c=mix(c,[177,114,87],.18)
 c=mix(c,[121,71,56],s(1758,1465,y)*s(530,903,z)*.30)
 c*=rgb([1.0,.983,1.018])
 hairline=688+.207*(y-1427)+21*sin(.037*y+.013*x)+7*cos(.092*y-.052*z)
 shadow=s(hairline-62,hairline+96,z)*s(1628+21*sin(.056*x)+12*cos(.074*z),1482,y)*s(1193,1360,y)*(.81+.19*g(x,184))
 shadow*=sat(.926+.18*sin(.071*x+.061*y)+.15*cos(.11*z-.076*y))
 c=mix(c,[86,53,39],shadow*.42)
 # Hair pigment continues below the mandible at a shallower density.
 gu=380+.615*(z-681)+6*sin(.023*y+.013*x)
 gv=906+.781*(y-1373)+6*sin(.015*x-.015*z)
 below=sample('side-right',gu,gv)
 alternate=sample('side-left',1091-gu,gv+22)
 below=mix(below,alternate,s(-49,64,x))
 lim=s(1217,1341,y)*s(1585,1519,y)*s(455,575,z)*s(2.41,2.16,abs(a))
 c=mix(c,below*rgb([1.018,1.018,1.032]),.88*lim)
 # Gentle skin value variation below the weight-bearing part of the neck.
 # Wrap the uninterrupted lateral strip in arc-length coordinates. This
 # lets pores follow the collar without stretching in a profile view.
 nu=422+167*(1.73-abs(a))+.083*(y-1347)+6*sin(4*a-.014*y)
 nv=869+.78*(y-1376)-.21*(nu-432)+5*cos(a*3.86)
 skin=sample('temple',nu,nv)
 skin*=rgb([1.018,1.061,1.097])
 valid=s(268,313,nu)*s(638,522,nu)*s(755,814,nv)*s(1110,1008,nv)
 c=mix(c,skin,valid*.94*s(1281,1373,y))
 # A second strip covers the throat and larynx down to the neckline.
 throat=sample('side-right',447+.476*x,1117+.51*(y-1644)+.054*x)
 c=mix(c,throat*rgb([1.012,1.011,1.024]),s(1515,1616,y)*s(1.17,.58,abs(a))*.63)
 # One uninterrupted strip under the jaw. Color and density follow the
 # head, while pore directions follow the underlying neck muscles.
 tu=777+219*a+28*sin(.021*y-3.7*a)+.097*(y-1530)
 tv=497+1.94*(y-1511)+67*sin(a-.17)+41*sin(2.8*a-.002*y)
 tv=914-abs(914-abs(tv))
 skin=sample('neck-skin',tu,tv)*rgb([.985,1.045,1.203])
 skin*= (1-.158*g(y-1312,161)*s(541,829,z)-.109*g(y-1478,164)*s(669,899,z))[...,None]
 plain=1-.67*shadow
 neckfade=s(1158+32*sin(3*a),1387+43*sin(4*a),y)
 c=mix(c,skin,neckfade*plain*(.334-.098*g(a,1.22)) * s(pi,2.79,abs(a)))
 c+=rgb([2.7,2.9,3.4])*(sin(.071*x+.063*y)*cos(.041*z-.006*y)*neckfade)[...,None]
 uv=512+.638*(z-660)+.129*(y-1450)+.13*x+9*sin(.021*y+.018*x)
 vv=873+.535*(y-1292)+.116*x+11*cos(.02*z-.011*x)
 undercoat=sample('temple',uv,vv)*rgb([1.03,1.071,1.104])
 c=mix(c,undercoat,.92*shadow)
 c*= (1-.115*g(y-1576,73)*s(664,959,z))[...,None]
 # Soft, interrupted folds cross the sternomastoid and the nape.
 fold=y-1546-58*sin(a+.45)-8*sin(4*a+.2)-1.2*sin(.06*x)
 crease=(g(fold,4.6)+.62*g(fold+22,3.1)-.42*g(fold-8,5.6))*s(2.72,1.56,abs(a))
 c*=(1-.069*crease-.057*g(y-1449+.44*x,17)*s(1.22,2.4,abs(a)))[...,None]
 c*= (1-.26*s(.94,1,t))[...,None]
 mesh('Neck',P,c,.6)
 from groom import strands
 j,i=np.where(shadow>.09);N=surface(P)
 rr=np.random.default_rng(91)
 k=rr.uniform(size=len(j))<shadow[j,i]**1.26*.256
 # Jitter in surface coordinates so the roots stay attached to the neck.
 aa=a[j[k],i[k]]+rr.uniform(-.006,.006,k.sum())
 yy=y[j[k],i[k]]+rr.uniform(-1.3,1.3,k.sum())
 p=neck(aa,yy);n=N[j[k],i[k]]
 hairflow=vec(p[:,0]*-.002,np.cos(.014*p[:,2]+1.7)*.43+.9,
              -.37+.46*sin(.051*yy)+.32*sin(.029*p[:,2]+.035*yy))
 strands('Stubble',p,n,hairflow,rr.uniform(3.7,18,len(p)),rr.uniform(3.1,10,len(p)),.218,.089,1.72,(52,37,30),8)

 def cloth(collar):
  # Jersey is modeled with a rolled welt and a pair of edge seams.
  count=1241 if collar else 721
  a,t=grid((-pi,pi),(0,1),count,69 if collar else 194)
  B=neck(a,boundary(a))
  X,Y,Z=np.moveaxis(B,-1,0)
  f=sat(cos(a))
  warp=.56*sin(a*11+1.6)+.24*sin(a*23)+.35*sin(a*6-1.2)+1.25*sin(a*3-.51)
  def offsets(v):
   off=curve([(0,-4),(.058,3),(.14,10),(.21,13),(.79,37),(.88,42),(.97,44),(1,43)])(v)
   dy=curve([(0,5),(.067,-3),(.14,-5),(.22,-4),(.8,16),(.94,20),(1,25)])(v)
   # The inside of the folded band lies just beneath the skin at every
   # orientation. The rolled top rises slightly past the contact line.
   return off*1.54+warp*2.2-16*s(.126,0,v),dy*1.71+2.8*warp+.47*sin(a*186)
  if collar:
   off,dy=offsets(t)
   rib=sin(a*365+2*t+.8*warp)
   stitch=(.5+.5*sin(206*a+warp+t))*(g(t-.74,.019)+g(t-.89,.021))
   off+=1.27*rib+2.1*g(t-.85,.023)+1.23*stitch
   dy-=2.1*stitch
   x=X+sin(a)*off;z=Z+cos(a)*off;y=Y+dy
   c=vec(26,25,28)+vec(1,1,1.12)*(5.34*rib+noise(a.shape,.5)*2.51+warp*1.6+16.6*stitch)[...,None]
   c*= (1-.47*g(t-.16,.07)-.39*g(t-.93,.022)-.22*g(t-.78,.024))[...,None]
   name='Rib knit'
  else:
   off,dy=offsets(.94*np.ones_like(a))
   # Broad planes of the trapezius and shoulders, then the torso.
   levels=np.array([0,.035,.09,.19,.33,.46,.58,.78,.98,1])
   h0=Y+dy-4
   w0=X+sin(a)*(off-2)
   d0=Z+cos(a)*(off-2)
   radius=curve(list(zip(levels,[0,16,54,140,260,356,417,444,432,432])))(t)
   x=w0+(radius*(1+.26*(1-f)))*sin(a)
   z=d0+cos(a)*radius*.59
   y=h0+curve(list(zip(levels,[0,10,32,69,126,197,299,532,880,888])))(t)*(1-.44*f**1.86)
   y-=71*g(abs(a)-1.51,.72)*s(0,.31,t)
   # Extend the front lower edge away from the visible crop.
   y+=(330*f**2+752)*s(.72,1,t)
   fold=sin(16*a+5*t+.64*sin(a*9))*.64+.43*sin(33*a-4*t)+.21*sin(47*a+6*t)
   ripple=(3.18+5.2*s(.07,.45,t))*fold+g(a-.78+t*.3,.112)*9-g(a+.57-t*.4,.052)*13
   # Fan-shaped compression creases start at different points on the welt.
   for slope,source,end,height in [(.62,-.71,.43,24),(.69,-.82,.39,-14),
       (-.28,.69,.29,21),(-.44,.82,.37,-12),(-.31,1.22,.68,12),(.57,-1.38,.43,14),
       (.43,-.04,.33,11),(-.91,-1.08,.55,-9),(.39,1.96,.43,17)]:
    v=a-source+slope*t+.016*sin(t*12+source)
    ripple+=height*(g(v,.018+.09*t)-.44*g(v-.066,.046+.09*t))*s(end,.046,t)
   ripple*=s(0,.083,t)
   x+=ripple*sin(a);z+=ripple*cos(a)
   y+=ripple*.49+(.9*sin(a*239)+.7*sin(a*427))*g(t-.052,.018)
   y+=-6*g(abs(a)-1.43+.2*t,.022)*s(.6,.32,t)
   y+=s(.06,.43,t)*(32*sin(a+1.1)+37*g(a-.91,.6)-23*g(a+1.45,.44))
   # Double raised shoulder seam, curved around the sleeve cap.
   seam=abs(a)-1.51+.46*t+.036*sin(12*t+2*a)
   thread=(g(seam-.016,.004)+g(seam+.016,.004))*(.56+.44*sin(673*t+7*a))
   welt=(5*g(seam,.026)+2*thread-2*g(abs(seam)-.03,.018))*s(.63,.37,t)
   y-=welt+5.7*g(t-.05,.021)*sin(7*a)
   z+=.66*welt
   c=vec(25,25,28)+vec(1,1,1)*(2.7*fold+noise(a.shape,.7)*2.28+noise(a.shape,3)*1.36)[...,None]
   # Low frequency wrinkles and reflected room color from the textile guide.
   U=531+.874*x
   V=1325-.16*abs(x)-.00046*x*x+264*t+19*sin(a*3.07+t)
   V=np.maximum(V,1126-.09*abs(U-534)+59*g(U-534,381))
   V=np.minimum(V,1424-19*sin(5.6*a+9*t))
   tint=sample('sunroom',np.clip(U,6,1087),V)
   tint=np.clip(tint,7,73)
   weight=s(1169,1315,V+abs(x)*.55)*s(575,454,abs(x))*s(1.91,1.16,abs(a))
   c=mix(c,tint*.86,.74*weight)
   c+=vec(1,1,1.1)*(14.8*thread+.42*welt)[...,None]
   c*=(1-.32*g(t-.022,.018)+.27*g(t-.06,.011))[...,None]
   name='Cotton jersey'
  p=vec(x,y,z)
  n=surface(p); n[:,0]=n[:,-1]=norm(n[:,0]+n[:,-1])
  if not exists('jersey'):
   from material import guide
   encode('jersey',guide('fabric')*.83+rgb([30,30,32]))
  uv=vec((a+pi)*6/(2*pi),t*(.127 if collar else 2.17)+.032*sin(3*a))
  mesh(name,p,np.minimum(c*5.72,255),.92,double=True,normal=n,albedo='jersey',uv=uv)
 cloth(True);cloth(False)
