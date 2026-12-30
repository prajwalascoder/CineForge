# CineForge Studio

**[Lensborne Director · Chat to video](docs/LENSBORNE.md)**. Choose **Chat** to render a local Blender preview from a prompt, play it inline and revise the same take in a conversation. The DXB example uses the separately supplied V2 world. Chat includes offline model selection, optional password protection and a system theme.

**[Cloud GPU for Worlds](docs/CLOUD_GPU.md)** · Compare GPU rentals by hourly price or estimated shot cost, connect a Linux NVIDIA machine over SSH, or build a local file for free community rendering. Review the supplier’s charges and stop rentals directly with the supplier.

**Phase 7.9 · [Reusable worlds, camera controls and weather](docs/PHASE79.md)**. Start Studio, choose **Worlds → Import** and select the separately supplied `DXB-CineForge.world.zip` without unpacking it. Direct a shot, review the interpreted plan in the 3D viewport and save it before rendering. A Git checkout alone does not include Dubai or any cloud renders. The original Generate and Editor workflows remain available.

**Phase 7.8B · [DXB C15 render audit and recovery](docs/PHASE78B.md)**. From a configured checkout, run `python -m scripts.location omdb --fetch --profile production --cpu --threshold .075 --force` for three fresh 1080p stills. Only `--film` requests an MP4. Each job prints its own directory. Studio also offers this fixed illustrative study through Generate. The [7.8A record](docs/PHASE78A.md) describes the earlier release.

**Phase 7.7 is an illustrative animation study.** Open Review → Open Departure study to plan a one-minute airport sequence. See [workflow and commands](docs/PHASE77.md), [audit](docs/PHASE77_AUDIT.md) and [benchmark results](docs/PHASE77_RESULTS.md). Production approval and Phase 8 remain on hold.

**Phase 7.6 remains under visual review.** The owner rejected the previous character and environment results. See the [quality recovery report and startup steps](docs/PHASE76.md), [benchmark evidence](docs/PHASE76_TESTS.md), [asset review and production gates](docs/PHASE76_GATES.md) and [offline material guide](docs/PHASE76_MATERIALS.md). The supplied work is illustrative. Phase 8 remains on hold.

CineForge is an offline-first documentary editor and render engine. This version is an early working release for a single editor on a trusted machine. It can turn a script and assets into a playable MP4. The Meridian studies include a rigged investigator, a passenger aircraft and an exploded fan assembly. See [verified progress and limits](DEVELOPMENT_STATUS.md) and [the cinematic renderer guide](docs/PHASE2.md).

See [Phase 3 lighting, character motion and camera studies](docs/PHASE3.md) for the new editable projects and the optional CPU preview renderer.

[Phase 4A • Digital humans](docs/PHASE4A.md) includes Intel Mac setup, the character library, motion import and the 28-second office study.

[Phase 6 simulation studies](docs/PHASE6.md) cover a 20-second ocean expedition, motion recovery, a rainy road, a motor cutaway and a rigid-body drop. Rebuild the native viewport after pulling these changes.

## Phase 7.5 · World modelling studies

Try **Generate → New prompt** and enter “A historical stone arcade and in front of it a timber bench”. Review metric geometry, references and placement in **World plan**. See the [Studio walkthrough](docs/WORLD_STUDIO.md), [cave and cross-category studies](docs/PHASE75.md) and [test report](docs/PHASE75_TESTS.md). This phase remains incomplete and requires human visual review.

## Cinematic director

**Generate** opens the offline cinematic director. **Script** opens the same workflow. Try the [20-second submarine brief](apps/studio/e2e/expedition.txt) or write a shorter paragraph such as “A person walks through an office, then a passenger aircraft flies above clouds.” For precise cuts use contiguous ranges such as “Scene 1: 0–5 seconds — A ship sails.” and “Scene 2: 5–10 seconds — A submarine descends underwater.”

