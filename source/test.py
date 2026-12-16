"""Exercise the same self-contained WebGL app a recipient opens locally."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import cv2
import numpy as np
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--test',action='store_true',help='Run on the staging copy')
args=parser.parse_args()
folder=Path('cache') if args.test else Path('../Avatar')
slug='candidate' if args.test else 'Kai'
viewer=folder/(slug+'.html')
model=folder/(slug+'.glb')
out=Path('checks')
out.mkdir(exist_ok=True)
def digest(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()
def tofile(page,name):
 page.screenshot(path=out/(name+'.png'))
def image_bytes(page):
 return base64.b64decode(page.evaluate("document.querySelector('canvas').toDataURL().split(',')[1]"))
def settle(page):
 page.evaluate('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
def preset(page,label):
 button=page.get_by_role('button',name=label,exact=True)
 angle=float(button.get_attribute('data-angle'))
 button.click()
 page.wait_for_function('a=>Math.cos(studio.pivot.rotation.y-a*Math.PI/180)>.99999999',arg=angle)
 settle(page)
 assert button.get_attribute('aria-pressed')=='true'
def load(page):
 page.goto(viewer.resolve().as_uri())
 page.wait_for_function('window.ready===true && !document.querySelector("#loading")',timeout=90000)
 settle(page)
def fits(page):
 return page.evaluate("""()=>Array.from(document.querySelectorAll('button,select'))
 .every(b=>{const r=b.getBoundingClientRect();return !r.width||(r.left>=-.5&&r.right<=innerWidth+.5&&r.top>=0&&r.bottom<=innerHeight+.5)})""")

# The standalone viewer contains its own mesh. A Git checkout can test it
# without downloading the separate full-resolution model from the release.
report={'html':digest(viewer),'glb':digest(model) if args.test or model.exists() else None}
errors=[]
requests=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':1260,'height':860},accept_downloads=True)
 page.context.set_offline(True)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:errors.append(m.text[:800]) if m.type=='error' else None)
 page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
 load(page)
 assert fits(page)
 report['geometry']=page.evaluate("""()=>{
   let triangles=0,meshes=0;
   studio.pivot.traverse(o=>{if(o.isMesh){++meshes;triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;}});
   return {meshes,triangles}
 }""")
 assert report['geometry']['triangles']>1e6 and report['geometry']['meshes']>=15
 tofile(page,'desktop')
 for label in ['Profile facing right','Three-quarter facing left','Profile facing left','Three-quarter facing right','Back','Front']:
  preset(page,label)
  if label=='Profile facing right':tofile(page,'side')
 page.mouse.move(540,420)
 page.mouse.down()
 page.mouse.move(620,459,steps=4)
 page.mouse.up()
 page.wait_for_function('Math.abs(Math.sin(studio.pivot.rotation.y))>.35')
 start_fov=page.evaluate('studio.camera.fov')
 page.mouse.wheel(0,-251)
 page.wait_for_function('f=>studio.camera.fov<f',arg=start_fov)
 tofile(page,'zoom')
 page.click('#spin')
 initial=page.evaluate('studio.pivot.rotation.y')
 page.wait_for_function('a=>Math.abs(studio.pivot.rotation.y-a)>.06',arg=initial)
 page.click('#spin')
 page.keyboard.press('Home')
 page.wait_for_function('Math.cos(studio.pivot.rotation.y-Number(document.querySelector("[data-angle]").dataset.angle)*Math.PI/180)>.99999999')
 settle(page)
 page.keyboard.press('ArrowRight')
 settle(page)
 assert not page.evaluate('document.querySelector("nav [aria-pressed=true]")!==null')
 preset(page,'Front')
 samples=set()
 for mode,tag in [('0','room'),('1','studio'),('2','transparent')]:
  page.select_option('#background',mode)
  settle(page)
  expected=image_bytes(page)
  with page.expect_download() as ev:page.click('#photo')
  export=out/(tag+'.png')
  ev.value.save_as(export)
  data=export.read_bytes()
  if data!=expected:
   # Chrome can choose different lossless encoders for toBlob and
   # toDataURL. Compare all four decoded channels in that case.
   pix=lambda raw:cv2.imdecode(np.frombuffer(raw,'u1'),cv2.IMREAD_UNCHANGED)
   diff=cv2.absdiff(pix(expected),pix(data))
   print(tag,'values changed:',np.count_nonzero(diff),'maximum:',np.max(diff))
   assert not np.any(diff),tag+' export differs from canvas'
  samples.add(digest(export))
  im=cv2.imread(str(export),cv2.IMREAD_UNCHANGED)
  assert im.shape[:2]==(860,1260)
  if mode=='2':
   alpha=im[:,:,3]
   assert alpha[0,0]==0 and alpha[400,630]==255
   assert np.mean(alpha==0)>.42 and np.mean((alpha>0)&(alpha<255))>.0007
  else:
   assert im.shape[2]==3 or np.min(im[:,:,3])==255
 assert len(samples)==3
 report['png_exports']=['room','studio','transparent']
 page.select_option('#background','0')
 for width,height in [(390,844),(320,568),(375,667),(575,750),(576,750),(710,680),(711,680),(844,390)]:
  page.set_viewport_size({'width':width,'height':height})
  page.wait_for_function('w=>studio.renderer.domElement.width===w',arg=width)
  settle(page)
  assert fits(page),(width,height)
  tofile(page,'size-'+str(width))
  if width==390:
   preset(page,'Profile facing right')
   tofile(page,'mobile-profile')
   preset(page,'Front')
 b.close()
assert not errors,errors
assert not requests,requests
report['external_requests']=requests
report['errors']=errors
report['checks']=['load offline','geometry','presets','drag','wheel','turntable','keyboard','transparent alpha','export equality','control layout']
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
