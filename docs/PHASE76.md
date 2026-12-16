# 7.6 · Recovering the picture and the performance

**Open.** The owner rejected the 7.5 visuals. The approved target remains the supplied Wyngx reference standard. No original reference set was available for a new side-by-side assessment in this checkout. This work does not authorize a production export or Phase 8.

## Evidence from the rejected material

The saved passage behind the 20-second edit has a 192-frame timeline. The earlier nine-second benchmark and the separate two-second highlands scene are different files. Their counts are recorded separately in [the environment audit](PHASE76_ENVIRONMENT.md) and [the rig study](PHASE76_RIGS.md). The local review folder includes the rejected contact sheet, a frame decoded at ten seconds, measurements of the passage and matched environment rerenders. Both the old and new locations are illustrations. The seed, measurements and equipment choreography carry no site-survey or historical authority.

| Question | Evidence | Finding and corrective work |
| --- | --- | --- |
| Why did people look segmented? | The long passage contained 1,183 mesh objects, 81 curves, 15 empties, 14 lights, five cameras, zero armatures and zero skin modifiers. The drysuit shell had 224 vertices, 194 faces, no weights or UVs and one flat-colour material. The separate older nine-second diver used 50 mesh objects and 14 pivots. | Rigid sections and small lofts defined the silhouette. There were no skin weights to correct. The legacy swimmer remains a disclosed preview. The fitted character uses one connected deforming garment surface and bone-mounted gear. |
| Did scale explain the appearance? | The previous helmet was 0.338 m across. The passage covered 28 m. No measured wearer, anatomical landmarks or surveyed cave were supplied. | No evidence of a universal unit error. Segment proportions and unverified fit were the problem. Keep metre scale, full-body inspection and fit-specific constraints. |
| Why did movement look mechanical? | The old root travelled at 0.657074–0.657097 m/s. The stage drove modular limbs through repeated trigonometric cycles and baked Bézier keys. The sample contains 46 actions without a deforming skeleton. | Dense keys preserved the uniform motion. Replace with supported retargeted clips or authored interaction-specific poses, foot support and grip targets. The original footage contains no ground walk from which to infer a walking drift measurement. |
| Why did the terrain read as a game set? | The old highlands repeated 2,019 plants from 16 variants of the same design. The valley floor had six faces and no UVs. Small calcite and flowstone examples had 72 and 29 faces. The passage itself already had 24,960 faces. | Repetition, surface structure, weak silhouettes and material choice dominated. Rebuild banks, vegetation, terrain erosion, deposits, exposed fractures and moisture response. The ridges still need stronger regional evidence. |
| Was the surface response credible? | The long scene contained 25 materials and zero photographic image maps. The original shader graph relied on tint and procedural variation. | Add reviewed photographic cloth, rock and sediment maps and audit UV usage. The separate D study adds photographic ferns and boulders. Real skin, region-specific flora and scanned Thai rock coverage remain open. |
| Did camera or rendering cause the failure? | The passage used 27, 26, 21, 25 and 23 mm lenses, CPU Cycles, 640 × 360 at 12 fps, four samples, two bounces and no diffuse bounce. AgX, exposure 0 and denoising were active. | Wide close cameras accentuated silhouettes. Weak bounce, noise and denoising removed shadow and texture detail. This was a preview. There is no evidence of an incorrect colour transform. Higher resolution cannot correct the missing rig. |
| Were scripts or generated images substituted? | The original program called the in-tree stage and the saved scene contained generated geometry, actual cameras, lights and keyed objects. | No evidence of unrestricted generated-code execution as the source. The new path still uses validated data and packaged Python. Imported scripts are disabled. |

## Implementation in the existing engine

