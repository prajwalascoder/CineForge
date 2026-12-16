# Phase 7.6 imported performers and recorded motion

## Audit and scope

The inspected Phase 7.5 cave study had 1,296 objects, no armatures and no skin modifiers on the diver. The diver's 79 descendants included 50 mesh objects and 14 pivots. The diver's meshes totaled 6,424 vertices when repeated mesh data was counted per instance. Its 108 frames at 12 fps and four Cycles samples showed a segmented figure. That scene fails the production character requirement. The new transfer path applies to independent imported performers. A separate fitted performance module handles the authored rescue exercises.

The existing model importer now records `skin_audit`, `shape_keys` and failures in `rig_issues`. It checks deform group membership, weight sums within 0.02 of one, influence counts, wholly rigid skins, detached components inside each mesh, missing armature links and rigid accessories attached through a bone or a bone-mounted ancestor. It records the number of unused deform bones and shape animation curves. An armature-only source receives `clip`. Missing or contradictory bindings receive `failed`. Additional mesh islands or more than eight influences require `review`. Separate eyes, clothing and UV splits can be legitimate. A `pass` still requires deformation, wardrobe, rights and shot review. The report does not grade facial performance or infer topology quality from vertex counts.

## Transfer

A reviewed actor needs a single upright armature, a bound mesh, and a baked FK export without active control constraints. Import a separate clip, choose the action, trim and speed, and select locomotion only for flat-ground walks. Studio's renderer calls `imports.place_character`, which retains source materials, centres the actor, resolves left/right orientation and normalizes total dressed height to 1.78 m before object scaling.

- The inspector and automatic clip matcher share humanoid roles. The retargeter checks 15 core joints, parent chains, axis orientation, finite transforms, bone lengths and scale. It rejects ambiguous joint roles. The old partial BVH preview remains available for the legacy mannequin.
- Mixamo-style namespaces, MakeHuman split limbs and Rigify-style baked DEF names are supported. The Rigify test checks a named hierarchy. Active Rigify controls, widgets and constraint drivers require an external bake. No restricted platform access is involved.
- Evaluated world rotations include unmapped intermediate bones. Segment directions correct differences between relaxed, T and A rest poses. Trajectory scale follows thigh and shin lengths, and stage tracks survive in-place playback. Loop blending uses quaternion interpolation with hemisphere continuity. Flat-ground loops remove accumulated hip-height drift.
- Locomotion measures sustained slow ankle intervals below 0.24 m/s, interpolates hip-height offsets capped at 12 cm and applies non-stretch IK with sampled foot orientation. A candidate drag over 8.5 cm is excluded. The armature stores measured horizontal ankle drift before and after correction, contact count and a review flag for absent contacts or residual drift over 15 mm. These are ankle measurements within detected intervals. Heel and toe contact, boot clipping, gait realism and hand placement still need review.

## Measured checks

On Blender 4.5.17 LTS, `scripts/check_motion.py` generated a 15-joint authored fixture, exported four formats and transferred a trimmed, speed-adjusted, blended loop over 48 frames. The baseline and updated transfers both cleared the existing assertions.

| Source | Travel, m | Left arm range, rad |
| --- | ---: | ---: |
| BLEND | 0.30987 | 0.41179 |
| BVH | 0.31020 | 0.41095 |
| FBX | 0.31020 | 0.40709 |
| GLB | 0.31020 | 0.41095 |

Six scoped tests passed in 35.21 seconds with one Starlette test client deprecation warning. These include a weighted synthetic strip on a rotated, differently sized Mixamo-style receiving armature, shape key detection, duplicate-action reuse, authored path preservation, unweighted and unnormalized vertex rejection, a conflicting head-to-foot remap and the earlier partial BVH render. The strip is a technical fixture only.

```sh
python -m pytest -q tests/test_rig76.py tests/test_assets5.py::test_skeleton_classification tests/test_assets5.py::test_retarget_scope tests/test_phase2.py::test_model_and_bvh
```

## Optional nonlinear animation for imported performers

Choose a compatible imported performer and base motion in Studio. Add up to eight further clips in **Motion sequence**. Times are seconds from the start of the scene, rounded to the nearest output frame. The base clip's category determines whether to run the flat-ground stance pass. Single-clip, Atlas and dedicated fitted performance workflows keep their existing paths. Layered transfers require an imported, skinned actor.

- **Full body** starts after frame zero. The new clip crossfades over the preceding body clip for the chosen fade, then takes over until the next cue or the end of the scene. The preceding clip needs enough material to cover the entire transition. An explicit zero fade makes a cut. The two clips' local travel increments blend through the transition, preserving the actor's accumulated position.
- **Upper body** starts at its selected time and requires a duration covering the fade at each end. It replaces compatible spine, neck, head, shoulder, arm and hand channels over the underlying body motion. Pelvis, feet, legs, toes and root travel remain on the body track. This is a replacement mask, with no additive or per-finger layer mixer.
- Give each crossfade space to complete. Separate upper-body windows and allow at least two sampled frames per strip. Choose a sufficient source range or enable looping explicitly. Each clip has its own trim, action and playback speed. Loop blending adjusts the seam in that source. The layer fade controls its transition against other sources.
- Preflight verifies each source's bytes, commercial rights, skeletal compatibility, mapping, timing and coverage. Every source participates in catalogue usage, shot cache invalidation and the headless job. Production approval remains blocked for these motion studies.

