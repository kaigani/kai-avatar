from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,subprocess
testing='--test' in sys.argv
model='candidate.glb' if testing else '../../Avatar/Kai.glb'
Path('cache').mkdir(exist_ok=True)
Path('checks/raw').mkdir(parents=True,exist_ok=True)
subprocess.run(['node','node_modules/esbuild/bin/esbuild','stage.js','--bundle','--loader:.png=dataurl','--minify','--outfile=cache/stage.min.js'],check=True)
args=[a for a in sys.argv[1:] if a!='--test'] or ['0','36','90']
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader','--allow-file-access-from-files'])
 page=b.new_page(viewport={'width':840,'height':1100})
 page.on('console',lambda m:print(m.text[:2400]))
 page.on('pageerror',lambda m:print(m))
 page.context.set_offline(True)
 Path('cache/test.html').write_text('''<style>*{margin:0}canvas{width:100%;height:100%;background:#888}</style><canvas></canvas><script src="stage.min.js"></script><script>fetch('MODEL').then(r=>r.arrayBuffer()).then(studio.load)</script>'''.replace('MODEL',model))
 page.goto(Path('cache/test.html').resolve().as_uri())
 page.wait_for_function('window.ready===true')
 for deg in args:
  page.evaluate('''d=>{studio.draw(d*Math.PI/180,0,1.,0);}''',float(deg))
  page.screenshot(path='checks/raw/view'+deg+'.png')
 b.close()
