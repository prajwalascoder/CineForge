# CineForge motion and lighting studies

These fictional shots extend the Phase 2 stage alongside the newer Northwell director. The three unvoiced stories use only original geometry and authored motion. See [the visual audit](../PHASE_3_VISUAL_AUDIT.md) and [rights record](../assets/phase3-licences.json).

| Study | Length | Set and action |
|---|---:|---|
| A • After hours | 21 s | Mara traverses a corridor, pushes open a door, crosses the office, steps around a chair, sits and reaches for a mouse. Eight cameras share the same animated set. |
| B • First light | 12 s | The generic M-07 accelerates, rotates, climbs, stows the gear and turns. Three cameras track it. The trajectory is illustrative. |
| C • Alignment | 5 s | A fan turns and separates on inspection rails. A detail move cuts to the full assembly. |

## Run from source

Use Python 3.12, Blender 4.5 LTS, FFmpeg and FFprobe on PATH. BLENDER_BIN overrides Blender discovery. FFmpeg needs libx264 and AAC. A C++17 compiler is needed only for the optional CPU viewport. Run these commands from the repository root. On Windows use PowerShell in a Visual Studio developer environment and activate with .venv\Scripts\Activate.ps1. The build script also accepts CXX as a compiler executable name.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m engine probe
python -m scripts.build_viewport
python -m scripts.phase3
mkdir -p scratch-outputs/Phase3/Proofs
python -m engine templates/phase3/A-proof.json scratch-outputs/Phase3/A-proof.mp4
python -m engine templates/phase3/B-proof.json scratch-outputs/Phase3/B-proof.mp4
python -m engine templates/phase3/C-proof.json scratch-outputs/Phase3/C-proof.mp4
python -m engine templates/phase3/A.json scratch-outputs/Phase3/A.mp4
python -m engine templates/phase3/B.json scratch-outputs/Phase3/B.mp4
python -m engine templates/phase3/C.json scratch-outputs/Phase3/C.mp4
python -m scripts.verify_phase3 scratch-outputs/Phase3
python -m pytest -q
```

The proof requests select one frame each. They use Cycles, denoising, eight samples, 24 fps timing and 1280 × 720 output. The command-line encoder puts each in a one-frame MP4. The verifier copies the unencoded JPEGs from the cache if available. For the comparisons point the optional second argument at a folder containing the Phase 2 A.mp4, B.mp4 and C.mp4. Use the same data directory for rendering and verification.

```sh
python -m scripts.verify_phase3 scratch-outputs/Phase3 scratch-outputs/Phase2
python -m scripts.lighting_board scratch-outputs/Phase3 scratch-outputs/Phase2
```

If the earlier editable office project is available, place A.json and A.blend from Phase 2 alongside the earlier MP4s. Compare the actual first walking actions with this optional Blender command.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/compare_walk.py -- scratch-outputs/Phase2 scratch-outputs/Phase3
```

The report samples both roots at 12 Hz, rounds action endpoints to the nearest sample and includes one extra speed interval on each side. It measures the change in forward speed over one twelfth of a second and the side-to-side range in rig space. The walks have different lengths and stopping points. The report measures the authored motion, with no reference capture to establish human accuracy.

The authoring script overwrites the six study templates. Make changes in a copy. A project is a normal validated CineForge Project. Each proof wraps one in Render with zero-based inclusive first and last fields. After a stopped render, rerun the same command. The engine validates cached frames and requests missing ones. To repair a range set refresh to true on a Render with first and last, then resume the original export.

## Preview and production

All geometry, rigs, material graphs, animation curves and camera markers are constructed in Blender. The saved blend files remain Cycles scenes. Overlays and the last display trim are added by CineForge. Opening the blend alone does not show the illustration badge.

- The supplied MP4 projects set settings.viewport to true. The small optional C++17 rasterizer receives Blender's evaluated meshes, pose deformations, camera and object transforms for every frame. It clips triangles at the near plane, interpolates normals with perspective correction, resolves four coverage samples, and approximates shadows, contact, atmospheric perspective, metal reflection and local lighting. It requires no graphics context. It applies a custom display curve and uses a simpler sky. It omits path traced reflections, optical defocus, motion blur, volumetrics and texture maps. The map, HDRI and projection combinations are rejected during validation. Use the viewport for the original procedural sets.
- For the physically shaded route, set viewport to false. Choose Preview for 640 × 360, 720p for director review, 1080p for cinematic output, 1440p or 4K for larger masters. Settings.preset chooses 2, 8, 32, 48 and 64 samples respectively. Set fps to 24 or 30 for production. Set camera.aperture to a positive f-stop and motion_blur to true as needed. The GPU option checks actual device availability in Blender. EEVEE has a separate headless draw probe. CPU is the tested target here.
- Example of a full-quality project conversion using the original cuts and timing follows.

