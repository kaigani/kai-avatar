# Kai Avatar

A 3D portrait of Kai in Three.js. Rotate the head, change the background and save a transparent PNG online or offline.

[**Open the 3D portrait**](https://kaigani.com/kai-avatar/) · [Download the viewer](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai.html) · [Full GLB](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai.glb) · [Head turn video](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-turn.mp4) · [Complete portrait pack](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-Avatar.zip)

<p align="center">
  <a href="Avatar/Views/Profile%20facing%20right.png"><img src="Avatar/Views/Profile%20facing%20right.png" width="32%" alt="Kai’s right-facing profile rendered in Three.js"></a>
  <a href="https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-turn.mp4"><picture><source media="(prefers-reduced-motion: reduce)" srcset="Avatar/Kai.png"><img src="source/preview/turn.webp" width="32%" alt="Kai turns from screen-left to screen-right, making brief eye contact and blinking"></picture></a>
  <a href="Avatar/Views/Three-quarter%20facing%20left.png"><img src="Avatar/Views/Three-quarter%20facing%20left.png" width="32%" alt="Kai at the left-facing three-quarter preset"></a>
</p>

The outer images are direct exports from the viewer. The center preview comes from the animated video. All three use the same sculpt.

## Explore the portrait

[Open the viewer on GitHub Pages](https://kaigani.com/kai-avatar/) in a WebGL 2 browser such as desktop Chrome. The 43 MB file includes the mesh, textures, shaders and Three.js, so the first load can take a moment. For offline use, download **Kai.html** or open `Avatar/Kai.html` from a clone.

- Drag to turn or tilt the head. Scroll, pinch or press **+** and **−** to zoom.
- Pick a preset, use the arrow keys or start the turntable. Left and right describe where the face points on screen. **Home** or a double-click resets the view.
- Switch between **Room**, **Studio** and **Transparent**. **Save PNG** exports the canvas without the controls, including the alpha channel in Transparent mode.

## Choose a file

| File | What it contains |
| --- | --- |
| [Portrait pack](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-Avatar.zip) | The complete `Avatar` folder, including the full model, viewer, seven PNGs and both videos. |
| [Kai.glb](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai.glb) | A 123 MB static glTF 2.0 bust in meters with 25 meshes, 3,501,722 triangles and two embedded color textures. |
| [Animated turn](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-turn.mp4) | A glance toward the camera, one blink and a turn through both profiles. |
| [Steady turn](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai-study.mp4) | The same sweep with the viewer’s resting expression, useful for inspecting the silhouette. |
| [Front](Avatar/Kai.png) · [Other angles](Avatar/Views) · [Cutout](Avatar/Kai%20cutout.png) | Six 960 × 1280 views and a transparent 1440 × 1920 portrait. |

Both MP4s are silent H.264 videos at 1440 × 1920 and 60 fps. Each runs for 5.2 seconds. The [release](https://github.com/kaigani/kai-avatar/releases/tag/v1.0.0) includes SHA-256 checksums for the downloads.

## How it works

The sculpt started from two photographs used as visual references. Python builds the head, eyes, mouth, ears, hair and clothing from curves and surface grids. [Synthetic material studies](source/materials/README.md) supply color and fine detail at fixed points on the mesh. The original photographs stay outside the repository and the build. Unseen areas, especially the back of the head, are estimates.

The viewer decodes a compressed copy of the mesh. As the head turns, the shoulders follow through a smaller angle. Three.js shades the skin, eyes and hair and applies depth of field. The standalone GLB has a fixed expression and no skeleton. Other viewers will light it differently. The [animation code](source/motion/README.md) adds the gaze, blink and facial movement at render time.

## Build and check

The viewer works immediately after cloning. To rebuild it, use Python 3.13 and Node.js 22 with npm. Run these commands in an activated Python virtual environment from the repository root.

```sh
python -m pip install -r source/requirements.txt
npm --prefix source ci
npm --prefix source run build
```

The build writes `source/cache/candidate.glb` and `source/cache/candidate.html` and leaves the shipped portrait intact. Install desktop Chrome to run `npm --prefix source test`. For the original uncompressed GLB, run `python source/release.py --fetch-model` or use the download above. It lives in the release because of its size.

[Setup and tests](source/README.md) · [Render a video](source/motion/README.md) · [Review method and results](source/REVIEW.md)
