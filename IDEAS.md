# Ideas

What we've talked about adding, and where each one stands. **Check the table first.**
Anything marked *not built* is only an idea: nothing there is decided. Add your thoughts,
or open an issue or PR if you want to pick one up.

## Status at a glance

| Idea | Status |
|---|---|
| Keep the haul through a refresh or closed tab (step 1) | ✅ **Built** |
| Haul history (step 2) | ✅ **Built**, without the crew split |
| Past hauls suggested from game logs | ✅ **Built**, as a helper you check before saving |
| Share a plan by link, read-only view (step 3) | ✅ **Built**, without the crew split |
| Extra cargo for spare space, along the route ("Find extra cargo", "Add to route") | ✅ **Built** |
| History on more than one device | ⬜ Not built. Where to keep it is undecided |
| Crew split | ⬜ Not built |
| Live Jobs that update for your crew (step 4) | ⬜ Not built. Bot or free service still undecided |
| Top-down grid map | ✅ **Built**, with real positions where known |
| Look-alike cargo (same commodity, different destinations) | ✅ **Built** |
| Trade detours off the route | ⬜ Not built |
| Telemetry: pickup, location, ship, payouts from the recorder's files | ✅ **Built** (see the README) |
| Telemetry: tick stops off when you arrive; contract deadlines | ⬜ Not built. Needs real 5.0 location names first |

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
  Both keep the ship setup and the haul history.

## Haul history (step 2)

