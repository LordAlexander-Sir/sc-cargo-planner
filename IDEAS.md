# Ideas

What we've talked about adding, and where each one stands. **Check the table first.**
Anything marked *not built* is only an idea: nothing there is decided. Add your thoughts,
or open an issue or PR if you want to pick one up.

## Status at a glance

| Idea | Status |
|---|---|
| Keep the haul through a refresh or closed tab (step 1) | ✅ **Built** |
| Share a plan by link, read-only view (step 3) | ✅ **Built**, without the crew split |
| Extra cargo for spare space, along the route ("Find extra cargo") | ✅ **Built** |
| Haul history (step 2) | ⬜ Not built. Suggested next |
| Crew split | ⬜ Not built |
| Live Jobs that update for your crew (step 4) | ⬜ Not built. Bot or free service still undecided |
| Top-down grid map | ⬜ Not built |
| Trade detours off the route | ⬜ Not built |

---

# ✅ Already built

Nothing to pick up here. This is a record of what the planner does today.

## Keeping the haul (step 1)

Details are in the [README](README.md#refreshing-and-closing-the-page).

- The haul is saved in the browser as you work: ship, module, actual grid sizes, start
  location, missions, stop order, hand-placed cargo and ticked-off stops.
- Reload or reopen and the plan is rebuilt, scrolled to your next stop.
- **Done** on each stop tracks progress.
- A haul left untouched for 12 hours is cleared. **Start new haul** clears it at once.
  Both keep the ship setup and the earnings log.

## Share link (step 3)

Details are in the [README](README.md#sharing-a-plan).

- **Share** packs the built plan into a `#plan=` link, with your name if you add it. No
  server is involved, and anyone with the link can read it.
- It opens as a read-only snapshot: route, grids, stop view and stops already done.
- **Copy into my planner** turns it into the viewer's own haul to edit.
- Not included: each person's cut (see [Crew split](#crew-split)).

## Extra cargo for spare space

The **Find extra cargo** button under each trip.

- Looks up live UEX prices for goods to buy at one stop and sell at a later stop of the
  **same route**.
- Only uses grids that have room, and carry nothing for another destination, for that
  whole stretch.
- Shows up to five options, ranked by estimated profit and marked down for old price scans
  and thin stock or demand. Illegal cargo is hidden unless you ask for it.
- It never changes the plan, and isn't shown in a shared view.
- It does **not** suggest stops off your route (see
  [Trade detours](#trade-detours-off-the-route)).

## Earnings log (basic)

**Add to earnings log** on a plan with rewards banks the payout. The log shows the
lifetime total and recent payouts. Step 2 below would build on it.

---

# ⬜ Not built yet

## Haul history and live Jobs (steps 2 and 4)

These are what's left of a four-step plan (1 and 3 are built, above). In-game missions
vanish when you log off; what's worth keeping long term is a record of how you did.

### What they can build on

The saved "haul" record already exists (`sc-haul-v1`; see *Keep and share the haul* in
`index.html`). It has a version number and holds the inputs only, from which the plan is
rebuilt: ship setup, grids, start location, mission text, stop order, hand edits, ticked
stops and the haul's start time (kept on the device, not sent in share links).

Still missing from it: which missions were completed or failed, and the crew split.

### Step 2: haul history (local) — not built

- A **Finish haul** button: tick which missions you actually completed, and the haul is
  saved as a record: date, start-to-finish time, ship, missions done and failed, SCU
  moved, stops, systems, mission payout plus trade-pickup profit, your share of the split.
- Shows lifetime totals, aUEC per hour and per SCU, best haul and best week, per-ship
  comparison, favourite stations and routes, and a weekly earnings chart.
- Existing earnings-log entries carry over (with less detail). Export to CSV.

**Effort:** about a day.

### Step 4: live Jobs through the Discord bot (auto-updating) — not built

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

**Planner side, new work:** Discord sign-in, Start job and automatic sending of changes.
The read-only viewer is already built (step 3); live following would reuse it.

**Things to keep in mind**

- If the bot's machine is offline, live sharing stops; the planner itself keeps working,
  and the static link (step 3) still works.
- The planner's privacy note (today: the haul stays on your device unless you share a
  link) needs a line saying shared jobs go to the bot and are kept 24 hours. The data is
  missions, stations and SCU, nothing personal.
- The Hangar Exporter privacy page (sc-session-analyzer `privacy.html`) is already out of
  date: it says there's no backend, but the extension now sends to the bot's API.
- The Chrome extension isn't needed for any of this. Its one possible later use is a
  "your ships" list in the ship picker, which the bot can also supply after sign-in.

**Effort:** about a day on the bot and a day on the planner.

### Step 4 alternative: live Jobs without the bot (free hosted service)

**Open decision for whoever picks this up:** bot, or a free hosted service? Both are free
for a group our size. Everything else on this page needs no server of ours; only live
updates and cross-device history need something in the middle.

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

~~1~~ (built) → ~~3~~ (built) → **2 next** → 4. Step 2 adds history locally; step 4 makes
sharing live and moves history to the bot so it follows you across devices.

## Crew split

**Status:** not built. The planner has nowhere to enter who gets what.

A split on the haul (names and shares) would let the shared view show each person's cut,
and let haul history and live Jobs record it.

## Top-down grid map (schematic)

**Status:** not built. We prefer the simple schematic over true positions.

**Already there today, which this builds on:** real grid sizes are filled in per ship,
grids and zones can be renamed (so `Front-L` instead of `G1` works now), and the plan shows
each grid's load with a stop selector. There is no drawing.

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

- In the stop view, colour each zone by destination at the selected stop and outline
  what gets unloaded there.
- True grid positions: sc-cargo.space's grid files include where each grid sits in the
  ship (x/z per group). That could draw the real layout, but orientation would need
  checking ship by ship. The Star Citizen Wiki has grid sizes but no positions.

**Rough effort:** schematic about half a day; stop-view colouring a few hours more;
true positions about another day.

## Trade detours off the route

**Status:** not built. Trade pickups **along** the route are built
([Extra cargo for spare space](#extra-cargo-for-spare-space)); this is the off-route part.

A later step could spot a great trade just off the route and offer it as "+1 stop,
+40k aUEC" for the player to accept or ignore. That would need travel time and
profit-per-hour scoring, which the Discord bot's trade code already has ideas for
(`trading/routes.py`).

The bot's stock history database was looked at and isn't needed: prices barely change
over months, and UEX's live data already includes stock averages.
