import * as T from 'three';
import {pose, shoulderAngle} from '../skin.js';

const rad = Math.PI/180;
const tilt = {value: new T.Matrix3()};
const eye = {value: new T.Vector2()};
const closure = {value: 0};
const expression = {value:new T.Vector2()};
const rest = new T.Euler();
const rotation = new T.Matrix4();

const vertexControls = `
uniform mat3 nod;
uniform vec2 aim;
uniform float blink;
uniform vec2 expression;
#ifdef LID
 attribute vec3 lidDelta;
 attribute vec3 lidNormal;
#endif
#ifdef RIM
 attribute vec3 blinkDelta;
#endif
#ifdef EYE
 attribute vec4 orbital;
 varying vec2 aperture;
 // Use the same corneal and eyelid surfaces as the parametric sculpt.
 float ocularZ(float x, float y, vec2 look){
   vec2 d = vec2(x-139.2*sign(x)-1.5,y-972.+sign(x)*1.8)-look;
   float u = abs(x)-140.;
   return 1101.9-.241*u-.0084*u*u-.00745*(y-976.)*(y-976.)+6.35*exp(-dot(d,d)/612.);
 }
 vec2 lids(float x, float q) {
   float f = max(0.,1.-q*q);
   float yc = 977.+4.7*q-1.6*sign(x)+1.15*sin(x/26.);
   float w = q-.44, b = q+.79;
   return vec2(yc-(17.24+sign(x)*.78)*pow(f,1.19)-2.25*q*f-1.18*exp(-w*w/.1444)*f,
               yc+(16.77+.66*sign(x))*pow(f,1.24)+1.29*q*f+2.6*exp(-b*b/.0289)*smoothstep(-1.,-.8,q));
 }
#endif
`;

const moveFace = `
 vec3 moved = position;
 vec3 movingN = normal;
 #if defined(HEAD) || defined(FACIAL_HAIR)
   if(pos.z>938.){
     float u=abs(pos.x);
     float front=smoothstep(938.,1114.,pos.z);
     float a=pos.y;
     if(a>785. && a<955.){
       float rise=smoothstep(785.,879.,a)*(1.-smoothstep(908.,955.,a));
       float outer=smoothstep(15.,79.,u)*(1.-smoothstep(162.,242.,u));
       moved.y+=.000235*expression.y*rise*outer*(1.+.13*sign(pos.x))*front;
     }
     if(a>1173.){
       // Preserve the original lip margin and roll the soft tissue over
       // the stationary teeth. Hair roots follow the same displacements.
       float f=max(0.,1.-u*u/12656.25);
       float line=1293.7-2.1*exp(-pow(abs(pos.x+32.)/35.,2.))+1.8*sin(pos.x/33.)
                 +2.*exp(-pow(abs(u-103.)/37.,2.));
       float up=line-(10.85+5.9*exp(-pow(abs(u-41.)/25.,2.))-2.72*exp(-pow(u/19.,2.)))*pow(f,1.22);
       float lo=line+(16.2+3.55*exp(-pow(abs(pos.x-11.)/44.,2.)))*pow(f,1.28);
       float v=clamp((a-up)/max(.15,lo-up),0.,1.);
       float edge=smoothstep(up-76.,up-3.,a)*(1.-smoothstep(lo+17.,lo+89.,a));
       float chin=smoothstep(1322.,1402.,a)*(1.-smoothstep(95.,204.,u));
       float d=(.358-v)*(lo-up)*edge-3.42*chin;
       moved.y-=.000235*expression.x*d*front;
       moved.z+=.000235*expression.x*(1.86*edge*f+.4*chin)*front;
     }
   }
 #endif
 #ifdef LID
   moved += blink*lidDelta;
   moved.z += 35.*lidDelta.y*lidDelta.y*blink*(1.-blink);
   movingN = normalize(normal + blink*lidNormal);
 #endif
 #ifdef RIM
   moved += blink*blinkDelta;
   moved.z += 35.*blinkDelta.y*blinkDelta.y*blink*(1.-blink);
 #endif
 #ifdef EYE
   // Move the limbus and the corneal dome on the eyeball, holding both
   // canthi still. The superior and inferior limits follow the actual lids.
   float x=orbital.x, y=orbital.y, q=orbital.z, v=orbital.w;
   float s=sign(x);
   float limbus=1.-smoothstep(24.,63.,abs(x-138.68*s+.95));
   float xx=x+aim.x*limbus;
   float qq=(abs(xx)-140.5-.7*s)/(67.-1.4*s);
   vec2 edges=lids(xx,qq);
   float edge=mix(edges.x,edges.y,v);
   float yy=mix(edge,y+aim.y*limbus,smoothstep(.02,.33,min(v,1.-v))*.85);
   float zz=ocularZ(xx,yy,aim)-ocularZ(x,y,vec2(0.));
   moved+=vec3(xx-x,y-yy,zz)*.000235;
   aperture=vec2(qq,(yy-edges.x)/max(.05,edges.y-edges.x));
   pos.xy+=vec2(xx-x,yy-y);
 #endif
 // The head inclines at the upper end of the cervical spine. Carry the
 // rotation through the upper neck and its rooted hairs, leaving the shirt.
 #if !defined(CLOTH)
   float joint=1.;
   #if defined(NECK) || defined(STUBBLE)
     joint=1.-smoothstep(1310.,1680.,pos.y);
   #endif
   vec3 hinge=vec3(0.,.004,-.025);
   moved=mix(moved,nod*(moved-hinge)+hinge,joint);
   movingN=mix(movingN,nod*movingN,joint);
 #endif
 N=normalMatrix*movingN;
 vec4 mv=modelViewMatrix*vec4(moved,1.);
`;

