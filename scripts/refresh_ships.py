#!/usr/bin/env python3
"""Refresh the embedded ship list in index.html from the UEX Corp vehicles API.

Keeps the planner a single self-contained file (no runtime fetch): this script
regenerates the `const SHIPS=[...]` array between the SHIPS:START / SHIPS:END
markers, plus `const MODULAR={...}` (from ship_overrides.json) between MODULAR:START / END. Run it locally, or let .github/workflows/update-ships.yml run it weekly.

    python scripts/refresh_ships.py            # fetch + rewrite index.html
    python scripts/refresh_ships.py --check     # exit 1 if the file would change

Source: https://api.uexcorp.space/2.0/vehicles  (public, no token, community-maintained)
"""
import argparse, json, re, sys, urllib.request
from pathlib import Path

API = "https://api.uexcorp.space/2.0/vehicles"
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OVERRIDES = Path(__file__).resolve().parent / "ship_overrides.json"
START, END = "// SHIPS:START", "// SHIPS:END"
MOD_START, MOD_END = "// MODULAR:START", "// MODULAR:END"


def fetch_ships(url=API):
    # generic client name only — never send personal info to a third-party service
    req = urllib.request.Request(url, headers={"User-Agent": "sc-cargo-planner-ship-updater"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    rows = data["data"] if isinstance(data, dict) else data
    ships = {}
    for v in rows:
        scu = v.get("scu") or 0
        name = re.sub(r"\s+", " ", (v.get("name_full") or "").strip())
        if not name or scu < 1 or v.get("is_ground_vehicle"):
            continue
        ships[name] = max(ships.get(name, 0), int(scu))  # dedup, keep largest SCU
    return ships


def load_overrides():
    if not OVERRIDES.exists():
        return {}
    return json.loads(OVERRIDES.read_text(encoding="utf-8"))


def check_modular(modular):
    # Fail loudly here rather than ship a layout the planner would silently misread.
    for ship, cfg in modular.items():
        if not cfg.get("modules"):
            raise ValueError(f"{ship}: needs at least one module")
        for module, grids in cfg["modules"].items():
            layout = cfg.get("base", []) + grids
            names = [n for n, _ in layout]
            if not layout:
                raise ValueError(f"{ship} / {module}: no cargo grids")
            if len(set(names)) != len(names):
                raise ValueError(f"{ship} / {module}: duplicate grid name")
            for n, scu in layout:
                if not n.strip() or any(c in n for c in '="<>\n'):
                    raise ValueError(f"{ship} / {module}: bad grid name {n!r}")
                if type(scu) is not int or scu < 1:
                    raise ValueError(f"{ship} / {module}: {n} needs a whole SCU above 0")


def apply_overrides(ships, ov):
    # Manual corrections that must survive the API refresh (modular ships, stale UEX numbers).
    for name in ov.get("remove", []):
        ships.pop(name, None)
    for name, scu in ov.get("set", {}).items():
        ships[name] = int(scu)
    # Modular ships are listed once, from MODULAR; drop flat entries ("X" or "X (Cargo)").
    for mod in ov.get("modular", {}):
        for name in [n for n in ships if n == mod or n.startswith(mod + " (")]:
            del ships[name]
    return ships


def render(ships):
    body = ",".join(f'["{n}",{s}]' for n, s in ships)
    return f"const SHIPS=[{body}];"


def render_modular(modular):
    body = json.dumps(modular, separators=(",", ":")).replace("<", "\\u003c")
    return f"const MODULAR={body};"


def rewrite(ships, modular):
    text = INDEX.read_text(encoding="utf-8")
    block = f"{START}\n{render(ships)}\n{END}"
    if START in text and END in text:
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), block, text, flags=re.S)
    else:  # first run: wrap the existing bare `const SHIPS=[...]` line
        new = re.sub(r"const SHIPS=\[.*?\];", block, text, flags=re.S)
    mod_block = f"{MOD_START}\n{render_modular(modular)}\n{MOD_END}"
    if MOD_START in new and MOD_END in new:
        pattern = re.escape(MOD_START) + r".*?" + re.escape(MOD_END)
        new = re.sub(pattern, lambda _: mod_block, new, flags=re.S)
    else:  # first run: add it right after the ship list
        new = new.replace(END, f"{END}\n{mod_block}", 1)
    return text, new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html would change, write nothing")
    ap.add_argument("--url", default=API)
    args = ap.parse_args()

    raw = fetch_ships(args.url)
    if not raw:
        print("No ships returned from API — aborting.", file=sys.stderr)
        return 2
    ov = load_overrides()
    modular = ov.get("modular", {})
    check_modular(modular)
    ships = sorted(apply_overrides(raw, ov).items())
    old, new = rewrite(ships, modular)
    changed = old != new
    scus = [s for _, s in ships]
    print(f"{len(ships)} fixed + {len(modular)} modular cargo ships (SCU {min(scus)}..{max(scus)}).", end=" ")
    if args.check:
        print("CHANGED" if changed else "up to date")
        return 1 if changed else 0
    if changed:
        INDEX.write_text(new, encoding="utf-8")
        print("index.html updated.")
    else:
        print("index.html already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
