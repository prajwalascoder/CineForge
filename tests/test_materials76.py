"""Exercise the pinned offline material workflow with local test JPEGs only."""

import hashlib
import json
import shutil

import pytest
from PIL import Image, ImageCms

from engine.assets import library, materials
from scripts.import_materials import main
from scripts.study_cave import maps


def bind_manifest(folder, records):
    for rec in records:
        payload = (folder / rec["name"]).read_bytes()
        rec["sha256"] = hashlib.sha256(payload).hexdigest()
        rec["bytes"] = len(payload)
    (folder.parent / "manifest.json").write_text(json.dumps(records))


@pytest.fixture(scope="module")
def source_pack(tmp_path_factory):
    folder = tmp_path_factory.mktemp("source_pack") / "assets"
    folder.mkdir()
    records = json.loads(materials.MANIFEST.read_bytes())
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    for i, rec in enumerate(records):
        name = rec["name"]
        color = (i * 6, 31, 68)
        extra = {}
        if "_nor_gl_" in name:
            color = (i * 6, 127, 255)
            extra["icc_profile"] = profile
        elif "_rough_" in name or "_disp_" in name:
            color = (i * 7,) * 3 if name.startswith("forest_floor") else i * 7
        Image.new("L" if isinstance(color, int) else "RGB", (1024, 1024), color).save(
            folder / name, **extra
        )
    bind_manifest(folder, records)
    return folder


@pytest.fixture()
def pack(source_pack, tmp_path, monkeypatch):
    folder = shutil.copytree(source_pack, tmp_path / "assets")
    shutil.copyfile(source_pack.parent / "manifest.json", tmp_path / "manifest.json")
    isolated = tmp_path / "library"
    isolated.mkdir()
    monkeypatch.setattr(library, "LIB", isolated)
    monkeypatch.setattr(materials, "MANIFEST", tmp_path / "manifest.json")
    return folder, json.loads(materials.MANIFEST.read_bytes())


def test_complete_pack_cli_check_and_import(pack, capsys):
    folder, records = pack
    main([str(folder), "--check"])
    checked = json.loads(capsys.readouterr().out)["maps"]
    assert len(checked) == len(records) == 23
    assert not list(library.LIB.iterdir())
    for item in checked:
        assert item["dimensions"] == [1024, 1024]
        assert item["color_space"] == (
            "sRGB" if item["role"] == "albedo" else "Non-Color"
        )
        if item["role"] == "normal":
            assert item["profile"].lower().startswith("srgb")
    main([str(folder)])
    bindings = json.loads(capsys.readouterr().out)["surfaces"]
    assert set(bindings) == set(materials.PACKS)
    assert set(bindings["fabric"]) == {"albedo", "roughness", "normal"}
    assert len(list(library.records())) == 23
    for a in library.records():
        assert not a.approved and not a.reviewed_checksum
        assert a.license == "CC0-1.0"
        assert a.commercial_use == a.redistribution == "unknown"
        assert a.dimensions == [1024, 1024]
        assert bindings[a.tags[0]][a.tags[1]] == a.id


def test_cave_uses_the_original_six_ids_without_other_maps(pack, capsys):
    folder, records = pack
    original = {}
    selected = set()
    for name, slug in (("mud", "brown_mud_leaves_01"), ("rock", "rock_face")):
        original[name] = {}
        for role, suffix in (
            ("albedo", "diff"),
            ("height", "disp"),
            ("roughness", "rough"),
        ):
            path = folder / f"{slug}_{suffix}_1k.jpg"
            with path.open("rb") as stream:
                item = library.ingest(
                    stream,
                    path.name,
                    "CC0-1.0",
                    f"https://polyhaven.com/a/{slug}",
                    [name, role],
                )
            original[name][role] = item.id
            selected.add(path.name)
    for record in records:
        if record["name"] not in selected:
            (folder / record["name"]).unlink()
    old, _ = library.fetch(original["mud"]["height"])
    old.commercial_use = "restricted"
    old.license = "Existing licence"
    library.save(old)
    current = maps(folder.parent)
    assert {n: s.maps for n, s in current.items()} == original
    main([str(folder), "--terrain"])
    assert json.loads(capsys.readouterr().out)["surfaces"] == original
    assert len(list(library.records())) == 6
    assert library.fetch(old.id)[0] == old


@pytest.mark.parametrize(
    "problem",
    [
        "missing",
        "wrong length",
        "corrupt",
        "symlink",
        "bad dimensions",
        "wrong mode",
        "ICC",
        "RGB scalar",
    ],
)
def test_invalid_late_file_prevents_partial_import(pack, problem):
    folder, records = pack
    path = folder / "rock_face_rough_1k.jpg"
    if problem == "missing":
        path.unlink()
    elif problem == "wrong length":
        path.write_bytes(b"truncated")
    elif problem == "corrupt":
        path.write_bytes(bytes(path.stat().st_size))
    elif problem == "symlink":
        saved = path.rename(folder / "outside.jpg")
        path.symlink_to(saved)
    else:
        mode = {"wrong mode": "CMYK", "RGB scalar": "RGB"}.get(problem, "L")
        size = (64, 64) if problem == "bad dimensions" else (1024, 1024)
        extra = {"icc_profile": b"untrusted"} if problem == "ICC" else {}
        Image.new(mode, size, (20, 70, 130) if mode == "RGB" else 0).save(path, **extra)
        bind_manifest(folder, records)
    with pytest.raises(ValueError):
        maps(folder.parent)
    assert not list(library.LIB.iterdir())


def test_role_slug_selection_manifest_trust_and_filename_validation(pack):
    folder, records = pack
    chosen = materials.verify_maps(folder, "fabric_pattern_05", "albedo")
    assert chosen[0].record.name == "fabric_pattern_05_col_01_1k.jpg"
    for names, roles in [
        (("fabric",), ("height",)),
        (("wood", "worn_planks"), None),
        (("../mud",), None),
    ]:
        with pytest.raises(ValueError):
            materials.verify_maps(folder, names, roles)
    for patch in (
        {"name": "../rock_face_diff_1k.jpg"},
        {"terms": "https://example.org/"},
        {"credit": {}},
        {"license": "unspecified"},
        {"source": "https://example.org/evil"},
    ):
        material = [dict(records[0], **patch), *records[1:]]
        materials.MANIFEST.write_text(json.dumps(material))
        with pytest.raises(ValueError):
            materials.verify_maps(folder)
