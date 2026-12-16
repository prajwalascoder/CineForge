"""Run the import adapter on a local OBJ and transformed instance without rendering."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine/renderer/stage"))
from imports import inspect_uv, read

bpy.ops.wm.read_factory_settings(use_empty=True)
with TemporaryDirectory() as folder:
    source = Path(folder) / "sheet.obj"
    source.write_text(
        "o Panel\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\n"
        "vt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nf 1/1 2/2 3/3 4/4\n"
    )
    (original,) = read(str(source), "Z")
assert inspect_uv([original]) == ("valid", [])
linked = original.copy()
linked.scale.x = 12
bpy.context.scene.collection.objects.link(linked)
bpy.context.view_layer.update()
status, issues = inspect_uv([linked, original])
assert status == "valid" and len(issues) == 1 and "peak 12x" in issues[0], issues
assert inspect_uv([linked], distortion=False) == ("valid", [])
print(issues[0])
mesh = original.data
layers = mesh.uv_layers
clean = layers.active
invalid = layers.new(name="Collapsed")
invalid.data[2].uv = invalid.data[1].uv
layers.active = clean
invalid.active_render = True
status, issues = inspect_uv([original])
assert status == "degenerate" and len(issues) == 1, issues
print(issues[0])
layers.remove(invalid)
layers.remove(clean)
assert inspect_uv([original])[0] == "missing"
assert inspect_uv([]) == ("unchecked", [])
print("Imported OBJ, render UV layer and linked-instance checks passed")
