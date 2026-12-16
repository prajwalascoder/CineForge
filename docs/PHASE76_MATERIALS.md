# Offline photographic materials

The [local catalogue](../assets/phase76-materials.json) records 23 Poly Haven JPEGs with their original names, file sizes, SHA-256 digests, credited contributors, source pages and terms. Use exact local copies of the listed 1K files. The importer never fetches missing media.

| Name | Accepted source name | Maps |
| --- | --- | --- |
| rock | rock_face | Albedo, roughness, height, OpenGL normal |
| mud | brown_mud_leaves_01 | Albedo, roughness, height, OpenGL normal |
| fabric | fabric_pattern_05 | Albedo variant 01, roughness, OpenGL normal |
| wood | worn_planks | Albedo, roughness, height, OpenGL normal |
| metal | rusty_metal | Albedo, roughness, height, OpenGL normal |
| forest | forest_floor | Albedo, roughness, height, OpenGL normal |

From the repository root, run the following commands in the project Python environment. Replace the example folder with the directory containing the JPEGs.

```sh
python -m scripts.import_materials /path/to/maps --check
python -m scripts.import_materials /path/to/maps fabric wood
python -m scripts.import_materials /path/to/maps --terrain
```

Omit names to select the full pack. The check prints provenance, source encoding and Blender colour space without registering files. Import prints the map IDs in the current CineForge library. The terrain option selects the six albedo, height and roughness files consumed by the cave shader. The material called metal does not include a metallic map. Fabric does not include height.

`engine.assets.materials.verify_maps` checks every selected file before registration. It rejects unexpected names, changed bytes, symlinks, invalid JPEGs, dimensions other than 1024 × 1024, unsupported colour profiles and non-scalar height or roughness channels. Albedo uses sRGB. OpenGL normals, roughness and height use Non-Color even if an exporter embedded an sRGB tag. This checks the file and channel contract. Visual fidelity and real-world texture scale still need inspection.

`import_materials(folder, names, roles)` returns the existing `Surface` objects by material name. It passes the validated bytes to `library.ingest`, which reuses matching checksums and preserves existing rights decisions. New files carry the catalogue licence and source page. Approval stays off and commercial use and redistribution stay unknown until reviewed. Repeating an interrupted import reuses files already registered.

## UV measurements on imported meshes

The Blender inspector measures the render UV layer, falling back to the active layer. It reads per-corner coordinates from triangulated source meshes before normalization, including nonuniform object transforms. Mirrored charts and uniform UV tiling preserve the measured shape ratio. Identical geometry with different nonuniform instance transforms gets separate checks.

Two conservative review thresholds apply to imported meshes. These are CineForge heuristics, with no claim that they predict every visible defect.

- **Shape distortion** compares the two principal stretches of each triangle's UV mapping. A ratio above 8× over at least 5% of usable world-space surface area raises a finding.
- **Relative area** compares UV area per surface area with the area-weighted geometric mean for that material slot on that mesh. A ratio above 16× or below 1/16 over at least 5% of usable surface area raises a finding. Splitting by material avoids comparing unrelated texture budgets.

The thresholds measure coverage by surface area. Subdividing a small detail into many triangles cannot give it disproportionate influence. The implementation processes 65,536 triangles at a time, retaining per-triangle area and log density for the material comparison. UV triangles with non-finite coordinates or absolute double area below 1e-12 fail independently of coverage. Zero-area source geometry also raises an issue.

The library stores flagged object names, percentages, peak ratios and invalid counts in the existing `geometry_issues` field. Production preflight reports up to three specific UV findings per shot and asset. A `valid` UV status records the presence of usable coordinates and can coexist with a distortion finding. Check both fields. Existing records retain their previous evidence until inspected again. The internal illustrative generator retains its collapse and geometry checks. Its intentional tiling does not trigger the two new production distortion thresholds. Inspection cannot approve a model or change licensing.

The test assumes square texture space. It does not trace shader mapping nodes, custom UV selections, non-square image aspect, later modifiers, changing poses or final camera visibility. Intentional chart scale differences can trigger review. Examine a UV checker and the final textured surface at shot distance. Small yet prominent details can fall below the area threshold.

```sh
python -m pytest -q tests/test_uv76.py
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P tests/blender_uv76.py
```

The Blender check imports a small local OBJ, verifies a 12× stretched linked instance, switches the render layer to a collapsed UV map and checks missing UVs. It renders no images.
