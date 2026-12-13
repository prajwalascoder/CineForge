# Meridian cinematic renderer

Meridian is a fictional commissioning trial. A dispatcher enters the operations room, the camera examines a fan assembly and a generic passenger aircraft takes off. Every shot in A through D uses animated Blender geometry. The label in the upper corner identifies the footage as illustrative. The desk lamp import is a separate asset test.

## Reproduce the previews

From the repository root, install Python 3.12, Node 24, FFmpeg with libx264 and AAC, FFprobe, and Blender 4.5 LTS. Use the actual Blender executable on PATH or set BLENDER_BIN. Run the following on macOS or Linux. For Windows PowerShell, replace the activation line with `.venv\Scripts\Activate.ps1`. All remaining commands work in either shell. The studio build is optional for headless rendering.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m engine probe
npm --prefix apps/studio ci
npm --prefix apps/studio run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000 and choose **Add scene → Meridian → Full cut**. A new copy opens. The same choices are in **New project**. Choose **Render 3D preview** per scene or use **Export** for the entire project. The job appears in **Renders** with cancellation, retry, download and playback. The monitor scrubs cached 12 fps Blender frames. Edits invalidate the affected scene. The original blocking templates retain their WebGL view until **Enable cinematic 3D** is selected.

Select the current camera at the playhead. Changing a movement preset clears that shot's manual camera path. A lens change keeps the path. **Shot sequence** adds or removes cuts. A duration edit scales the authored keys, action intervals and cuts together. Use camera cuts within a cinematic scene to keep the environment continuous. Generic scene splitting remains available for legacy projects. The inspector's **Instructions** view exposes precise JSON including tracks, timing and transforms. Review a new framing after changing aspect ratio, changing the actor height or moving props.

Run the following in a second activated terminal. A, B and C can be run independently. D also works from an empty cache. Running all four in this order reuses the 480 rendered images once in D. No network or AI service is needed.

```sh
python -m engine templates/phase2/A.json scratch-outputs/A.mp4
python -m engine templates/phase2/B.json scratch-outputs/B.mp4
python -m engine templates/phase2/C.json scratch-outputs/C.mp4
python -m engine templates/phase2/D.json scratch-outputs/D.mp4
python -m scripts.verify_demos scratch-outputs
```

The verifier requires the matching frame cache and Blender. It writes the three source .blend files, four decoded contact sheets and results.json. It checks FFprobe metadata, exact decoded RGB hashes and within-shot differences. A separate headless Blender process reopens each scene, evaluates rigs, skinning, gear, rotor and camera motion, and measures ground contact. Screenshots alone cannot verify these properties. In Blender, choose a camera view and scrub from frame 0. Source scenes use timeline markers for the cuts. D is an ordered project containing A, C and B. CineForge applies disclosure labels and performs encoding after Blender. Rendering directly from a .blend skips those steps.

Use `python -m scripts.demos` to regenerate the four checked-in examples. Save edits under different names first. To test a single second of the office scene, use the following command. The first and last indices are inclusive and relative to the selected scene.

```sh
python -c "from pathlib import Path; from engine.core.models import Project,Render; from engine.compositor.movie import render; p=Project.model_validate_json(Path('templates/phase2/D.json').read_bytes()); render(Render(project=p,scene_id='office',first=120,last=131),Path('scratch-outputs/check.mp4'),print)"
```

## Pipeline and data contracts

