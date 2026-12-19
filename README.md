# SC Cargo Grid Planner

A deterministic cargo-hauling planner for Star Citizen multi-grid ships (Railen, etc.).
It assigns each mission's boxes to specific cargo grids, builds a stop-by-stop
load/unload plan, and verifies that every box is delivered to the correct station
with no grid ever over capacity.

**It runs entirely in your browser** — no server, no install, no account. Open the
page on a tablet, phone, or desktop, paste your missions, and get a color-coded plan.

## Why

Asking an AI chatbot to track 30+ cargo boxes by hand is unreliable — they miscount,
mis-deliver, and then confidently claim they checked. This tool does the bookkeeping
with actual code (JavaScript in your browser), so the arithmetic can't be fudged:
every plan is checked against hard rules and won't render if anything is wrong.

## Use it

Open the hosted page (GitHub Pages) or download `index.html` and open it in any browser.

1. Enter your ship's grids (`name = capacity`, one per line).
2. Pick your current location (search the list, or type any other place). The route starts there.
3. Paste your missions in the format shown.
4. Press **Build plan**.

While you fly, press **Done** on each stop. Done stops fold away and the next one is
highlighted.

### Changing the route

The plan has a **Route order** list for each trip:

- Move a stop with the arrows, or drag it. A move that would deliver cargo before picking it
  up isn't allowed, and the list says why.
- **Add stop** puts an extra visit (fuel, repairs, somewhere to finish) where it adds the
  least distance. Remove it with ✕.
- Each stop shows what you load and unload and how much is aboard. The route's distance is
  compared with the automatic order. If an order can't be arranged on your grids, the plan
  says so and the list stays editable.
- Your order is kept when you add missions and press **Build plan** again; new stops are
  slotted in. It lasts until you press **Back to auto** or **Start new haul**.

### The grid drawing

Beside the grid cards, each trip shows the hold from above, **FRONT** at the top.

- Each box is a grid with its name and load. **Whole trip** shows how full it gets. Pick a
  stop, or step through with **‹** and **›**, to see which contracts are aboard after it
  (in their colours), what you load there (green outline) and what you unload (orange).
