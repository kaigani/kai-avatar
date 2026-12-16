import * as T from 'three';
import '../stage.js';
import {animate} from './animate.js';
import {performanceAt, studyAt, duration} from './movement.js';

// Integrate a short shutter interval in linear light. Every subframe
// re-evaluates the articulated 3D model, occlusion, lighting and camera.
function shutter(renderer) {
  const size = renderer.getDrawingBufferSize(new T.Vector2());
  const frame = new T.FramebufferTexture(size.x,size.y);
  const exposure = new T.WebGLRenderTarget(size.x,size.y,{
    type:T.HalfFloatType, depthBuffer:false,
    minFilter:T.NearestFilter, magFilter:T.NearestFilter
  });
  const cam = new T.OrthographicCamera(-1,1,1,-1,0,1);
  const plane = new T.PlaneGeometry(2,2);
  const pass = (texture, additive) => {
    const scene = new T.Scene();
    const mat = new T.ShaderMaterial({
      depthTest:false, depthWrite:false, transparent:additive,
      blending:additive?T.AdditiveBlending:T.NoBlending,
      uniforms:{image:{value:texture},weight:{value:1}},
      vertexShader:`varying vec2 coord;
        void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}`,
      fragmentShader:`varying vec2 coord;
        uniform sampler2D image;
        uniform float weight;
        void main(){
          vec3 c=texture2D(image,coord).rgb;
          ${additive ? `c=mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));` : `c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c));`}
          gl_FragColor=vec4(weight*c,1.);
        }`
    });
    scene.add(new T.Mesh(plane,mat));
    return weight=>{ mat.uniforms.weight.value=weight; renderer.render(scene,cam); };
  };
  const add = pass(frame,true), finish = pass(exposure.texture,false);
  return (count, draw)=>{
    if(count===1){draw(0);return;}
    renderer.setRenderTarget(exposure);
    renderer.clear();
    renderer.setRenderTarget(null);
    for(let j=0;j<count;++j){
      draw((j+.5)/count-.5);
      renderer.copyFramebufferToTexture(frame);
      renderer.setRenderTarget(exposure);
      renderer.autoClear=false;
      add(1/count);
      renderer.autoClear=true;
      renderer.setRenderTarget(null);
    }
    finish(1);
  };
}

async function load(){
  const study = location.search.includes('study');
  const {renderer} = studio;
  const gl=renderer.getContext();
  const get = async uri=>{
    const file=await fetch(uri);
    if(!file.ok)throw Error(uri+' '+file.status);
    return file;
  };
  const [glb,layout,data] = await Promise.all([
    get('../../../Avatar/Kai.glb').then(r=>r.arrayBuffer()),
    get('rig.json').then(r=>r.json()),
    get('rig.bin').then(r=>r.arrayBuffer())
  ]);
  await studio.load(glb);
  const sum=shutter(renderer), at=study?studyAt:performanceAt;
  const draw=study?p=>studio.draw(p.yaw*Math.PI/180,0,1,0):animate(studio,layout,data);
  const pixels=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);
  const info=gl.getExtension('WEBGL_debug_renderer_info');
  const render=({t,seconds=0,taps=1,overrides={}})=>{
    sum(taps,z=>draw({...at(t+seconds*z),...overrides}));
    if(gl.isContextLost())throw new Error('WebGL context was lost');
    return {...at(t),...overrides};
  };
  const save=params=>{
    const state=render(params);
    gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    if(gl.getError()!==gl.NO_ERROR)throw new Error('WebGL readback failed');
    const url=URL.createObjectURL(new Blob([pixels],{type:'application/octet-stream'}));
    const a=document.createElement('a');
    a.download='frame.rgba';
    a.href=url;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1200);
    return state;
  };
  render({t:0});
  window.cameraRoll={
    render,save,at,
    settings:{
      duration,study,model:layout.model,renderer:info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):'WebGL2',
      size:[gl.drawingBufferWidth,gl.drawingBufferHeight],
      film:[studio.film.width,studio.film.height],
      samples:studio.film.samples
    }
  };
}
load().catch(e=>{console.error(e.stack);window.filmError=e.stack;});
