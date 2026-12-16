# Render the left-to-right head turn

[Animated portrait](../../Avatar/Kai%20left%20to%20right.mp4) · [Steady turn](../../Avatar/Views/Continuous%20turn.mp4) · [Video checks](../checks/videos.json)

Both clips move from screen-left to screen-right at 60 fps. Each contains 312 frames over 5.2 seconds, encoded as silent 1440 × 1920 H.264 video in BT.709.

The animated version leads the head turn with the eyes, pauses briefly near the lens and blinks as the shoulders catch up. The steady version keeps the viewer’s original expression and pose calculation, with eased starts and stops.

## Reproduce a clip

Complete the [project setup](../README.md) and make sure desktop Chrome, FFmpeg with libx264 and ffprobe are available. Run these commands from the repository root in the activated environment.

```sh
python source/release.py --fetch-model
python source/motion/render.py --stills 0 1.45 2.47 2.70 3.48 5.18
```

The first command installs or verifies the uncompressed `Avatar/Kai.glb`. The second saves test frames in `source/motion/checks` at the specified times in seconds. The rig depends on the original vertex order. The model hash check protects against animating a reordered or compressed mesh.

```sh
python source/motion/render.py
python source/motion/verify.py turn
python source/motion/render.py --study --shutter .27 --taps 7
python source/motion/verify.py study
```

Working videos are written to `source/motion/cache/turn.mp4` and `source/motion/cache/study.mp4`. The verifier decodes every frame, checks timestamps and stream properties, and compares the direction of motion to five viewer poses. The optional `--publish` flag on the verifier copies a verified file into the local `Avatar` folder and refuses to overwrite a different video.

## Adjust the motion

- [movement.js](movement.js) controls gaze, head and shoulder angles, blink timing and facial expression.
- [rig.py](rig.py) calculates the lid, lash and tear-line offsets. [animate.js](animate.js) applies the deformations to the mesh.
- [film.js](film.js) averages nine poses per exposure for the animated turn and seven for the steady turn. [render.py](render.py) sends the rendered pixels to FFmpeg at fixed time steps.
- [verify.py](verify.py) compares decoded frames with the left profile, left three-quarter, front, right three-quarter and right profile. This tests movement and framing. The [still-image assessments](../REVIEW.md) apply only to the viewer PNGs.

The camera stays fixed while the head turns in three dimensions. The script loads the GLB and shaders for every render session. The extra facial motion lives in the scripts, so the GLB and offline viewer keep their original expression.
