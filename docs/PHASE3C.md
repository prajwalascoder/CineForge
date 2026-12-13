# Phase 3C | Directing Northwell

Northwell is an invented hydroelectric station. Two workers are stuck in service lift 04. An approach route establishes the place, an exterior identifies the tower, and the camera follows the recovery team to the console. An opening section reveals the 18 m separation. A drive collar disengages, the standby drive takes over and the cabin rises. The final camera pulls back across the reservoir. This is a visual explanation of a fictional device. It provides no operational or rescue guidance.

## Reproduce the film

Use Python 3.12, Blender 4.5 LTS, FFmpeg and FFprobe on PATH. The tested Linux versions are 3.12.14, 4.5.3 and 7.1.5 respectively. FFmpeg needs libx264 and AAC. Set BLENDER_BIN to the executable if necessary. From the repository root on Linux or macOS run the following. On Windows activate with `.venv\Scripts\Activate.ps1` in PowerShell instead.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m engine probe
mkdir -p scratch-outputs
python -m engine plan templates/northwell/rescue.json scratch-outputs/project.json
python -m engine scratch-outputs/project.json scratch-outputs/Northwell.mp4
python -m scripts.verify_northwell scratch-outputs
python -m scripts.northwell_proofs scratch-outputs
```

The verifier is specific to the unmodified Preview cut. It needs the render cache from that export. It decodes the video, measures frame differences, reopens each Blender file with script execution disabled, samples cameras, bones and mechanical transforms and writes results.json, motion.json, Contact.jpg, Comparison.jpg, Blender and Cameras. The final optional command generates three independent 720p frames and Quality.jpg. A warm cache reuses existing frames. The proof timings reflect the last Blender job in each corresponding cache.

The complete authored [rescue story](../templates/northwell/rescue.json) compiles to the [checked-in project](../templates/northwell/project.json). Running `python -m scripts.northwell` regenerates both from the Python authoring helpers. Keep edits in copies. To try the shorter example with automatic shot selection run `python -m engine plan templates/northwell/story.json scratch-outputs/example.json`. Its sample comparison numbers are fictional.

### Render one shot or repair a range

```sh
python -c "import json,pathlib; p=json.loads(pathlib.Path('scratch-outputs/project.json').read_bytes()); pathlib.Path('scratch-outputs/pick.json').write_text(json.dumps(dict(project=p,scene_id='couple',first=12,last=35,refresh=True)))"
python -m engine scratch-outputs/pick.json scratch-outputs/coupling.mp4
```

These zero-based inclusive indices select two seconds of the standby drive at 12 fps. Omit first and last for the entire shot. Omit refresh for normal recovery. Re-run the full export after a change. Save manual Blender changes outside the cache. CineForge recompiles JSON and does not import edits to cached .blend files.

### Studio and tests

The tested web build used Node 24.22.3 and npm. Once dependencies are installed no remote service or AI provider is required.

```sh
npm --prefix apps/studio ci
npm --prefix apps/studio run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

