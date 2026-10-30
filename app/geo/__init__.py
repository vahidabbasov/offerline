"""US places for the Job Sources search: suggestions as people type, and miles between places.

The data is GeoNames' US postal code list (www.geonames.org, CC BY 4.0), loaded once on first use.
"""

import math
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "us_zips.tsv"


@lru_cache(maxsize=1)
def _load():
    zips = {}
    cities = {}  # (city lower, state code) -> [name, state, state name, lat sum, lon sum, zip count]
    states = {}  # state code -> [name, lat sum, lon sum, count]
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        code, city, st, st_name, lat, lon = line.split("\t")
        lat, lon = float(lat), float(lon)
        zips[code] = (city, st, lat, lon)
        c = cities.setdefault((city.lower(), st), [city, st, st_name, 0.0, 0.0, 0])
        c[3] += lat
        c[4] += lon
        c[5] += 1
        s = states.setdefault(st, [st_name, 0.0, 0.0, 0])
        s[1] += lat
        s[2] += lon
        s[3] += 1
    city_list = [
        {"city": c[0], "state": c[1], "state_name": c[2], "lat": c[3] / c[5], "lon": c[4] / c[5], "size": c[5]}
        for c in cities.values()
    ]
    # Bigger places (more ZIP codes) come first among equal matches.
    city_list.sort(key=lambda c: -c["size"])
    state_list = {code: {"name": s[0], "lat": s[1] / s[3], "lon": s[2] / s[3]} for code, s in states.items()}
    names = {s["name"].lower(): code for code, s in state_list.items()}
    return zips, city_list, state_list, names


def _place(label, kind, lat, lon, city="", state=""):
    return {"label": label, "kind": kind, "lat": round(lat, 4), "lon": round(lon, 4), "city": city, "state": state}


def suggest(text: str, limit: int = 8) -> list[dict]:
    zips, cities, states, state_names = _load()
    text = text.strip()
    if not text:
        return []
    if text.isdigit():
        found = [(code, z) for code, z in zips.items() if code.startswith(text)][:limit]
        return [_place(f"{z[0]}, {z[1]} {code}", "zip", z[2], z[3], z[0], z[1]) for code, z in sorted(found)]

    city_part, _, state_part = (p.strip().lower() for p in text.partition(","))
    state_code = state_part.upper() if len(state_part) == 2 else state_names.get(state_part, "")
    out = []
    for c in cities:
        name = c["city"].lower()
        if not name.startswith(city_part):
            continue
        if state_part and not (c["state"] == state_code or c["state_name"].lower().startswith(state_part)):
            continue
        out.append(c)
        if len(out) >= limit * 4:
            break
    # Exact name matches first, then bigger places.
    out.sort(key=lambda c: (c["city"].lower() != city_part, -c["size"]))
    results = [_place(f"{c['city']}, {c['state']}", "city", c["lat"], c["lon"], c["city"], c["state"]) for c in out[:limit]]
    if not state_part and len(city_part) >= 3:
        # A matching state goes first: "virg" most likely means Virginia.
        matched = [_place(s["name"], "state", s["lat"], s["lon"], "", code)
                   for code, s in sorted(states.items(), key=lambda kv: kv[1]["name"]) if s["name"].lower().startswith(city_part)]
        results = matched[:2] + results
    return results[:limit]


def state_code(name: str) -> str:
    """ "Virginia" -> "VA", or empty when it isn't a US state."""
    return _load()[3].get((name or "").strip().lower(), "")


PLACE_PATTERN = re.compile(r"^\s*([A-Za-z .'\-]+?)\s*,\s*([A-Za-z]{2})\b")


def locate(text: str) -> tuple[float, float] | None:
    """Coordinates for "City, ST", "City, ST 12345" or a ZIP code, if we know the place."""
    if not text:
        return None
    zips, cities, states, _ = _load()
    zip_match = re.search(r"\b(\d{5})\b", text)
    if zip_match and zip_match.group(1) in zips:
        z = zips[zip_match.group(1)]
        return z[2], z[3]
    match = PLACE_PATTERN.match(text)
    if match:
        city, st = match.group(1).lower(), match.group(2).upper()
        for c in cities:
            if c["city"].lower() == city and c["state"] == st:
                return c["lat"], c["lon"]
    return None


def miles(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))
