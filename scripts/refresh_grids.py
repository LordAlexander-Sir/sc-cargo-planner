#!/usr/bin/env python3
"""Refresh each ship's real cargo grid layout, embedded in index.html, from sc-cargo.space.

sc-cargo.space (https://github.com/sccargospace/sc-cargo.space, MIT licence) keeps one JSON
file per ship listing every cargo grid's size. This script downloads that repo, works out
each grid's SCU (width x height x length, official layout, secured grids only) and writes

    const LAYOUTS={"Gatac Railen":[128,128,128,128,64,64], ...};

between the LAYOUTS:START / LAYOUTS:END markers, keyed by the names in SHIPS. Picking a
ship with a layout fills in its real grids instead of splitting the capacity evenly.
Run refresh_ships.py first, so the names line up.

    python scripts/refresh_grids.py                   # fetch + rewrite index.html
    python scripts/refresh_grids.py --check           # exit 1 if the file would change
    python scripts/refresh_grids.py --from-file FILE  # use a saved repo .tar.gz

Matching: an exact name (or a name from scripts/grid_overrides.json "aliases") always takes
the layout, even when its total differs from UEX's. A special edition that only matches by
prefix ("Drake Caterpillar Pirate Edition" -> "Drake Caterpillar") takes it only when the
totals agree. Modular ships (MODULAR) aren't in SHIPS, so they keep their own grids.
If the download fails, or far fewer ships match than before, nothing is written.
"""
import argparse, io, json, os, re, sys, tarfile, urllib.request
from pathlib import Path

SOURCE = "https://codeload.github.com/sccargospace/sc-cargo.space/tar.gz/refs/heads/main"
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OVERRIDES = Path(__file__).resolve().parent / "grid_overrides.json"
START, END = "// LAYOUTS:START", "// LAYOUTS:END"
MAKERS = {"consolidated outland": "C.O."}   # their manufacturer spelling -> UEX's
MIN_MATCHED = 50          # fewer matches than this means a bad or unexpected download
MIN_KEPT = 0.8            # refuse to replace the layouts with less than 80% as many


class RefreshError(Exception):
    pass


def fetch(from_file=None):
    """{file stem: vehicle json} for every grid file in the repo."""
    if from_file:
        raw = Path(from_file).read_bytes()
    else:
        # generic client name only — never send personal info to a third-party service
        req = urllib.request.Request(SOURCE, headers={"User-Agent": "sc-cargo-planner-grid-updater"})
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
    out = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        for m in tf.getmembers():
            hit = re.search(r"/src/grids/([^/]+)\.json$", m.name)
            if hit and m.isfile():
                out[hit[1]] = json.load(tf.extractfile(m))
    if not out:
        raise RefreshError("no grid files found in the download")
    return out


def grids_of(vehicle):
    """SCU of each secured grid in the official layout, or None if it's unusable."""
    layout = vehicle.get("official") or {}
    caps = []
    for group in layout.get("groups", []):
        for g in group.get("grids", []):
            if g.get("unsecured"):
                continue
            scu = int(g["width"]) * int(g["height"]) * int(g["length"])
            if scu > 0:
                caps.append(scu)
    return caps or None


def key(name):
    name = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", name)       # "[Concept]", "(Mk I)"
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def names_for(vehicle):
    maker = vehicle.get("manufacturer", "")
    makers = [maker, MAKERS.get(maker.casefold(), maker)]
    bases = [vehicle.get("name", "")] + list(vehicle.get("alternativeNames", []))
    return [f"{m} {b}" for m in dict.fromkeys(makers) for b in bases]


def build(vehicles, ships, overrides):
    """({ship name: [scu,...]}, notes) matching grid files to the names in SHIPS."""
    scu_of = dict(ships)
    by_key = {key(n): n for n in scu_of}
    aliases = overrides.get("aliases", {})
    skip = set(overrides.get("skip", []))
    layouts, notes, prefix = {}, [], []
    for stem, v in sorted(vehicles.items()):
        caps = grids_of(v)
        if not caps:
            continue
        ship = aliases.get(stem)
        if ship and ship not in scu_of:
            notes.append(f"alias {stem} -> {ship!r}: no such ship in SHIPS")
            ship = None
        ship = ship or next((by_key[key(n)] for n in names_for(v) if key(n) in by_key), None)
        if ship:
            layouts[ship] = caps
            if sum(caps) != scu_of[ship]:
                notes.append(f"{ship}: grids total {sum(caps)}, UEX says {scu_of[ship]} (using grids)")
        prefix.append((names_for(v), caps))
    # Special editions: "X Something Edition" borrows X's grids, but only if the totals agree.
    for ship, scu in scu_of.items():
        if ship in layouts:
            continue
        best = None
        for names, caps in prefix:
            for n in names:
                base = re.sub(r"\s*(\[[^\]]*\]|\([^)]*\))", "", n).strip().casefold()
                if ship.casefold().startswith(base + " ") and sum(caps) == scu:
                    if best is None or len(base) > best[0]:     # longest prefix wins
                        best = (len(base), caps)
        if best:
            layouts[ship] = best[1]
    for ship in skip:
        layouts.pop(ship, None)
    return dict(sorted(layouts.items())), notes


def render(layouts):
    body = ",\n".join(f"{json.dumps(n, ensure_ascii=False)}:{json.dumps(c)}" for n, c in layouts.items())
    return "const LAYOUTS={\n" + body + "\n};"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html would change, write nothing")
    ap.add_argument("--from-file", help="read a saved sc-cargo.space .tar.gz instead of downloading")
    ap.add_argument("--allow-shrink", action="store_true", help="accept far fewer layouts than before")
    args = ap.parse_args()

    try:
        text = INDEX.read_text(encoding="utf-8")
        if text.count(START) != 1 or text.count(END) != 1:
            raise RefreshError(f"index.html needs one {START} and one {END} marker")
        found = re.search(re.escape(START) + r"\s*const LAYOUTS=(\{.*?\});\s*" + re.escape(END), text, re.S)
        ships_m = re.search(r"const SHIPS=(\[.*?\]);", text, re.S)
        if not found or not ships_m:
            raise RefreshError("couldn't read LAYOUTS / SHIPS already in index.html")
        old = json.loads(found[1])
        ships = json.loads(ships_m[1])
        overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
        layouts, notes = build(fetch(args.from_file), ships, overrides)
        if len(layouts) < MIN_MATCHED:
            raise RefreshError(f"only {len(layouts)} ships matched a grid layout")
        if len(layouts) < len(old) * MIN_KEPT and not args.allow_shrink:
            raise RefreshError(f"layouts fell from {len(old)} to {len(layouts)} "
                               "(re-run with --allow-shrink if that is correct)")
    except (RefreshError, OSError, ValueError, KeyError, tarfile.TarError) as e:
        print(f"Grid layouts not updated: {e}", file=sys.stderr)
        return 2

    new = text[:found.start()] + f"{START}\n{render(layouts)}\n{END}" + text[found.end():]
    for n in notes:
        print("note:", n)
    for label, changed in (("added", set(layouts) - set(old)), ("removed", set(old) - set(layouts))):
        if changed:
            print(f"{label}: " + ", ".join(sorted(changed, key=str.casefold)))
    print(f"{len(layouts)} of {len(ships)} ships have a grid layout.", end=" ")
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
