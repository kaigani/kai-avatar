// All shading is evaluated on the actual mesh. The head uses one fixed
// cylindrical UV atlas. Fiber normals, enamel and corneas have their own BRDF.
import * as T from 'three';

function noiseTable(){
 const bytes=new Uint8Array(256*256*4);
 let x=0xa7b9d035;
 for(let i=0;i<bytes.length;i++){
  x^=x<<13;x^=x>>>17;x^=x<<5;
  bytes[i]=x>>>24;
 }
 const tex=new T.DataTexture(bytes,256,256,T.RGBAFormat);
 tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipmapLinearFilter;
 tex.generateMipmaps=true;tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.needsUpdate=true;
 return tex;
}
const noise=noiseTable();
const vert=`
uniform mat4 bindMatrixLocal;
uniform mat3 transformUV;
uniform mat3 pose;
uniform float shoulderAngle;
varying vec3 pos,base,N,V;
varying vec2 tex;
void main(){
 vec4 p=bindMatrixLocal*vec4(position,1.);
 pos=p.xyz*vec3(1.,-1.,1.)/.000235+vec3(0.,1120.,810.);
 N=normalMatrix*normal;
 vec4 mv=modelViewMatrix*vec4(position,1.);
 #if defined(NECK) || defined(CLOTH) || defined(STUBBLE)
  // The collar glides around the cylindrical section below the jaw.
  // Keep root positions fixed at the jaw instead of stretching the hair.
  float weight=1.;
  #if defined(NECK) || defined(STUBBLE)
   weight=.19*smoothstep(1500.,1770.,pos.y);
  #endif
  float a=shoulderAngle*weight;
  float co=cos(a),si=sin(a);
  mat3 turn=mat3(co,0.,-si,0.,1.,0.,si,0.,co);
  vec3 q=p.xyz+vec3(0.,.11,.019505);
  float slope=.009*a;
  vec3 delta=turn*q-q;
  delta.y+=slope*q.x;
  mv.xyz+=pose*delta;
  vec3 localN=N*pose;
  localN.x-=slope*localN.y;
  N=pose*(turn*localN);
 #endif
 V=-mv.xyz;
 base=color.rgb;
 tex=(transformUV*vec3(uv,1.)).xy;
 gl_Position=projectionMatrix*mv;
}`;
const frag=`
uniform sampler2D pigment,table;
uniform float shoulderAngle;
uniform mat3 pose;
uniform vec3 key;
uniform float gain;
varying vec3 pos,base,N,V;
varying vec2 tex;

float gauss(float x,float w){return exp(-x*x/(w*w));}
float ramp(float a,float b,float x){float t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}
float sq(float x){return x*x;}
float rect(vec2 p,vec2 w,float b){return (1.-smoothstep(w.x-b,w.x+b,abs(p.x)))*(1.-smoothstep(w.y-b,w.y+b,abs(p.y)));}
vec3 fabric(vec3 c, vec2 uv, vec3 n, vec3 eye){
 float freq=max(1.,length(fwidth(uv)));
 float twill=(.5*sin(2.6*uv.x+sin(uv.y*3.1))+.45*cos(2.8*uv.y))*ramp(3.3,1.,freq);
 vec3 fluff=texture2D(table,uv*.0028).rgb-.5;
 float grazing=pow(1.-abs(dot(n,eye)),3.3);
 return c*(.76+twill*.18+fluff.g*.52+.23*texture2D(table,uv*.00037).b)+
        vec3(.0036,.0043,.0051)*grazing*(1.4+fluff.r);
}
void main(){
 vec3 n=normalize(N),eye=normalize(V);
 vec3 p=pos;
 vec3 c=base;
 #if defined(HEAD) || defined(CLOTH)
  c*=texture2D(pigment,tex).rgb;
 #endif
 #ifdef CLOTH
  if(!gl_FrontFacing)n=-n;
 #endif
 vec3 l=normalize(key);
 vec3 fill=normalize(vec3(.87,.32,.14));
 float up=n.y;
 // Wide, soft key, cool sky fill and a warm floor bounce.
 vec3 irradiance=vec3(.251,.285,.308)+vec3(.04,.054,.063)*up;
 irradiance+=vec3(.205,.168,.114)*max(0.,-up);
 irradiance+=vec3(.119,.138,.143)*max(0.,dot(n,fill));
 float ndl=dot(n,l);
 float wide=.5*(ndl+sqrt(ndl*ndl+.22));
 irradiance+=vec3(1.02,1.075,1.11)*wide*gain;
 irradiance+=vec3(.315,.31,.30)*pow(max(0.,dot(n,normalize(vec3(.45,.49,-.9)))),1.8);
 // The room guides already carry soft, indirect illumination. Avoid
 // multiplying that fill a second time. A broad source lights the whole
 // sitter, with a cooler contribution from the rear opening.
 vec3 toWall=normalize(vec3(-.6,.11,-.95));
 float sky=pow(max(dot(n,toWall),0.),2.55);
 float ceiling=max(0.,up)*.25+.75;
 vec3 bounce=vec3(1.04,.962,.926)*ceiling;
 irradiance=irradiance*.79+bounce*.234+vec3(.135,.184,.212)*sky;
 // A tall side window wraps around the crown. Its lower half is
 // partially screened by the sill and the sitter's shoulders.
 float height=1.-smoothstep(1090.,1855.,p.y);
 float daylight=pow(max(.0,dot(n,normalize(vec3(-.87,.22,-.42)))),2.47);
 irradiance+=vec3(.493,.576,.632)*daylight*(.34+.66*height);
 irradiance*=vec3(.984,.951,.922)*(.923+.091*height);
 // A tall window is close enough for incident light to fall off visibly
 // across the face. Some of that light bounces off the table and wall.
 float windowDistance=dot(V-vec3(.411,-.049,.667),vec3(.92,-.17,-.19));
 float wash=smoothstep(-.525,-.246,windowDistance);
 irradiance*=vec3(.927,.901,.923)+vec3(.271,.314,.358)*wash;
 irradiance+=vec3(.045,.037,.042)*max(0.,n.z);
 vec3 h=normalize(eye+l);
 vec3 reflection=reflect(-eye,n);
 vec3 spec=vec3(0.);
 vec2 local=vec2(p.x+.534*p.z,p.y+.418*p.z);
 float lum=dot(c,vec3(.29,.59,.12));
 #ifdef SKIN
  // Object-space micro relief. The frequencies follow real-world units
  // and therefore remain stable through orbit, zoom and perspective.
  vec3 rn=normalize(n*pose);
  vec3 w=rn*rn;
  vec3 pores=(texture2D(table,p.xy*.00317).rgb*w.z
             +texture2D(table,p.zy*.00317).rgb*w.x
             +texture2D(table,p.xz*.00317).rgb*w.y)-.5;
  vec3 grain=texture2D(table,local*.0014).rgb-.5;
  vec3 blush=texture2D(table,local*.000262).rgb-.5;
  vec3 tone=texture2D(table,vec2(p.x*.78+.59*p.z,p.y-.32*p.x)*.000096).rgb-.5;
  vec3 pn=normalize(n+pose*(pores*.205+grain*.104));
  float diffuse=dot(pn,l);
  irradiance+=vec3(.175,.207,.218)*(diffuse-ndl);
  c*=vec3(1.012,.998,.984)+vec3(.088,.108,.124)*pores.g+.041*grain.b+vec3(.04,.054,.062)*blush.r;
  c*=1.+tone.g*vec3(.04,.06,.07)+tone.b*vec3(.059,.017,-.018);
  // Cooler sky fill, diffuse transmission near the ears and a very soft
  // ceiling shadow falling over the back of the jaw.
  float vault=smoothstep(830.,1145.,p.y)*ramp(1470.,1260.,p.y);
  float soft=1.-.064*vault*gauss(p.z-636.,191.);
  irradiance*=soft;
  float earShadow=gauss(p.y-1118.,94.)*gauss(p.z-581.,73.)*smoothstep(142.,223.,abs(p.x));
  irradiance*=1.-earShadow*vec3(.243,.291,.316);
  float wet=.0;
  float satin=.46;
  #ifdef HEAD
   float front=smoothstep(900.,1070.,p.z);
   float forehead=gauss(p.x,153.)*gauss(p.y-800.,134.);
   float nose=gauss(p.x,77.)*gauss(p.y-1105.,83.);
   float lip=gauss(p.x,105.)*gauss(p.y-1338.,38.);
   float cheek=gauss(abs(p.x)-166.,69.)*gauss(p.y-1070.,82.);
   wet=front*(.153*forehead+.27*nose+.21*cheek+.72*lip);
   float beard=smoothstep(1318.,1449.,p.y)+gauss(p.y-1211.,36.)*gauss(p.x,130.);
   satin=(1.-.88*min(1.,beard*front))*smoothstep(.013,.146,lum);
   float nw=smoothstep(.07,.84,abs(l.x))*gauss(p.y-1099.,84.)*front;
   float shadow=gauss(p.x+sign(l.x)*(70.+.16*(p.y-1090.)),37.);
   irradiance*=1.-vec3(.085,.09,.11)*nw*shadow;
   // Blood-rich thinner tissue and reflected light in the hollows.
   c*=vec3(.994,1.016,.978);
   // Keep the broad color of the face consistent with the temples.
   float facial=smoothstep(848.,1112.,p.z)*ramp(1422.,1308.,p.y)*ramp(1221.,1136.,p.y);
   c*=mix(vec3(1.),vec3(.967,1.005,.859),facial);
   // Bounce from the window on the neck and underside of the nose.
   float lower=gauss(p.y-1154.,26.)*gauss(p.x,106.)*front;
   irradiance+=vec3(.115,.108,.085)*lower;
   c+=vec3(.009,.0055,.004)*lower;
   float sockets=gauss(abs(p.x)-127.,90.)*gauss(p.y-932.,70.)*front;
   irradiance+=vec3(.053,.06,.052)*sockets;
   float middle=gauss(p.y-1090.,114.)*front;
   irradiance*=vec3(1.)-vec3(.025,.018,.022)*middle;
   float brow=gauss(p.y-889.,26.)*gauss(abs(p.x)-119.,99.)*front;
   c+=vec3(.003,.002,.0019)*brow;
   float upperLip=gauss(p.y-1216.,44.)*gauss(p.x,127.)*front;
   c+=vec3(.009,.006,.004)*upperLip;
   // Restore warm translucency above the nostril without lifting the cavity.
   float tip=gauss(p.y-1115.,65.)*gauss(p.x,83.)*front;
   c*=1.-vec3(.162,.193,.224)*tip*smoothstep(.12,.32,lum);
   float shine=gauss(p.y-1104.,79.)*gauss(p.x,93.)*front*smoothstep(.146,.526,lum);
   c=mix(c,vec3(.389,.167,.116),shine*.496);
   irradiance*=1.-.083*shine;
   // Cool bounce along the shadowed cheek below the far eye.
   irradiance+=vec3(.03,.037,.055)*cheek*(1.-wide)*front;
   float cheekbone=gauss(p.y-1070.,76.)*gauss(abs(p.x)-172.,69.)*front;
   c*=1.+cheekbone*vec3(.036,-.012,-.017);
   float darkLid=gauss(abs(p.x)-152.,65.)*gauss(p.y-959.,17.)*front;
   irradiance*=1.-darkLid*vec3(.081,.116,.133);
  #endif
  float ndh=clamp(dot(pn,h),0.,1.);
  float edge=pow(1.-clamp(dot(n,eye),0.,1.),3.6);
  float strength=.006+.03*wet;
  float specular=pow(ndh,36.+wet*45.)*strength*max(.0,.69+1.32*grain.g+1.27*pores.r+.52*blush.b);
  spec=vec3(.95,.985,1.03)*satin*gain*(specular+.002*pow(ndh,6.));
  spec+=vec3(.006,.006,.007)*edge*(.24+.76*wide)*satin;
  #ifdef HEAD
   // Bright, broken lip reflections and a fine, wet mucosal margin.
   float line=1294.+.003*p.x*p.x+1.7*sin(.039*p.x);
   float margin=gauss(p.y-line-18.+.0019*p.x*p.x,3.25)+.58*gauss(p.y-line+11.,4.);
   float lipglaze=gauss(p.y-1339.,23.)*gauss(p.x,95.)*smoothstep(1158.,1204.,p.z);
   float glint=smoothstep(.18,.43,pores.r+.92*grain.r);
   spec+=vec3(.235,.226,.216)*(lipglaze*pow(ndh,20.)*.59+margin*gauss(p.x,84.)*
         smoothstep(1189.,1210.,p.z)*(.27+.32*ndh))*glint;
  #endif
  #ifdef EAR
   float pinna=gauss(p.z-610.,89.)*gauss(p.y-1087.,104.);
   vec3 transmitted=vec3(.023,.004,.002)*pinna*clamp(-ndl+.16,0.,1.);
   c*=vec3(1.034,.995,.989);
   irradiance=mix(irradiance,vec3(1.075,1.018,.991),.244);
   spec=spec*(.27+.3*pores.r)+transmitted;
  #endif
  #ifdef NECK
   irradiance*=mix(1.,.72,gauss(p.y-1515.,113.)*smoothstep(702.,890.,p.z));
   irradiance+=vec3(.125,.129,.137)*gauss(p.y-1677.,136.);
   c*=vec3(.981,.977,1.052);
   float a=atan(p.x,p.z-727.)-shoulderAngle*(1.-.19*smoothstep(1500.,1770.,p.y))-.081;
   float band=1594.+155.*cos(a)+17.*cos(2.*a)+9.*sin(a+.42)+8.*sin(3.*a+.6)+3.*sin(6.*a+1.5);
   irradiance*=1.-.52*smoothstep(band-39.,band+12.,p.y);
  #endif
 #endif
 #ifdef EYE
  // Reflected window panes on a globe. The reflection slides as the head turns.
  float side=sign(p.x);
  vec2 delta=vec2(p.x-side*138.05-2.6,-(p.y-971.76+side*.93));
  vec3 cornea=normalize(pose*normalize(vec3(delta,33.)));
  vec3 r=reflect(-eye,cornea);
  vec2 xy=r.xy-vec2(l.x*.43+.034*side,l.y*.79-.018*side);
  xy.x+=xy.y*.16;
  vec3 trees=texture2D(table,xy*.129+vec2(.601+side*.002,.17)).rgb;
  float panes=rect(xy,vec2(.206,.18),.026);
  panes*=.27+.73*smoothstep(.006,.028,abs(xy.x+.011));
  panes*=.55+.45*smoothstep(.004,.019,abs(xy.y-.043));
  panes*=.37+.63*trees.r;
  panes*=mix(.15,1.,smoothstep(-.135,-.06,xy.y+.067*sin(22.*xy.x)+.06*trees.g));
  float glow=exp(-dot(xy,xy)*12.)*.027;
  float chip=rect(xy-vec2(.085,.048),vec2(.045,.058),.013);
  float mask=smoothstep(.3,.76,r.z)*ramp(34.,20.,length(delta));
  spec=vec3(.81,.927,1.03)*mask*(panes*.407+glow+.66*chip)*(.79-.17*side);
  // A second, low-contrast reflection from the bright wall opposite
  // the window. It breaks up under the shadow of the eyelashes.
  vec2 wallUV=r.xy-vec2(.58,.31);
  wallUV.x-=.13*wallUV.y;
  float opening=rect(wallUV,vec2(.164,.11),.037)*(.46+.54*trees.g);
  float scatter=exp(-dot(wallUV,wallUV)*8.);
  spec+=mask*vec3(.115,.137,.16)*(opening+.09*scatter)*smoothstep(-.45,.15,r.y);
  spec+=vec3(.19,.21,.21)*mask*rect(xy+vec2(.11*side,-.178),vec2(.042,.023),.012);
  spec+=vec3(.012,.014,.017)*pow(max(0.,dot(cornea,h)),15.);
  // Grazing reflection on the fluid meniscus as the eye turns out of view.
  float fres=pow(1.-clamp(dot(eye,cornea),0.,1.),3.);
  vec3 skyCol=vec3(.06,.066,.075)*max(0.,.45+.53*r.y);
  spec+=fres*skyCol*ramp(25.,15.,length(delta));
  // The far skylight and a narrow window frame are also visible in
  // the outer part of the cornea at high incidence angles.
  vec2 w=vec2(r.z+.603,r.y-.087);
  float sideLight=rect(w,vec2(.073,.068),.026)+.67*rect(w-vec2(.116,-.026),vec2(.027,.057),.016);
  float highAngle=smoothstep(.59,.91,abs(pose[2].x));
  spec+=vec3(.57,.66,.73)*sideLight*ramp(28.,15.,length(delta))*highAngle;
  c+=(vec3(.015,.006,.001)*ramp(26.,15.,length(delta)))*smoothstep(.03,.66,fres);
  irradiance=mix(irradiance,vec3(.977,.98,.99),.48);
  c*=vec3(1.08,1.086,1.045);
  c+=vec3(.016,.006,.002)*gauss(length(delta)-17.,7.2);
 #endif
 #ifdef TEAR
  spec+=vec3(.17,.18,.19)*pow(max(dot(n,h),0.),9.)*(.53+.44*sin(p.x*1.14));
  spec+=vec3(.102,.128,.157)*smoothstep(.62,.92,texture2D(table,local*.0024).r);
 #endif
 #ifdef TOOTH
  vec3 vt=normalize(eye+vec3(-.28,.34,.69));
  float dentin=pow(max(dot(n,vt),0.),41.);
  vec3 sheen=texture2D(table,local*.0025).rgb;
  float line=gauss(p.y-1288.-.74*sin(.49*p.x)+.05*p.x,1.83);
  spec+=vec3(.11,.111,.119)*(dentin*(.13+.64*sheen.r)+.28*line*smoothstep(.28,.71,sheen.g))*smoothstep(.037,.24,lum);
  irradiance=mix(irradiance,vec3(1.18,1.145,1.105),.75);
  float enamel=smoothstep(.026,.19,lum);
  c*=mix(vec3(1.),vec3(1.145,1.258,1.322),enamel);
  c+=vec3(.038,.041,.047)*smoothstep(.029,.091,lum)*smoothstep(1292.,1306.,p.y);
 #endif
 #ifdef HAIR
  float grazing=pow(1.-abs(dot(n,eye)),3.);
  spec+=vec3(.009,.009,.01)*pow(max(.0,dot(n,h)),14.);
  spec+=vec3(.008,.008,.008)*grazing*(.3+wide);
  irradiance=irradiance*1.06+.061;
 #endif
 #ifdef CLOTH
  c=fabric(c,local,n,eye)*.87;
  spec+=vec3(.001)*pow(max(.0,dot(n,h)),6.);
 #endif
 vec3 linear=max(vec3(.0),c*irradiance+spec);
 // Soft shoulder, preserving hue and a little bounce at the black point.
 float peak=max(linear.x,max(linear.y,linear.z));
 if(peak>.72)linear*= (.72+.28*(1.-exp(-3.57*(peak-.72))))/peak;
 vec3 display=1.055*pow(linear+vec3(.0011,.00106,.00126),vec3(.41666667))-.055;
 gl_FragColor=vec4(max(display,vec3(.0)),1.);
}`;

