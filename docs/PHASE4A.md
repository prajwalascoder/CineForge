# Phase 4A • The Seventh File

The 28-second study follows Iris Vale from a corridor into a records office. She picks up a file with both hands, sits, scans the document and pauses. All nine camera angles share one continuous Blender scene. The film is fictional, silent and procedurally animated. The viewer sees a stylized faceless investigator. No external motion capture or human model is included.

## Test on an Intel Mac

Install Xcode Command Line Tools with `xcode-select --install` if needed. Install the **Intel** release of [Blender 4.5 LTS](https://www.blender.org/download/lts/4-5/) in Applications. The studio discovers the executable and runs it in the background. The following example assumes Homebrew, a macOS release supported by those tools and an Intel build of Node 24. The runtime also works with the equivalent official Python and Node installers. FFmpeg needs libx264, AAC and FFprobe.

```sh
brew install python@3.12 node@24 ffmpeg
export PATH="$(brew --prefix node@24)/bin:$PATH"
git clone https://github.com/prajwalascoder/CineForge.git
cd CineForge
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix apps/studio ci
npm --prefix apps/studio run build
python -m scripts.build_viewport
python -m engine probe
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

For an existing clone, run `git pull --ff-only` in its root and repeat the install and build steps. Stop the server with Ctrl+C. For subsequent sessions activate the environment and run only the final command. If detection fails, set BLENDER_BIN to the full executable path before starting Python. Linux and Windows use the same Python commands after installing the tools in [the setup guide](../README.md). Windows PowerShell activates with `.venv\Scripts\Activate.ps1`. Use a C++17 compiler for the optional viewport. Windows builds can run in a Visual Studio developer shell. The script writes a local native library, so rebuild it on each new machine. Registered engines in the probe are scheduling candidates. EEVEE still needs to pass a headless draw test.

## Use CineForge

1. Open [CineForge Studio](http://127.0.0.1:3000) and choose **Review → Characters**. Select a cast portrait. Change clothing, colour or accessories. **Save revision** records a new snapshot. **Save copy** creates a different identity. The included portraits represent the original versions.
2. Choose **Front, side, rear** and **Render screen test**. Follow the actual frame count and play the MP4 in **Renders**. Choose **Open as project** for a separate editable scene. Use **Apply to project** to update a matching identity. Older projects retain their embedded snapshots.
3. For the complete film, choose **Review → Characters → Open The Seventh File**. Use **Export** at Preview, CPU and 24 fps. Start with frames 360–383 to inspect the grip. Then export the whole project. **Review** has its own 12 fps proxy cache. The GUI can fall back to Cycles if the viewport helper is absent.
4. Import a trusted licensed motion through **Assets**. Set the source, licence, commercial rights and correct up axis. In **Characters**, choose **Imported action**, an asset and its active or named action. Set start, stop, speed, looping or root lock. For unusual naming, the optional JSON maps source names to Atlas joints, for example `{"hip_ctrl":"Pelvis","upperarm_l":"Arm.L"}`. Incompatible files produce a failed render with diagnostics. The library does not independently establish your usage rights.

## Reproduce from the repository root

```sh
python -m scripts.build_viewport
python -m scripts.phase4 --portraits
mkdir -p scratch-outputs/Phase4A
python -m engine templates/phase4/views.json scratch-outputs/Phase4A/Studio-views.mp4
python -m engine templates/phase4/locomotion.json scratch-outputs/Phase4A/Motion-studies.mp4
python -m engine templates/phase4/file07.json scratch-outputs/Phase4A/The-Seventh-File.mp4
python -m scripts.verify_phase4 scratch-outputs/Phase4A
python -m scripts.verify_movement scratch-outputs/Phase4A
python -m pytest -q
npm --prefix apps/studio test
npm --prefix apps/studio run e2e
```

The optional regeneration step overwrites the supplied project templates. Rerunning an export validates and reuses complete cached frames. The verification command checks the office and view exports in the same data directory, copies editable scenes and generates boards. To compare the earlier film, append a second argument pointing at a Phase 3 delivery containing A.mp4, Blender/A.blend and Projects/A.json. Playwright uses its installed Chromium or CHROMIUM_BIN. To exercise motion interchange in isolation use this background-only diagnostic with the Blender executable on PATH.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_motion.py -- scratch-outputs/interchange
```

## Architecture and scope

- Versioned Character and Persona contracts live in engine/core/models.py. The local character catalogue stores one validated JSON per revision under CINEFORGE_HOME/characters. Rendering uses the embedded cast. The cache key includes all referenced identity settings. A character's build and height vary independently. Adult age is a styling cue, with grey hair for older adults. Eight clothing configurations share patterns, details and material swatches.
- Atlas extends the 15-bone Meridian bind pose to 45 bones. The added joints cover the root, neck, shoulders, toes, two links per digit and four baked IK references. The armature carries keyed pose transforms. Reopen the blend to edit actions and cuts. The limb solver is analytical with bounded reach and elbow and knee poles. The IK references record the solved performance. They are not an interactive reverse-foot control rig.
- Performance compiles authored links, prerequisites, possession, turns and movement into action tracks. Interruptions reshape a pending locomotion or gesture clip before baking. Contacts must finish. Timed head and arm gesture layers have independent envelopes and masks. The file drives both hands after the reach and stays with the torso as weight settles. Stair tests use a matching straight, four-step platform. These paths are calibrated for the illustrated set and actor.
- The asset importer supports BVH, FBX, GLB, embedded glTF and BLEND actions with an armature. It can inspect skeleton-only files. The retargeter validates axes, finite transforms, hierarchy and required limb chains, transfers rotations in rest space and scales hip displacement by thigh length. It can correct cyclic pose offsets. The original partial BVH route remains available for older Meridian scenes. The strict Atlas path requires a complete core body. Root lock removes horizontal travel. Use the motion category in the project and library tags to organize clips. Interchange tests use an authored 15-joint fixture. Real studio capture, arbitrary twist chains, differing rest poses, multiple source rigs, unbound actions and general NLA blending still need work.
- The CPU viewport evaluates the Blender armature, deformed meshes, props and cameras for each frame. It approximates lighting and materials. Set settings.viewport to false for Cycles. Renderer device probes, file inspection, rig checks and normal exports all run Blender in background mode. No Blender GUI or AI service is required.
- The rig uses fitted garments and a designed silhouette. Finger curling, shoe motion and the grip are approximations. The checker tests contact targets, selected mesh overlaps and sole heights. It cannot certify all collisions, cloth folds or individual fingertip contact. Specific phone, equipment, handshake and multi-person interaction clips, simulated cloth and photorealistic bodies remain outside this release. Preview validation was on CPU Linux. GPU, Windows and Intel macOS still need native testing.
