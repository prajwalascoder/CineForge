# Render verification

Intel macOS, 12 logical CPU threads, 16 GiB RAM, no detected Cycles GPU, Blender 4.5.17 LTS, FFmpeg and FFprobe 9.1, Python 3.12.16 and Node 24.16.0. The [README](../README.md) includes the exact demonstration commands. These are workstation measurements under varying concurrent loads.

## Phase 5 · 14 December 2026

Chromium entered the prompts in **Generate**, chose Native, reviewed the storyboard and requested **Generate Preview**. For each accepted prompt, the player advanced and the MP4 came from the download link. The files are silent 640 × 360 H.264 previews at 12 fps. Blender built and evaluated each animated scene in background mode. The native CPU renderer drew the frames and FFmpeg encoded them. These are continuous previews, with no repeated footage for duration. The six accepted briefs total **93 seconds and 1,116 frames**. The lamp is an additional two-second import test.

| Test | Seconds / frames | Search ms | Setup s | Blender s/frame | Peak MiB | Encode s | Job s | Cache MiB | MP4 MiB | Est. HD min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Discovery | 20 / 240 | 6.98 | 6.25 | 0.171 | 258 | 0.87 | 60.0 | 29.0 | 1.95 | 10.6 |
| B · Spacecraft | 15 / 180 | 5.60 | 2.71 | 0.097 | 229 | 0.55 | 30.1 | 18.7 | 1.27 | 4.4 |
| D · Settlement | 20 / 240 | 8.36 | 11.86 | 0.413 | 336 | 1.39 | 109.1 | 37.3 | 2.82 | 24.2 |
| E · Motor | 15 / 180 | 6.52 | 2.61 | 0.095 | 218 | 0.42 | 27.8 | 14.4 | 0.50 | 4.4 |
| F · Rail | 15 / 180 | 7.42 | 7.04 | 0.338 | 283 | 0.74 | 76.1 | 22.2 | 1.70 | 16.4 |
| G · Planet and asteroid | 8 / 96 | 6.08 | 5.00 | 0.144 | 238 | 0.32 | 20.0 | 12.0 | 0.70 | 2.4 |
| Lamp | 2 / 24 | 22.52 | 2.49 | 0.212 | 243 | 0.18 | 6.9 | 4.5 | 0.10 | — |

Search includes inventory lookup and resolution. Setup sums scene preparation measurements. Blender seconds per frame include setup. Peak memory is the highest sampled Blender process RSS. Cache includes files in plate and finishing directories. Job time also includes process startup, compositing and validation. Concurrent tests and local disk state affect timings.

**Estimated HD** uses the same native renderer at 1920 × 1080 and 24 fps. For each environment, subtract measured setup, scale remaining work by target pixels and frames, then add setup once per scene and take the median across available observations. There were one to five observations per environment, including earlier framing iterations. The six estimates total about 62 minutes of local CPU rendering. The projection excludes finishing and assumes linear scaling with no extra geometry cost. These six HD films were not rendered. Do not apply these figures to Cycles or 4K.

### Prompts and visual checks

- **A** “Create a 20-second cinematic sequence showing a research vessel, a descending research submersible and an underwater shipwreck illuminated by searchlights.”
- **B** “Create a 15-second cinematic sequence showing a rocky planet, a natural satellite and a spacecraft moving across the illuminated side of the planet.”
- **C** “Create a 15-second sequence showing a whale swimming through a detailed underwater environment.”
- **D** “Create a 20-second cinematic visualization of a fictional medieval settlement with stone buildings, pathways, environmental details and moving inhabitants.”
- **E** “Create a 15-second animated technical explanation of an electric motor using moving components, cutaways and modern technical labels.”
- **F** “Create a 15-second cinematic sequence showing a train travelling through a mountain valley at sunrise.”
- **G** “A ringed gas giant planet rotates in space for 4 seconds, then an asteroid orbits a star for 4 seconds.”

G was chosen after building the generators. The first pass cropped the asteroid path. An orbit bound based on distance, lens and image dimensions corrected it. The revised two-scene run kept the tracked target in frame for 96 of 96 samples. C stopped before the queue. The library lacked a verified licensed whale mesh, cetacean skeleton and suitable swim clip. The renderer also needs a species adapter. There is no C film or duration to count.