- [Production gates](PHASE76_GATES.md) extend the current catalogue, director, compiler, FastAPI preflight and Studio. The same submission validation runs for CLI and queued renders. The strict path currently accepts a narrow class of reviewed static studio product shots. Character and generated set studies cannot clear it. An approved model and an approved shot are separate decisions.
- [Imported actors and motion](PHASE76_RIGS.md) covers the hierarchy audit, bind orientation, retargeted actions, stance correction, layering and optional real recorded walk. The recorded transfer has separate limitations. B, C and F use authored performance systems. There is no claim of captured diving or validated rescue technique.
- The field operator uses an adult MakeHuman base, a continuous fitted garment, separate rigid protective equipment, a covered head and articulated fingers. The garment replaces the original surface. Its small folds are modelled, without a garment simulation. Originals and provenance are in [the operator manifest](../assets/phase76-operator.json). A re-export may have different bytes and must be reviewed independently.
- The fitted solver evaluates the calibrated hierarchy in bind space, projects unreachable goals onto fixed-length chains, keys root, spine, neck and joints, and maintains quaternion continuity. B uses discrete planted changes of support, weight shifts and an independently led turn. C uses a two-handed target in prop space with anticipatory reach, a crouch and a carried load. The sole support sampler fits a plane to four corners plus the ankle on a static mesh. It rejects missing support, grades above 0.34 and more than 12 mm of local unevenness. The test lane is level. A load must start on a level patch. This is a placement check without a dynamic balance or contact-force solve.
- F uses its own recovery, drive and glide timings, staggered leg motion, changing cadence, quadratic drag, depth curve, reducing amplitude near the restriction, a line-relative hand goal, fins, emitters and practical light. The prescribed depth is a buoyancy approximation. The route is independent of the walk. Air supply and equipment operation are outside this visual model.
- [The environment](PHASE76_ENVIRONMENT.md) uses a common 37 seed, metre coordinates, 1.35 m water datum and linked scatter meshes. The original water shader, refractive index, surface and submerged volume remain. The swimmer contributes a local wave and exhalation particles. Equal water hashes were measured on the unoccupied comparison set at four times. They cannot certify visual equivalence in a diver shot.
- [The material collection](PHASE76_MATERIALS.md) uses the [offline manifest](../assets/phase76-materials.json). It includes 23 files across six sets. Colour-space handling and geometric UV distortion checks cover some failure modes. The terrain uses triplanar sampling, roughness and height-derived bump. Equipment materials are partly procedural. Texture size and anisotropy thresholds are screening tools.
- The 30-second edit uses the existing director and compiler. Its five parts last 4, 4.5, 6.5, 5 and 10 seconds. The walk begins at x = −10 m, the load is collected at x = −7.57 m and the diver continues inside the same seeded flooded passage. It is an edited sequence with a time ellipsis for donning dive equipment. The last ten seconds reuse F's identical keyed scene. No in-between video, freeze frames or animated stills are used.

## Studio and local review

Start at the repository root with Python 3.12, Node 24, Blender 4.5 and FFmpeg installed per [README](../README.md). Use a new data home for experiments. A new home contains no licensed operator or maps. Keep it separate from existing personal projects.

