import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {meshopt} from '@gltf-transform/functions';
import {MeshoptEncoder} from 'meshoptimizer';
import {readFileSync, writeFileSync, existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {build} from 'esbuild';
import validator from 'gltf-validator';
const candidate=process.argv.includes('--test');
const input=candidate?'cache/candidate.glb':'../Avatar/Kai.glb';
const output=candidate?'cache/candidate.html':'../Avatar/Kai.html';
async function compress(){
const report=await validator.validateBytes(new Uint8Array(readFileSync(input)),{maxIssues:300});
console.log('GLB errors',report.issues.numErrors,'warnings',report.issues.numWarnings);
if(report.issues.numErrors||report.issues.numWarnings) throw Error(JSON.stringify(report.issues.messages.filter(m=>m.severity<2).slice(0,3)));
writeFileSync('cache/validation.json',JSON.stringify(report,null,2));
await MeshoptEncoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder});
const model=await io.read(input);
// Only the two synthesized surface atlases are allowed in the model.
const textures=model.getRoot().listTextures();
if(textures.length!==2) throw Error('Expected just the dermis and jersey atlases');
for (const name of ['dermis','jersey']){
 const image=textures.find(t=>t.getName()===name)?.getImage();
 if(!image||!Buffer.from(image).equals(readFileSync('cache/'+name+'.jpg')))throw Error('Mismatched material '+name);
}
await model.transform(meshopt({encoder:MeshoptEncoder,quantizePosition:16,quantizeTexcoord:16,quantizeColor:11,level:'high'}));
return Buffer.from(await io.writeBinary(model));
}
const cache='cache/viewer.glb';
const stamp=cache+'.sha256';
const key=createHash('sha256').update(readFileSync(input)).update(readFileSync('pack.mjs')).digest('hex');
const reusable=candidate&&process.argv.includes('--rebundle')&&existsSync(cache)&&existsSync(stamp)&&readFileSync(stamp,'utf8')===key;
const data=reusable?readFileSync(cache):await compress();
if(!reusable){writeFileSync(cache,data);writeFileSync(stamp,key)}
console.log('viewer mesh',data.length);
const js=await build({entryPoints:['viewer.js'],bundle:true,write:false,minify:true,legalComments:'inline',loader:{'.png':'dataurl'}});
const html=readFileSync('template.html','utf8').replace('/*script*/',()=>js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')).replace('MODEL_DATA',data.toString('base64'));
const notices=['three/LICENSE','meshoptimizer/LICENSE.md'].map(f=>readFileSync('node_modules/'+f,'utf8')).join('\n');
writeFileSync(output,html.replace('</head>',()=> '<!--\n'+notices+'\n-->\n</head>'));
