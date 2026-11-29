#!/usr/bin/env python3
"""Refresh each ship's real cargo grid layout, embedded in index.html.

Sources, in order:
  1. Star Citizen Wiki API (https://api.star-citizen.wiki) — cargo grids read from the game
     files, so it's the default for every ship it has grids for.
  2. sc-cargo.space (https://github.com/sccargospace/sc-cargo.space, MIT licence) — community
     grid files, used only for ships the wiki has no grids for (concept ships, a few others).
     Grid SCU = width x height x length, official layout, secured grids only.

Writes, between the LAYOUTS:START / LAYOUTS:END markers and keyed by the names in SHIPS,

    const LAYOUTS={"Gatac Railen":[64,64,128,128,128,128], ...};
    const LAYOUTS_SCC=[...];      // the ships whose grids came from sc-cargo.space

Also writes, between SPOTS:START / SPOTS:END, where each grid sits seen from above, for the
planner's drawing:

    const GRID_SPOTS={"Gatac Railen":[[64,0,0,2,8],[128,4,0,4,8],...], ...};
    const SPOTS_CHECKED=[...];   // ships whose front and back someone has confirmed

Each box is [SCU, from the left, from the front, width, length] in SCU units, with a trailing 1
for a grid stacked on another. Positions come from sc-cargo.space and are used only where its
grid sizes equal ours box for box. In scripts/grid_overrides.json, "turn" lists ships its files
draw back to front, "spots" places a loadout by hand (modular ships: "Ship: Module"), and
"checked" lists the ships whose direction is confirmed.

Picking a ship with a layout fills in its real grids instead of splitting the capacity
evenly. Run refresh_ships.py first, so the names line up.

    python scripts/refresh_grids.py                      # fetch + rewrite index.html
    python scripts/refresh_grids.py --check              # exit 1 if the file would change
    python scripts/refresh_grids.py --wiki-file F.json   # saved list of wiki vehicles
    python scripts/refresh_grids.py --scc-file F.tar.gz  # saved sc-cargo.space repo

Matching: an exact name (or one from scripts/grid_overrides.json "aliases") always takes the
layout, even when its total differs from UEX's. A special edition that only matches by
prefix ("Drake Caterpillar Pirate Edition" -> "Drake Caterpillar") takes it only when the
totals agree. Modular ships (MODULAR) aren't in SHIPS, so they keep their own grids.
If a source fails the other is still used, but if far fewer ships match than before (or a
bad response), nothing is written.
"""
import argparse, io, json, os, re, sys, tarfile, unicodedata, urllib.parse, urllib.request
from pathlib import Path
from refresh_ships import MOD_START, MOD_END, OVERRIDES as SHIP_OVERRIDES, check_modular, render_modular

WIKI = "https://api.star-citizen.wiki/api/v2/vehicles?page%5Bsize%5D=50&page%5Bnumber%5D={page}"
WIKI_ITEM = "https://api.star-citizen.wiki/api/v2/items/{name}"
SCC = "https://codeload.github.com/sccargospace/sc-cargo.space/tar.gz/refs/heads/main"
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OVERRIDES = Path(__file__).resolve().parent / "grid_overrides.json"
START, END = "// LAYOUTS:START", "// LAYOUTS:END"
SPOT_START, SPOT_END = "// SPOTS:START", "// SPOTS:END"
MAKERS = {"consolidated outland": "C.O."}   # sc-cargo.space manufacturer spelling -> UEX's
MIN_MATCHED = 50          # fewer matches than this means a bad or unexpected download
MIN_KEPT = 0.8            # refuse to replace the layouts with less than 80% as many
# generic client name only — never send personal info to a third-party service
HEADERS = {"User-Agent": "sc-cargo-planner-grid-updater", "Accept": "application/json"}


class RefreshError(Exception):
    pass


def get(url, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=timeout) as r:
        return r.read()


def key(name):
    name = unicodedata.normalize("NFKD", name)               # "Hyūn" -> "Hyun"
    name = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", name)        # "[Concept]", "(Mk I)"
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def strip_tags(name):
    return re.sub(r"\s*(\[[^\]]*\]|\([^)]*\))", "", name).strip()


# ---- Star Citizen Wiki ----
def fetch_wiki(from_file=None):
    if from_file:
        return json.loads(Path(from_file).read_text(encoding="utf-8"))
    rows, page = [], 1
    while True:
        d = json.loads(get(WIKI.format(page=page)))
        rows += d.get("data") or []
        if page >= (d.get("meta") or {}).get("last_page", 1) or page > 50:
            return rows
        page += 1


