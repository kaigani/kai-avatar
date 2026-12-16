"""Render the left-to-right turn directly from the reviewed GLB, offline."""
from contextlib import contextmanager
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import time

from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

from rig import build, CACHE, HERE, ROOT

CHECKS = HERE / 'checks'
FPS = 60


def prepare():
    build()
    CHECKS.mkdir(exist_ok=True)
    subprocess.run(['node','node_modules/esbuild/bin/esbuild','motion/film.js',
                    '--bundle','--loader:.png=dataurl','--minify',
                    '--outfile=motion/cache/film.js'],cwd=HERE.parent,check=True)
    (CACHE / 'index.html').write_text(
        '<!doctype html><meta charset="utf-8"><style>body{margin:0}canvas{display:block;'
        'width:100vw;height:100vh}</style><canvas></canvas><script src="film.js"></script>')


@contextmanager
def camera(width, study):
    height = 4*width//3
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=[
            '--enable-gpu','--enable-unsafe-swiftshader','--allow-file-access-from-files'])
        try:
            page=browser.new_page(viewport={'width':width,'height':height},offline=True,
                                  accept_downloads=True,device_scale_factor=1)
            errors=[]
            def error(msg):
                errors.append(str(msg)[:4800])
                print(errors[-1],flush=True)
            page.on('console', lambda msg: error(msg.text) if msg.type=='error' else None)
            page.on('pageerror',error)
            page.on('request',lambda req:error(req.url) if req.url.startswith(('http:','https:')) else None)
            page.goto((CACHE/'index.html').as_uri()+('?study' if study else ''))
            page.wait_for_function('window.cameraRoll || window.filmError',timeout=90000)
            if errors or page.evaluate('Boolean(window.filmError)'):
                raise RuntimeError(errors)
            settings=page.evaluate('cameraRoll.settings')
            assert settings['size']==[width,height]
            print(json.dumps(settings),flush=True)
            yield page,settings,errors
            if errors:
                raise RuntimeError(errors)
        finally:
            browser.close()


def preview(page,settings,times,taps,shutter):
    prefix='study' if settings['study'] else 'turn'
    for t in times:
        state,data=page.evaluate("""params=>{
          const state=cameraRoll.render(params);
          return [state,studio.renderer.domElement.toDataURL('image/png').split(',')[1]];
        }""",dict(t=t,taps=taps,seconds=shutter/FPS))
        out=CHECKS/f'{prefix}-{round(1000*t):04d}.png'
        out.write_bytes(base64.b64decode(data))
        print(out.name,'yaw',round(state['yaw'],3),'gaze',round(state['gazeX'],2),
              'blink',round(state['blink'],3),flush=True)


def video(page,settings,errors,taps,shutter):
    label='study' if settings['study'] else 'turn'
    w,h=settings['size']
    total=round(settings['duration']*FPS)
    movie=CACHE/f'{label}.mp4'
    title='Kai | Left to right' + (' | Continuous turn' if settings['study'] else '')
    # Browser pixels are full-range RGB, bottom row first. Convert to
    # standard limited-range HD YUV and tag it identically in codec/container.
    vf=('vflip,scale=in_range=pc:out_range=tv:out_color_matrix=bt709:'
        'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,'
        'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    cmd=['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','rawvideo',
         '-pixel_format','rgba','-video_size',f'{w}x{h}','-framerate',str(FPS),
         '-i','pipe:0','-an','-vf',vf,'-c:v','libx264','-preset','slow','-crf','14',
         '-profile:v','high','-g',str(FPS),'-bf','3','-threads','10',
         '-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
         '-color_trc','bt709','-movflags','+faststart','-metadata','title='+title,
         '-metadata','comment=Rendered in Three.js from the Kai avatar',
         '-video_track_timescale','60000',str(movie)]
    track=[]
    start=time.perf_counter()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        try:
            previous=0
            for i in range(total):
                t=i/FPS
                args=dict(t=t,seconds=shutter/FPS,taps=taps)
                # Chrome limits bursts of file events. Throttle the
                # readback, and recover the *same* framebuffer over the
                # Playwright pipe if a file event is dropped.
                remaining=.114-(time.perf_counter()-previous)
                if remaining>0:
                    page.wait_for_timeout(remaining*1000)
                previous=time.perf_counter()
                try:
                    with page.expect_download(timeout=3500) as slot:
                        state=page.evaluate('params=>cameraRoll.save(params)',args)
                    download=slot.value
                    pixels=download.path().read_bytes()
                    download.delete()
                except BrowserTimeout:
                    print('Reading RGBA directly for frame',i,flush=True)
                    pixels=base64.b64decode(page.evaluate("""()=>{
                      const gl=studio.renderer.getContext();
                      const data=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);
                      gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,data);
                      return data.toBase64();
                    }"""))
                if errors or len(pixels)!=w*h*4:
                    raise RuntimeError((errors,len(pixels)))
                proc.stdin.write(pixels)
                track.append(dict(frame=i,time=t,**state))
                if i%30==0 or i+1==total:
                    print(f'{label} {i+1}/{total}   {state["yaw"]:+.2f} deg   '
                          f'{time.perf_counter()-start:.1f}s',flush=True)
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Encoding failed')
    assert all(b['yaw']>=a['yaw']-1.e-6 for a,b in zip(track,track[1:]))
    assert track[0]['yaw']<=-89.99 and track[-1]['yaw']>=89.99
    renderFiles=[*HERE.glob('*.js'),*HERE.glob('*.py'), HERE.parent/'skin.js',HERE.parent/'stage.js',
                 HERE.parent/'materials'/'hall.png']
    source={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in renderFiles}
    record=dict(settings=settings,fps=FPS,exposure=shutter/FPS,taps=taps,
                digest=hashlib.sha256(movie.read_bytes()).hexdigest(),source=source,
                chrome=page.context.browser.version,ffmpeg=cmd,frames=track)
    (CHECKS/f'{label}.json').write_text(json.dumps(record,indent=2))
    print(movie,movie.stat().st_size,record['digest'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study',action='store_true')
    p.add_argument('--width',type=int,default=1440)
    p.add_argument('--taps',type=int,default=9)
    p.add_argument('--shutter',type=float,default=.4)
    p.add_argument('--stills',type=float,nargs='+')
    a=p.parse_args()
    assert a.width%6==0 and a.taps>0 and 0<=a.shutter<=1
    prepare()
    with camera(a.width,a.study) as (page,settings,errors):
        if a.stills:
            preview(page,settings,a.stills,a.taps,a.shutter)
        else:
            video(page,settings,errors,a.taps,a.shutter)
