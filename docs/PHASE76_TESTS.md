# Phase 7.6 execution record

15 December 2026. **Visual acceptance pending. Phase 7.6 remains open.** These are engineering previews. The Wyngx reference footage was unavailable for a direct match in this checkout. No human approval was entered. The [investigation](PHASE76.md) describes the rejected work and the [gate report](PHASE76_GATES.md) describes production restrictions.

## Machine and interpretation

The local probe reported macOS 26.5.1 x86_64, 12 logical CPUs, 16 GB RAM and no available Cycles GPU. Blender 4.5.17 LTS ran headlessly with automatic script execution disabled. FFmpeg 9.1 handled the encodes. The Python environment used 3.12. The application and verification libraries were kept separate.

Times are measured in seconds. The last invocation includes setup, cache hits and encoding where the normal pipeline is used. The 1080p detail uses the successful Blender process time. Peak resident memory is the largest recorded Blender process for each study, in MiB. Several jobs overlapped. Selected jobs paused for about 95 seconds during browser testing. These measurements cannot be used to extrapolate production cost. Interrupted refinements and discarded revisions are excluded from the last invocation. The saved run logs preserve interruptions under the same cache key.

| Study | Pixels and samples per pixel | Frames | Reused | Elapsed s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| A · six inspection angles | 1280 × 720, 8 | 6 | 0 | 185.13 | 1124.48 |
| A · loaded grip at frame 90 | 1920 × 1080, 32 | 1 | 0 | 209.78 | 1908.46 |
| B · fixed walk, stop and turn | 640 × 360, 3 | 120 | 55 | 306.98 | 548.24 |
| C · crouch, grasp, lift and carry | 640 × 360, 3 | 120 | 20 | 896.39 | 550.37 |
| F · flooded passage | 640 × 360, 3 | 120 | 0 | 2134.49 | 812.12 |