The verifier compared the SHA-256 of each downloaded file with its job, checked frame count, duration, frame rate and dimensions, decoded each video and produced contact sheets. All seven MP4s had zero identical neighboring downsampled luma pairs. The test detects change and cannot certify realism. Reopening nine Blender scenes and sampling the beginning, midpoint and end confirmed moving cameras and subject transforms, with no missing file textures reported. Evidence included moving radar, propeller, moon and spacecraft hinges, Atlas poses, motor components, rail axles, asteroid and rotating lamp.

- A spans two scenes with four cameras. B has one animated set with two cameras. E has separate rotor, stator and bearing transforms. These are illustrations.
- D initially kept 452 of 480 projected head positions inside the frame. Following the group midpoint and widening the moving view improved that to 480 of 480 for two people over 240 frames. Minimum root spacing was 1.528 m. In 572 measured contact samples the maximum ground penetration was 0 mm and maximum contact motion was 1.551 mm. This does not measure body collisions or facial expression.
- F originally stored sunrise as sunset and used generic native lighting. The revised model preserves sunrise and uses warm low-angle illumination and directional haze. The consist origin was visible on 160 of 180 samples. The lead-car close shot crops the origin. The train remained visible in the inspected frames.
- A one-scene Director preview from a two-scene storyboard played at 1280 × 720, 24 fps for one second. The browser test verified the selected scene, refresh request, dimensions and duration. The full project remained available.

### Asset and motion verification