```sh
python -c "from pathlib import Path; from engine.core.models import Project,Settings; p=Project.model_validate_json(Path('templates/phase3/A.json').read_bytes()); p.settings=Settings.preset('1080p',fps=24,samples=32,motion_blur=True); Path('scratch-outputs/production.json').write_text(p.model_dump_json(indent=2))"
python -m engine scratch-outputs/production.json scratch-outputs/production.mp4
```

## Authoring controls

A scene opts in with film. The original preview shader remains available to scenes without this field. Turn the field on for an entire continuous stage. Asset IDs, character wardrobe, object positions and lighting are then shared by all shot markers.

- Lighting rig names are investigation, daylight, corporate, factory, underground, sunset, overcast, city, airfield and product. Interior rigs place windows, practical sources and wall fixtures at the office coordinates. Factory lighting follows the inspection bay. Sky keys use orientation, angular size, power and ambient strength. HDRIs plug into the existing world input. Volumetric density is intended for the higher profiles.
- Themes are neutral, investigative, historical, aviation, geopolitical and engineering. AgX handles exposure, balance and bright highlights on the Cycles path. The display trim controls contrast, saturation, shadow lift, highlight compression and optional bloom, vignette and deterministic grain. The proofs cover the investigative, aviation and engineering themes.
- Set film.surfaces by object ID. Each override replaces that object's entire material assignment. Maps take imported raster IDs under albedo, normal, metallic, roughness, ao and height. The mesh needs UVs. Height uses bump mapping. An explicit transmission weight supports glass. The original procedural stage also uses textured stone, timber and clothing, roughness variation and coated paint.
- Asset inspection records polygons, embedded texture sizes, material and armature metadata. Trivial newly imported meshes with at most 12 faces are marked as placeholders. Other assets start unrated. PUT /api/assets/{id}/quality accepts quality, material_quality and rig_quality. Classifications are placeholder, background, midground, hero or unrated. Production rejects explicitly flagged placeholders and cube or sphere stand-ins. An unrated asset still needs human review. Existing imports are not retroactively inspected.
- In engine.director.blocking, Performance links check entry pose, dependencies, transition time, walking speed and office alignment. The resulting tracks are ordinary editable cues. Forward motion uses a speed ramp, alternating stance and swing, planted targets, ankle roll, knee IK, hip transfer and counter-rotation. Reach solves a two-link arm toward the handle, mouse, keyboard, document or an explicit world point. A Grip on a prop can bake its pose to either hand, relative to the wrist. Import cleared BVH motion via the existing asset workflow and use clip_id for a mapped biped. The studies use procedural performance only.
- Spline tracks use cubic Hermite tangents in seconds. Ease is quintic. Set follow_path on a moving vehicle to align the heading with the tangent and drive wheel travel. Aircraft can also pitch and bank. A rotation track takes precedence. Cars and trucks have a sprung body with a small distance-dependent bounce. A set track on the wind channel moves office blind slats. Camera control adds a quadratic Bézier control point. Lag is expressed in seconds. The optional compose flag on an unpositioned camera samples the start, midpoint and end of a cut, tests candidate rays against actual geometry, then scores visibility, scale, headroom, lead space, thirds, background separation and tilt. The selector rejects paths when all tested candidates are obstructed. A specified position remains authoritative. The three demo edits use authored angles. The vehicle template exercises selection.
- engine.director.sequence.sequence allocates cut times by role, emphasis, movement, detail and pace, and catches repeated framing or explicit tracking reversals. engine.director.studies.tableau exposes room, corridor, computer, document, interaction, vehicle, aircraft, industrial, engineering and geography. The cast function returns investigator, engineer or archivist. Include the relevant characters when creating a Project.

## Boundaries

These are original stylized illustrations. The three films target motion review and are deliberately silent. The terrain still has angular outlines. Distant trees are simple proxies. The low-sample proofs retain some mottling. The actor has a limited skeleton and rigid fingers. The handle is pushed and then released as the door swings. The chair, door and desktop targets are specific to this office. The seated pose is calibrated to Mara. There is no universal furniture collision solver, cloth simulation, finger grasp solver, arbitrary mocap blending or general stair traversal. Contact checks compare bone-derived points with authored targets. They cannot certify every surface. Wind, air particles and bounded smoke are stylized effects. There is no fluid simulation. Automatic composition is sampled, so manual review remains necessary. Production-length 1080p and 4K exports, alternate operating systems and GPU acceleration have not been benchmarked here.
