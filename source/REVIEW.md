# Checking the portrait

The question behind the still-image review was narrow. Would a reviewer looking at a single frame choose **PHOTO** or **3D RENDER**? Every image in the test was a Three.js render.

Each assessment used a fresh GPT-6.3 Astra High context and one neutrally named 960 × 1280 PNG exported from the WebGL canvas in Room mode. The reviewer saw neither the reference photographs nor earlier judgments. It had to choose a label, give its confidence, describe the strongest visual evidence and give a counterargument.

## Four required views

The rule required **PHOTO at 80% confidence or higher on each of four angles from the same build**. The percentage is the reviewer’s confidence in its chosen label. There was no averaging.

| View | Earlier build | Final build |
| --- | --- | --- |
| [Left profile, −90°](../Avatar/Views/Profile%20facing%20left.png) | 3D RENDER 72% | PHOTO 92% |
| [Left three-quarter, −36°](../Avatar/Views/Three-quarter%20facing%20left.png) | 3D RENDER 72% | PHOTO 80% |
| [Right three-quarter, +36°](../Avatar/Views/Three-quarter%20facing%20right.png) | PHOTO 78% | PHOTO 80% |
| [Right profile, +90°](../Avatar/Views/Profile%20facing%20right.png) | 3D RENDER 78% | PHOTO 92% |

The [opening view at 2°](../Avatar/Kai.png) received PHOTO 82% in a separate assessment. The opening and rear views were outside the four-view rule. The videos were tested separately for timing, framing and direction.

Earlier frames showed regular rows of stubble, stiff ear folds and a sharp transition from jaw to neck. The revisions varied strand direction, changed the ear and neck geometry, and let the collar move independently of the jaw. Both three-quarter views reached the cutoff exactly. Reviewers still noticed glassy eyes and a smooth scalp.

These are individual judgments of photographic appearance. They do not establish resemblance to the subject, predict another reviewer’s answer or cover every pose and lighting setup.

## Recheck the evidence

The [assessment record](checks/assessments.json) contains the prompt, all 21 decisions across revisions, summarized observations and PNG hashes. Assessment numbers stand in for private session links. Only the final images ship with the project.

Run `python verify_review.py` from `source` after [setup](README.md). It checks the release files, label consistency, independent assessment identifiers, four-view rule and SHA-256 hashes of the five final assessed PNGs. It reads the recorded judgments without sending any images to a service.

The [GLB validation report](checks/validation.json) records zero errors and zero warnings. The single informational message concerns the fabric texture dimensions. The [video checks](checks/videos.json) include frame counts, timing error and alignment with five reference poses.
