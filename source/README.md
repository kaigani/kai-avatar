# Build and test Kai Avatar

[Project overview](../README.md) · [Material studies](materials/README.md) · [Video renderer](motion/README.md) · [Review record](REVIEW.md)

The viewer runs directly from `Avatar/Kai.html`. These tools are for editing the portrait, checking a build or rendering new frames. All commands below start at the repository root.

## Set up

The tested environment used 64-bit Python 3.13, Node.js 22, npm 10 and desktop Google Chrome on Windows. The mesh build uses native packages, including Embree through `embreex`. Chrome is needed for browser tests and image capture. The video renderer additionally requires FFmpeg with libx264 and ffprobe on the path.

Create a virtual environment and activate it in your shell.

```sh
python -m venv .venv
```

| Shell | Activation |
| --- | --- |
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Command Prompt | `.venv\Scripts\activate.bat` |
| bash or zsh | `source .venv/bin/activate` |

```sh
python -m pip install -r source/requirements.txt
npm --prefix source ci
```

## Publish the viewer

The [Pages workflow](../.github/workflows/pages.yml) copies `Avatar/Kai.html` to `index.html` at [kaigani.com/kai-avatar/](https://kaigani.com/kai-avatar/). It publishes only that file. Updating the viewer or the workflow on `main` redeploys the site. To republish the same build, run [Publish Kai Avatar to GitHub Pages](https://github.com/kaigani/kai-avatar/actions/workflows/pages.yml) on `main` in GitHub Actions.

## Check a download

```sh
python source/release.py
python source/release.py --fetch-model
```

Both commands use only the Python standard library. The first verifies the viewer, seven PNGs, both videos and the GLB if present. The second also installs the [original GLB](https://github.com/kaigani/kai-avatar/releases/download/v1.0.0/Kai.glb) in `Avatar`. It checks the download against the [release manifest](checks/delivery-sha256.json) and refuses to replace an existing file with a different hash. The [video reports](checks/videos.json) provide the MP4 hashes.

## Rebuild in a separate folder

```sh
npm --prefix source run build
python source/release.py --candidate
```

The first command generates the meshes, bakes textures and shadows, runs the Khronos glTF validator, and bundles a Meshopt-compressed copy into the offline HTML. The geometry and lighting calculations can take several minutes. The results are `source/cache/candidate.glb` and `source/cache/candidate.html`. The second command checks whether both files match the original release byte for byte. It is intended for unchanged source and dependencies.

For a quick viewer edit after a full build, run `node pack.mjs --test --rebundle` from inside `source`. This reuses the compressed mesh if the packer and input GLB match the cache. Run the full build again after editing geometry or material data. Calling `build.py` and `pack.mjs` directly without `--test` writes into `Avatar`.

## Exercise the viewer

```sh
npm --prefix source test
npm --prefix source run test:views
npm --prefix source run test:build
```

- `test` runs the download and review-rule unit tests, checks the recorded results, and drives the shipped viewer with Playwright in offline Chrome. It exercises rotation, zoom, presets, keyboard input, layout, the turntable and PNG export, including transparent edges.
- `test:views` clicks all six presets at 960 × 1280 and compares the canvas with the shipped stills. Each saved download must match its canvas. The pixel comparison allows fewer than 100 color channels to differ by at most one level. Other GPU drivers and Chrome versions can produce larger differences.
- `test:build` runs the viewer and preset checks on the rebuilt copy. It requires `npm --prefix source run build` first.

The release checks are intentionally strict. If you change the portrait, inspect the new images separately. Earlier review scores apply only to the original PNGs.

## Export frames

Run these commands from the repository root. The first captures the six presets from the released viewer. The second exports a transparent portrait from the rebuilt viewer.

```sh
cd source
python capture.py --out results/views start -36 36 -90 90 180
python capture.py --test --background transparent --size 1440x1920 --out results/cutout start
```

`start` selects the opening 2° pose. Numbers are yaw in degrees. For studio lighting without the room, use `--background studio`.

## Where to edit

| Files | Role |
| --- | --- |
| [sculpt.py](sculpt.py), [features.py](features.py), [groom.py](groom.py) | Head shape, eyelids, mouth, ears, clothing and hair strands |
| [material.py](material.py), [finish.py](finish.py) | Surface landmarks, color atlases, seams and ray-traced occlusion |
| [geometry.py](geometry.py), [build.py](build.py), [pack.mjs](pack.mjs) | glTF buffers, build sequence, validation, compression and bundling |
| [skin.js](skin.js), [stage.js](stage.js) | Materials, lighting, shoulder movement and camera effects |
| [template.html](template.html), [viewer.js](viewer.js) | Controls, accessibility, responsive layout and PNG download |
| [motion](motion/README.md) | Vertex deformation, motion curves, frame capture and video checks |

The HTML includes the license notices for Three.js and meshoptimizer. Preserve those notices when redistributing the viewer.
