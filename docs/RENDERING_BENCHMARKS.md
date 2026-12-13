# Render verification · 13 December 2026

Intel macOS, 12 logical CPU threads, 16 GiB RAM, no detected Cycles GPU, Blender 4.5.17 LTS, FFmpeg and FFprobe 9.1, Python 3.12.16 and Node 24.16.0. The [README](../README.md) includes the exact demonstration commands. These are workstation measurements under varying concurrent loads.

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
