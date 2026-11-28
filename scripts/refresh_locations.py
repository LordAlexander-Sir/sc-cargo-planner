#!/usr/bin/env python3
"""Refresh the locations and distances embedded in index.html from the UEX Corp API.

Keeps the planner a single self-contained file (no runtime fetch): this script rewrites
`const LOCATION_DATA={...}` between the LOCATIONS:START / LOCATIONS:END markers. Run it
locally, or let .github/workflows/update-ships.yml run it weekly.

    python scripts/refresh_locations.py                   # fetch + rewrite index.html
    python scripts/refresh_locations.py --check           # exit 1 if the file would change
    python scripts/refresh_locations.py --save-dir DIR    # also keep the raw API responses
    python scripts/refresh_locations.py --from-dir DIR    # rebuild from saved responses

If a download fails, or the new data is much smaller than what is already embedded,
nothing is written. Use --allow-shrink when UEX really did remove that much.

Source: https://api.uexcorp.uk/2.0  (public, no token, community-maintained)
"""
import argparse, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

HOSTS = ["https://api.uexcorp.uk/2.0", "https://api.uexcorp.space/2.0"]
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OVERRIDES = Path(__file__).resolve().parent / "location_overrides.json"
START, END = "// LOCATIONS:START", "// LOCATIONS:END"
MIN_KEPT = 0.8            # refuse to replace the data with less than 80% of the locations
MAX_MISSING = 0.05        # refuse if more than 5% of a system's distances are absent

# Alias strength: when two places claim the same text, only the strongest claim counts.
PINNED, NAME, NICKNAME, ORBIT = range(4)


class RefreshError(Exception):
    pass


