"""Validate, relink and inspect portable model assets without importing bpy in the API."""

import base64
import json
import mimetypes
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from engine.core.config import BLENDER, ROOT, run


def embed_gltf(document, resources):
    """Reconnect glTF sidecars by relative name or a unique matching basename."""
    for field in ("buffers", "images"):
        for item in document.get(field, []):
            uri = item.get("uri", "")
            if not uri or uri.startswith("data:"):
                continue
            key = unquote(uri).replace("\\", "/")
            if key not in resources:
                candidates = [k for k in resources if Path(k).name == Path(key).name]
                if len(candidates) != 1:
                    raise ValueError(f"Missing or ambiguous dependency: {key}")
                key = candidates[0]
            raw = resources[key]
            mime = mimetypes.guess_type(key)[0] or "application/octet-stream"
            item["uri"] = "data:" + mime + ";base64," + base64.b64encode(raw).decode()
    return json.dumps(document, separators=(",", ":")).encode()


def inspect_model(path, thumbnail, axis):
    if not BLENDER:
        raise ValueError("Blender is required to validate models")
    with TemporaryDirectory() as folder:
        out = Path(folder) / "report.json"
        try:
            run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(ROOT / "engine/renderer/stage/imports.py"),
                    "--",
                    str(path),
                    str(out),
                    str(thumbnail),
                    axis,
                ],
                timeout=150,
            )
        except subprocess.CalledProcessError as e:
            detail = (e.stdout + e.stderr).decode(errors="replace")
            raise ValueError("Blender import failed. " + detail[-650:]) from e
        return json.loads(out.read_text())