With one explicit authorization, an isolated test library fetched the [Poly Haven desk lamp](https://polyhaven.com/a/desk_lamp_arm_01) by Kuutti Siitonen and Yann Kervran under [CC0](https://polyhaven.com/license). Five pinned files totalled 2,875,984 bytes. Import took 4.179 seconds and found 24,102 polygons, two materials and three 1024 px textures. Placement scales the longest side to three units. The advisory score was 88/100. A manual midground review allowed an alias prompt, “A task lamp rotates for 2 seconds.” Network acquisition was disabled again. Reusing cached data with network access blocked returned the same ID. The lamp has no animation rig. Its turntable uses a keyed transform.

A separate synthetic 15-joint fixture exercised Blender transfer from BLEND, BVH, FBX and GLB. Observed displacement was about 0.31 m with 0.407–0.412 rad of measured rotation. A reviewed one-second gesture called Acknowledge tagged as a nod matched at 1× speed and rendered with zero reused frames. These tests do not validate commercial motion packs or animal rigs.

To reproduce, follow [setup](../README.md#run-the-studio), choose a fresh data directory and enter one prompt at a time. Keep completed jobs and cache files in place. From the same virtual environment use `python -m scripts.verify_phase5 JOB_ID /absolute/export/directory/A.mp4`, substituting the actual job ID and file. Choose a destination outside the active data root. The script can copy a missing MP4 or compare an existing browser download. It writes the project, licence manifest, QA results, log, contact sheet and an editable Blender folder beside that file.

## Prompt workflow repair · 13 December 2026

The [expedition prompt](../apps/studio/e2e/expedition.txt) was entered into the running React application in Chromium. The browser generated a storyboard, checked the four time ranges and used **Generate Preview**. The worker launched Blender 4.5.17 LTS in background mode for all four scenes. It saved editable geometry, baked transforms and camera samples. The native CPU renderer drew the evaluated meshes. FFmpeg encoded H.264 with a silent audio track. FFprobe checked frame count, size, frame rate and duration. Browser playback advanced before the MP4 was saved using the download link.

| Input | Resolution | Rate | Duration | Decoded frames | Identical adjacent luma samples |
| --- | --- | ---: | ---: | ---: | ---: |
| Marine preview | 640 × 360 | 12 fps | 20 s | 240 | 0 |
| Marine final | 1920 × 1080 | 24 fps | 20 s | 480 | 0 |
| Office walk | 640 × 360 | 12 fps | 2.5 s | 30 | 0 |
| Passenger flight | 640 × 360 | 12 fps | 2.5 s | 30 | 0 |
| Planet and star | 640 × 360 | 12 fps | 2.5 s | 30 | 0 |
| Mechanical assembly | 640 × 360 | 12 fps | 2.5 s | 30 | 0 |

The first marine preview took 85.9 seconds with no cache hits. Its four headless Blender processes took 14.20, 13.62, 24.62 and 13.88 seconds. In the same workspace, **Render Final Video** with **Native · fast HD** took 929.8 seconds and reused zero frames. The four Blender processes drew 120, 120, 144 and 96 frames in 155.58, 189.10, 371.41 and 126.21 seconds respectively. FFprobe reported exactly 20.000 seconds at 24 fps. After a server restart, the inline player in a fresh Chromium session reached the end with zero dropped frames.

Reopening the four final scene files in background Blender confirmed 109, 208, 382 and 382 mesh objects respectively and moving cameras in every scene. The first scene has a travelling vessel and moving water. The submarine descends 3.5 scene metres in the second scene. Two spotlights move with the submarine in all three underwater scenes. The wreck stays fixed during discovery and the final pullback.

The four short studies used the same offline planner and renderer with a 2.5-second duration override. The aircraft was checked again after adding an explicit retracted gear track. The mechanical prompt used an electric motor with separate moving rotor, stator and bearing. These are stylized illustrations. Adjacent-frame checks measure change in downscaled samples and cannot certify visual realism or physical correctness.

## Completed animation

The five previews use 640 × 360 at 12 fps, the native CPU viewport on evaluated Blender meshes, and H.264 encoding. F starts with 144 frames of animated map graphics and has four Blender scenes of 144 frames each. Every Blender scene was saved as an editable file. No external generation or stock video was used.

| Demo | Duration | Frames | Blender seconds for final plates | Mean luma change | Identical adjacent samples |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · engineers | 6 s | 72 | 27.67 | 5.988 | 0 |
| B · survey vessel | 5 s | 60 | 16.09 | 3.161 | 0 |
| C · illustrative orbits | 6 s | 72 | 8.79 | 0.783 | 0 |
| D · electric motor | 5 s | 60 | 9.43 | 1.584 | 0 |
| E · swimming animal | No render | 0 | — | — | — |
| F · fictional expedition | 60 s | 720 | 123.00 | 1.440 | 0 |

Blender seconds sum logged subprocess wall times for the final cached plates, excluding map generation and composition. Peak sampled process RSS was below 301 MB on those previews. The first F job took 174.08 s end to end. After revising the survey vessel, 576 of 720 cached frames were reused in 42.98 s. Visual inspection then found a portrait backdrop obscuring the motor because unrelated Atlas cast members entered the stage. Filtering the job cast by visible IDs fixed this. The last revision also changed the route and reused 432 frames, taking 32.25 s. All five projects were reopened through the API and re-encoded from cached frames. HTTP byte-range playback and progress logs were checked.

A separate 3 s, 36-frame test combined an Atlas engineer and a rotating, exploding motor. A 2 s, 24-frame bearing study baked gravity and deck impact to transform keys. The bearing center moved from 1.900 m to 0.240 m, settling on its radius. These are illustrative tests. A separate CPU Cycles render of motor frames 24–35 produced exactly 1.000 s at 1280 × 720 and 12 fps, three samples, in 90.45 s end to end. Its Blender process took 88.06 s and peaked at approximately 1.095 GB. This cannot establish sustained throughput for HD or 4K.

To repeat the Cycles check, first generate D.json with the README workflow, then run the following from the same shell.

```sh
python - <<'PY'
import json
from pathlib import Path
p = json.loads(Path("scratch-outputs/D.json").read_bytes())
p["settings"].update(profile="720p", viewport=False, backend="CPU", samples=3)
Path("scratch-outputs/cycles.json").write_text(json.dumps({"project": p, "first": 24, "last": 35}))
PY
python -m engine scratch-outputs/cycles.json scratch-outputs/cycles.mp4
```

## QA method

The verifier checks decoded count and duration against the compiled timeline and streams adjacent 160 × 90 grayscale samples. It reports mean absolute luma change on a 0–255 scale, identical pairs and the longest run below 0.05. F had four consecutive low-change intervals. Noise and overlays can change a sample without moving the intended subject. Contact sheets and the saved 3D geometry provide separate evidence.

The background Atlas inspection reopens saved scenes, projects each head joint and measures evaluated shoe vertices. In A all 216 head samples were in frame. In F all 288 laboratory head samples were in frame, including the tighter cut where feet were outside the frame. The minimum actor-root separation was 1.06 m in both. For consecutive samples with the lowest sole vertex within 1.5 mm of floor level, the largest center displacement from first contact was 0.333 mm in A and 0.000 mm in F. Measured penetration rounded to 0.000 mm. These tests do not certify optical visibility through every foreground object, finger contacts, whole-body collisions, realism or scientific accuracy.
