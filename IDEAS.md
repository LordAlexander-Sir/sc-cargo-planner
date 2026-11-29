# Ideas we're talking about

Feature ideas that are being discussed but **not built yet**. Nothing here is decided;
add your thoughts, or open an issue or PR if you want to pick one up.

## Keeping a haul, haul history, and sharing with your crew

**Status:** steps 1 and 3 are built (see the README); steps 2 and 4 are not started. One
plan, built in four steps; each step is useful on its own and reuses the one before it.

In-game missions vanish when you log off, so the current haul only needs to survive a play
session. What's worth keeping long term is a record of how you did.

Not covered yet by what's built: marking missions completed or failed (belongs with step
2's **Finish haul**) and the crew split with each person's cut (the planner has no split
input).

### The shared piece: one "haul" record

Everything below saves, sends or shows the same small object, with a version number:

- the setup: ship, module, the actual grid sizes (not just the ship name, so a weekly data
  refresh never reshapes a run in progress), start location, route override
- the pasted mission text
- hand edits as a short list ("moved stack X to G4"), replayed on top of the rebuilt plan
- progress: which stops are done, which missions were completed or failed
- the crew split, and the haul's start time

Only inputs are stored, not the computed plan: planning is deterministic, so rebuilding
from the same inputs gives the same plan. Hand edits that no longer apply after the
missions change are dropped with a note instead of breaking the page.

### Step 1: survive a refresh or closed tab (local) — built

- Autosave the haul in the browser on every change; on reload, fill everything back in and
  rebuild the plan, reopening at the current stop.
- Auto-expire after about 12 hours, since missions don't outlast a session anyway.
- A **Start new haul** button clears it (the earnings log is untouched).
- Stays on the device, like everything else the planner keeps today. Private windows
  forget it when closed.

**Effort:** a few hours, plus about half a day for hand edits and stop progress.

### Step 2: haul history (local)

- A **Finish haul** button: tick which missions you actually completed, and the haul is
  saved as a record: date, start-to-finish time, ship, missions done and failed, SCU
  moved, stops, systems, mission payout plus trade-pickup profit, your share of the split.
- Shows lifetime totals, aUEC per hour and per SCU, best haul and best week, per-ship
  comparison, favourite stations and routes, and a weekly earnings chart.
- Existing earnings-log entries carry over (with less detail). Export to CSV.

**Effort:** about a day.

### Step 3: static share link (copy-paste) — built, without the crew split

- A **Share** button packs the haul into the link (compressed, after `#plan=`) and copies
  it. Your crew opens it and sees a **read-only** view: stops, grids, stop view, and each
  person's cut of the split. A banner says whose plan it is.
- The data is in the link itself, so there's no server involved, and the part after `#` is
  never sent to GitHub. Anyone you give the link to can read it.
- It's a snapshot: when you add missions, press Share again and resend.
- Same pattern the Session Analyzer already uses for the extension handoff (`#ext=`).

**Effort:** about half a day.

### Step 4: live Jobs through the Discord bot (auto-updating)

The bot already runs an HTTPS API at `api.scflightledger.com` (behind Cloudflare) that
accepts calls from this GitHub Pages site and checks Discord sign-in. Jobs would use it:

1. **Sign in with Discord** in the planner (identify scope only, as the Hangar Exporter
   extension does). The planner handles the return from Discord itself, checks a random
   state value, and wipes the token from the address bar.
2. **Start job:** the bot creates a job with you as owner and returns a share link
   (`#job=<secret token>`). Can also be started from Discord (`/job start`), with the bot
   posting the link in the channel.
3. **Live updates:** each change in the owner's planner is sent to the bot (only the owner
   can update). Viewers' pages check every few seconds and follow along, read-only. No
   sign-in needed to view, or optionally require being in the Discord server.
4. **Finish job:** records the payout and everyone's share in the bot's database, per
   Discord user. That gives a crew-wide history and org leaderboards, and the bot can
   post a summary ("Job done: 1.2M aUEC, A 600k / B 600k").

**Bot side, new work:** job storage in the bot's database (not memory, so a restart
doesn't drop a running job), endpoints to create / update (owner only) / read / finish,
24-hour expiry, optional `/job` command. The existing `/api/session` handoff (store once,
read by token, 24 h, in memory) is the model to extend.

**Planner side, new work:** Discord sign-in, Start job, automatic sending of changes, and
the read-only viewer (shared with step 3).

**Things to keep in mind**

- If the bot's machine is offline, live sharing stops; the planner itself keeps working,
  and the static link (step 3) still works.
- The planner's privacy note needs a line saying shared jobs go to the bot and are kept
  24 hours. The data is missions, stations and SCU, nothing personal.
- The Hangar Exporter privacy page (sc-session-analyzer `privacy.html`) is already out of
  date: it says there's no backend, but the extension now sends to the bot's API.
- The Chrome extension isn't needed for any of this. Its one possible later use is a
  "your ships" list in the ship picker, which the bot can also supply after sign-in.

**Effort:** about a day on the bot and a day on the planner.

### Step 4 alternative: live Jobs without the bot (free hosted service)

