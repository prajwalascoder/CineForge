"""Read-only vendor quotes. No account, purchase or project data in these requests."""

import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import lru_cache
from http.client import HTTPException
from time import monotonic
from urllib.request import Request, urlopen

SOURCES = {
    "Vast.ai": (
        "https://console.vast.ai/api/v0/bundles/",
        "https://cloud.vast.ai/create/",
    ),
    "Shadeform": (
        "https://api.shadeform.ai/v1/instances/types",
        "https://platform.shadeform.ai/",
    ),
}


def fetch(url):
    request = Request(
        url,
        headers={
            "User-Agent": "CineForgeStudio/7.9 (public GPU pricing)",
            "Accept": "application/json",
        },
    )
    with urlopen(request, timeout=8) as response:
        return json.loads(response.read(4_000_000))


def normalize(provider, payload):
    vast = provider == "Vast.ai"
    rows = payload["offers" if vast else "instance_types"]
    offers = []
    for row in rows:
        try:
            if row["num_gpus"] != 1:
                continue
            if vast:
                if (
                    row["rentable"] is not True
                    or row["rented"] is not False
                    or row["verification"] != "verified"
                    or row["is_bid"] is not False
                    or row["direct_port_count"] < 1
                    or not row["cuda_max_good"]
                ):
                    continue
                model = row["gpu_name"]
                region = row["geolocation"]
                rate = float(row["dph_total"])
                vram = float(row["gpu_ram"]) / 1024
                vendor = f"Offer {int(row['id'])}"
            else:
                config = row["configuration"]
                if config["gpu_manufacturer"].lower() != "nvidia":
                    continue
                regions = [
                    a["display_name"]
                    for a in row["availability"]
                    if a["available"] is True and a["rental_type"] == "on_demand"
                ]
                if not regions:
                    continue
                region = ", ".join(regions[:2])
                model = config["gpu_type"]
                vram = float(config["vram_per_gpu_in_gb"])
                rate = float(row["hourly_price"]) / 100  # USD cents per instance-hour
                vendor = row["cloud"]
            if (
                0 < rate < 10000
                and 0 < vram < 1000
                and all(
                    isinstance(s, str) and s.strip() for s in (vendor, region, model)
                )
            ):
                offers.append(
                    {
                        "provider": provider,
                        "model": model,
                        "vendor": vendor,
                        "region": region,
                        "hourly": round(rate, 6),
                        "vram": round(vram, 2),
                        "link": SOURCES[provider][1],
                    }
                )
        except (TypeError, KeyError, ValueError, OverflowError, AttributeError):
            continue
    return offers


@lru_cache(maxsize=2)
def lookup(provider, window):
    try:
        return normalize(provider, fetch(SOURCES[provider][0]))
    except (KeyError, ValueError, TypeError, OSError, HTTPException):
        return None


def compare():
    window = math.floor(monotonic() / 120)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(
            zip(SOURCES, pool.map(lambda name: lookup(name, window), SOURCES))
        )
    return {
        "checked": datetime.now(UTC).isoformat(),
        "unavailable": [name for name, rows in results.items() if rows is None],
        "offers": sorted(
            (offer for rows in results.values() if rows for offer in rows),
            key=lambda r: r["hourly"],
        ),
    }
