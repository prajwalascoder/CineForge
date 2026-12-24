"""Observation provenance is separate from artistic render inputs."""

import csv
import hashlib
import json
import math
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from engine.assets.worlds import load, save
from engine.core.config import DATA
from engine.geospatial.site import solar

CACHE = DATA / "weather_cache"


def fetch(url):
    req = Request(
        url,
        headers={
            "User-Agent": "CineForgeStudio/7.9 https://github.com/prajwalascoder/CineForge"
        },
    )
    with urlopen(req, timeout=12) as r:
        return r.read(2000000).decode("utf8")


def metar(code):
    raw = code.split(" TEMPO")[0].split(" BECMG")[0].split(" RMK")[0]
    data = {}
    if m := re.search(r"\b(\d{3}|VRB)(\d{2,3})(?:G(\d+))?(KT|MPS)\b", raw):
        factor = 0.514444 if m[4] == "KT" else 1
        data["wind"] = round(int(m[2]) * factor, 2)
        if m[1] != "VRB":
            data["direction"] = int(m[1])
        if m[3]:
            data["gust"] = round(int(m[3]) * factor, 2)
    if m := re.search(r"\b(M?\d\d)/(M?\d\d)\b", raw):
        t, d = [int(s.replace("M", "-")) for s in m.groups()]
        data.update(
            temperature=t,
            dewpoint=d,
            humidity=round(
                100 * math.exp(17.625 * d / (243.04 + d) - 17.625 * t / (243.04 + t))
            ),
        )
    if m := re.search(r"\bQ(\d{4})\b", raw):
        data["pressure"] = int(m[1])
    if "CAVOK" in raw or " 9999" in raw:
        data.update(visibility=10000, visibility_limit="at least")
    elif m := re.search(r" (\d{4})(?:NDV)?\b", raw):
        data["visibility"] = int(m[1])
    layers = [
        {"code": c, "base": round(int(z) * 30.48), "type": kind or None}
        for c, z, kind in re.findall(r"\b(FEW|SCT|BKN|OVC)(\d{3})(CB|TCU)?\b", raw)
    ]
    if layers:
        data.update(
            layers=layers,
            base=min(l["base"] for l in layers),
            clouds=max(
                {"FEW": 19, "SCT": 44, "BKN": 75, "OVC": 100}[l["code"]] for l in layers
            ),
        )
    data["phenomena"] = re.findall(
        r"(?:^| )([+-]?(?:(?:VC|SH|BL|MI|FZ|TS)?(?:RA|SN|DU|FG|BR|HZ|DS|SS|DZ|TS)+))\b",
        raw,
    )
    return data


def remote(p, t, now):
    mode = p.weather.mode
    station = p.station
    if mode == "historical":
        if t > now:
            raise ValueError("Historical observations unavailable for a future instant")
        start = t - timedelta(hours=2)
        end = t + timedelta(days=1)
        url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?" + urlencode(
            {
                "station": station,
                "data": "metar",
                "year1": start.year,
                "month1": start.month,
                "day1": start.day,
                "year2": end.year,
                "month2": end.month,
                "day2": end.day,
                "tz": "Etc/UTC",
                "format": "onlycomma",
            }
        )
        obs = [
            (datetime.fromisoformat(r["valid"]).replace(tzinfo=UTC), r["metar"])
            for r in csv.DictReader(fetch(url).splitlines())
            if r["station"] == station and station in r["metar"]
        ]
        provider = "Iowa Environmental Mesonet · METAR archive"
    elif mode == "live":
        url = f"https://aviationweather.gov/api/data/metar?ids={station}&format=json"
        obs = [
            (datetime.fromtimestamp(o["obsTime"], UTC), o["rawOb"])
            for o in json.loads(fetch(url))
            if o.get("icaoId") == station
        ]
        provider = "NOAA Aviation Weather Center · METAR"
        t = now
    elif mode == "forecast":
        if not now <= t <= now + timedelta(days=10):
            raise ValueError(
                "Forecast requires a future time inside the provider horizon"
            )
        url = "https://api.met.no/weatherapi/locationforecast/2.0/compact?" + urlencode(
            {"lat": round(p.origin[1], 4), "lon": round(p.origin[0], 4)}
        )
        series = json.loads(fetch(url))["properties"]["timeseries"]
        choices = [(datetime.fromisoformat(r["time"]), r["data"]) for r in series]
        when, r = min(choices, key=lambda item: abs((item[0] - t).total_seconds()))
        if abs((when - t).total_seconds()) > 10800:
            raise ValueError("Forecast outside available interval")
        data = r["instant"]["details"]
        result = {
            a: data[b]
            for a, b in {
                "temperature": "air_temperature",
                "humidity": "relative_humidity",
                "pressure": "air_pressure_at_sea_level",
                "wind": "wind_speed",
                "direction": "wind_from_direction",
                "clouds": "cloud_area_fraction",
            }.items()
            if b in data
        }
        if "next_1_hours" in r:
            result["precipitation_mm"] = r["next_1_hours"]["details"][
                "precipitation_amount"
            ]
        return {
            "provider": "MET Norway · Locationforecast · CC BY 4.0",
            "source": url,
            "valid": when.isoformat(),
            "fields": result,
            "classification": "forecast",
        }
    else:
        raise ValueError("Select an observation mode")
    eligible = [(d, r) for d, r in obs if timedelta() <= t - d <= timedelta(minutes=90)]
    if not eligible:
        raise ValueError("No matching report within the preceding 90 minutes")
    when, raw = max(eligible)
    return {
        "provider": provider,
        "source": url,
        "valid": when.isoformat(),
        "raw": raw,
        "fields": metar(raw),
        "classification": "station observation",
        "age_minutes": round((t - when).total_seconds() / 60, 1),
    }


