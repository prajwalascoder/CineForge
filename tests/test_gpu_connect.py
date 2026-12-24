"""Offline provider, transfer and spending guard regression tests."""

import hashlib
import io
import json
from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from engine.renderer import cloud_gpu as gpu
from engine.renderer import gpu_market, world

VAST = {
    "id": 10,
    "num_gpus": 1,
    "rentable": True,
    "rented": False,
    "is_bid": False,
    "verification": "verified",
    "direct_port_count": 2,
    "cuda_max_good": 12.7,
    "gpu_name": "RTX 4090",
    "geolocation": "Zone A",
    "dph_total": 0.43,
    "gpu_ram": 24576,
}
SHADE = {
    "configuration": {
        "gpu_manufacturer": "nvidia",
        "gpu_type": "A4000",
        "vram_per_gpu_in_gb": 16,
    },
    "hourly_price": 15,
    "num_gpus": 1,
    "cloud": "Host B",
    "availability": [
        {"display_name": "Zone B", "available": True, "rental_type": "on_demand"}
    ],
}
AUTH = {
    "host": "cineforge-gpu",
    "device": "fixture",
    "minutes": 2,
    "hourly": 0.3,
    "allow_transfer": True,
}


def test_filter_offers():
    rows = [
        VAST,
        {},
        VAST | {"rentable": False},
        VAST | {"rented": True},
        VAST | {"num_gpus": 4},
        VAST | {"is_bid": True},
        VAST | {"verification": "unverified"},
        VAST | {"dph_total": -1},
    ]
    offers = gpu_market.normalize("Vast.ai", {"offers": rows})
    assert len(offers) == 1 and offers[0]["vram"] == 24
    other = gpu_market.normalize(
        "Shadeform",
        {
            "instance_types": [
                SHADE,
                SHADE | {"availability": []},
                SHADE | {"hourly_price": float("nan")},
            ]
        },
    )
    assert len(other) == 1 and other[0]["hourly"] == 0.15
    assert all(o["link"].startswith("https://") for o in offers + other)


def test_provider_failure_keeps_other_quotes(monkeypatch):
    gpu_market.lookup.cache_clear()

    def get(url):
        if "vast.ai" in url:
            raise TimeoutError
        return {"instance_types": [SHADE]}

    monkeypatch.setattr(gpu_market, "fetch", get)
    try:
        data = gpu_market.compare()
        assert (
            data["unavailable"] == ["Vast.ai"]
            and data["offers"][0]["provider"] == "Shadeform"
        )
    finally:
        gpu_market.lookup.cache_clear()


@pytest.mark.parametrize(
    "bad",
    [
        {"host": "-oProxyCommand=bad"},
        {"host": "a;data"},
        {"allow_transfer": False},
        {"hourly": -1},
        {"minutes": 0},
        {"minutes": 1441},
    ],
)
def test_invalid_remote_request(bad):
    with pytest.raises(ValidationError):
        gpu.Remote(**(AUTH | bad))


def test_ssh_pinned_to_local_config(monkeypatch):
    monkeypatch.delenv("CINEFORGE_GPU_HOST", raising=False)
    monkeypatch.setattr(gpu.shutil, "which", lambda _: "ssh")
    with pytest.raises(ValueError, match="destination changed"):
        gpu.command("some-other-host")
    cmd = gpu.command("cineforge-gpu")
    assert "-oStrictHostKeyChecking=yes" in cmd and "-oForwardAgent=no" in cmd
    assert "--disable-autoexec" in cmd[-1] and "CYCLES" in cmd[-1]
    assert "OPTIX" in cmd[-1] and "CUDA" in cmd[-1]


def test_scene_build_cannot_trigger_upload(monkeypatch):
    monkeypatch.delenv("CINEFORGE_GPU_HOST", raising=False)
    req = world.Request(
        plan={"world": "x", "digest": "a" * 64, "device": "GPU"},
        task="scene",
        remote=AUTH,
    )
    with pytest.raises(ValueError, match="image or video"):
        world.prepare(req)
    req.task = "movie"
    req.plan.device = "CPU"
    with pytest.raises(ValueError, match="image or video"):
        world.prepare(req)


@pytest.mark.parametrize("fault", ["index", "length", "digest", "device", "eof", None])
def test_frame_transport_receipt(tmp_path, fault):
    file = tmp_path / "scene.blend"
    file.write_bytes(b"compiled fixture")

    def record(data):
        return (json.dumps(data) + "\n").encode()

    device = record({"device": "other" if fault == "device" else "fixture"})
    pixels = b"payload"
    header = record(
        {
            "frame": 0 if fault == "index" else 17,
            "size": -1 if fault == "length" else len(pixels),
            "sha256": "bad"
            if fault == "digest"
            else hashlib.sha256(pixels).hexdigest(),
        }
    )
    body = (
        device
        + header
        + (b"" if fault == "eof" else pixels + record({"finished": True}))
    )
    proc = SimpleNamespace(
        stdin=io.BytesIO(), stdout=io.BytesIO(body), wait=Mock(return_value=0)
    )
    events = Queue()

    def transfer():
        gpu.receive(proc, file, [17], tmp_path, "png", gpu.Remote(**AUTH), events)

    if fault:
        with pytest.raises(ValueError):
            transfer()
        assert not (tmp_path / "17.png").exists() and events.empty()
    else:
        transfer()
        assert (
            tmp_path / "17.png"
        ).read_bytes() == pixels and events.get_nowait() == 17
        assert proc.stdin.getvalue().endswith(file.read_bytes())
    assert not list(tmp_path.glob("*.part"))


def test_offline_world_cannot_connect(monkeypatch):
    monkeypatch.setattr(world, "compile_world", Mock(side_effect=AssertionError))
    req = world.Request(
        plan={"world": "x", "digest": "a" * 64, "device": "GPU"},
        task="still",
        offline=True,
        remote=AUTH,
    )
    with pytest.raises(ValueError, match="offline mode"):
        world.prepare(req)


def test_resume_requires_fresh_consent(monkeypatch):
    from fastapi import HTTPException

    from apps.api import main

    monkeypatch.setattr(main, "rows", lambda _: [{"spec": "{}"}])
    monkeypatch.setattr(main, "write", Mock(side_effect=AssertionError))
    for body in (None, {}, {"confirm_gpu": False}, {"confirm_gpu": "true"}):
        with pytest.raises(HTTPException) as err:
            main.retry("world_ssh_sample", body)
        assert err.value.status_code == 409