const fragmentControls = `
uniform vec2 aim;
uniform float blink;
uniform mat3 nod;
varying vec2 aperture;
`;

const moveGlint = `
  // Occlusion comes from the eyelids. Trim the recessed eye surface at
  // the wet line as well, so no specular fleck can cut through at closure.
  float q=aperture.x;
  float split=.803-.041*q*q+.016*q;
  float fraction=blink*(1.-smoothstep(.84,1.,abs(q)));
  float top=split*fraction;
  float bottom=1.-(1.-split)*fraction;
  if (blink>.994 || aperture.y<top-.034 || aperture.y>bottom+.034) discard;
  float shade=1.-.24*min(1.,blink*6.)*(1.-smoothstep(top,top+.17,aperture.y));
  c*=shade;
  delta -= aim*vec2(1.,-1.);
  vec3 cornea=normalize(pose*nod*normalize(vec3(delta+aim*vec2(.63,-.63),33.)));
`;

function replace(source, part, replacement) {
  if(!source.includes(part)) throw new Error('Incompatible avatar shader in '+part);
  return source.replace(part,replacement);
}

function installAttributes(meshes, layout, data){
  for(const a of layout.attrs){
    const mesh = meshes[a.mesh], g = mesh.geometry;
    if(g.attributes.position.count!==a.count || mesh.material.name!==a.name)
      throw new Error('Unexpected vertex layout for '+a.name);
    const active = new Uint32Array(data, a.offset, a.active);
    const values = new Float32Array(data, a.offset+4*a.active, a.active*a.components);
    function bind(name,offset,size){
      const array = new Float32Array(a.count*size);
      for(let j=0;j<active.length;j++){
        for(let k=0;k<size;k++) array[size*active[j]+k] = values[j*a.components+offset+k];
      }
      g.setAttribute(name,new T.BufferAttribute(array,size));
    }
    if(a.name.startsWith('Head')){
      mesh.material.defines.LID=1;
      bind('lidDelta',0,3); bind('lidNormal',3,3);
    } else if(a.name==='Cornea') {
      bind('orbital',0,4);
    } else {
      mesh.material.defines.RIM=1;
      bind('blinkDelta',0,3);
    }
  }
}

export function animate(studio,layout,data){
  const meshes=[];
  studio.pivot.traverse(o=>{if(o.isMesh)meshes.push(o)});
  if(meshes.length!==25)throw new Error('Expected the 25 meshes of the delivered GLB');
  installAttributes(meshes,layout,data);
  for(const {material:m} of meshes){
    m.uniforms.nod=tilt;
    m.uniforms.expression=expression;
    m.uniforms.blink=closure;
    m.uniforms.aim=eye;
    if(['Moustache','Beard','Vellus','Eyebrow'].includes(m.name))m.defines.FACIAL_HAIR=1;
    m.vertexShader=vertexControls+replace(m.vertexShader,
      'N=normalMatrix*normal;\n vec4 mv=modelViewMatrix*vec4(position,1.);',moveFace);
    if(m.defines.EYE){
      m.fragmentShader=fragmentControls+replace(m.fragmentShader,
        'vec3 cornea=normalize(pose*normalize(vec3(delta,33.)));',moveGlint);
    }
    if(m.defines.TOOTH){
      m.fragmentShader='uniform vec2 expression;\n'+replace(m.fragmentShader,
        'float enamel=','c*=1.-.55*expression.x;spec*=1.-.79*expression.x;\n  float enamel=');
    }
    m.needsUpdate=true;
  }
  let p;
  const {scene,pivot}=studio;
  scene.onBeforeRender=()=>{
    if(!p)return;
    // Leave the original camera fixed. The thorax catches up a fraction
    // of a second after the upper spine, without rotating the whole shot.
    const a=p.yaw*rad;
    shoulderAngle.value=(p.shoulder-p.yaw)*rad;
    pivot.position.x=-.0028*Math.cos(a)-.005*Math.sin(a)+p.lean;
    pivot.updateMatrixWorld(true);
    pose.setFromMatrix4(pivot.matrixWorld);
  };
  return sample=>{
    p=sample;
    rest.set(p.dip*rad,0,p.bank*rad,'ZXY');
    tilt.value.setFromMatrix4(rotation.makeRotationFromEuler(rest));
    eye.value.set(p.gazeX,p.gazeY);
    expression.value.set(p.soft,p.brow);
    closure.value=p.blink;
    studio.draw(p.yaw*rad,0,1.042,.017+p.lift);
  };
}