def astronomy(p):
    zone = ZoneInfo(p.timezone)
    local = p.local.replace(tzinfo=zone)

    def sun(d):
        return solar(p.origin, d.isoformat(), p.axis)

    current = sun(local)
    midnight = local.replace(hour=0, minute=0, second=0)
    phases = {}
    for key, threshold in [("sun", -0.833), ("civil", -6)]:
        previous = sun(midnight)["elevation"]
        for i in range(1, 25):
            x = midnight + timedelta(hours=i)
            el = sun(x)["elevation"]
            if (previous < threshold) != (el < threshold):
                a = x - timedelta(hours=1)
                b = x
                for _ in range(9):
                    mid = a + (b - a) / 2
                    if (sun(mid)["elevation"] < threshold) == (previous < threshold):
                        a = mid
                    else:
                        b = mid
                phases[key + ("_rise" if el > previous else "_set")] = b.strftime(
                    "%H:%M"
                )
            previous = el
    current.update(
        phases,
        moon_cycle_approx=round(
            (
                (local - datetime(2000, 1, 6, 18, 14, tzinfo=UTC)).total_seconds()
                / 86400
                / 29.53059
            )
            % 1,
            4,
        ),
    )
    return current


def get(p, offline=False, refresh=False, now=None):
    now = now or datetime.now(UTC)
    t = p.local.replace(tzinfo=ZoneInfo(p.timezone)).astimezone(UTC)
    w = p.weather
    mode = w.mode
    base = {"requested": t.isoformat(), "station": p.station, "origin": list(p.origin)}
    params = w.model_dump()
    if mode == "manual" and not w.lock:
        return dict(
            **base,
            available=True,
            classification="artistic manual",
            render=params,
            fields={},
            missing=[],
            cached=False,
        )
    key = hashlib.sha256(
        json.dumps(
            [p.station, p.origin, mode, t.isoformat() if mode != "live" else "now"]
        ).encode()
    ).hexdigest()
    index = CACHE / (key + ".pointer")
    lock = w.lock
    if mode == "cached" and not lock and CACHE.is_dir():
        entries = [load(f) for f in CACHE.glob("*.json")]
        matches = [x for x in entries if all(x.get(k) == v for k, v in base.items())]
        if matches:
            lock = max(matches, key=lambda x: x["retrieved"])["id"]
    item = None
    if lock and (CACHE / (lock + ".json")).exists():
        item = load(CACHE / (lock + ".json"))
        if item["station"] != p.station or item["origin"] != base["origin"]:
            raise ValueError("Weather lock belongs to another location")
    elif not lock and index.exists():
        item = load(CACHE / (load(index) + ".json"))
    cached = True
    warning = None
    stale = (
        item
        and mode != "historical"
        and (now - datetime.fromisoformat(item["retrieved"])).total_seconds() > 600
    )
    if not lock and not offline and mode != "cached" and (refresh or not item or stale):
        try:
            item = dict(**base, **remote(p, t, now), retrieved=now.isoformat())
            item["id"] = hashlib.sha256(
                json.dumps(item, sort_keys=True).encode()
            ).hexdigest()
            save(CACHE / (item["id"] + ".json"), item)
            save(index, item["id"])
            cached = False
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
            warning = str(e)
    if not item:
        return dict(
            **base,
            available=False,
            classification="unavailable",
            warning=warning
            or "No matching local report. Choose manual weather or fetch online.",
            cached=False,
            fields={},
            missing=[],
        )
    if stale and cached and mode in ("live", "forecast") and not warning:
        warning = (
            "Cached weather is over ten minutes old. Refresh online for an update."
        )
    data = item["fields"]
    for k in ("base", "visibility", "clouds", "wind", "direction"):
        if k in data:
            params[k] = data[k]
    phenomena = " ".join(data.get("phenomena", []))
    params["rain"] = (
        60
        if "RA" in phenomena or "DZ" in phenomena or data.get("precipitation_mm", 0) > 0
        else 0
    )
    params["dust"] = 65 if any(x in phenomena for x in ("DU", "SS", "DS")) else 0
    if "CAVOK" in item.get("raw", "") or " NSC" in item.get("raw", ""):
        params["clouds"] = 6
    if w.lock and item["requested"] != t.isoformat():
        warning = "Locked observation differs from the lighting time."
    return dict(
        item,
        available=True,
        render=params,
        cached=cached,
        warning=warning,
        locked=bool(w.lock),
        age_now_minutes=round(
            (now - datetime.fromisoformat(item["valid"])).total_seconds() / 60, 1
        ),
        missing=[
            k
            for k in (
                "temperature",
                "humidity",
                "pressure",
                "visibility",
                "clouds",
                "layers",
                "wind",
                "direction",
                "gust",
                "precipitation_mm",
                "snowfall",
            )
            if k not in data
        ],
        confidence="model forecast"
        if item["classification"] == "forecast"
        else "station report, no independent verification",
    )
