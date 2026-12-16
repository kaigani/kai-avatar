import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import {pose,furnish,key,gain,shoulderAngle} from './skin.js';
import roomUrl from './materials/hall.png';

const canvas=document.querySelector('canvas');
const scene=new T.Scene();
const renderer=new T.WebGLRenderer({canvas,antialias:false,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
const camera=new T.PerspectiveCamera(40,1,.194,1.62);
const pivot=new T.Group();scene.add(pivot);
const film=new T.WebGLRenderTarget(1,1,{samples:4,depthTexture:new T.DepthTexture(1,1,T.UnsignedIntType)});
const post=new T.Scene(),flat=new T.OrthographicCamera(-1,1,1,-1,0,1);
const u={
 plate:{value:null},frame:{value:film.texture},depth:{value:film.depthTexture},
 resolution:{value:new T.Vector2()},backgroundMode:{value:0},
 focus:{value:.58},aperture:{value:.85},grain:{value:.795},bias:{value:0},
 crop:{value:.809}
};
const lens=new T.ShaderMaterial({
 depthTest:false,depthWrite:false,uniforms:u,
 vertexShader:`varying vec2 xy;
 void main(){xy=uv;gl_Position=vec4(position.xy,0.,1.);}`,
 fragmentShader:`
 varying vec2 xy;
 uniform sampler2D frame,plate,depth;
 uniform vec2 resolution;
 uniform float backgroundMode,focus,aperture,grain,bias,crop;
 float rand(vec2 p){
  vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));
  p3+=dot(p3,p3.yzx+33.33);
  return fract((p3.x+p3.y)*p3.z);
 }
 void main(){
  vec2 texel=1./resolution;
  vec2 q=xy-.5;
  float aspect=resolution.x/resolution.y;
  vec2 fit=vec2(min(1.,aspect/.75),min(1.,.75/aspect));
  vec2 uv=(mat2(.9994,-.032,.032,.9994)*(q*vec2(aspect,1.)))*fit*crop/vec2(aspect,1.)+vec2(.498+bias,.577-.148*fit.y);
  // Integrate the distant room over a small disc on the lens. Different
  // parts of the ceiling and the far wall fall at different distances.
  float lensRadius=.0019+.0017*(1.-smoothstep(.38,.82,uv.y));
  vec2 ring=vec2(1.,0.);
  vec3 bg=texture2D(plate,uv).rgb;
  bg*=bg;
  for(int j=1;j<13;j++){
   ring=mat2(.737369,.67549,-.67549,.737369)*ring;
   vec2 duv=vec2(1.333,1.)*ring*lensRadius*sqrt(float(j)*.1);
   vec3 b=texture2D(plate,uv+duv).rgb;
   bg+=b*b;
  }
  bg=sqrt(bg/13.)*vec3(.933,.973,1.065);
  float openWindow=pow(dot(bg,vec3(.256,.594,.15)),6.);
  bg*=1.+openWindow*.27;
  bg=mix(bg,vec3(.92,.953,1.),.021+.077*smoothstep(.26,.73,uv.x)*(1.-smoothstep(.56,.76,uv.y)));
  if(backgroundMode==1.)bg=mix(vec3(.335,.35,.372),vec3(.685,.674,.65),clamp(.72-q.x*.62+q.y*.47,0.,1.));
  float d=texture2D(depth,xy).x;
  float z=.194*1.62/(1.62-d*1.426);
  float scale=min(1.58,resolution.y/1170.);
  float coc=aperture*min(2.35,abs(z-focus)*16.7)*scale;
  if(d>.999)coc=.99*scale;
  // Finite sensor sites integrate a peaked optical response with a soft
  // shoulder. Evaluate the response over premultiplied coverage, so a
  // silhouette collects the same light as detail within the face.
  float radius=sqrt(.73+.54*scale*scale+coc*coc);
  vec4 original=texture2D(frame,xy);
  vec4 sum=original*2.;
  vec2 rot=vec2(0.,1.);
  for(int i=0;i<10;i++){
   rot=mat2(-.737369,.67549,-.67549,-.737369)*rot;
   vec2 offset=rot*texel*radius*sqrt((float(i)+.5)*.1);
   sum+=texture2D(frame,xy+offset);
  }
  sum/=12.;
  vec4 spread=vec4(0.);
  for(int j=0;j<8;j++){
   rot=mat2(.707107,.707107,-.707107,.707107)*rot;
   spread+=texture2D(frame,xy+rot*texel*(1.68*radius+.61));
  }
  float fringe=.073+.061*dot(q,q);
  sum=mix(sum,spread*.125,fringe);
  float alpha=sum.a;
  vec3 fg=sum.rgb;
  vec3 col=backgroundMode==2.?fg/max(.0001,alpha):fg+bg*(1.-alpha);
  // Lens shading in the corners, then a small, fixed sensor noise pattern.
  col*=1.-.31*pow(dot(q,q),1.46);
  col=mix(vec3(dot(col,vec3(.229,.645,.126))),col,.947);
  col=clamp((col-.048)*1.081+.026,.0,1.);
  vec2 fc=gl_FragCoord.xy;
  float n=(rand(fc)+rand(fc+12.37)+rand(fc-19.84)-1.5);
  vec3 chroma=vec3(rand(fc+.561),rand(fc-8.76),rand(fc-52.6))-.5;
  float strength=clamp(.74+1.38*col.g*(1.-col.g),.0,1.);
  col+=grain*(n*.013+.008*chroma)*strength;
  float a=backgroundMode==2.?alpha:1.;
  gl_FragColor=vec4(clamp(col,.0,1.)*a,a);
 }`
});
post.add(new T.Mesh(new T.PlaneGeometry(2,2),lens));
let last=[0,0,1,0];
function draw(yaw=0,pitch=0,zoom=1,offset=0){
 last=[yaw,pitch,zoom,offset];
 const w=canvas.clientWidth,h=canvas.clientHeight,r=w/h;
 // Use more of the sensor in the portrait orientation. Maintain breathing
 // space around both profiles when the viewport is very narrow.
 const size=.213*Math.max(1,.648/r)/zoom;
 const distance=.795;
 camera.position.set(0,.012,distance);
 camera.aspect=r;camera.fov=2*Math.atan(size/distance)*180/Math.PI;
 camera.updateProjectionMatrix();
 shoulderAngle.value=-1.132*Math.sin(yaw);
 pivot.rotation.set(pitch+.044,yaw,.014-.006*Math.sin(yaw),'ZXY');
 pivot.position.set(-.003*Math.cos(yaw)-.011*Math.sin(yaw),-.009+offset,0);
 pivot.updateMatrixWorld();
 pose.setFromMatrix4(pivot.matrixWorld);
 const eyePoint=new T.Vector3(-.032*Math.sign(Math.sin(yaw)),.034,.072).applyMatrix4(pivot.matrixWorld);
 u.focus.value=distance-Math.max(.048,eyePoint.z);
 u.bias.value=.009;
 renderer.setRenderTarget(film);renderer.clear();renderer.render(scene,camera);
 renderer.setRenderTarget(null);renderer.render(post,flat);
}
function resize(){
 const w=canvas.clientWidth,h=canvas.clientHeight;
 const ratio=Math.min(devicePixelRatio,2,Math.sqrt(5e6/(w*h)));
 renderer.setPixelRatio(ratio);
 renderer.setSize(w,h,false);
 renderer.getDrawingBufferSize(u.resolution.value);
 // Integrate subpixel hair coverage at a higher linear resolution, within
 // the same memory ceiling as a high-DPI screen. The exported film still
 // has exactly the requested dimensions and the native camera framing.
 const target=u.resolution.value;
 const aa=Math.min(1.65,Math.sqrt(4.65e6/(target.x*target.y)));
 film.setSize(Math.round(target.x*aa),Math.round(target.y*aa));
 u.depth.value=film.depthTexture;
}
function backdrop(n){
 u.backgroundMode.value=n;draw(...last);
}
async function load(buffer){
 const [model,plate]=await Promise.all([
  new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer,''),
  new T.TextureLoader().loadAsync(roomUrl)]);
 u.plate.value=plate;
 model.scene.updateMatrixWorld(true);
 model.scene.traverse(o=>{if(o.isMesh)furnish(o)});
 pivot.add(model.scene);
 resize();draw();
 window.ready=true;
}
window.studio={draw,resize,load,renderer,scene,pivot,backdrop,film,camera,u,key,gain};