1. FastAPI and the standalone engine share the same strict Pydantic contracts in `engine/core/models.py`. The updated schema 1.0 adds optional fields. The original renderer remains the default for older projects. A cinematic scene uses a 3D template, a single environment, shared actor and object IDs, a seed, lighting and a shot list. A default subject is derived if omitted. The project validates actor references, linked evidence and frame boundaries.
2. `engine/scene_compiler/plan.py` resolves file hashes and computes per-scene keys including settings, relevant identities, scene data and renderer revision. `motion.py` expands presets only when an authored channel is absent. A scene can use explicit channels without preset motion. Right-handed Z-up coordinates use metres, +X forward, seconds, XYZ Euler angles in radians and millimetre focal lengths. The action turn and gaze angles use degrees.
3. `engine/renderer/frames.py` starts a factory Blender subprocess with automatic script execution disabled. The job contains validated data and resolved asset paths. No Python from the project is evaluated. The stage in `engine/renderer/stage/main.py` creates the set, bakes transforms, resolves cameras against moving subjects, then saves a compressed editable scene. Camera positions are relative to the subject when follow is true. With follow false, the camera position is in world space and still aims at the target. An explicit path overrides procedural placement. Position, aim offset and focal settings can vary between shots. Focus follows the target unless a fixed distance is supplied.
4. `kit.py` supplies shared meshes, lofts, turned profiles, instancing, reusable materials, UV textures and normal/bump shading. The preview approximates reflected light with directional shader ramps and uses direct shadows. Character previews below four samples also receive spatial median filtering per frame. Higher profiles use the Principled materials and Cycles denoising with more than two samples. The shader presets and set lighting are authored for AgX.
5. `human.py` skins garments and shoes to a 15-bone biped. It bakes alternating foot targets, a two-link leg solve, root travel, a seated pose and overlapping joint motion within each action. Action intervals on one actor are sequential. The blend field controls easing. `retarget.py` can transfer named BVH bone rotations and scaled hip travel onto this rig over one scene. Choose a clip or the procedural actions for that actor.
6. `aircraft.py`, `turbine.py` and `ground.py` construct hierarchical assemblies. `interiors.py` and `exterior.py` share sets across camera cuts. Track keys contain a time, a three-component value and outgoing linear, smooth or hold interpolation. Use location and rotation for transforms. The first component of gear and explode controls deployment or separation, spin and power drive fan and wheel angles, and set.light and set.door adjust relative intensity and opening. Wind is a vector offset for cloud and water motion. See the example JSON for exact units and trajectories.
7. Each 360-frame batch rebuilds the same stage and bakes the entire timeline for consistent random access. Blender writes PNGs with completion markers. The compositor stamps provenance and atomically installs JPEGs. Recovery decodes and checks dimensions before reuse. Reissue the original render after interruption. Remove only the affected numbered JPEGs to force selective rendering with unchanged settings. The cache folder under CINEFORGE_HOME/render_cache contains scene.blend, blender.log and runs.jsonl. Logs measure per-process wall time and sampled peak resident bytes. Use separate data roots for concurrent workers. Cache reuse does not cross hardware or renderer versions reliably.
8. FFmpeg encodes H.264 with AAC, and FFprobe checks delivery. The browser uses the existing SQLite job queue and SSE channel. Remote jobs use the existing trusted ZIP worker. See [operations](OPERATIONS.md) for deployment boundaries.

## Asset workflow

Use **Assets → Import** with a meaningful source and licence. Mark commercial use allowed, restricted or unknown. Upload packed GLB, FBX or BLEND files, geometry-only OBJ, or a glTF document with its buffers and textures. Sidecars are embedded by relative name or a unique matching basename. Resolve missing or ambiguous files before import. Pack linked resources in Blender first for other formats. OBJ and BVH allow an explicit Y or Z up axis. The other formats use their Blender importers' native conventions.

Blender measures the model at import, records materials, textures, armatures, bone names and available actions, and generates a thumbnail. At placement a parent transform centres the footprint, grounds the lowest point and fits the longest dimension to three metres. Set object scale to the desired longest dimension divided by three. Validate orientation and real units against the source. Store each file and its JSON receipt in CINEFORGE_HOME/library. Duplicate checks reuse the first matching SHA-256. The API supports offset, limit, category and query on GET /api/assets. GET /api/licences exports the local inventory. Only referenced geometry enters Blender. The metadata scan and the current browser inventory can grow expensive for very large libraries.

The following optional command obtains one reviewed Poly Haven model. Network retrieval requires the [workstation's opt-in policy](../README.md#optional-model-acquisition). It checks each file against the SHA-256 list in [the manifest](../assets/licences.json) before importing. Run it again to use the cached downloads. No external model is needed for Meridian. Pre-downloaded resources can be supplied using --from-folder with the relative names in the manifest.

```sh
python -m scripts.acquire desk_lamp_arm_01
```

The delivery includes a separate Lamp-worker.zip with its original receipt and embedded glTF so its asset ID survives transfer. From the repository root, point the following command at the extracted bundle. This is a one-second model inspection.

```sh
python -m workers.render Phase2/Lamp-worker.zip scratch-outputs/lamp.mp4
```

## Profiles and cost controls

| Profile | Landscape | Default fps | Samples |
| --- | --- | ---: | ---: |
| Preview | 640 × 360 | 12 | 2 |
| 720p | 1280 × 720 | 24 | 8 |
| 1080p | 1920 × 1080 | 24 | 32 |
| 1440p | 2560 × 1440 | 24 | 48 |
| 4K | 3840 × 2160 | 24 | 64 |

These defaults come from Settings.preset and the resolution picker. Explicit values in existing projects take precedence. Vertical swaps the dimensions. Changing the profile string alone retains fps and samples. Set camera aperture above zero to enable depth of field. Motion blur is optional. Proxy mode simplifies terrain and aircraft detail. A GPU request checks Cycles devices. An EEVEE request first draws a tiny test frame. Failed attempts fall back to Cycles CPU. On an Intel laptop use Preview first and check free space. High-resolution long-form performance and thermal limits have not been tested there.
