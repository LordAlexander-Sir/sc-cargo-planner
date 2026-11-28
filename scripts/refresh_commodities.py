#!/usr/bin/env python3
"""Refresh the commodity suggestions embedded in index.html from the UEX Corp API.

Keeps the planner a single self-contained file (no runtime fetch): this script rewrites
`const COMMODITIES=[...]` between the COMMODITIES:START / COMMODITIES:END markers. Run it
locally, or let .github/workflows/update-ships.yml run it weekly.

    python scripts/refresh_commodities.py                    # fetch + rewrite index.html
    python scripts/refresh_commodities.py --check            # exit 1 if the file would change
    python scripts/refresh_commodities.py --from-file FILE   # use a saved API response

The list is every commodity UEX shows as visible and in the live game, minus raw ores,
with scripts/commodity_overrides.json applied on top. If the download fails, or the result
is much smaller than expected, nothing is written. Use --allow-shrink when it really did
shrink that much.

Source: https://api.uexcorp.uk/2.0/commodities  (public, no token, community-maintained)
"""
import argparse, json, os, re, sys, urllib.request
from pathlib import Path

HOSTS = ["https://api.uexcorp.uk/2.0", "https://api.uexcorp.space/2.0"]
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OVERRIDES = Path(__file__).resolve().parent / "commodity_overrides.json"
START, END = "// COMMODITIES:START", "// COMMODITIES:END"
MIN_FROM_API = 40         # fewer usable names than this means a bad or unexpected response
MIN_KEPT = 0.8            # refuse to replace the list with less than 80% of its size


class RefreshError(Exception):
    pass


def fetch(from_file=None):
    if from_file:
        payload = json.loads(Path(from_file).read_text(encoding="utf-8"))
    else:
        failures = []
        for host in HOSTS:
            try:
                # generic client name only — never send personal info to a third-party service
                req = urllib.request.Request(f"{host}/commodities", headers={
                    "User-Agent": "sc-cargo-planner-commodity-updater", "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    payload = json.load(r)
                break
            except (OSError, ValueError) as e:
                failures.append(f"{host}: {e}")
        else:
            raise RefreshError("; ".join(failures))
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        status = payload.get("status") if isinstance(payload, dict) else "unreadable"
        raise RefreshError(f"API status {status!r}")
    return payload.get("data") or []


def clean(name):
    return re.sub(r"\s+", " ", str(name or "")).strip()


def usable(name):
    # A mission line reads "Deliver 5 <commodity> to <station>", so a name can't contain
    # " to " or characters the page treats as markup.
    return bool(name) and not re.search(r'[<>"]|\sto\s', name, re.I)


def build(rows, overrides):
    """Names for the dropdown, plus the ones that had to be skipped."""
    rename = {k.casefold(): v for k, v in overrides.get("rename", {}).items()}
    names, skipped = {}, []
    for row in rows:
        if row.get("is_visible") == 0 or row.get("is_available_live") == 0 or row.get("is_raw") == 1:
            continue
        name = clean(row.get("name"))
        name = rename.get(name.casefold(), name)
        if usable(name):
            names.setdefault(name.casefold(), name)
        elif name:
            skipped.append(name)
    if len(names) < MIN_FROM_API:
        raise RefreshError(f"only {len(names)} usable commodities in the response")
    for name in map(clean, overrides.get("add", [])):
        if not usable(name):
            raise RefreshError(f"commodity_overrides.json: can't use the name {name!r}")
        names[name.casefold()] = name                 # your spelling wins
    for name in overrides.get("remove", []):
        names.pop(clean(name).casefold(), None)
    return sorted(names.values(), key=str.casefold), skipped


def render(names):
    body = ",\n".join(json.dumps(n, ensure_ascii=False) for n in names)
    return f"const COMMODITIES=[\n{body}\n];"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html would change, write nothing")
    ap.add_argument("--from-file", help="read a saved API response instead of downloading")
    ap.add_argument("--allow-shrink", action="store_true", help="accept far fewer commodities than before")
    args = ap.parse_args()

    try:
        text = INDEX.read_text(encoding="utf-8")
        if text.count(START) != 1 or text.count(END) != 1:
            raise RefreshError(f"index.html needs one {START} and one {END} marker")
        block_re = re.escape(START) + r"\s*const COMMODITIES=(\[.*?\]);\s*" + re.escape(END)
        found = re.search(block_re, text, re.S)
        if not found:
            raise RefreshError("couldn't read the commodity list already in index.html")
        old = json.loads(found[1])
        overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
        names, skipped = build(fetch(args.from_file), overrides)
        if len(names) < len(old) * MIN_KEPT and not args.allow_shrink:
            raise RefreshError(f"commodities fell from {len(old)} to {len(names)} "
                               "(re-run with --allow-shrink if that is correct)")
    except (RefreshError, OSError, ValueError) as e:
        print(f"Commodities not updated: {e}", file=sys.stderr)
        return 2

    block = f"{START}\n{render(names)}\n{END}"
    new = text[:found.start()] + block + text[found.end():]
    for name in skipped:
        print("skipped:", name)
    for label, changed in (("added", set(names) - set(old)), ("removed", set(old) - set(names))):
        if changed:
            print(f"{label}: " + ", ".join(sorted(changed, key=str.casefold)))
    print(f"{len(names)} commodities.", end=" ")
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
