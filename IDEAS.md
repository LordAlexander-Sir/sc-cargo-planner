# Ideas we're talking about

Feature ideas that are being discussed but **not built yet**. Nothing here is decided;
add your thoughts, or open an issue or PR if you want to pick one up.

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
