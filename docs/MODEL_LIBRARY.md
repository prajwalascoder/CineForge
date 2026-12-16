# Reusable models and reference measurements

These tools produce illustrative studies under the [production quality standard](../PRODUCTION_QUALITY_STANDARD.md). The library, references and job queue live in the same local Studio data directory. Use the [normal installation](../README.md#run-the-studio) and one server per data directory.

## Measure a reference

1. Open **Assets → Model references**. Import one to twelve authorized views of one subject. Record the source, licence and commercial rights for each group of files. Import trusted 3D models through the usual **Assets → Import** control first.
2. Choose **Photograph**, **Diagram**, **Map**, **Floor plan** or **Technical drawing** for a JPEG, PNG or WebP file. Choose the orientation. Click the two endpoints of a known distance in the picture and enter the corresponding length in metres. The numeric pixel span can also be corrected directly.
3. Choose **Analyse and save**. Review the evidence and warnings. A front view measures width and height, a side view measures depth and height, and a top view measures width and depth. A perspective view cannot supply reliable world dimensions. For example, use a calibrated elevation and a matching floor plan to estimate three extents.
4. Supply any missing dimensions or override incorrect values in **Manual corrections**. Save again to retain a separate study. A corrected value records the editor's judgement. It carries no independent historical or scientific certification.
5. Under **Generate**, open a planned object's controls, choose **Link reference** and **Regenerate world**. Check the new dimensions and tint. Linking a reference only to the overall world records context. Use **Surface** to set the material explicitly.

The image analyser estimates a silhouette using transparency or contrast with the border, on an image reduced to at most 768 pixels per side. It scales the measured envelope back to the oriented source resolution. It uses the median of compatible estimates. A spread above 10% leaves that axis unresolved until corrected. All three extents must be available to apply the measurements as a group. The planner rounds to centimetres and enforces the recipe's size limits.

The visible colour of the first usable photo supplies an approximate tint. The analyser suggests a shape class from the aspect ratio and a possible material from colour. Check for shadows, reflections, labels, map margins, clipping, scale changes and background clutter. An imported mesh supplies measured bounds in its source units, which require verification. No photogrammetry, perspective rectification, OCR, AI reconstruction, contour-to-solid modelling or surveyed terrain import is available. The generator supplies the shape and hidden surfaces.

## Create and review a reusable model

1. Enter **A timber bench** in **Generate → New prompt**. Generate the storyboard, inspect the world plan and open the bench. Adjust size, position, yaw, surface or colour, then regenerate after changes. A new project retains the old project's saved instructions.
2. Choose **Build reusable model** for a supported procedural object. A bench, bridge, arcade, tower, room suite or DNA double helix can be baked as a static model. Use full detail for a reviewable version. Follow progress under **Renders**. Cancel or retry from the queue. Retry can resume from a completed mesh checkpoint after the file hash is verified.
3. Open **Assets → Generated models**. Inspect the Cycles preview and generation record. Check measured dimensions, open edges, UV repairs and source rights. Inspect the model at the intended framing and verify the resulting scene before making any approval decision.
4. If appropriate, select a review tier, record attribution and redistribution terms, check **Approve at the selected detail tier** and save the review. Unknown or restricted commercial rights and proxy geometry prevent approval. Approving a generated study makes it eligible for illustrative reuse. Photorealistic delivery still requires suitable replacement geometry.
5. Replan with the same settings. Automatic reuse checks the generator, recipe version, validated parameters including seed and detail, tint, reference IDs, file integrity, inspection evidence, rights and approval. **Model source** selects an approved replacement explicitly. Check its original materials, dimensions and placement. Imported models can carry different coordinate origins.

## Storage and failure recovery

The existing API accepts local uploads, records measurements at `POST /api/references/analyse`, lists them at `GET /api/references` and queues a snapshot at `POST /api/models/build`. The existing render worker serializes model jobs with video jobs and supplies the same progress events, cancellation and retry endpoints. The queue persists validated data. No natural-language text, downloaded script or generated Python is executed.

The worker selects a registered structure and runs the trusted Blender stage in background mode with auto-execution disabled. The geometry step allows 120 seconds and the independent reimport and thumbnail step allows 150 seconds. The static bake caps output at 4,000 mesh objects and 500,000 faces. It evaluates modifiers, applies transforms, checks topology and allows one corrective pass for flat faces, inconsistent adjacent normals or collapsed UVs. It rechecks geometry, dimensions, material assignments and UVs after saving. A centre-crop exposure check can reject blank or clipped previews. Passing these checks cannot establish correct physical behaviour, texel density, visual quality or rights.

Each distinct recipe result gets a content-derived library ID and a version number within that generator family. The previous version remains available. The library retains the static Blender mesh, thumbnail, source hashes and generation metadata. The original parametric project remains the editable source for a new version. A changed recipe needs a new recipe version. Reference analyses are separate, hash-checked records under `library/references`. Back up the complete Studio data directory to preserve the library, measurements, projects and job history together. A video or model alone does not contain the working reference library.

## Local preview measurements

These are single runs on the Intel MacBook Pro with 16 GiB RAM and Blender 4.5.17 LTS, under concurrent CPU load. Each used the default dimensions, seed 42, full component geometry and a 480 × 270 denoised, eight-sample CPU Cycles thumbnail. Seconds include local construction, reimport, thumbnail rendering and inspection. They exclude queue time and final publication. Each mesh passed the checks after one UV repair and had zero measured open edges.

| Study | Recipe version | Dimensions in metres | Faces | Seconds |
| --- | ---: | --- | ---: | ---: |
| Tower | 1 | 14 × 11 × 34 | 2,472 | 20.536 |
| Bridge | 2 | 24 × 6.5 × 5.2 | 2,414 | 15.137 |
| Arcade | 2 | 15.5 × 5 × 6.7 | 31,896 | 24.457 |
| DNA double helix | 1 | 2.2 × 2.2 × 6.7 | 13,516 | 19.892 |
| Bench | 1 | 1.65 × 0.6 × 0.88 | 1,688 | 17.217 |
| Room suite | 1 | 10 × 12 × 3.6 | 9,842 | 7.214 |

The first thumbnails showed pronounced grain and a visible plinth horizon behind tall objects. The reviewed pass used a larger floor and denoising. The arcade and bridge gained support geometry. Surface repetition, simplified edges and idealized materials remain visible. The helix is enlarged and has no verified molecular sequence. All six outputs remain unapproved studies.
