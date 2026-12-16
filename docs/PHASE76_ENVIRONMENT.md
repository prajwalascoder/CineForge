# Phase 7.6 environment review

Benchmarks D and E remain **open for human review**. The studies depict an invented mountain forest and connected flooded limestone cave. They use the existing Blender stage and a shared world. No site survey, species inventory, geographical elevation model or historical reconstruction was supplied.

## Why the earlier images failed

Inspection of the saved Phase 7.5 highlands and Thailand Blender scenes found 2,019 and 888 linked copies of one shrub design respectively. The highlands used 16 mesh variants and the cave used 10. Repeated triangular leaf clusters remained visible at both distances. A six-face valley floor had no UV layer. A repeated 72-face rock and 29-face flowstone had little silhouette variation. Neither file contained photographic texture images. The main mineral shader derived pigment and bump from the same noise field with uniform roughness. These issues survived changes in lighting.

Both previews used denoised four-sample Cycles, zero diffuse bounces, AgX and zero exposure compensation. These choices further suppressed dark surface detail. The highlands used a 24 mm lens across 24 frames. The 108-frame rescue used 27, 29 and 23 mm lenses. Neither had an animated armature. The matched comparisons below use the highlands file for all four old views to isolate the environment without a diver.

## Revised set

- The shared terrain and entrance functions retain a fixed approach at 1.52 m for the centre 2.9 m of the lane. Seeded banks, sediment margins, gullies, attached roots and a broken cliff lip connect it to the cave. Terrain tiles share edge positions. A distance blend approximates haze.
- The biome field combines slope, altitude, soil, moisture and patch density. Linked Blender meshes share geometry across broadleaf trees, folded arum leaves, ferns and grass tufts. The full vista contains 952 such instances from 46 meshes. Close vegetation uses finer geometry. The existing road, valley and aircraft environments retain their own generators.
- The chamber sweep has 40,560 faces, up from 24,960. The escarpment has 9,984, up from 5,040. The valley floor has 18,544 and the ridge tiles total 125,440. Irregular roof deposits, floor deposits, talus and warped layers vary at several scales. Four hashes of the evaluated 17,600-face Floodline vertex coordinates matched the original at frames 0, 6, 12 and 23. This checks sampled geometry only.
- The saved-scene audit covered named terrain, plant, water and cave surface meshes, counting linked objects once. Of 104 previous meshes, 59 had no UV layer. All 113 revised meshes checked had material slots, nonempty UV layers, finite coordinates and positive face areas. This check leaves texture distortion, seams and intersections for separate inspection.
- Reviewed rock and mud maps use shared warped world coordinates and blended box projection. The saved study packs all six 1K JPEGs. Albedo uses sRGB. Roughness and height use Non-Color. Wetness modifies tone and roughness. Height feeds bump shading. The optional procedural fallback provides layout previews.