def wiki_vehicles(rows):
    """[(names, [scu,...])] for every wiki vehicle with cargo grids."""
    out = []
    # Several rows can share a name (paint/event variants); the plainest class name wins.
    for r in sorted(rows, key=lambda r: len(r.get("class_name") or "")):
        caps = [int(g["scu"]) for g in r.get("cargo_grids") or [] if (g.get("scu") or 0) >= 1]
        if caps:
            names = [n for n in (r.get("game_name"), r.get("name"), r.get("shipmatrix_name")) if n]
            out.append((names, caps))
    return out


# ---- sc-cargo.space ----
def fetch_scc(from_file=None):
    raw = Path(from_file).read_bytes() if from_file else get(SCC)
    out = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        for m in tf.getmembers():
            hit = re.search(r"/src/grids/([^/]+)\.json$", m.name)
            if hit and m.isfile():
                out[hit[1]] = json.load(tf.extractfile(m))
    return out


def scc_vehicles(files, aliases):
    """[(names, [scu,...], alias-or-None)] for every sc-cargo.space grid file."""
    out = []
    for stem, v in sorted(files.items()):
        caps = []
        for group in (v.get("official") or {}).get("groups", []):
            for g in group.get("grids", []):
                scu = int(g["width"]) * int(g["height"]) * int(g["length"])
                if not g.get("unsecured") and scu > 0:
                    caps.append(scu)
        if caps:
            maker = v.get("manufacturer", "")
            makers = dict.fromkeys([maker, MAKERS.get(maker.casefold(), maker)])
            bases = [v.get("name", "")] + list(v.get("alternativeNames", []))
            out.append(([f"{m} {b}" for m in makers for b in bases] + bases, caps, aliases.get(stem)))
    return out


def scc_boxes(vehicle):
    """[[scu, x, z, width, length]] for one grid file, seen from above (a trailing 1 marks a grid
    stacked on another), or None if the boxes can't be shown without covering each other."""
    boxes = []                                     # [level, scu, x, z, width, length]
    for group in (vehicle.get("official") or {}).get("groups", []):
        for g in group.get("grids", []):
            scu = int(g["width"]) * int(g["height"]) * int(g["length"])
            if not g.get("unsecured") and scu > 0:
                boxes.append([g.get("y", 0), scu, group.get("x", 0) + g.get("x", 0),
                              group.get("z", 0) + g.get("z", 0), int(g["width"]), int(g["length"])])
    def overlap(a, b):
        return a[2] < b[2] + b[4] and b[2] < a[2] + a[4] and a[3] < b[3] + b[5] and b[3] < a[3] + a[5]
    upper = []
    for top in sorted((b for b in boxes if b[0] > 0), key=lambda b: b[0]):
        under = [b for b in boxes if b is not top and b[0] < top[0] and overlap(top, b)]
        if not under:
            continue
        if len(under) > 1:
            return None
        low = under[0]                             # share the lower grid's floor, half each
        half = low[5] / 2
        front = top[3] + top[5] / 2 <= low[3] + half
        top[2], top[4], top[5] = low[2], low[4], half
        top[3] = low[3] if front else low[3] + half
        low[3], low[5] = low[3] + half if front else low[3], half
        upper.append(top)
    if any(overlap(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:]):
        return None
    return [b[1:] + ([1] if any(b is u for u in upper) else []) for b in boxes]


def tidy(boxes, turn=False):
    """Start the boxes at 0,0, turn them front to back if asked, and list them front to back,
    left to right — the order the planner gives grids of one size their places in."""
    left, front = min(b[1] for b in boxes), min(b[2] for b in boxes)
    wide = max(b[1] + b[3] for b in boxes) - left
    deep = max(b[2] + b[4] for b in boxes) - front
    out = []
    for scu, x, z, w, l, *up in boxes:
        x, z = x - left, z - front
        if turn:
            x, z = wide - x - w, deep - z - l
        out.append([scu, *(int(v) if v == int(v) else v for v in (x, z, w, l)), *up])
    return sorted(out, key=lambda b: (b[2], b[1]))