- Drag a stack onto a box, or tap the stack and then the box, to move it.
- With a ship's real grids, boxes sit as they do in the ship (positions from
  [sc-cargo.space](https://sc-cargo.space)). It's a floor plan, so height isn't shown; a
  dashed box is a grid stacked above its neighbour.
- Split into your own zones, a custom ship, or a ship with no matching positions gives a
  **schematic** instead: columns from front to back, bigger boxes for bigger grids.
- Front and back have been checked in game only for the RSI Galaxy's Cargo module; the
  MISC Fortune and the Starlancer MAX and TAC rely on labels in their grid files. If
  another ship is drawn backwards, press **Turn around**. It's remembered for that ship in your browser, and share links keep it.
- `G1`, `G2`, ... are the planner's names, not the game's. Grids of the same size are
  numbered front to back, left to right; rename them to whatever your crew calls them.

### Look-alike cargo

The game only accepts each delivery's own cargo: Aluminum for Seraphim Station can't be
turned in at Baijini Point. When one commodity is aboard for more than one destination,
whether from one contract or several, the planner helps you keep the loads apart.

- Each load gets a letter (**A**, **B**, ...). Cargo for the same destination shares a
  letter, even from different pickups.
- Look-alikes go on separate grids whenever there's room, splitting a stack if that's what
  it takes.
- A **Look-alike cargo** panel lists what each letter is, where it's from and bound, its
  contract and its grid.
- At each stop you're told what not to mix when loading, and which letter to take and which
  to leave when unloading. The same letters show on the grid drawing and in the ledger.
- If they must share a grid (a ship with only one, like the Anvil Asgard), a picture shows
  where to put each pile: back, middle or front. The first one delivered goes nearest the
  back. Pile sizes show their share of the grid in SCU; it doesn't fit the actual boxes.

The letters can only help if you load that way: take one letter at a time from the pickup.

### Extra cargo for spare space

Under each trip, **Find extra cargo** looks up live UEX prices for goods you could buy at
one stop of your route and sell at a later one. Press **Add to route** on a suggestion and:

- the buy and sell appear in the route order and on those two stops, with the grids to use
  and about what you'll pay and get;
- the cargo takes up space in the grid plan, shown **striped** on the drawing;
- the run total under the contract payout adds the estimated profit.

It only uses grids that have room, carry nothing for another destination, and hold no
contract cargo of the same name for that whole stretch. Contract cargo stays where it was.
After you add one, the other suggestions are worked out again around it, and none is
offered at a stop you've marked done. **Remove** takes it off again. If a later change
leaves no room, or the route no longer goes there, it stays listed with the reason.

Prices are community-reported estimates, saved with the cargo at the moment you add it.
Check them in game before you buy.

### Refreshing and closing the page

Your haul is saved in your browser as you work: ship, module and grids, current location,
missions, your stop order, extra cargo you added, cargo you moved between grids, and the
stops you marked done.
Reload or reopen the page and it comes back at your next stop.

- Cargo you placed yourself stays put when you add missions; the rest is arranged around
  it. If a placement no longer fits, or you change grids, the plan says what was
  rearranged.
- Done stops stay done while the plan up to them is unchanged. If adding a mission changes
  an earlier stop, the ticks from there on are cleared and the plan says so.
- A haul left untouched for 12 hours is cleared. Your ship setup is kept. If it had a
  plan, **Bring it back** is offered until you start on something else.
- **Start new haul** clears it straight away without recording it. Your haul history is
  separate and untouched.
- It stays on that device and browser. Private windows forget it when closed, and the page
  opened from your disk and the hosted page each keep their own.

### Sharing a plan

Press **Share** to get a link to the plan you built, optionally with your name on it.

- Whoever opens it sees a read-only copy: route, cargo grids, extra cargo, stops and the
  ones already done. Their own saved haul isn't touched.
- **Copy into my planner** turns it into their haul so they can change it.
- The plan travels inside the link (after `#plan=`), so there's no server and that part is
  never sent to GitHub. Anyone with the link can read it.
- It's a snapshot. After changes, share it again.
- Links made from a copy on your disk open the hosted page
  (`https://lordalexander-sir.github.io/sc-cargo-planner/`; set `SHARE_HOME` in
  `index.html` if yours lives elsewhere).
- A big haul makes a long link that may not fit in one Discord message; the planner tells
  you when it passes 2,000 characters.

### Finishing a haul and your history

Press **Finish haul** (above or below the plan) when you're done flying:

- Untick any mission you failed or abandoned, and check the rewards (`67k`).
- Optionally add the time taken and your profit from extra cargo. If you added extra cargo
  to the route, the profit starts at the estimate: change it to what you really made. The
  time is filled in from when you started entering the haul, unless that was over 12 hours ago.
- **Save to history** records it and clears the haul. **Undo** brings both back.

**Haul history**, at the bottom of the page, shows:

- total earned, hauls, SCU moved, aUEC per hour (timed hauls where every finished mission
  has a reward) and per SCU (mission pay);
- your best haul and best week, and a chart of the last 12 weeks;
- a comparison by ship, your top stations and routes, and each haul (✕ deletes one).

Entries from the old earnings log are carried over automatically, with only a date and an
amount. There's no crew split yet.

**Keeping it safe.** The history is saved in this browser only. The planner asks the
browser to keep it, but clearing site data erases it, private windows forget it, and the
hosted page and a copy on your disk each keep their own.

- **Back up** downloads the history as a file.
- **Restore** adds the hauls in a backup file to this copy, skipping ones already there.
  Use it to move your history to another browser or device.
- **Export CSV** is for spreadsheets.

#### Past hauls from your logs

**From logs** suggests hauls you've already flown. It's a helper, not a full record:
nothing is saved until you've checked it and ticked it.

1. Press **From logs**, then **Choose logs**, and pick `Game.log` from
   `StarCitizen\LIVE` and the files in `logbackups`. You can add them in several goes.
   The files are read in your browser and not uploaded.
2. Completed contracts you held at the same time are shown as one haul. Check the ship,
   time, rewards and stations, and fill in what you can. Every box can be left blank.
3. Contracts with no ending in the log are listed separately and unticked.
4. Press **Save … ticked hauls to history**. Contracts already saved are left out next time.

What to expect:

| Detail | From the log |
|---|---|
| Cargo and SCU | Only for contracts that were tracked when you accepted them |
| Stations | Delivery names, or a match on map position; some need your answer |
| Reward | Only older game versions have been seen to log payouts. Two arriving together can be swapped. With telemetry, from your balance going up |
| Time | First acceptance to last delivery, so waiting counts. Doubtful times are left blank |
| Ship | A guess, from which ships you left the pilot seat of |

A haul around the same time as one you saved by hand, or as an old earnings entry, starts
unticked so it isn't counted twice. Stations you haven't confirmed are left out of your top
stations and routes.

### Mission format

```
# Any label for the mission
Pickup: LOCATION
Reward: 67k
Deliver 7 Pressurized Ice to L3
Deliver 5 Processed Food to L1
```

For a mission whose boxes are collected at several stations, put the source on each
line with `from`:

```
# Waste and Scrap
Deliver 1 Waste to Baijini from L5
Deliver 2 Waste to Baijini from L1
Deliver 1 Scrap to Baijini from L2
Deliver 1 Scrap to Baijini from L4
```

Mission codes (`L2-96`, `BP-20`, …) are generated automatically from pickup + total SCU.

`Reward` is optional. Write it as the game shows it (`67k`, `67.5k`) or just `67`: a number
under 1,000 counts as thousands. The full figure (`67000`) works too.

### Finding your ship

Start typing in the ship box to filter the list to names containing what you typed; add
words to narrow it further. If nothing matches exactly, close spellings are suggested.
Use the arrow keys and Enter, or tap a result.

### Real cargo grids

For most ships, picking the ship fills in its real cargo grids (the Gatac Railen gets
2 × 64 + 4 × 128, for example). Grid sizes come from the
[Star Citizen Wiki API](https://api.star-citizen.wiki), which reads them from the game files.
Ships the wiki has no grids for fall back to [sc-cargo.space](https://sc-cargo.space)
(MIT licence, see `THIRD_PARTY_NOTICES.md`). Both are refreshed weekly by
`python scripts/refresh_grids.py`. Change the grid count to split the
hold into zones instead; **Use real grids** puts them back. A ship whose name doesn't match
on its own can be tied to its grid file in `scripts/grid_overrides.json`.

The same refresh collects grid positions for the [drawing](#the-grid-drawing). In that file,
`turn` flips a ship that is drawn backwards for everyone, `checked` lists ships whose front
and back are confirmed, and `spots` places a modular ship's grids by hand.

### Modular ships

Ships such as the RSI Galaxy and Aegis Retaliator are listed once. Pick the ship, then tap the installed module;
the grids fill in with that layout, and the last module you used is remembered in your
browser. Changing module replaces any grid edits.

The Retaliator's buttons are which bays hold a cargo module (front, rear or both).
Their grid sizes are refreshed weekly from the Star Citizen Wiki by
`scripts/refresh_grids.py` (rules in `modular` of `scripts/grid_overrides.json`). To add
another modular ship, describe it in `modular` of `scripts/ship_overrides.json`, then run
`python scripts/refresh_ships.py` (or the **Update ship, location and commodity data** action).

### Locations and routes

Station fields search every live station, city and outpost that UEX lists in each star
system, and you can still type any other place. Shorthand such as `L1`, `HURL2`, `Baijini`
or `Checkmate` works. A name shared by several places (`Jumptown`, `Pyro Gateway`) needs the
moon or system added; the plan warns you if it can't tell.

Plans can span systems. Routes cross between them through the jump gateways, and the summary
shows the distance and the number of jumps.

- Distances are UEX's figures between orbits, so places at the same planet (surface, moons
  and orbital station) count as 0 Gm apart.
- An unlisted place that names a planet or moon is estimated from that body.

To add another spelling, rename or hide a place, or change how strongly the router avoids
jumps (`jump_cost`), edit `scripts/location_overrides.json`, then run
`python scripts/refresh_locations.py` (or the **Update ship, location and commodity data** action).

### Commodities

Commodity fields search the list UEX publishes, and you can still type any other name.
Names your imported logs mention are added to the list in your browser.

To add a name UEX doesn't have, or rename or hide one, edit
`scripts/commodity_overrides.json`, then run `python scripts/refresh_commodities.py` (or
the **Update ship, location and commodity data** action).

## Add a mission from logs

Star Citizen writes your accepted contracts to `Game.log`. The **Add a mission from
logs** section reads the open hauling contracts, asks you only for what the log doesn't
say, and adds them to the Missions box.

**Before accepting a contract, have nothing tracked.** In testing, the game logged the
cargo and drop-off points only when it tracked the new contract for you.

### Getting the log in

- **Automatic (Windows):** double-click **Start Planner.cmd**. It finds your
  `StarCitizen\LIVE` folder, opens the planner and keeps it supplied while the window
  stays open. Coming back to the page picks up new contracts. If your game is somewhere
  unusual it asks for the folder once.
- **By hand (any device):** press **Import log** or drop `Game.log` onto the section.
  If you've restarted the game since accepting a contract, add the recent files in
  `logbackups` too.

The launcher copies only the lines the planner reads (contracts, payouts, route starts and
which ships you left the pilot seat of), with your account name and number removed. It reads
the last three days of `logbackups`, and of `Documents\SC Telemetry` if you record telemetry;
for older hauls, choose the files by hand.

A web page can't read the game folder on its own (browsers block folder access under
`Program Files`), which is why the automatic route needs the launcher. It only reads
the game folder, writes `log-data.js` and `log-folder.txt` beside `index.html` (both
ignored by git), and sends nothing anywhere. Browsers keep separate saved data for the
page opened from your disk and the hosted page.

### Telemetry (Star Citizen 5.0)

Star Citizen 5.0 can share live telemetry with apps on your PC. The
[SC Profile Manager](https://github.com/LordAlexander-Sir/sc-profile-manager) recorder saves it
to `Documents\SC Telemetry\sc-telemetry-<date>.jsonl`. Give the planner those files and it uses
them alongside the log:

| From telemetry | Where it shows |
|---|---|
| Where you were when you accepted a contract | Offered as its pickup station, for you to confirm |
| Where you are now | **Use as current location**, when it's newer than the log's last route |
| The ship you flew last | **Use the …** button, if the planner lists that ship |
| Your aUEC balance going up as a contract completes | Its reward in **From logs** past hauls. If two contracts finish within two minutes, the rise is shown for you to split |
| Your balance since the haul started | A hint in **Finish haul** (it counts everything you earned and spent) |
| Ships you sat in | Added to the ship guess in **From logs** |

**Start Planner.cmd** picks the files up by itself (the last three days). On the hosted page,
choose or drop them with your logs.

The files are read in your browser and never uploaded, and nothing from them goes into share
links. CIG's terms keep telemetry on your own PC, so don't share the files themselves.

### What you may be asked

| Question | Why |
|---|---|
| Pickup station | The log gives only a map position. Your answer is remembered in this browser. With telemetry, you only confirm where you were when you accepted it. |
| Confirm a station | The position is close to a known station, but not an exact match. |
| SCU from each pickup | The log gives only the total for multi-pickup contracts. |
| Cargo and SCU | The contract wasn't tracked when you accepted it. |
| Reward (optional) | Current game versions haven't been seen to log it. |

Completed and abandoned contracts are left out. The log format is the game's own and
can change with any update.

## What it checks

Every plan must pass, or it shows an error instead:

- every cargo stack is loaded once and pulled off once;
- each stack is pulled from the same grid it was loaded onto;
- each stack is delivered to its correct destination (no mis-delivery);
- no grid ever exceeds its capacity at any point in the route;
- the stack count matches the missions entered.

Capacity is the hard limit; the planner keeps each big haul on its own grid where it
can and only combines the small drops onto a shared grid when there aren't enough
grids to go around.

## Tips

- Screenshots of contract screens can't be read here (no OCR). Import your log, type the
  missions, or have any AI transcribe screenshots into the format above and paste that in.
- The stop order is worked out from UEX's in-game distances, including jumps between
  systems. To change it, use the **Route order** list in the finished plan.