1. Choose **New prompt** to clear a previous draft. Enter text and optionally set duration, style, aspect, resolution and fps. Default output is 1080p at 24 fps, in landscape. Explicit output controls take precedence over prompt settings. A duration must agree with the timed cuts.
2. **Generate Storyboard** checks the timeline, capabilities and assets. Review the subjects, camera choices and lighting. A valid result automatically becomes a separate project. Unavailable models or actions block rendering. Change the prompt and generate again to revise the plan.
3. **Generate Preview** renders a continuous MP4. Choose Fast at 360p and 12 fps, Smooth at 360p and 24 fps or Director at 720p and 24 fps. Watch live frames, progress and logs, cancel or resume, and play the result here.
4. **Render Final Video** submits the reviewed scenes at the planned size and rate. Choose **Native · fast HD** before planning for a fast desktop export with simplified shading, or Cycles for path tracing. Cycles can take hours on CPU. Both use background Blender. Play the completed video and click **MP4** to save it. **Renders** keeps previous jobs.

The offline parser supports a limited vocabulary. See [available capabilities](CAPABILITY_MATRIX.md), [architecture](docs/ARCHITECTURE.md), [known limitations](docs/KNOWN_ISSUES.md) and [measured results](docs/RENDERING_BENCHMARKS.md). A configured model and Board JSON are optional advanced modes. **Editor**, **Review**, **Assets** and the photo screenplay remain available.

## Phase 5 · Assets and procedural scenes

Try **A train with 3 cars travels through a mountain valley at sunrise for 8 seconds.** Open **Asset plan** after generating the storyboard. Each subject shows its role, required detail, motion, generator settings or file, source and unresolved requirements. The scene cards show estimated complexity, camera adjustments and a preview button for just that scene. Final export still uses the full project. The [capability matrix](CAPABILITY_MATRIX.md) distinguishes tested combinations from unsupported requests.

- **Assets → Import** accepts trusted local models and animation. Supply an accurate source, licence, commercial-use status and specific subject tags. A glTF bundle can contain one model and its relative resources in a ZIP. Check the preview, materials, rig and scale. Choose a quality tier in Assets and save the review. Production approval is a separate decision. Replan the prompt to apply a review or replace a missing item.
- **Assets → Library usage** lists files, generated model settings and project counts across saved revisions. Search by subject, inspect the project IDs or download the inventory. Exact file duplicates reuse their registered identity. Saved procedural models are reproducible recipes. They share scene cache entries when all render inputs also match.
- A saved plan and project keep the selected IDs, motion and generator settings. A prompt draft can survive workspace switches in the same browser tab. Use **New prompt** to start over. For long productions, use short, independent scenes and keep the data directory and original imports together.

### Optional model acquisition