The [National Park Service overview of speleothems](https://www.nps.gov/subjects/caves/speleothems.htm) informed placement of ceiling and floor deposits. The [National Park Service cave and karst plate](https://www.nps.gov/subjects/caves/upload/2014_caveandkarstnpsPoster_LRes.pdf#page=2) provides general context. Site-specific photo matching remains outstanding. The material references were [Rock Face](https://polyhaven.com/a/rock_face) by Greg Zaal and Dario Barresi and [Brown Mud Leaves 01](https://polyhaven.com/a/brown_mud_leaves_01) by Rob Tuytel under [CC0](https://polyhaven.com/license). See `assets/phase76-materials.json` for file hashes, sources, roles and sizes. The study uses photographic maps on generated meshes. Scanned rock geometry is still missing.

## Reproduction

Use the project environment and the previously saved Phase 7.5 highlands study. Supply the six locally reviewed files listed in the manifest. The preparation helper verifies their hashes, sizes and licences before registration and writes a project with library asset IDs. It does no network acquisition. The benchmark invokes the stage directly to keep the camera, profile and frame constant. The original comparison used a first-pass 7.6 sky and mountain treatment. The current generator includes a later revision to the ridges. To reproduce the full progression, the commands below replay the earlier 7.6 set from its saved Blender file. If that file is unavailable, replace `--previous "$SOURCE/revised/environment.blend"` with `--terrain-maps "$QA/terrain_maps.json"` to generate all four views with the current code.

```sh
export CINEFORGE_HOME="$HOME/Movies/CineForge-76/runtime-env"
SOURCE="$HOME/Movies/CineForge-76/environment"
QA="$HOME/Movies/CineForge-76/environment-repeat"
OLD="$HOME/Movies/CineForge-75-review/studies/highlands"
python -m scripts.prepare_environment "$QA/../assets" "$OLD/project.json" "$QA"
blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P scripts/benchmark_environment.py -- "$QA/before" --previous "$OLD/scene.blend" --width 960 --samples 6
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/benchmark_environment.py -- "$QA/revised" --width 960 --samples 6 --previous "$SOURCE/revised/environment.blend" --neutral
python -m scripts.review_environment "$QA"
python -m scripts.review_environment "$QA" --neutral
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/benchmark_environment.py -- "$QA/vista" --width 960 --samples 6 --terrain-maps "$QA/terrain_maps.json" --shots D-wide
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P scripts/inspect_environment.py -- "$OLD/scene.blend" "$QA/vista/environment.blend" "$QA/vista/environment-checks.json"
python -m scripts.review_environment "$QA" --vista
python -m pytest -q tests/test_environment76.py tests/test_karst.py
```

## Measured review frames

Blender 4.5.17 LTS rendered 960 × 540 frame 6 on CPU with six samples, denoising, four maximum bounces, one diffuse bounce, AgX medium high contrast and exposure zero. Each row uses a fixed camera. The neutral check switches off scene lights, adds a white sun and two area lights and resets the AgX look. Emissive meshes and sky remain. The practical and neutral checks are diagnostic previews.

| View | Lens | Previous seconds | Revised seconds | Neutral seconds | Remaining visual issues |
| --- | ---: | ---: | ---: | ---: | --- |
| D wide | 24 mm | 11.09 | 22.26 | 24.18 | Soft peaks and blank sky. The distant forest needs a richer canopy. |
| D close | 32 mm | 17.14 | 37.03 | 89.76 | Different foliage forms are readable. Angular leaf tips and similar branch forks still repeat. |
| E entrance | 27 mm | 16.32 | 29.80 | 66.22 | The approach is too clean. Some wall clusters look rounded and attached. |
| E pool | 23 mm | 21.54 | 35.24 | 193.65 | Shadow detail falls away in the passage. The practical panels and cyan markers are too conspicuous. |

Times include writing PNGs. Opening the earlier file and preparing cameras took 0.39 s. Generating and saving the revised set took 17.99 s. Thread counts and concurrent CPU work varied, so these timings cannot isolate the cost of the new geometry. See each run's `measurements.json`, `revised/environment-checks.json` and the `review.png` sheet for all three conditions. The saved `revised/environment.blend` contains all four camera objects with practical lighting. No claim of production quality or user acceptance follows from the tests or renders.

## Additional wide view

The separate `vista/D-wide-lit.png` renders the same camera after the first inspection. The current vista uses a single simple subdivision level in full detail on distant tiles, a bounded shared weathering displacement, projected cliff albedo, slope-based ground cover and height-dependent haze. A clouded gradient affects daylight camera rays. HDRI and Nishita skies retain their selected models. Vegetation at great distances is a shader approximation. This pass improves contrast and sky texture. Far peaks still have exaggerated points and repeated colour bands. The `vista.png` sheet shows all three wide renders side by side.

Under concurrent CPU load, building and saving `vista/environment.blend` took 84.37 s and the six-sample frame took 78.87 s. The Cycles log reported a peak of 758.14 M. Blender evaluated 388,864 ridge faces. Of 6,199 shared edge samples tested, the largest height difference was 0.0038 mm. All four water hashes still matched. Only the wide view was rerendered for this last change.

Twelve environment and cave tests passed. Six matching road, aircraft, valley, mountain or landscape tests passed. Fourteen explicit daylight, rail continuity, adaptive generation, chapter movement and cross-category cases also passed in a separate run. These selections overlap. They exercise software behaviour and cannot establish the required visual standard.

## Film revision

The 30-second study uses one more terrain edit after the matched D and E diagnostics. The opening frame showed serrations at the distant crest. The revised film camera sees a wider drainage field, gentler cuts and 3.1 m procedural displacement strength in place of 6.5 m. This is still a generated mountain silhouette. The scoped geometry and boundary tests passed after this change. Only the valley portion uses the additional ridges. The passage and the four original water comparisons have their own measurement files.

## Separate 47 mm forest detail

Powered by Poly Haven. The [local manifest](../assets/phase76-nature.json) pins eleven dependencies under the [CC0 terms](https://polyhaven.com/license). [Fern 02](https://polyhaven.com/a/fern_02) credits scanning to Rob Tuytel and modelling to Rico Cilliers. [Namaqualand Boulders 01](https://polyhaven.com/a/namaqualand_boulders_01) credits modelling to Jenelle van Heerden and photography to Greg Zaal. Poly Haven describes rock photogrammetry in the [South African collection field report](https://blog.polyhaven.com/namaqualand/). The individual boulder listing does not establish a capture method or rock composition. These models provide no evidence about Thai limestone or the local plant community.

The optional harness verifies the local files against their lengths and SHA-256 digests before importing the glTF meshes and attaching the fern opacity map as non-colour data. It uses four fern forms and two boulders, preserves the imported UVs and packs the scene. The first view let one smooth boulder dominate. The revision lowers it into the bank and brings fern fronds across the foreground. A soft source represents an opening in the canopy. The stills are a separate 47 mm study with shallow focus. The film and matched 32 mm comparisons retain the original forest. Stylised leaves and smooth stones remain visible. No production asset or automatic download was added.

Run from the repository root using reviewed local copies of the manifest files. Keep the relative layout under `assets/nature`.

```sh
blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P scripts/benchmark_environment.py -- "$OUT/environment/fern" --previous "$OUT/environment/revised/environment.blend" --nature "$OUT/assets/nature" --width 960 --samples 8 --neutral --shots D-close
```

The second setup finished in 4.40 s. At eight CPU samples, the revised 47 mm lit image took 148.85 s and the neutral pass took 135.58 s alongside the film render. The scene contains 1,719 objects and 145 meshes. The saved file reopens with all 13 used file images packed.