def build_spots(scc_files, layouts, modular, ships, overrides, old, notes):
    """{ship or "ship: module": boxes} for every loadout whose positions are known."""
    wanted = dict(layouts)
    for ship, m in modular.items():
        for mod, grids in m.get("modules", {}).items():
            wanted[f"{ship}: {mod}"] = [g[1] for g in m.get("base", []) + grids]
    def fits(name, boxes):
        return name in wanted and sorted(b[0] for b in boxes) == sorted(wanted[name])
    if scc_files:
        vehicles, files = [], {}
        for stem, v in sorted(scc_files.items()):
            for names, caps, alias in scc_vehicles({stem: v}, overrides.get("aliases", {})):
                vehicles.append((names, caps, alias))
                files[id(caps)] = v
        spots = {}
        for ship, caps in match(vehicles, ships, [], "positions").items():
            boxes = scc_boxes(files[id(caps)])
            if boxes and fits(ship, boxes):
                spots[ship] = tidy(boxes, ship in overrides.get("turn", []))
    else:                                          # keep what we had, where it still fits
        spots = {n: b for n, b in old.items() if fits(n, b)}
    for name, boxes in overrides.get("spots", {}).items():
        if fits(name, boxes):
            spots[name] = tidy(boxes)
        else:
            notes.append(f"positions for {name}: sizes differ from its grids (not used)")
            spots.pop(name, None)
    return dict(sorted(spots.items()))


def render_spots(spots, checked):
    body = ",\n".join(f"{json.dumps(n, ensure_ascii=False)}:{json.dumps(b, separators=(',', ':'))}"
                      for n, b in spots.items())
    return ("// where each grid sits, seen from above: [SCU, from left, from front, width, length, stacked]\n"
            "// positions from sc-cargo.space (MIT), see THIRD_PARTY_NOTICES.md\n"
            "const GRID_SPOTS={\n" + body + "\n};\n"
            "// ships whose front and back have been confirmed\n"
            "const SPOTS_CHECKED=" + json.dumps([c for c in checked if c in spots], ensure_ascii=False) + ";")


# ---- Matching ----
def match(vehicles, ships, notes, label):
    """{ship: [scu,...]} for one source. vehicles = [(names, caps, alias)]."""
    scu_of = dict(ships)
    by_key = {}
    for s in scu_of:
        words = s.split(" ")
        by_key.setdefault(key(s), s)
        # "Gatac Railen" also answers to "Railen", "Grey's Market Shiv" to "Shiv" — but only
        # where that short name belongs to a single ship.
        for i in (1, 2):
            if len(words) > i:
                by_key.setdefault(("short", key(" ".join(words[i:]))), []).append(s)
    found = {}
    for names, caps, alias in vehicles:
        ship = alias if alias in scu_of else None
        if alias and not ship:
            notes.append(f"{label}: alias -> {alias!r}: no such ship in SHIPS")
        for n in names:
            if ship:
                break
            ship = by_key.get(key(n))
            short = by_key.get(("short", key(n)), [])
            if not ship and len(short) == 1:
                ship = short[0]
        if ship and ship not in found:
            found[ship] = caps
    # Special editions borrow the base ship's grids, but only if the totals agree.
    for ship, scu in scu_of.items():
        if ship in found:
            continue
        best = None
        for names, caps, _ in vehicles:
            for n in names:
                base = strip_tags(n).casefold()
                if base and ship.casefold().startswith(base + " ") and sum(caps) == scu:
                    if best is None or len(base) > best[0]:
                        best = (len(base), caps)
        if best:
            found[ship] = best[1]
    return found


def build(wiki_rows, scc_files, ships, overrides):
    notes = []
    aliases = overrides.get("aliases", {})
    wiki = match([(n, c, None) for n, c in wiki_vehicles(wiki_rows)], ships, notes, "wiki") if wiki_rows else {}
    scc = match(scc_vehicles(scc_files, aliases), ships, notes, "sc-cargo.space") if scc_files else {}
    layouts, from_scc = dict(wiki), []
    for ship, caps in scc.items():
        if ship not in layouts:
            layouts[ship] = caps
            from_scc.append(ship)
    for ship in overrides.get("skip", []):
        layouts.pop(ship, None)
    scu_of = dict(ships)
    for ship, caps in sorted(layouts.items()):
        if sum(caps) != scu_of[ship]:
            notes.append(f"{ship}: grids total {sum(caps)}, UEX says {scu_of[ship]} (using grids)")
    return dict(sorted(layouts.items())), sorted(s for s in from_scc if s in layouts), notes


def item_grids(item):
    """Every cargo grid SCU inside a wiki item (module items nest them in their ports)."""
    out = []
    def walk(o):
        if isinstance(o, dict):
            cg = o.get("cargo_grid")
            if isinstance(cg, dict) and (cg.get("scu") or 0) >= 1:
                out.append(int(cg["scu"]))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(item)
    return out