Studio can suggest the [reviewed Poly Haven lamp](https://polyhaven.com/a/desk_lamp_arm_01) from its local [catalogue](assets/licences.json). Planning requires no network access. Downloads default to off. To allow a specific workstation to request downloads, its owner can place the following JSON in `$CINEFORGE_HOME/acquisition.json` (default `data/acquisition.json`).

```json
{
  "enabled": true,
  "providers": ["polyhaven"],
  "licences": ["CC0-1.0"],
  "attribution": true,
  "max_asset_bytes": 33554432,
  "max_total_bytes": 268435456,
  "cache": "downloads"
}
```

The cache folder must be below `CINEFORGE_ASSET_CACHE` or the default data library. Limits apply to the source bundle and cumulative cached source bytes. Leave room for imported derivatives, thumbnails and renders. Only a catalogue entry with permitted terms, size and provider can be requested. Choose **Approve download** for an individual offer, inspect the imported model and save your quality review. To disable acquisition again set `enabled` to false. Already imported files remain usable offline. The [earlier CLI](docs/PHASE2.md) observes the same policy for network access.

## Run the studio

Use Python 3.12, Node 24 with npm, and FFmpeg with FFprobe, libx264 and AAC on PATH. Blender 4.5 LTS is required for the 3D render paths. Set the BLENDER_BIN environment variable to the Blender executable if it is outside PATH. Installation needs package registry access or local mirrors. Run commands in the repository root.

1. Create an environment with `python -m venv .venv`. Activate it with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in Windows PowerShell.
2. Install and build once.

```sh
python scripts/check_repository_integrity.py
python -m pip install -r requirements.txt
npm --prefix apps/studio ci
npm --prefix apps/studio run build
python -m scripts.build_viewport
python -m engine probe
```

The optional native renderer requires a C++17 compiler. Skip its build to use Cycles. Rebuild it after updating native code, including when upgrading from earlier CineForge versions. After an upgrade restart the running API and reload the browser to use the matching frontend and backend.

3. Start the studio. A single server serves the API and production frontend. Keep one server process per data directory.

```sh
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open [the studio](http://127.0.0.1:3000) in a modern browser. After installation no network service, account, model or API key is needed. Runtime fonts, illustrations and a public-domain land layer ship with the code. For a limited Intel laptop, use Preview, 12 fps, CPU and two samples. Check a single frame before committing to a long render. 4K scenes can consume large amounts of disk and RAM.

## Render a cinematic brief

Run these commands from the canonical root with the Python environment active. They plan and render the fictional 60-second expedition. Set CINEFORGE_HOME to a separate writable location for another library or worker.

```sh
python -m engine direct templates/universal/F.json scratch-outputs/F.json
python -m engine scratch-outputs/F.json scratch-outputs/F.mp4
python -m scripts.verify_universal scratch-outputs F
```

The first command writes the editable project and a companion F.report.json. A blocked proposal writes only the report and returns a nonzero exit status. Check the exit status before rendering, especially if an older project exists at that path. Use A, B, C or D for shorter examples. E deliberately tests the missing animal capability. To inspect all five completed projects, run the following in a POSIX shell.

```sh
for key in A B C D F; do
  python -m engine direct "templates/universal/$key.json" "scratch-outputs/$key.json" &&
    python -m engine "scratch-outputs/$key.json" "scratch-outputs/$key.mp4" || exit 1
done
python -m scripts.verify_universal scratch-outputs
```

For structured planning, send a Brief with `mode` set to `structured` and a serialized [Board](schemas/board.schema.json) in `prompt`. The optional provider mode uses CINEFORGE_DIRECTOR_URL pointing at a complete chat endpoint, CINEFORGE_DIRECTOR_MODEL and an optional CINEFORGE_DIRECTOR_KEY. For native Ollama chat set CINEFORGE_DIRECTOR_FORMAT to `ollama`. Otherwise use the OpenAI-compatible chat response format. Only choose provider mode when it is appropriate to share that prompt with the configured host. Keep credentials outside the repository. The renderer works offline.

## Direct and review a rescue film

Open **Review → Open Northwell rescue** for the fictional 60-second cut. Use **Plan story JSON** to turn a structured brief into editable shots. See the [Phase 3C guide](docs/PHASE3C.md) for graphics, camera tracking, individual shot recovery, evidence and known limits.

```sh
python -m engine templates/northwell/project.json scratch-outputs/Northwell.mp4
python -m scripts.verify_northwell scratch-outputs
```

## Render the Phase 2 documentary

Open **Add scene → Full cut** for a new copy of the Meridian project, or run the standalone command below after installing the Python requirements and external tools. The fictional 40-second cut uses 480 Blender frames at 640 × 360 and 12 fps. A clean render creates three editable scenes. Use [the reproduction guide](docs/PHASE2.md) for individual projects, contact sheets, benchmarks and model import.

```sh
python -m engine templates/phase2/D.json scratch-outputs/D.mp4
```

## Edit and render

- Open the project name to create, rename, open, save a copy, restore a revision or download a package. Editing autosaves to SQLite. Wait for **Saved locally** before closing. The project switcher is also accessible in Settings on narrow displays.
- For an archival project choose **Script → Photo screenplay**, then paste or import plain text. Use a line beginning with # for a chapter and one line per scene. **Build storyboard** uses offline rules. Review the proposal, then choose **Replace timeline** to apply it. Storyboard narration is text. Replace any stale voice recording after changing the script.
- In **Assets**, import trusted local files with a source and licence. Select a photo, model or MP4 and choose **Add as scene**. Audio can replace the selected voice or become the music bed. The importer reuses identical files by SHA-256.
- In **Editor**, use **Add scene** to insert a template or library visual after the selection. Drag scene rows or video clips to reorder. Drag the right edge to adjust duration. The timeline ruler scrubs, Space plays or pauses, arrows step by frame, S splits, Ctrl/Cmd+D duplicates and Ctrl/Cmd+Z undoes. Timeline locks apply to direct lane edits.
- Inspector controls change duration, movement, lens and lighting. Open its menu for source links, JSON instructions, visual replacement or a single-frame render. **Shot sequence** adds camera changes at the playhead. The WebGL viewport approximates blocking. Check the Blender result for actual geometry, framing and materials.
- Select a waveform to trim or replace narration and mix audio. Recording requires an available microphone, browser permission and localhost or HTTPS. The export applies compression, optional normalization, noise reduction and music ducking. The browser mix is approximate.
- **Export** renders the full timeline, a scene or an inclusive zero-based frame range. Output settings in this dialog apply to one job. **Settings** changes project defaults. **Renders** exposes progress, cancellation, retry, playback, MP4 and SRT. Retry uses the saved job snapshot. Start a new export to include subsequent edits.

## Standalone engine and remote machines

```sh
python -m engine templates/flight.json flight.mp4
python -m engine templates/blocking.json blocking.mp4
python -m scripts.contracts
```

The headless entry point accepts a Project JSON or a Render JSON wrapping a project, optional scene_id and optional first/last frame indices. See [schemas](schemas) and [operating notes](docs/OPERATIONS.md). The server exposes interactive API documentation at /docs.

Download a project package, copy it to another trusted machine with the same code and rendering tools, and run the worker there. Use separate data roots for the editor and other workers.

```sh
python -m workers.render CineForge.zip movie.mp4 --profile 720p
python -m workers.render --watch shared-jobs
```

For the watch command, copy a package into the shared folder with a temporary name and atomically rename it to a unique name ending in .ready.zip. The worker claims it, validates assets, and writes MP4 and SRT alongside it. A successful package ends in .done.zip. A failure leaves .failed.zip and a diagnostic. After a machine crash, confirm the old worker has stopped before renaming a stranded .working.zip back to .ready.zip. Reuse the same worker data root for cached frames. No public upload endpoint or cluster manager is needed.

## Development and tests

Use `python -m uvicorn apps.api.main:app --port 8765` and `npm --prefix apps/studio run dev` in separate shells for hot reload. For tests, activate the Python environment first. Build the production UI before Playwright. Set CHROMIUM_BIN to an installed Chromium executable or install Playwright Chromium from apps/studio with `npx playwright install chromium`.

```sh
ruff check
python -m pytest -q
npm --prefix apps/studio test
npm --prefix apps/studio run build
npm --prefix apps/studio run e2e
python -m scripts.check_profiles scratch-outputs
```

The final command is a longer optional workload test. It encodes a repeating ten-minute test and short clips at all delivery sizes. Test output is disposable.

[Release verification](docs/STATUS.md) · [Operation and data flow](docs/OPERATIONS.md) · [Licences and provenance](docs/LICENCES.md)

## Repository checks

Run from the checkout containing `.cineforge-root`. Enable the optional local guard with `git config --local core.hooksPath .githooks` if you have no existing hooks. The Git root contains one Python distribution and one npm package in apps/studio. Only synthetic trees under tests/fixtures/repository are exempt from source layout checks. See [the recovery inventory](docs/REPOSITORY_RECOVERY.md).
