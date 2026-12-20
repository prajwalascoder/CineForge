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


def inspect_model(path, thumbnail, axis, *, runner=run, study=False):
    if not BLENDER:
        raise ValueError("Blender is required to validate models")
    with TemporaryDirectory() as folder:
        out = Path(folder) / "report.json"
        try:
            runner(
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
                    *(["study"] if study else []),
                ],
                timeout=150,
            )
        except subprocess.CalledProcessError as e:
            detail = (e.stdout + e.stderr).decode(errors="replace")
            raise ValueError("Blender import failed. " + detail[-650:]) from e
        return json.loads(out.read_text())


# Only packed assets reach Blender. ZIP resources remain in memory, never extracted.
LIMIT = 128 << 20


def archive(stream):
    from pathlib import PurePosixPath
    from zipfile import BadZipFile, ZipFile

    try:
        with ZipFile(stream) as z:
            items = z.infolist()
            if len(items) > 128 or sum(i.file_size for i in items) > LIMIT:
                raise ValueError("Archive exceeds limits")
            files = {}
            seen = set()
            for i in items:
                key = i.filename
                path = PurePosixPath(key)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or ":" in key
                    or "\\" in key
                    or key.casefold() in seen
                    or i.flag_bits & 1
                    or (i.external_attr >> 28) == 10
                    or i.file_size > max(1, i.compress_size) * 250
                ):
                    raise ValueError("Unsafe archive entry")
                seen.add(key.casefold())
                if i.is_dir():
                    continue
                if path.suffix.lower() not in (
                    ".gltf",
                    ".glb",
                    ".bin",
                    ".png",
                    ".jpeg",
                    ".jpg",
                    ".webp",
                ):
                    raise ValueError("Expected only glTF resources")
                files[key] = z.read(i)
            models = [k for k in files if k.lower().endswith((".gltf", ".glb"))]
            if len(models) != 1:
                raise ValueError("Choose exactly one glTF or GLB model")
            model = models[0]
            packed = files.pop(model)
            if model.lower().endswith(".gltf"):
                base = PurePosixPath(model).parent
                packed = embed_gltf(
                    json.loads(packed),
                    {
                        str(PurePosixPath(k).relative_to(base)): v
                        for k, v in files.items()
                    },
                )
            elif files:
                raise ValueError("GLB must be self-contained")
            return model, packed
    except BadZipFile as e:
        raise ValueError("Invalid model archive") from e


def validate_container(path):
    import struct

    ext = path.suffix.lower()
    if ext == ".dae":
        # Only self-contained geometry and materials. No DTDs, external
        # libraries or sidecar paths passed through the Blender XML importer.
        from xml.etree import ElementTree

        text = path.read_bytes().decode("utf-8-sig")
        if any(token in text.lower() for token in ("<!doctype", "<!entity", "\x00")):
            raise ValueError("External definitions are unsupported in COLLADA")
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as error:
            raise ValueError("Invalid COLLADA geometry") from error
        if root.tag.split("}")[-1] != "COLLADA":
            raise ValueError("Expected COLLADA document")
        for element in root.iter():
            kind = element.tag.split("}")[-1]
            if kind in {"image", "include", "extra_file", "script", "ref", "code", "init_from", "import"}:
                raise ValueError("Use a self-contained GLB for textured COLLADA assets")
            for key, value in element.attrib.items():
                if key.split("}")[-1] in {"url", "href", "source", "target", "base"} and not value.startswith("#"):
                    raise ValueError("External COLLADA dependency")
        return
    if ext == ".obj":
        with path.open("rb") as stream:
            if any(line.lstrip().lower().startswith(b"mtllib") for line in stream):
                raise ValueError("Pack OBJ materials into GLB first")
    if ext not in (".gltf", ".glb"):
        return
    if ext == ".glb":
        with path.open("rb") as f:
            head = f.read(20)
            if len(head) != 20:
                raise ValueError("Truncated GLB")
            magic, version, size, length, kind = struct.unpack("<4sIII4s", head)
            if (
                magic != b"glTF"
                or version != 2
                or size != path.stat().st_size
                or kind != b"JSON"
                or length > 32 << 20
            ):
                raise ValueError("Invalid GLB container")
            doc = json.loads(f.read(length))
    else:
        doc = json.loads(path.read_bytes())
    if doc.get("asset", {}).get("version") != "2.0":
        raise ValueError("Expected glTF 2.0")
    for field in ("buffers", "images"):
        for item in doc.get(field, []):
            if "uri" in item and not item["uri"].startswith("data:"):
                raise ValueError(
                    "Missing dependencies. Embed textures and buffers or use GLB."
                )
    if sum(x.get("count", 0) for x in doc.get("accessors", [])) > 20000000:
        raise ValueError("Geometry exceeds import limit")
