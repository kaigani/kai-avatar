"""Check that the actual controls reproduce the reviewed canvas exports."""
import argparse, base64, hashlib, json
import cv2
import numpy as np
from pathlib import Path
from playwright.sync_api import sync_playwright

views={'start':'Kai.png','-36':'Views/Three-quarter facing left.png',
       '36':'Views/Three-quarter facing right.png','-90':'Views/Profile facing left.png',
       '90':'Views/Profile facing right.png','180':'Views/Back.png'}

def check(html,review,delivery=None):
    hash_bytes=lambda data:hashlib.sha256(data).hexdigest()
    report={'viewer':hash_bytes(html.read_bytes()),'views':{}}
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
        ctx=browser.new_context(viewport={'width':960,'height':1280},offline=True,
                                reduced_motion='reduce',accept_downloads=True)
        page=ctx.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text[:1400]) if m.type=='error' else None)
        page.goto(html.resolve().as_uri())
        page.wait_for_function('window.ready && !document.querySelector("#loading")',timeout=90000)
        for angle,name in views.items():
            preset='2' if angle=='start' else angle
            button=page.locator('[data-angle="'+preset+'"]')
            button.click()
            page.wait_for_function('d=> Math.cos(studio.pivot.rotation.y-d*Math.PI/180)>0.999999999',arg=float(preset))
            page.evaluate('()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f(1))))')
            assert button.get_attribute('aria-pressed')=='true'
            canvas=base64.b64decode(page.evaluate("document.querySelector('canvas').toDataURL().split(',')[1]"))
            reference_path=review/('view'+angle+'.png') if review else Path('../Avatar')/name
            reference=reference_path.read_bytes()
            decode=lambda data:cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED)
            delta=cv2.absdiff(decode(reference),decode(canvas))
            changed=int(np.count_nonzero(delta))
            # Some WebGL drivers round individual channels a step apart on
            # repeated render passes. Keep and report the exact difference.
            assert delta.max()<=1 and changed<100, (name,'preset does not reproduce review',changed,delta.max())
            if delivery:
                assert reference==(delivery/name).read_bytes(), (name,'incorrect delivery')
            with page.expect_download() as info:
                page.locator('#photo').click()
            assert Path(info.value.path()).read_bytes()==canvas, (name,'download mismatch')
            report['views'][name]={'sha256':hash_bytes(reference),'canvas_sha256':hash_bytes(canvas),
                                   'changed_channels':changed,'max_error':int(delta.max()),
                                   'button':button.get_attribute('aria-label') or button.inner_text(),
                                   'angle':int(preset),'filename':info.value.suggested_filename}
            print(name,report['views'][name]['sha256'])
        assert len({v['filename'] for v in report['views'].values()})==len(views)
        browser.close()
    assert not errors,errors
    report['verified']=['control','canvas','download','review' if review else 'delivery']+(['delivery'] if delivery else [])
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('review',type=Path,nargs='?',help='Optional directory of archived view<angle>.png files')
    p.add_argument('--test',action='store_true')
    args=p.parse_args()
    html=Path('cache/candidate.html' if args.test else '../Avatar/Kai.html')
    report=check(html,args.review,Path('../Avatar') if args.review and not args.test else None)
    dest=Path('cache' if args.test else 'checks')/'views.json'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