D and E used 960 × 540 stills. Building and saving the revised scene took 17.99 s. The four lit views took 22.26, 37.03, 29.80 and 35.24 s. The [environment report](PHASE76_ENVIRONMENT.md) gives neutral, earlier and later camera measurements. The [recorded walk](PHASE76_RIGS.md#recorded-walking-study) adds a separate 1.5 s, 24 fps retargeting exercise. The earlier operator appears in its 36 distinct frames. The revised suit was checked separately. The exercises in B, C and F use authored movement.

## What failed and what was measured again

- **B.** An early turn lost its orientation. A revised trajectory still crossed the shoes at frames 70–72. The saved take turns 180.000009° with no tread intersections detected. The maximum tracked horizontal drift of a boot tread vertex during a planned support was 0.01524 mm. No sampled support missed the floor by more than 1 mm. Travel covers 4.669 m. The lowest measured horizontal pelvis speed at the pause is 0.0067 m/s. Contact accuracy alone cannot establish a natural walk.
- **C.** Initial glove penetration reached 13.58 mm. The first contact revision still touched with the fingertips and looked weak in the large inspection. The revised pose curls the fingers, opposes the thumbs and corrects seven right-thumb vertices. From frames 41 through 119, the nearest glove-to-bar distances were about 0.116–0.121 mm with no sampled glove vertices inside the analytic bars. Points within 4 mm of the bar covered at least 275° on the right and 289° on the left. The pelvis lowered to 0.533 m. Maximum planted tread drift was 0.01284 mm. Grip force, balance under load and convincing weight transfer remain unverified. The bent knees and glove creases still need attention.
- **IK limits.** The recorded peak distances from requested targets before reach correction were 49.64 mm in B and 37.37 mm in C. These are different measurements from the evaluated support drift. A solver that projects an unreachable target cannot guarantee that every original goal was met.
- **D and E.** Matched 7.5 and 7.6 frames reveal repeated forks, exaggerated ridges and rounded deposits. The first revised wide view prompted another weathering pass and a gentler film silhouette. All four sampled unoccupied water meshes matched the original hashes. This comparison covers geometry at the sample times. It does not prove identical shading or swimmer interaction.
- **F.** The pelvis followed 6.739 m horizontally, at 0.492–0.813 m/s. Nearest hand-to-line gaps were approximately 0.046–0.136 mm. A second audit tested 82 swimmer components against the passage, two shelves and 622 deposits on all 120 frames. It detected no triangle overlaps. The closest sampled probe was about 0.402 m from cylinder to wall at frame 119. The probe can overestimate true minimum separation. This test excludes self-contact, subframes, containment, coplanar cases and shader displacement. Fin travel relative to the pelvis was about 0.296 m vertically per tip. Propulsion, visibility, grip and buoyancy require visual assessment.

## Regression results

| Check | Observed outcome |
| --- | --- |
| Python suite in separate runtime | 293 passed in 600.28 s. After adding the grip coverage check, 294 passed in 340.74 s. One FastAPI/Starlette TestClient deprecation warning. |
| Studio unit tests | 9 passed in three files. |
| Studio production build | Succeeded in 3.33 s. Vite warned about a chunk over 500 kB. |
| Studio browser suite | 15 of 17 passed while multiple Blender jobs competed for CPU. The resume and selective render tests timed out. The unchanged suite passed all 17 in 1.6 minutes with those jobs paused. This leaves a responsiveness risk under load. |
| Production preflight | With delivery settings, the preview operator blocked A, B and C. Missing commercial review of environment sources blocked F and G. No rights or approval override was applied to obtain a pass. |

For reproduction from the repository root use the [setup and study commands](PHASE76.md). Run `python -m pytest -q`, `npm --prefix apps/studio test`, `npm --prefix apps/studio run build` and `npm --prefix apps/studio run e2e`. The [asset](PHASE76_MATERIALS.md), [rig](PHASE76_RIGS.md) and [environment](PHASE76_ENVIRONMENT.md) notes describe narrower checks. Scope counts overlap. No complete high-sample 1080p24 sequence, independent artistic sign-off, external GPU measurement or evidence of historical accuracy is claimed.

## Support and transfer diagnostic

The supplementary balance checks ran against both final Blender files. All 120 poses in each take had at least one tread within 1 mm of the contact floor. The weighted suit in each take had zero open or inconsistently oriented edges in the initial topology. The diagnostic integrates signed tetrahedra for a uniform-density volume, then projects the centroid into the ground plane and compares it with the convex hull of near-floor tread vertices. The case sensitivity adds a hypothetical 10% of suit mass at the box centre once the case rises more than 1 mm from rest, starting at frame 50. The shell rests 1.5 mm above the floor, so the initial absolute-height test was corrected and rerun. Accessories, uneven body density, internal loads, inertia and ground forces are excluded.

| Take | Two-foot support | Single-foot support |
| --- | --- | --- |
| B | 33 frames, at least 31.7 mm inside | 87 frames outside, maximum 154.7 mm at frame 21 |
| C | 87 frames, at least 78.4 mm inside | 33 frames outside, maximum 174.2 mm at frame 89 |
| C with hypothetical case load | 37 loaded frames, at least 97.0 mm inside | 33 frames outside, maximum 191.0 mm at frame 89 |

Static support cannot classify a moving step as a fall. The consistent single-support offsets justify further examination of hip travel and load transfer, especially the loaded step at frame 89. Review both real-time playback and frame stepping before accepting the movement. The two new unit checks cover centroid weighting and signed hull distances. The six-test motion audit suite passed in 3.98 s after the full regression run.

## Integrated sequence and handoff

G rendered through the existing compiler, Blender stage and H.264 compositor in 2,121.17 s on the final invocation. Five shot groups cover the valley, approach, equipment, waterline and dive. The master has 360 distinct frames in 30.000 s at 640 × 360, 12 fps, three denoised samples per pixel. It reused the matching 48-frame valley and 120-frame dive caches. The largest recorded Blender process among its source runs was 1,190.51 MiB. The first approach was interrupted because the case appeared at pickup without being in the lane in the preceding view. The corrected approach includes the case. The saved dive scene has the same checksum as F.

The film still shows stylised tree forms, rounded cliffs, dark clothing and obscured underwater detail. It cuts from a dry pickup through the threshold to a suited diver. Gear changes and the descent occur off camera. Terrain, actions and the anonymous operator are illustrative. Neither the setting nor exact actions are verified reconstructions.

The review package includes the otherwise silent master and a 30-second viewing copy with a separate synthesized stereo mix. Their encoded video stream hashes match. The 20.000-second alternative uses 240 distinct frames from the five original cache segments, including all of F, with the earlier synthesized stereo score. Both soundtracks are 48 kHz AAC. The measured decoded peaks were −5.1 dB for the longer edit and −5.3 dB for the shorter one. No external video, duplicated pictures or still-image camera moves were used.

FFprobe and full frame decoding checked durations and distinct counts. Headless Blender reopened all 13 staged files with automatic script execution disabled. Used file images were packed. No external Blender libraries or text blocks were reported. The separate operator library is an appendable model. Raw base form and raw CMU inputs are excluded. The gallery loaded seven in-page videos in Chromium. The frame 89 shortcut, previous-frame button and still comparison dialog worked. These are functional checks. No browser test established cinematic quality.
