# Material studies

These images are synthetic inputs for a single three-dimensional portrait. OpenAI image generation produced the studies from text descriptions, earlier synthetic studies or renders of the procedural sculpt. Two personal photographs guided the sculpt by eye. The photographs supplied no image pixels to the generator or the texture code.

The [material baker](../material.py) pairs landmarks on the sculpt with coordinates in these studies. It resamples and blends regions in surface space. The [mesh builder](../features.py) also samples material colors directly for the eyes, mouth, ears and neck. Once baked, a feature stays at the same point on the head as the viewer turns.

| Inputs | Role |
| --- | --- |
| `natural`, `daylight`, `window`, `sunroom` | Front of the face, skin color and local variation |
| `left`, `right`, `side-left`, `side-right`, `temple`, `profile`, `rear` | Sides of the head, cheeks, beard, temples and scalp |
| `hair-growth`, `short-stubble`, `whiskers` | Fine hair patterns beneath the individual 3D strands |
| `gaze`, `bite`, `inner-ear`, `neck-skin` | Detail on the eyes, teeth, ear folds and neck |
| `fabric` | Tiled jersey texture |
| `hall` | Empty room behind the model, generated from a text description |

The GLB embeds the 4096 × 2048 skin atlas and 1254 × 1254 fabric texture. [The scene](../stage.js) loads the hall separately. Studio and Transparent mode both omit the hall.

To inspect the final result, use the [viewer exports](../../Avatar/Views). The synthetic studies in this directory are intermediate materials and can differ from the finished portrait.
