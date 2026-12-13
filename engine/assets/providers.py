"""Reviewed, hash-pinned bundles. Provider URLs and permissions never come from prompts."""

import hashlib
import json
import os
import threading
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from pydantic import Field

from engine.assets import library
from engine.assets.intelligence import synonyms, terms
from engine.assets.models import embed_gltf
from engine.core.config import DATA, ROOT
from engine.core.models import Model, uid


class Policy(Model):
    enabled: bool = False
    providers: list[str] = Field(default_factory=lambda: ["polyhaven"])
    licences: list[str] = Field(default_factory=lambda: ["CC0-1.0"])
    attribution: bool = True
    max_asset_bytes: int = Field(32 << 20, gt=0, le=128 << 20)
    max_total_bytes: int = Field(256 << 20, gt=0, le=8 << 30)
    cache: str = "downloads"

    def folder(self):
        root = Path(os.getenv("CINEFORGE_ASSET_CACHE", DATA / "library")).resolve()
        p = (root / self.cache).resolve()
        if not p.is_relative_to(root) or p == root:
            raise ValueError("Choose a cache subfolder")
        return p


def policy():
    path = DATA / "acquisition.json"
    return Policy.model_validate_json(path.read_bytes()) if path.is_file() else Policy()


class Catalog:
    def __init__(self, name, host, items):
        self.name, self.host, self.items = name, host, items

    def offer(self, key, config):
        entry = self.items[key]
        if (
            self.name not in config.providers
            or entry["license"] not in config.licences
            or entry["commercial_use"] != "allowed"
            or not entry["source"]
            or not entry["terms"]
        ):
            raise ValueError("Provider or individual licence not approved")
        if config.attribution and not entry["authors"]:
            raise ValueError("Missing attribution")
        for file in entry["files"].values():
            u = urlsplit(file["url"])
            if u.scheme != "https" or u.netloc != self.host or file["bytes"] < 1:
                raise ValueError("Unapproved source file")
        size = sum(x["bytes"] for x in entry["files"].values())
        if size > min(config.max_asset_bytes, config.max_total_bytes):
            raise ValueError("Asset exceeds download policy")
        return {
            "provider": self.name,
            "key": key,
            "subject": entry["subject"],
            "licence": entry["license"],
            "source": entry["source"],
            "attribution": ", ".join(entry["authors"]),
            "bytes": size,
            "enabled": config.enabled,
        }

    def search(self, subject, config):
        for key, item in self.items.items():
            if terms(item["subject"]) in synonyms(subject):
                try:
                    yield self.offer(key, config)
                except ValueError:
                    continue


def catalogs():
    manifest = json.loads((ROOT / "assets/licences.json").read_text())
    return {
        "polyhaven": Catalog(
            "polyhaven",
            "dl.polyhaven.org",
            {k: v for k, v in manifest.items() if v.get("provider") == "polyhaven"},
        )
    }


def discover(subject):
    config = policy()
    return [
        offer
        for catalog in catalogs().values()
        for offer in catalog.search(subject, config)
    ]


def download(url, size):
    with httpx.stream(
        "GET",
        url,
        timeout=30,
        follow_redirects=False,
        headers={"User-Agent": "CineForgeStudio/0.5", "Accept-Encoding": "identity"},
    ) as response:
        response.raise_for_status()
        raw = bytearray()
        for chunk in response.iter_raw(65536):
            if len(raw) + len(chunk) > size:
                raise ValueError("Download exceeded manifest")
            raw.extend(chunk)
        return bytes(raw)


lock = threading.Lock()


def acquire(provider, key, config, offline=None, notify=lambda _: None):
    catalog = catalogs().get(provider)
    if not catalog or key not in catalog.items:
        raise ValueError("Unknown catalogue entry")
    offer = catalog.offer(key, config)
    entry = catalog.items[key]
    if not config.enabled and not offline:
        raise ValueError("Downloads disabled in acquisition policy")
    with lock:
        root = config.folder()
        root.mkdir(parents=True, exist_ok=True)
        used = sum(p.stat().st_size for p in root.glob("*") if p.is_file())
        pending = sum(
            f["bytes"]
            for f in entry["files"].values()
            if not (root / f["sha256"]).exists()
        )
        if pending + used > config.max_total_bytes:
            raise ValueError("Download cache limit exceeded")
        files = {}
        for name, item in entry["files"].items():
            path = root / item["sha256"]
            if path.is_symlink():
                raise ValueError("Invalid cache path")
            if path.exists():
                if path.stat().st_size != item["bytes"]:
                    raise ValueError("Corrupt cached file")
                raw = path.read_bytes()
            elif offline:
                raw = (Path(offline) / name).read_bytes()
            else:
                notify("Downloading " + name)
                raw = download(item["url"], item["bytes"])
            if (
                len(raw) != item["bytes"]
                or hashlib.sha256(raw).hexdigest() != item["sha256"]
            ):
                raise ValueError("Unexpected file version " + name)
            if not path.exists():
                tmp = root / (uid() + ".tmp")
                tmp.write_bytes(raw)
                tmp.replace(path)
            files[name] = raw
        notify("Validating materials and dependencies")
        packed = embed_gltf(json.loads(files.pop(entry["model"])), files)
        notify("Normalizing model and inspecting rig")
        asset = library.ingest(
            BytesIO(packed),
            key + ".gltf",
            entry["license"],
            entry["source"],
            [entry["subject"], entry["license"]],
            "allowed",
        )
        if asset.source == entry["source"]:
            asset.attribution = offer["attribution"]
            library.save(asset)
        return asset
