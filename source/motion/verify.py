"""Validate the rendered MP4 against its recorded motion and the viewer stills."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AVATAR=ROOT/'Avatar'
CHECKS=HERE/'checks'
FILES={'turn':AVATAR/'Kai left to right.mp4',
       'study':AVATAR/'Views'/'Continuous turn.mp4'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(path, w, h):
    # Luma for temporal checks and for comparing framing, independent of
    # the motion metadata. Decode every frame, stopping on a codec error.
    cmd=['ffmpeg','-v','error','-xerror','-i',str(path),'-vf',
         f'scale={w}:{h}:flags=area:out_range=pc','-pix_fmt','gray','-f','rawvideo','pipe:1']
    return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,h,w)


def verify(label,publish):
    path=HERE/'cache'/f'{label}.mp4'
    record=json.loads((CHECKS/f'{label}.json').read_text())
    assert sha(path)==record['digest']
    hashes=json.loads((ROOT/'source'/'checks'/'delivery-sha256.json').read_text())
    assert record['settings']['model']==hashes['Kai.glb']
    assert all(sha(AVATAR/k)==v for k,v in hashes.items())
    report=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
        '-show_format','-show_frames','-show_entries','frame=pts_time','-of','json',str(path)]))
    assert len(report['streams'])==1
    s=report['streams'][0]
    assert s['codec_name']=='h264' and s['codec_type']=='video' and s['pix_fmt']=='yuv420p'
    assert [s['width'],s['height']]==record['settings']['size']
    assert s['color_space']==s['color_transfer']==s['color_primaries']=='bt709'
    assert s['color_range']=='tv'
    assert s['avg_frame_rate']==s['r_frame_rate']==str(record['fps'])+'/1'
    n=int(s['nb_frames'])
    pts=np.array([float(frame['pts_time']) for frame in report['frames']])
    assert len(pts)==n==len(record['frames'])
    assert np.allclose(pts,np.arange(n)/record['fps'],atol=1.e-6,rtol=0.)
    assert abs(float(s['duration'])-record['settings']['duration'])<1e-6
    raw=path.read_bytes()
    assert 0<raw.index(b'moov')<raw.index(b'mdat')
    frames=decode(path,360,480)
    assert len(frames)==n and np.min(frames.std((1,2)))>25
    # Compare motion in the face with the static background above it.
    change=np.abs(np.diff(frames.astype('i2'),axis=0))
    travel=change[:,92:375,42:318].mean((1,2))
    background=change[:,:55].mean((1,2))
    assert background.max()<1.25
    turns=np.array([item['yaw'] for item in record['frames']])
    assert abs(turns[0]+90)<.001 and abs(turns[-1]-90)<.001
    assert np.all(np.diff(turns)>=-1.e-6) and np.max(np.diff(turns))<2.
    active=np.diff(turns)>.09
    assert np.all(travel[active]>.09)
    # Correlate the actual decoded images with the five reference views.
    # The head has room to shift slightly for the nod and change of posture.
    ref_paths={-90:'Views/Profile facing left.png',
               -36:'Views/Three-quarter facing left.png',0:'Kai.png',
               36:'Views/Three-quarter facing right.png',90:'Views/Profile facing right.png'}
    w=360 if label=='study' else 375
    refs={a:decode(AVATAR/f,w,w*4//3)[0] for a,f in ref_paths.items()}
    alignment={}
    for angle,im in refs.items():
        nearest=int(np.argmin(np.abs(turns-angle)))
        if angle==90: nearest=n-1
        if angle==0: nearest=n//2
        def correlation(template):
            middle=template.shape[1]//2
            # Restrict the reference to the face. The room behind the
            # ears stays fixed when the animated avatar lifts its head.
            face=template[142:367,middle-83:middle+83]
            mat=cv2.matchTemplate(frames[nearest],face,cv2.TM_CCOEFF_NORMED)
            return float(np.max(mat))
        score=correlation(im)
        alignment[str(angle)]={'frame':nearest,'correlation':round(score,5)}
        if angle:
            reverse=correlation(refs[-angle])
            alignment[str(angle)]['opposite']=round(reverse,5)
            assert score>reverse+.25, (angle,score,reverse)
        assert score>.83,(angle,score)
    result=dict(file=FILES[label].relative_to(ROOT).as_posix(),sha256=record['digest'],
                model=record['settings']['model'],bytes=path.stat().st_size,
                fps=record['fps'],duration=float(s['duration']),frames=n,codec=s['codec_name'],
                size=record['settings']['size'],format=s['pix_fmt'],color=s['color_space'],
                streams=len(report['streams']),fastStart=True,originalFilesUnchanged=True,
                maxTimingErrorMs=round(float(np.max(np.abs(pts-np.arange(n)/record['fps'])))*1000,6),
                maxBackgroundDelta=round(float(background.max()),5),
                minTurnDelta=round(float(travel[active].min()),5),
                maxTurnDelta=round(float(travel.max()),5),views=alignment)
    if publish:
        target=FILES[label]
        if target.exists() and sha(target)!=record['digest']:
            raise FileExistsError('Archive the previous video first: '+str(target))
        if not target.exists():
            shutil.copyfile(path,target)
        assert sha(target)==record['digest']
        result['delivered']=True
    (CHECKS/f'{label}-verification.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('label',choices=list(FILES))
    p.add_argument('--publish',action='store_true')
    args=p.parse_args()
    verify(args.label,args.publish)