Details are in the [README](README.md#finishing-a-haul-and-your-history).

- **Finish haul** records the date, time taken, ship, missions done and failed, SCU, route,
  mission pay and extra-cargo profit.
- Totals, aUEC per hour and per SCU, best haul and week, a 12-week chart, by-ship
  comparison, top stations and routes.
- Back up and restore as a file, export to CSV. The old earnings log was folded in.
- Saved in the browser (`sc-history-v1`). All reading and writing goes through
  `readHistory` and `writeHistory` in `index.html`.
- Not included: your share of a split (see [Crew split](#crew-split)).

## Past hauls from game logs

Details are in the [README](README.md#past-hauls-from-your-logs).

- **From logs** groups completed contracts into suggested hauls to check, correct and save.
- Fills in what the log has: times, stations, cargo for tracked contracts, older payout
  notices and a ship guess.
- Possible next step, not built: let **Finish haul** read the current log to tick completed
  missions and fill in the time and ship.

## Share link (step 3)

Details are in the [README](README.md#sharing-a-plan).

- **Share** packs the built plan into a `#plan=` link, with your name if you add it. No
  server is involved, and anyone with the link can read it.
- It opens as a read-only snapshot: route, grids, stop view and stops already done.
- **Copy into my planner** turns it into the viewer's own haul to edit.
- Not included: each person's cut (see [Crew split](#crew-split)).

## Top-down grid map

Details are in the [README](README.md#the-grid-drawing).

- A drawing of each trip's hold beside the grid cards, with a stop view that colours what's
  aboard by contract and outlines what's loaded and unloaded.
- Real grid positions (from sc-cargo.space) for ships whose grid sizes match box for box;
  a schematic for split zones, custom ships and the rest.
- Possible next steps, not built: confirm front and back ship by ship (**Turn around**
  covers it meanwhile), and positions for ships whose grid files differ from our sizes
  (Idris-P, Ironclad, Hull A and C, Vulture, Syulen, Retaliator) or are missing (A2
  Hercules, 600i Executive, Aurora Mk I SE).
- Not built either: using the largest box size each grid accepts, which the Star Citizen
  Wiki lists and the refresh currently ignores.

## Look-alike cargo

**Built:** letters for loads of one commodity bound for different places, separate grids
where there's room, take/leave instructions at each stop, and a stacking picture for a
grid they have to share. See the README.

**Possible next steps:** a stacking picture that fits real box sizes (the wiki gives the
largest box each grid takes); letting the route order avoid carrying look-alikes together
when that costs little distance.

## Extra cargo for spare space

The **Find extra cargo** button under each trip. Details are in the
[README](README.md#extra-cargo-for-spare-space).

- Looks up live UEX prices for goods to buy at one stop and sell at a later stop of the
  **same route**.
- Only uses grids that have room, carry nothing for another destination, and hold no
  contract cargo of the same name, for that whole stretch.
- Shows up to five options, ranked by estimated profit and marked down for old price scans
  and thin stock or demand. Illegal cargo is hidden unless you ask for it.
- **Add to route** puts a suggestion into the stops, grid plan and run total, and
  **Remove** takes it off. It's saved and shared with the haul. A shared view lists what
  was added, read-only.
- It does **not** suggest stops off your route (see
  [Trade detours](#trade-detours-off-the-route)).

**Possible next steps:** choosing a smaller quantity than offered (for your budget);
showing a total for several suggestions before adding them.

---

# ⬜ Not built yet

## History on more than one device

**Status:** not built. Today the history lives in one browser, with **Back up** and
**Restore** to move it by hand.

Size isn't the pressing limit: a seven-stop haul is about 1,000 characters, and browsers
allow [about 5 MiB per site](https://developer.mozilla.org/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria),
so a few thousand hauls fit. The limits are that it stays in one browser on one device, and
can be wiped (clearing site data; Safari can delete it after seven days of browser use
without a visit). If size ever matters, the browser's IndexedDB holds far more with
nothing to set up, but changes neither of those.

Free options, easiest first (limits checked 29 Nov 2026):

| Option | To set up | You get | Catch |
|---|---|---|---|
| **A file you choose** | Nothing for players. About half a day to build | The planner keeps a history file up to date; put it in a OneDrive or Dropbox folder | [Chrome and Edge](https://developer.chrome.com/docs/capabilities/web-apis/file-system-access) only, and it may ask for permission again later |
| **[Firebase](https://firebase.google.com/pricing)** (free Spark plan) | Once: create a project, add its settings to `index.html`, write access rules. Players sign in | The same history on any device, phones included. No payment method needed | An account to look after. Sign-in needs the hosted page. Free limits: 1 GiB, 20K writes and 50K reads a day |
| **[Supabase](https://supabase.com/pricing)** (free) | Similar to Firebase | A SQL database, 500 MB | Pauses after a week unused; no automatic backups |
| **[Cloudflare Workers + D1](https://developers.cloudflare.com/d1/platform/pricing/)** | Write and deploy a small server, including sign-in | 5 GB, 100K writes a day | The most work |
| **The Discord bot** (below) | New code in the bot | Discord sign-in already exists | The home machine has to be on |

## Live Jobs (step 4)

What's left of a four-step plan (1, 2 and 3 are built, above).

### What it can build on

The saved "haul" record (`sc-haul-v1`; see *Keep and share the haul* in `index.html`) has a
version number and holds the inputs only, from which the plan is rebuilt: ship setup,
grids, start location, mission text, stop order, hand edits, ticked stops and the haul's
start time (kept on the device, not sent in share links). **Finish haul** already collects
which missions were completed. Still missing: the crew split.

### Through the Discord bot (auto-updating)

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

### Without the bot (free hosted service)

**Open decision for whoever picks this up:** bot, or a free hosted service? Both are free
for a group our size. Everything else on this page needs no server of ours; only live
updates and cross-device history need something in the middle.

Assumed job: 1 owner + 3 viewers, about 3 hours, about 100 updates from the owner (saved
after a short pause in editing, not on every keystroke). Free limits change over time. The
Firebase and Cloudflare request limits were checked on 29 Nov 2026; the Supabase live and
Cloudflare KV figures are from memory.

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

~~1~~ → ~~3~~ → ~~2~~ (built) → 4. Choosing where history lives across devices comes first,
because step 4 would use the same place.

## Crew split

**Status:** not built. The planner has nowhere to enter who gets what.

A split on the haul (names and shares) would let the shared view show each person's cut,
and let haul history (built) and live Jobs record your share.

## Trade detours off the route

**Status:** not built. Trade pickups **along** the route are built
([Extra cargo for spare space](#extra-cargo-for-spare-space)); this is the off-route part.

A later step could spot a great trade just off the route and offer it as "+1 stop,
+40k aUEC" for the player to accept or ignore. That would need travel time and
profit-per-hour scoring, which the Discord bot's trade code already has ideas for
(`trading/routes.py`).

The bot's stock history database was looked at and isn't needed: prices barely change
over months, and UEX's live data already includes stock averages.