def fetch_item(class_name):
    d = json.loads(get(WIKI_ITEM.format(name=urllib.parse.quote(class_name))))
    return item_grids(d.get("data", d))


def wiki_modular(wiki_rows, ship_ov, rules, notes, fetch_item=fetch_item):
    """ship_overrides 'modular' with grid sizes refreshed from the wiki (names kept).

    A module rule is either a regex for a wiki vehicle class that includes the hull's grids
    (Galaxy: the Cargo version minus the base hull), or {"items": {label: item class}} for
    module items whose grids are added on top of the hull (Retaliator front/rear modules)."""
    out = json.loads(json.dumps(ship_ov.get("modular", {})))
    def grids(pattern):
        hits = [r for r in wiki_rows if re.fullmatch(pattern, r.get("class_name") or "")]
        if len(hits) != 1:
            return None
        return [int(g["scu"]) for g in hits[0].get("cargo_grids") or [] if (g.get("scu") or 0) >= 1]
    def named(old, sizes, prefix):
        if len(old) == len(sizes):
            return [[n, s] for (n, _), s in zip(old, sizes)]
        return [[f"{prefix} {i + 1}" if len(sizes) > 1 else prefix, s] for i, s in enumerate(sizes)]
    item_cache = {}
    def items(spec):
        """[[name, scu]] for {label: item class}, or None if any item is unreadable/empty."""
        rows = []
        for label, cls in spec.items():
            if cls not in item_cache:
                try:
                    item_cache[cls] = fetch_item(cls)
                except (OSError, ValueError) as e:
                    item_cache[cls] = None
                    notes.append(f"wiki item {cls}: {e}")
            g = item_cache[cls]
            if not g:
                return None
            rows += [[label if len(g) == 1 else f"{label} {i + 1}", s] for i, s in enumerate(g)]
        return rows
    for ship, rule in rules.items():
        if ship not in out:
            notes.append(f"modular {ship}: not in ship_overrides.json")
            continue
        base = grids(rule["base"])
        if base is None:
            notes.append(f"modular {ship}: wiki base {rule['base']!r} not found (kept as is)")
            continue
        new_mods = {}
        for mod, spec in rule["modules"].items():
            old = out[ship]["modules"].get(mod, [])
            if isinstance(spec, dict):
                got = items(spec["items"])
                if got:
                    new_mods[mod] = named(old, [s for _, s in got], "") if len(old) == len(got) else got
                    continue
            else:
                full = grids(spec)
                rest = list(full or [])
                for s in base:                         # the vehicle entry includes the hull's grids
                    if s in rest:
                        rest.remove(s)
                    else:
                        full = None
                if full:
                    new_mods[mod] = named(old, rest, mod if mod != "Cargo" else "Module")
                    continue
            notes.append(f"modular {ship} / {mod}: wiki data {spec!r} not usable (kept as is)")
            break
        else:
            out[ship]["base"] = named(out[ship].get("base", []), base, "Hangar")
            out[ship]["modules"].update(new_mods)
    return out