```sh
source .venv/bin/activate
export CINEFORGE_HOME="$HOME/Movies/CineForge-work/bench-runtime"
python scripts/check_repository_integrity.py
python -m engine probe
npm --prefix apps/studio run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000. Use Assets to inspect, tag and document an imported model. Select a reviewed model and motion source in the model inspector. A baked, compatible rig supports action, category, speed, trim, loop and motion sequence controls. New upper-body actions take a start, fade and duration. A full-body action takes over from a chosen time. Unavailable clips, missing rights and unsupported rigs require correction. Fitted performances require a compatible field-suit export. Importing a different 163-bone model under that tag is insufficient.

For an illustrative cave use Generate with “An adult diver swims along a guide line through a flooded limestone cave”. Use the diver's world controls to choose a reviewed fitted performer and regenerate the plan. Verify that the plan names the selected model and swim action. Automatic resolution considers reviewed compatible suits. Without a match the legacy diver can still appear in a preview. An explicit missing or incompatible selection blocks generation. A production request keeps these studies blocked. Never grant approval to make a test run.

For the supplied review package open `Review.html` locally. Inspect the original clips at speed, pause and step through the contact intervals. Downloading or uploading model JSON is unnecessary. The gallery links the scene files and technical reports. Use a trusted Blender installation with automatic script execution disabled. The Studio operates locally even without external services.

## Outstanding artistic and engineering work

The operator is one covered adult with a stylised hard-surface kit. The tests do not establish believable facial expression, hair, skin scattering, clothing dynamics, realistic grip force, age and body variation, all joint limits or corrective shapes. Imported baked rigs support more appearances, subject to individual inspection. The recording is a short transfer check. A verified professional library of natural locomotion, load-bearing, crawling, climbing, swimming and rescue clips is missing. Layered FK, fixed-chain IK and solver correction do not yet provide a general animator-facing IK/FK switch. The dry walk can still read as measured or stiff. Planted boot roll and curled-finger silhouettes require close inspection.

Forest canopies and mountain profiles still have a synthetic appearance. The latest film camera uses a smoother drainage field and reduced peak displacement after the wide diagnostic exposed pointed ridges. Lighting still loses detail in the cave. Surveyed elevation, verified local rock scans, local flora and sufficient licensed site imagery are absent. Diver motion is a physical approximation. No finite sampling test can establish subframe clearance or guarantee an anatomically credible action. See the [execution report](PHASE76_TESTS.md) for observed failures and settings. Final rendering and temporal review on stronger hardware remain necessary.

## Reproducing the studies

Use a fresh writable study folder and its own Studio data home. Keep the supplied review files separate. Repeating a study in the same location can replace its project, scene, metrics and video. Before running any study, put the operator and the reviewed photographic files in the new assets folder. In Studio import that exact operator with the tag `field-suit`. Record the actual commercial-use decision after reviewing the source. Production approval must remain off. A CLI-only first import defaults to unknown rights, which will block later cave work. Check any duplicate record against the source digest.

The optional research commands use the same scene models, Cycles stage, frame cache and compositor as the application. They do not download anything. Use local files whose provenance and terms you have reviewed. `OUT` is the folder containing `assets/Field-operator.blend` and the named photographic maps. A new library assigns its own model IDs. Generate the projects again in that library. Import the operator, review the commercial rights and verify the tag `field-suit` before generating a cinematic cave study. The terms for the base, suit and photographs are documented separately. Leave production approval pending.

```sh
export OUT="$HOME/Movies/CineForge-work"
export CINEFORGE_HOME="$OUT/bench-runtime"
python -m scripts.import_materials "$OUT/assets" --check
python -m scripts.study_performance "$OUT" inspect
python -m scripts.study_performance "$OUT" stride
python -m scripts.study_performance "$OUT" lift
python -m scripts.study_performance "$OUT" deformation
python -m scripts.study_performance "$OUT" swim
python -m scripts.study_performance "$OUT" sequence
for study in stride lift swim
do
  blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P scripts/inspect_performance.py -- "$OUT/$study/scene.blend" --out "$OUT/$study/audit.json"
done
for study in stride lift
do
  blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P scripts/inspect_balance.py -- "$OUT/$study/scene.blend" --out "$OUT/$study/balance.json"
done
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P scripts/inspect_clearance.py -- "$OUT/swim/scene.blend" --out "$OUT/swim/clearance.json"
python -m scripts.review_phase76 "$OUT"
```

See [D and E reproduction](PHASE76_ENVIRONMENT.md) for the two lighting passes. The standalone operator library contains Blender data blocks for append or import. Use the inspection scene to open an already staged character. If rebuilding the library, use a fresh empty output area. The fitting script accepts only the exact source hash in the manifest and the three verified textile maps. Place the reviewed local GLB at `$NEW/assets/form.glb` and the maps alongside it, then run the following command. The fitting step has no rendering or network access.

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P scripts/fit_field_suit.py -- "$NEW/assets"
```

The photographer and source pages are pinned in the material manifest. The [Innerscene / MakeHuman listing](https://www.innerscene.com/tools/library/3d-parts/male-base-mesh-3d-person-rigged-a-pose-380e6d89) and the embedded notice identify the source as CC0. The response ETag matched the measured MD5. The listing's separate hash field has an unspecified algorithm and differs from the measured SHA-256. The manifest pins the bytes observed twice. There is no automatic importer for that URL. The [CMU capture attribution and independent conversion details](PHASE76_RIGS.md#recorded-walking-study) apply only to the separate transfer example. The review bundle excludes the original base form, raw BVH and cached downloads.


For the short edit keep the five scene caches and set `SCORE` to the original 20-second stereo WAV. The recut checks that the cached Blender files match the master. The verifier decodes the videos, checks frame counts, cadence and saved scene checksums, inspects the stills and writes the gallery. Complete the D and E diagnostics before verifying. A rebuilt Blender library may be byte-different. Review and record any new revision separately. The verifier binds to the operator digest measured in this run.

```sh
python -m scripts.short_recovery "$OUT" "$SCORE"
python -m scripts.verify_recovery "$OUT"
```

The local ZIP is the selected review package. The working area also contains unbundled inputs, audit files and a private runtime. Keep that directory local.