The editable Blender scene stores a separate nonlinear animation (NLA) track per retargeted take. The placement object carries the integrated trajectory. For locomotion, the stance pass measures the mixed pose and attaches foot IK afterward. Editing the strips manually in Blender does not recompute the trajectory or IK. Regenerate the take through CineForge after timing changes. Arbitrary additive stacks, automatic beat synchronization and transition matching by gait phase are outside this implementation.

The scoped run of `python -m pytest -q tests/test_motion_layers76.py tests/test_rig76.py tests/test_production_gates.py tests/test_assets5.py::test_retarget_scope` passed 14 tests in 49.11 seconds. A further two-test rerun verified the serialized Blender job without invoking a renderer. The one-thread Blender test saved and reopened three strips on an authored weighted fixture. Across frames 12–16 at 24 fps, a left arm transitioned from +0.470 to −0.600 radians, passing through −0.073 radians at frame 14. A later upper-body cue reached +1.2 radians with the leg remaining at +0.25 radians despite the source's +1.4 radian leg pose. A second layered locomotion fixture measured 0.107 mm peak horizontal ankle drift. These are technical fixture checks. No rendered multi-clip visual benchmark or human approval is claimed.

## Production preflight

A fresh isolated library containing a checksum-verified copy of the revised fitted operator accepted the stride preview. With 1080p production settings, the production-check endpoint returned seven blockers and left visual approval pending. Direct compilation independently refused the preview asset. No asset was promoted or modified in the source library.

The gate now checks for native animation and control constraints even when the shot specifies no separate clip. Imported performers require skin evidence, compatible joint ancestry and an FK export. Fitted performance also checks the required joint names and the stored fit identifier when available. The Blender stage checks the actual fit identifier again. Reimport legacy actors with missing skin evidence. Exported studies with a trimmed, nonlooping action that finishes before the final frame must shorten the shot or enable a deliberate loop.

Twelve scoped metadata and gate tests passed in 11.39 seconds. A single-threaded Blender audit without rendering verified that skeletal channels resolved on the four local interchange fixtures and that an unrelated pose channel was rejected.

## Recorded walking study

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. The [CMU Graphics Lab FAQ](https://mocap.cs.cmu.edu/faqs.php) permits adapting the capture. [CMU's resources page](https://mocap.cs.cmu.edu/resources.php) identifies the independent BVH conversion. The [Shriinivas mirror and conversion notice](https://github.com/Shriinivas/cmubvh/tree/3bc9c75c481ac6e622f3c378369b293d8de9be45) credits the conversion to Bruce and documents no additional use restriction. The [subject 07 index](https://github.com/Shriinivas/cmubvh/tree/3bc9c75c481ac6e622f3c378369b293d8de9be45/Sequence-001-009/07) identifies take 01 as walking. This is a local validation exercise. No raw motion, fitted mesh, catalogue entry, automatic acquisition or approval is included in source.

| Evidence | Value |
| --- | --- |
| [Pinned archive](https://raw.githubusercontent.com/Shriinivas/cmubvh/3bc9c75c481ac6e622f3c378369b293d8de9be45/Sequence-001-009/07/Data/07_01.zip) | 86,652 bytes, verified Git blob `07d175b212eca3c382257afca94d13dff52538a6` |
| Archive SHA-256 | `3df5d6d12896a661c44e5deb40c50cfd3db4d6303b2a4711f4e87f2a9b528ddd` |
| 07_01.bvh | 241,649 bytes, 317 frames at 0.0083333 s per sample |
| BVH SHA-256 | `f8d82ea6ed1aab0cb7d9ee680f476b65471e2322e1da84add8a8527a2cb0b9a2` |
| Original fitted operator SHA-256 | `d13bbd9444bea955ca95751174b5ba128f6111baa518d16781958cb62b4a1fb8` |
| Revised operator SHA-256 | `772f27f7b6ee6934cbf00f5a4756b467204deee0d606f6a5e9bb6905a06864a8` |

The local study uses the fitted Innerscene / MakeHuman actor, Rob Tuytel / Poly Haven textile and CineForge equipment. Blender measured one connected skin with 53,514 vertices, no missing or unnormalized weights, up to four influences and 163 deform bones. The original suit has 49 attached mesh accessories. The revised suit has 56. The recorded walk starts at 0.5 s and samples 36 poses at 24 fps. It transfers 21 shared joints. Over three detected contact intervals, peak horizontal ankle displacement fell from 34.07 mm to 1.62 mm after IK. The revised operator reproduced the result in a separate measurement-only run.

The original suit was rendered under studio lights in Cycles at 480 × 384, four samples and two bounces. FFprobe measured 1.500 s at 24 fps. FFmpeg decoded 36 distinct frames. Blender logged a total of 251.95 seconds across the 36 frame renders with four CPU threads while other render jobs were active. This excludes setup and encoding. Inspection revealed stiff gloved fingers, rear harness separation and occasional boot intersection with the floor. This is an unapproved movement study. The exercise does not establish production quality, terrain following, facial animation, speech synchronization or general hand-to-prop contact. The recorded walk is independent of the authored rescue animations.

With an authorized local fitted character and the verified BVH, run the optional study from the repository root. Append `--measure-only` for telemetry without images. The helper performs no downloads.

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python tests/blender_walk76.py -- "$FIT" "$BVH" "$OUT"
ffmpeg -framerate 24 -i "$OUT/walk-%02d.png" -frames:v 36 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags faststart "$OUT/walk.mp4"
```