export const pose=new T.Matrix3();
export const key=new T.Vector3(-1.04,.234,.59);
export const gain={value:1};
export const shoulderAngle={value:0};
export function furnish(o){
 const mat=o.material;
 const name=mat.name,defs={};
 if(name.startsWith('Head'))defs.HEAD=defs.SKIN=1;
 else if(name.startsWith('Ear'))defs.EAR=defs.SKIN=1;
 else if(name==='Neck')defs.NECK=defs.SKIN=1;
 else if(name==='Cornea')defs.EYE=1;
 else if(name==='Tear line')defs.TEAR=1;
 else if(name==='Enamel')defs.TOOTH=1;
 else if(/jersey|knit/i.test(name))defs.CLOTH=1;
 else {defs.HAIR=1;if(name==='Stubble')defs.STUBBLE=1;}
 if(mat.map){
  mat.map.anisotropy=4;
  mat.map.updateMatrix();
 }
 const m=new T.ShaderMaterial({
  name,defines:defs,uniforms:{
   bindMatrixLocal:{value:o.matrixWorld.clone()},transformUV:{value:mat.map?.matrix??new T.Matrix3()},
   pigment:{value:mat.map??null},pose:{value:pose},shoulderAngle,key:{value:key},gain,table:{value:noise}},
  vertexShader:vert,fragmentShader:frag,side:mat.side,vertexColors:true
 });
 o.material=m;mat.dispose();
}