At [the studio](http://127.0.0.1:3000) open **Review → Open Northwell rescue**, or use **Plan story JSON** with the rescue file. Both create a new editable project. The legacy Script workspace offers manually applied photo and title drafts. Review accepts structured direction. Scrub or play the selected proxy, inspect the camera XY trace, lights, sources, assets and continuity warnings, add notes and choose a decision. A blank shot needs its first proxy render. The decision is an editorial flag, independent of job status. **Replace instructions** opens the selected shot JSON for validation. **Re-render shot** forces only that preview. Use Export to render the full cut or a selected scene in the project profile. The Preview cache lives on the server. Copying an MP4 and the Blender projects alone does not populate it.

```sh
python -m pytest -q
npm --prefix apps/studio test
CHROMIUM_BIN="$(command -v chromium)" npm --prefix apps/studio run e2e
ruff check
```

For Playwright without system Chromium, run `cd apps/studio && npx playwright install chromium && npm run e2e` in a separate activated shell. The browser suite uses a temporary data directory.

## Contracts and boundaries

1. **Story**. The [JSON schema](../schemas/story.schema.json) describes the validated beats used by the CLI and POST /api/story. Each has an ID, purpose, subject, action and seconds. Visual explicitly selects a treatment. Rules otherwise match keywords and supported templates. Use objects, tracks, actions and a named environment for precise blocking. The rule vocabulary is deliberately limited. Unknown subjects, absent required assets and unsupported actions produce validation errors. It cannot infer arbitrary motions from prose.
2. **Project**. Each directed shot compiles into an independently selectable Scene with camera, lighting, subject, action, required assets, transition, source IDs, optional links and review metadata. Existing scenes with internal camera cuts remain valid. Themes set the default lighting during planning and palette during finishing. Per-shot choices take precedence. Investigative uses cool shadow and amber accents, Aviation a warm tracking treatment, Geographical a turquoise route palette, Engineering cool technical highlights. The rescue uses three themes with matching typography and the same grading path.
3. **Stage**. The existing headless Blender compiler builds one shot at a time. Northwell adds relief, powerhouse, gallery, section and hoist sets. A single gallery layout, two character IDs, matched end positions and common seeds connect cuts. The station uses a continuous rotor clock. The lift and drive share dedicated tracks for split casing, cable, pulley, collar and drum motion. Geometry is illustrative. The procedural humans use the existing skeletal rig. The editable file contains unlettered geometry, lighting, motion, and model signage.
4. **Graphics**. Blender projects object origins and named anchors through the actual active camera each frame. The camera.json sidecar stores eye coordinates and normalized screen positions. Graphic times are local seconds. Coordinates are fractions from top left. A label targets an object ID or named pin. Measures and arrows use target and to. For example, the cutaway pairs depth and landing. Other pins include launch, plant, tower, panel, car, primary, backup, collar, release and coil. The compositor draws eased supersampled text, leaders, brackets, diagram highlights, counters, timelines and comparisons. Regions, document rectangles and routes accept normalized points. A separate GeoJSON route uses longitude and latitude. The fictional inlet uses an animated 3D spline. Labels move to free vertical positions and skip off-camera anchors. Dense layouts may require manual changes.
5. **Explicit media**. Archive requires a long enough licensed video. Document requires an image and a document rectangle. Parallax takes a photograph and a white-foreground depth_mask. For camera projection choose parallax with the 3D subject as asset, a depth_mask and a projection object supplying foreground and background image IDs plus near and far distances in metres. Blender freezes two textured planes in the opening camera frustum. Supply a clean background and use small moves. The simpler single-image method has no hidden background recovery. Both paths disclose 2.5D. [Asset rights](LICENCES.md) depend on the uploader.
6. **Recovery and scale**. Each directed 3D shot has an unlettered image cache and a separate finished cache keyed by graphics, visual mode, disclosure and style. Editing notes or approval preserves both. Graphics changes reuse the plates. Missing and corrupt images are recovered from the appropriate layer. Saved camera telemetry and Blender files accompany the plates. FFmpeg receives one JPEG at a time in shot order. A project retains metadata and frame paths in RAM. Blender still bakes the current shot's entire animation for each batch, so divide long stories into short shots. Use the existing CINEFORGE_HOME setting to select a data volume.
7. **Review**. POST /api/review returns cache coverage, trace samples and editorial warnings. The browser fetches individual frames by cache key. Shot decisions and links are saved in existing SQLite project revisions. Inspect rendered framing manually. Links are advisory and do not prove physical continuity.

## Boundaries of this release

Preview uses 640 × 360, 12 fps, two Cycles samples and simplified shading. Grain, stylized terrain and stepped movement are visible. Crew hands and contact with the console remain approximate. Cabin occupants are simplified figures. The service shaft has a modeled opening shell. General-purpose arbitrary mesh sectioning, occlusion-aware typography and automatic background repair remain open. The map is fictional. Media rights and factual accuracy require editorial review. The long-form checks cover scheduling, cache isolation and range selection. Full 10–30 minute renders, GPU throughput, non-Linux platforms and a full HD render of this film have not been verified. See [measurements](northwell-results.json) and [development status](../DEVELOPMENT_STATUS.md).
