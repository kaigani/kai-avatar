"""Save exact WebGL canvas frames from the packaged viewer with networking off."""
import base64
from pathlib import Path
import argparse
import hashlib
from playwright.sync_api import sync_playwright

def capture(file,angles,size,out,background='room'):
 data=Path(file).resolve()
 print('HTML',hashlib.sha256(data.read_bytes()).hexdigest())
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
  w,h=map(int,size.split('x'))
  ctx=b.new_context(viewport={'width':w,'height':h},offline=True)
  page=ctx.new_page()
  errors=[]
  page.on('console',lambda m:errors.append(m.text[:2400]) if m.type=='error' else None)
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(data.as_uri())
  page.wait_for_function('window.ready===true',timeout=60000)
  Path(out).mkdir(parents=True,exist_ok=True)
  if background!='room':
   page.select_option('#background',{'studio':'1','transparent':'2'}[background])
  start=page.evaluate("Number(document.querySelector('[data-angle]').dataset.angle)")
  for angle in angles:
   payload=page.evaluate("""([angle,start])=>{
    const {renderer,draw,pivot}=studio;
    if(angle!=='start'||Math.abs(pivot.rotation.y-start*Math.PI/180)>1e-8)
     draw((angle==='start'?start:Number(angle))*Math.PI/180,0,1,0);
    return renderer.domElement.toDataURL('image/png').split(',')[1];
   }""",[angle,start])
   path=Path(out,'view'+angle+'.png')
   frame=base64.b64decode(payload)
   path.write_bytes(frame)
   print(path,hashlib.sha256(frame).hexdigest())
  b.close()
  assert not errors,errors

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('angles',nargs='*',default=['start','36','90'])
 p.add_argument('--size',default='960x1280')
 p.add_argument('--background',choices=['room','studio','transparent'],default='room')
 p.add_argument('--out',default='results')
 p.add_argument('--test',action='store_true')
 args=p.parse_args()
 capture('cache/candidate.html' if args.test else '../Avatar/Kai.html',args.angles,args.size,args.out,args.background)