**Open decision for whoever picks this up:** bot, or a free hosted service? Both are free
for a group our size. Steps 1–3 need no server either way; only live updates and
cross-device history need something in the middle.

Assumed job: 1 owner + 3 viewers, about 3 hours, about 100 updates from the owner (saved
after a short pause in editing, not on every keystroke). Free-tier limits below are from
memory and change over time; check current numbers before choosing.

| Free option | What runs out first | Rough capacity |
|---|---|---|
| **Firebase Realtime Database** | 100 people connected at once; ~10 GB a month downloaded | ~25 crews at the same time, ~80 jobs a day |
| **Supabase** | 200 people connected at once; ~2M live messages a month | ~50 crews at the same time, ~150 jobs a day. Free projects pause after about a week unused |
| **Cloudflare Workers + D1** | ~100k requests a day (every viewer "any changes?" check counts) | ~15 jobs a day checking every 5 s, ~45 every 15 s. Durable Objects (live connections) would lift this but is more setup |
| **Cloudflare Workers + KV** | ~1k writes a day | ~10 jobs a day. Too tight |
| **PeerJS (browser to browser)** | No real cap; nothing stored | Unlimited, but only live while the owner's page is open; no history |

Firebase and Supabase push changes to viewers, so the limit is people connected at once.
The simple Cloudflare setup has viewers checking every few seconds, so the limit is daily
requests.

**Bot vs free service**

| | Discord bot | Free hosted service |
|---|---|---|
| Capacity | No usage caps; limited by the home machine and its upload speed. Hundreds of viewers is fine | Capped by the free tier (table above) |
| Cost / accounts | Already running; Cloudflare in front is free | Free, but a new account and service to look after |
| Sign-in and security | Discord sign-in, rate limits and size caps already built | Must set up sign-in and rules ("only the owner can update") |
| History | Lives with the bot's other data (profiles, fleet, leaderboards) | Separate from the bot's data |
| Reliability | One machine at home: if it's off or offline, live sharing stops | Runs on the provider's servers, up when our PCs aren't |
| Who can use it | Best for our Discord | Works for anyone, Discord or not |

Either way, if the live part is down the planner still works and the static share link
(step 3) still works, so an outage only costs live updates.

### Suggested order

1 → 3 → 2 → 4. Steps 1 and 3 are quick wins with no server; step 2 adds history locally;
step 4 makes sharing live and moves history to the bot so it follows you across devices.

## Top-down grid map (schematic)

**Status:** discussed, not started. We prefer the simple schematic over true positions.

**Why:** so players can remember how they broke their cargo space down. If you split a
single big grid into zones (say an Ironclad into 6), the planner only knows the names and
sizes. A picture makes it easy to agree with your crew which zone is which.

**What it would show**

- One top-down drawing next to the grid list, with **FRONT** at the top, **BACK** at the
  bottom, and **LEFT** and **RIGHT** on the sides.
- Each grid or zone as a rectangle labelled with its identifier (`G1`, `G2`, ...) and SCU.
- It updates as you change the grid count or sizes, and prints with the plan.

```
              FRONT
     ┌───────────┬───────────┐
     │    G1     │    G2     │
L    │  367 SCU  │  367 SCU  │    R
E    ├───────────┼───────────┤    I
F    │    G3     │    G4     │    G
T    │  367 SCU  │  367 SCU  │    H
     ├───────────┼───────────┤    T
     │    G5     │    G6     │
     │  366 SCU  │  366 SCU  │
     └───────────┴───────────┘
              BACK
```

**How the layout would be worked out**

- **Even zones of one grid:** a tidy pattern of left/right columns and front/middle/back
  rows (2 × 3 for six zones). Odd counts get one row with a different number of zones.
- **Uneven zones:** a bigger zone gets a bigger share of the floor, so the picture
  matches the numbers.
- **Ships with several real grids** (Railen, Caterpillar...): each real grid is a box
  sized by its SCU, arranged neatly. This is a schematic, not the ship's true layout.
- Floor area only. Box stacking height isn't shown.
- Zones are a shared crew convention; the game itself doesn't know about them.

**Possible extras (later, if useful)**

- Let players rename zones to match the drawing (`Front-L` instead of `G1`).
- In the stop view, colour each zone by destination at the selected stop and outline
  what gets unloaded there.
- True grid positions: sc-cargo.space's grid files include where each grid sits in the
  ship (x/z per group). That could draw the real layout, but orientation would need
  checking ship by ship. The Star Citizen Wiki has grid sizes but no positions.

**Rough effort:** schematic about half a day; stop-view colouring a few hours more;
true positions about another day.

## Detour suggestions for trades

**Status:** idea only. Builds on the live on-route trade pickups ("Find extra cargo").

Today the trade panel only uses stops already on the route. A later step could spot a
great trade just off the route and offer it as "+1 stop, +40k aUEC" for the player to
accept or ignore. That would need travel time and profit-per-hour scoring, which the
Discord bot's trade code already has ideas for (`trading/routes.py`).

The bot's stock history database was looked at and isn't needed: prices barely change
over months, and UEX's live data already includes stock averages.