# ---------------------------------------------------------------- download
class Api:
    def __init__(self, from_dir=None, save_dir=None):
        self.from_dir = Path(from_dir) if from_dir else None
        self.save_dir = Path(save_dir) if save_dir else None
        self.host = None

    def get(self, resource, **params):
        label = "_".join([resource] + [f"{k}-{v}" for k, v in sorted(params.items())])
        if self.from_dir:
            path = self.from_dir / f"{label}.json"
            if not path.exists():
                raise RefreshError(f"{label}: no saved response in {self.from_dir}")
            payload = json.loads(path.read_text(encoding="utf-8"))
        else:
            payload = self._download(resource, params, label)
        if not isinstance(payload, dict) or payload.get("status") != "ok":
            status = payload.get("status") if isinstance(payload, dict) else "unreadable"
            raise RefreshError(f"{label}: API status {status!r}")
        if self.save_dir:
            self.save_dir.mkdir(parents=True, exist_ok=True)
            (self.save_dir / f"{label}.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
        return payload.get("data") or []

    def _download(self, resource, params, label):
        query = "?" + urllib.parse.urlencode(params) if params else ""
        failures = []
        for host in [self.host] if self.host else HOSTS:
            for attempt in (1, 2):
                time.sleep(0.6 if attempt == 1 else 5)  # stay under 120 requests per minute
                try:
                    # generic client name only — never send personal info to a third-party service
                    req = urllib.request.Request(f"{host}/{resource}{query}", headers={
                        "User-Agent": "sc-cargo-planner-location-updater", "Accept": "application/json"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        payload = json.load(r)
                    self.host = host
                    return payload
                except (OSError, ValueError) as e:
                    failures.append(f"{host}: {e}")
        raise RefreshError(f"{label}: " + "; ".join(failures))


# ---------------------------------------------------------------- names
def fold(s):
    """Lowercase words without accents or punctuation (matches foldName in index.html)."""
    s = "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def key(s):
    """The form aliases are stored and looked up in: folded, with the spaces removed."""
    return fold(s).replace(" ", "")


def clean(s):
    return " ".join((s or "").split())


def display_name(loc, renames):
    name = loc["name"]
    if name in renames:
        return renames[name]
    if re.match(r"[A-Z]{3}-L\d .+ Station$", name):
        return name[:-len(" Station")]
    return name


def name_aliases(loc):
    """(text, strength) for every way a player or contract might write this place."""
    name = loc["name"]
    out = [(name, NAME), (loc["display"], NAME)]
    if loc.get("nickname"):
        out.append((clean(loc["nickname"]), NICKNAME))
    short = []
    m = re.match(r"([A-Z]{3}-L\d) (.+?)(?: Station)?$", name)
    if m:
        short += [m[1], m[2], f"{m[2]} Station", f"{m[1]} {m[2]}"]
    m = re.match(r"(.+?)(?: Service)? Station$", name)
    if m:
        short.append(m[1])
    m = re.match(r"Rayari (.+?) Research Outpost$", name)
    if m:
        short += [m[1], f"Rayari {m[1]}"]
    m = re.match(r"Shubin Mining Facility (.+)$", name)
    if m:
        short += [m[1], f"Shubin {m[1]}"]
    m = re.match(r"ArcCorp Mining Area (.+)$", name)
    if m:
        short += [f"ArcCorp {m[1]}", f"Mining Area {m[1]}", f"ArcCorp Mining {m[1]}"]
    m = re.match(r"(.+ Gateway) \(.+\)$", name)
    if m:
        short.append(m[1])            # shared by both sides; the system name decides
    out += [(s, NICKNAME) for s in short]
    return out


def orbit_aliases(loc, body_aliases):
    m = re.match(r"(.+) Lagrange Point (\d)$", loc.get("orbit_name") or "")
    if not m:
        return []
    bodies = [m[1]] + [alias for alias, body in body_aliases.items() if body == m[1]]
    return [(text, ORBIT) for b in bodies for text in (f"{b} Lagrange Point {m[2]}", f"{b} L{m[2]}")]


def spellings(text):
    """Common variants: '&' typed as 'and', and the zero in SM0-13 typed as a letter."""
    forms = {text, text.replace("&", " and ")}
    forms |= {re.sub(r"(?i)sm0", "SMO", f) for f in forms}
    return {k for k in map(key, forms) if len(k) >= 3 and not k.isdigit()}


# ---------------------------------------------------------------- build
def load_locations(api, ov):
    rows = []
    for resource in ("space_stations", "outposts"):
        found = api.get(resource)
        if not found:
            raise RefreshError(f"{resource}: the API returned nothing")
        rows += [dict(r, kind=resource) for r in found]
    systems = sorted({r["id_star_system"] for r in rows if r.get("is_available_live")})
    for system in systems:
        rows += [dict(r, kind="cities") for r in api.get("cities", id_star_system=system)]

    hidden, orbits = set(ov.get("hide", [])), ov.get("orbit", {})
    kept, skipped = [], []
    for r in rows:
        r["name"] = clean(r.get("name"))
        if not r["name"] or not r.get("is_available_live") or r.get("is_decommissioned"):
            continue
        if r["name"] in orbits:
            r["id_orbit"] = orbits[r["name"]]
        if r["name"] in hidden:
            skipped.append(f"{r['name']} (hidden by override)")
        elif not r.get("id_orbit") or not r.get("id_star_system"):
            skipped.append(f"{r['name']} (UEX gives it no orbit)")
        else:
            kept.append(r)
    if not kept:
        raise RefreshError("no usable locations in the API data")
    return kept, skipped


def name_locations(locations, ov):
    """Give every location a unique display name."""
    renames = ov.get("rename", {})
    for loc in locations:
        loc["display"] = display_name(loc, renames)
    for suffix in (lambda l: l.get("moon_name") or l.get("planet_name") or l.get("star_system_name"),
                   lambda l: f"#{l['kind']} {l['id']}"):
        count = Counter(fold(l["display"]) for l in locations)
        for loc in locations:
            if count[fold(loc["display"])] > 1:
                loc["display"] += f" ({suffix(loc)})"


def build_aliases(locations, ov):
    body_aliases = ov.get("body_aliases", {})
    pinned = ov.get("aliases", {})
    claims = defaultdict(dict)                      # alias -> {location index: strength}
    for i, loc in enumerate(locations):
        texts = name_aliases(loc) + orbit_aliases(loc, body_aliases)
        texts += [(t, PINNED) for t in pinned.get(loc["name"], [])]
        for text, strength in texts:
            for k in spellings(text):
                claims[k][i] = min(strength, claims[k].get(i, strength))
    result = defaultdict(list)
    for alias, holders in claims.items():
        best = min(holders.values())
        for i, strength in holders.items():
            if strength == best:
                result[i].append(alias)
    return result


def build_bodies(locations, ov):
    """Planet and moon names -> the orbit used to estimate places that aren't listed."""
    votes = defaultdict(Counter)
    for loc in locations:
        spot = (loc["id_star_system"], loc["id_orbit"])
        orbit = loc.get("orbit_name") or ""
        for body in (loc.get("moon_name"), None if "Lagrange" in orbit or "Gateway" in orbit else orbit):
            if body and body != loc["name"]:
                votes[body][spot] += 1
    bodies = {}
    for body, count in votes.items():
        system, orbit = count.most_common(1)[0][0]
        bodies[key(body)] = [system, orbit, body]
    for alias, body in ov.get("body_aliases", {}).items():
        if key(body) in bodies:
            bodies.setdefault(key(alias), bodies[key(body)])
    return dict(sorted(bodies.items()))


def build_jumps(locations):
    """Pair 'B Gateway' in system A with 'A Gateway' in system B."""
    gates = {}
    for loc in locations:
        m = re.match(r"(.+?) Gateway \(.+\)$", loc["name"])
        if m and loc.get("is_jump_point"):
            gates[(fold(loc["star_system_name"]), fold(m[1]))] = loc
    jumps = []
    for (here, there), gate in gates.items():
        other = gates.get((there, here))
        if other:
            jumps.append([gate["id_star_system"], gate["id_orbit"],
                          other["id_star_system"], other["id_orbit"]])
    return sorted(jumps)


def version(row):
    return tuple(int(n) for n in re.findall(r"\d+", str(row.get("game_version") or "")))


def build_distances(api, locations):
    distances, warnings = {}, []
    for system in sorted({l["id_star_system"] for l in locations}):
        rows = api.get("orbits_distances", id_star_system_origin=system,
                       id_star_system_destination=system)
        used = {l["id_orbit"] for l in locations if l["id_star_system"] == system}
        found = defaultdict(list)
        for r in rows:
            a, b = r.get("id_orbit_origin"), r.get("id_orbit_destination")
            try:
                gm = float(r.get("distance"))
            except (TypeError, ValueError):
                continue
            if a in used and b in used and a != b and gm >= 0:
                found[tuple(sorted((a, b)))].append((version(r), gm))
        table = {}
        for (a, b), values in sorted(found.items()):
            newest = max(v for v, _ in values)               # prefer the latest game version
            latest = [gm for v, gm in values if v == newest]
            table[f"{a}-{b}"] = round(sum(latest) / len(latest))
        pairs = len(used) * (len(used) - 1) // 2
        missing = [p for p in combinations(sorted(used), 2) if p not in found]
        name = next(l["star_system_name"] for l in locations if l["id_star_system"] == system)
        if pairs and len(missing) > pairs * MAX_MISSING:
            raise RefreshError(f"{name}: {len(missing)} of {pairs} distances are missing")
        if missing:
            warnings.append(f"{name}: {len(missing)} of {pairs} distances are missing (treated as unknown)")
        distances[str(system)] = table
    return distances, warnings


def build(api, ov):
    jump_cost = ov.get("jump_cost", 150)
    if not isinstance(jump_cost, (int, float)) or jump_cost < 0:
        raise RefreshError("jump_cost in location_overrides.json must be a number, 0 or more")
    locations, skipped = load_locations(api, ov)
    locations.sort(key=lambda l: (fold(l["name"]), l.get("moon_name") or "", l["kind"], l["id"]))
    name_locations(locations, ov)
    aliases = build_aliases(locations, ov)
    jumps = build_jumps(locations)
    distances, warnings = build_distances(api, locations)

    systems = {str(l["id_star_system"]): l["star_system_name"] for l in locations}
    linked = {str(j[0]) for j in jumps}
    if len(systems) > 1:
        warnings += [f"{n}: no jump gateway pair found, so routes can't leave it"
                     for s, n in systems.items() if s not in linked]
    known = {l["name"] for l in load_names(locations, skipped)}
    for section in ("rename", "aliases", "orbit"):
        warnings += [f"override '{section}' names {n!r}, which UEX no longer lists"
                     for n in ov.get(section, {}) if n not in known]

    rows = []
    for i, loc in sorted(enumerate(locations), key=lambda p: fold(p[1]["display"])):
        # what to show beside the name, and the words that tell same-named places apart
        body = loc.get("moon_name") or loc.get("planet_name") or ""
        quals = [loc.get("moon_name"), loc.get("planet_name"), loc.get("star_system_name")]
        rows.append([loc["display"], loc["id_star_system"], loc["id_orbit"], body,
                     sorted(aliases[i]), sorted({key(q) for q in quals if q})])
    data = {"jumpCost": jump_cost, "systems": dict(sorted(systems.items())), "jumps": jumps,
            "locations": rows, "bodies": build_bodies(locations, ov), "distances": distances}
    return data, skipped, warnings


def load_names(locations, skipped):
    """Every UEX name seen, used or not, so overrides for hidden places don't look stale."""
    return locations + [{"name": s.rsplit(" (", 1)[0]} for s in skipped]


# ---------------------------------------------------------------- index.html
def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")


def render(data):
    parts = []
    for name, value in data.items():
        if name == "locations":                       # one per line keeps weekly diffs readable
            body = "[\n" + ",\n".join(compact(v) for v in value) + "\n]"
        elif name == "distances":
            body = "{\n" + ",\n".join(f"{compact(s)}:{compact(t)}" for s, t in value.items()) + "\n}"
        else:
            body = compact(value)
        parts.append(f"{compact(name)}:{body}")
    return "const LOCATION_DATA={\n" + ",\n".join(parts) + "\n};"


def embedded(text):
    """The data currently in index.html, or None on the first run."""
    m = re.search(re.escape(START) + r"\s*const LOCATION_DATA=(\{.*?\});\s*" + re.escape(END), text, re.S)
    return json.loads(m[1]) if m else None


def check_not_shrunk(old, new):
    problems = []
    if len(new["locations"]) < len(old["locations"]) * MIN_KEPT:
        problems.append(f"locations fell from {len(old['locations'])} to {len(new['locations'])}")
    gone = set(old["systems"].values()) - set(new["systems"].values())
    if gone:
        problems.append("star systems disappeared: " + ", ".join(sorted(gone)))
    links = lambda d: {(d["systems"][str(a)], d["systems"][str(c)]) for a, _, c, _ in d["jumps"]}
    lost = links(old) - links(new)
    if lost:
        problems.append("jump links disappeared: " + ", ".join(f"{a} -> {b}" for a, b in sorted(lost)))
    if problems:
        raise RefreshError("; ".join(problems) + " (re-run with --allow-shrink if that is correct)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html would change, write nothing")
    ap.add_argument("--from-dir", help="read saved API responses instead of downloading")
    ap.add_argument("--save-dir", help="keep a copy of the API responses")
    ap.add_argument("--allow-shrink", action="store_true", help="accept far fewer locations than before")
    args = ap.parse_args()

    try:
        text = INDEX.read_text(encoding="utf-8")
        if text.count(START) != 1 or text.count(END) != 1:
            raise RefreshError(f"index.html needs one {START} and one {END} marker")
        ov = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
        data, skipped, warnings = build(Api(args.from_dir, args.save_dir), ov)
        old = embedded(text)
        if old and not args.allow_shrink:
            check_not_shrunk(old, data)
    except (RefreshError, ValueError, KeyError) as e:
        print(f"Locations not updated: {e}", file=sys.stderr)
        return 2

    block = f"{START}\n{render(data)}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    for line in skipped:
        print("skipped:", line)
    for line in warnings:
        print("warning:", line, file=sys.stderr)
    per_system = Counter(data["systems"][str(r[1])] for r in data["locations"])
    print(f"{len(data['locations'])} locations ("
          + ", ".join(f"{n} {c}" for n, c in sorted(per_system.items()))
          + f"), {len(data['jumps']) // 2} jump links.", end=" ")
    if args.check:
        print("CHANGED" if new != text else "up to date")
        return 1 if new != text else 0
    if new == text:
        print("index.html already up to date.")
        return 0
    temp = INDEX.with_suffix(".html.tmp")
    temp.write_text(new, encoding="utf-8")
    os.replace(temp, INDEX)                           # never leave a half-written file
    print("index.html updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