def render(layouts, from_scc):
    body = ",\n".join(f"{json.dumps(n, ensure_ascii=False)}:{json.dumps(c)}" for n, c in layouts.items())
    return ("const LAYOUTS={\n" + body + "\n};\n"
            "// grids for these come from sc-cargo.space (the wiki has none for them)\n"
            "const LAYOUTS_SCC=" + json.dumps(from_scc, ensure_ascii=False) + ";")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html would change, write nothing")
    ap.add_argument("--wiki-file", help="read a saved JSON list of wiki vehicles instead of downloading")
    ap.add_argument("--scc-file", help="read a saved sc-cargo.space .tar.gz instead of downloading")
    ap.add_argument("--allow-shrink", action="store_true", help="accept far fewer layouts than before")
    args = ap.parse_args()

    try:
        text = INDEX.read_text(encoding="utf-8")
        if text.count(START) != 1 or text.count(END) != 1:
            raise RefreshError(f"index.html needs one {START} and one {END} marker")
        if text.count(SPOT_START) != 1 or text.count(SPOT_END) != 1:
            raise RefreshError(f"index.html needs one {SPOT_START} and one {SPOT_END} marker")
        spot_re = re.escape(SPOT_START) + r".*?" + re.escape(SPOT_END)
        old_spots_m = re.search(r"const GRID_SPOTS=(\{.*?\});", re.search(spot_re, text, re.S)[0], re.S)
        if not old_spots_m:
            raise RefreshError("couldn't read GRID_SPOTS already in index.html")
        old_spots = json.loads(old_spots_m[1])
        found = re.search(re.escape(START) + r".*?" + re.escape(END), text, re.S)
        old_m = re.search(r"const LAYOUTS=(\{.*?\});", found[0], re.S)
        ships_m = re.search(r"const SHIPS=(\[.*?\]);", text, re.S)
        if not old_m or not ships_m:
            raise RefreshError("couldn't read LAYOUTS / SHIPS already in index.html")
        old = json.loads(old_m[1])
        ships = json.loads(ships_m[1])
        overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
        wiki_rows = scc_files = None
        try:
            wiki_rows = fetch_wiki(args.wiki_file)
        except (OSError, ValueError) as e:
            print(f"warning: wiki not read ({e}); using sc-cargo.space only", file=sys.stderr)
        try:
            scc_files = fetch_scc(args.scc_file)
        except (OSError, ValueError, tarfile.TarError) as e:
            print(f"warning: sc-cargo.space not read ({e}); using the wiki only", file=sys.stderr)
        layouts, from_scc, notes = build(wiki_rows, scc_files, ships, overrides)
        ship_ov_text = SHIP_OVERRIDES.read_text(encoding="utf-8")
        ship_ov = json.loads(ship_ov_text)
        if wiki_rows:
            ship_ov["modular"] = wiki_modular(wiki_rows, ship_ov, overrides.get("modular", {}), notes)
        check_modular(ship_ov.get("modular", {}))     # refuse a layout the page would misread
        spots = build_spots(scc_files, layouts, ship_ov.get("modular", {}), ships, overrides, old_spots, notes)
        if len(layouts) < MIN_MATCHED:
            raise RefreshError(f"only {len(layouts)} ships matched a grid layout")
        if len(layouts) < len(old) * MIN_KEPT and not args.allow_shrink:
            raise RefreshError(f"layouts fell from {len(old)} to {len(layouts)} "
                               "(re-run with --allow-shrink if that is correct)")
    except (RefreshError, OSError, ValueError, KeyError) as e:
        print(f"Grid layouts not updated: {e}", file=sys.stderr)
        return 2

    new = text[:found.start()] + f"{START}\n{render(layouts, from_scc)}\n{END}" + text[found.end():]
    spot_block = f"{SPOT_START}\n{render_spots(spots, overrides.get('checked', []))}\n{SPOT_END}"
    new = re.sub(spot_re, lambda _: spot_block, new, count=1, flags=re.S)
    mod_re = re.escape(MOD_START) + r".*?" + re.escape(MOD_END)
    if re.search(mod_re, new, re.S):
        mod_block = f"{MOD_START}\n{render_modular(ship_ov.get('modular', {}))}\n{MOD_END}"
        new = re.sub(mod_re, lambda _: mod_block, new, count=1, flags=re.S)
    new_ov_text = json.dumps(ship_ov, indent=2, ensure_ascii=False) + "\n"
    # keep each [name, SCU] pair, and each list of them, on one line like the hand-written file
    new_ov_text = re.sub(r'\[\s*("(?:[^"\\]|\\.)*"),\s*(\d+)\s*\]', r"[\1, \2]", new_ov_text)
    new_ov_text = re.sub(r'\[\s*((?:\["[^\n]*?\],?\s*)+)\]',
                         lambda m: "[" + re.sub(r",\s*", ", ", m[1].strip()) + "]", new_ov_text)
    ov_changed = json.loads(ship_ov_text) != ship_ov
    if ov_changed:
        print("modular grids changed: " + json.dumps(ship_ov.get("modular", {}), ensure_ascii=False))
    for n in notes:
        print("note:", n)
    for label, changed in (("added", set(layouts) - set(old)), ("removed", set(old) - set(layouts)),
                           ("changed", {s for s in layouts if s in old and old[s] != layouts[s]})):
        if changed:
            print(f"{label}: " + ", ".join(sorted(changed, key=str.casefold)))
    print(f"{len(layouts)} of {len(ships)} ships have a grid layout "
          f"({len(layouts) - len(from_scc)} wiki, {len(from_scc)} sc-cargo.space); "
          f"{len(spots)} loadouts have grid positions.", end=" ")
    if args.check:
        print("CHANGED" if new != text or ov_changed else "up to date")
        return 1 if new != text or ov_changed else 0
    if ov_changed:
        SHIP_OVERRIDES.write_text(new_ov_text, encoding="utf-8")
        print("ship_overrides.json updated.", end=" ")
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
