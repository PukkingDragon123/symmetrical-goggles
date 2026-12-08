# Feathers & Flight: the Fletching Table

Arrows are made at the Fletching Table now: vanilla's arrow, spectral arrow and tipped arrow recipes are gone. The
table takes feathers, arrowheads and a potion (or glowstone), and builds the arrows one at a time while you watch.

![The table mid-craft](../screenshots/fletching_ui_v2.png)

## Code map

| what | where |
|---|---|
| heads, fletchings, an arrow's numbers | `fletching/Head.java`, `fletching/Fletching.java`, `fletching/ArrowSpec.java` |
| items, the `winterworks:arrow` component | `fletching/FletchingItems.java`, `fletching/FletchedArrowItem.java` |
| the arrow entity (curve, homing, eagle flight, blast, trails) | `fletching/FletchedArrow.java` |
| what the table makes | `fletching/FletchingRecipes.java` (pure logic, shared by the menu and the screen) |
| the menu, the table's quills and vial | `fletching/FletchingTableMenu.java`, `fletching/TableStore.java` |
| trades, loot, creative tabs, dispensers, opening the table | `fletching/FletcherTrades.java`, `fletching/FletchingFeature.java` |
| draw time, crossbow charge, the plain feather's speed, master trades | `mixin/fletching/*` |
| the screen, its region map, the renderer, particles, client glue | `client/fletching/*` |
| screenshots (`-Dwinterworks.fletchingshots=true`) | `client/fletching/FletchingShots.java` |
| art: icons, entity textures, particles | `examples/src/winterworks_fletching_art.py` |
| art: the GUI sheet (its docstring is the region map) | `examples/src/winterworks_fletching_gui.py` |
| models, recipes, recipe removals, tags, lang | `tools/data_fletching.py` |
| tests | `test/FletchingTests.java` |

## Items

* **Arrowheads**, made at a crafting table. Each recipe includes a stick, which becomes the arrow's shaft:
  * flint + stick makes 4 flint arrowheads;
  * 3 iron nuggets + stick makes 4 iron arrowheads;
  * 3 gold nuggets + stick makes 4 golden arrowheads;
  * gunpowder + flint + stick makes 2 gunpowder arrowheads.

  So flint, stick and feather still give 4 arrows, the same as vanilla.
* **Arrows.** A flint head with plain feathers makes `minecraft:arrow`. This keeps Infinity, every vanilla use of
  arrows, and the arrows other mods expect. Any other head or fletching makes `winterworks:fletched_arrow`, which
  carries the `winterworks:arrow` component (head, fletching, trail colour). Golden fletching makes
  `winterworks:golden_arrow`, a rare item that also has a head (golden arrows from loot and trades have a flint head).
* **Names and tooltips** come from the parts, e.g. "Parrot-Fletched Iron Arrow of Poison". Every arrow's tooltip,
  vanilla arrows included, shows its parts, its damage, its speed relative to vanilla, its draw time and its traits.
* **Icons** are 16 x 16 layers, picked by item-model overrides on the `winterworks:head`, `winterworks:fletching`
  and `winterworks:tipped` properties:
  * layer 0: the shaft (gilded for golden arrows);
  * layer 1: the head;
  * layer 2: the vanes (tinted with the feather's colour for parrot feathers);
  * layer 3: the dipped tip (tinted with the potion's colour).

  ![Arrow icons in the hotbar](../screenshots/fletching_hotbar.png)

## Numbers

An arrow hits for `ceil(speed x base damage)`, so a fast arrow would hit harder for free. To prevent that, the
arrow's base damage is set to `2 x damage / speed`. The damage column below is what the arrow really does.
Draw time is 20 ticks x head x fletching, at least 6 ticks.

| head | speed | damage | draw | gravity | full bow hit with feathers |
|---|---|---|---|---|---|
| flint | 1.00 | 1.00 | 1.00 | 1.00 | 6 (vanilla) |
| iron | 0.82 | 1.35 | 1.30 | 1.10 | 9 |
| gold | 1.30 | 0.70 | 0.70 | 0.90 | 5 |
| gunpowder | 0.75 | 0.50 | 1.60 | 1.20 | 3, plus the blast |

| fletching | speed | damage | gravity | draw | drag | in flight |
|---|---|---|---|---|---|---|
| feather | 1.05 | 1 | 1 | 1 | vanilla | slightly faster (vanilla arrows too, by `FeatherSpeedMixin`) |
| parrot | 1.00 | 1 | 0.9 | 1 | vanilla | curves, trails down in the feather's colour |
| golden | 1.60 | 1.6 | 0.6 | 0.9 | 0.993 | homes in, trails gold sparks, glows |
| eagle | 2.00 | 1.4 | 0.12 | 1.1 | 0.997 | flat and fast like a bullet, trails air rings |

* **Draw.** The bow's `getPowerForTime` gets the drawn ticks divided by the arrow's draw scale (`BowDrawMixin`). The
  bow's pull animation and the FOV zoom follow the same scale. A crossbow's charge time is multiplied by it
  (`CrossbowChargeMixin`). Gold heads draw fast; iron and gunpowder heads draw slowly.
* **Gunpowder.** A gunpowder head explodes where it hits, at power 1.5. It breaks blocks only when a player fired it
  and `mobGriefing` is on. Arrows from dispensers and mobs only hurt.
* **Parrot.** For its first 36 ticks the arrow turns 1.15° a tick sideways. It bends the way the archer was turning
  when they let go; if they held still, it bends toward their main hand. Dispensers pick a side at random.
* **Golden.** The server homes the arrow. Every 4 ticks it picks the hostile mob nearest the line of flight, inside a
  32° cone and within 20 blocks, with a clear path to it. The arrow turns at most 3.5° a tick, so it bends toward the
  target rather than snapping onto it. It ignores its owner, invisible mobs and anything that isn't an `Enemy`.
* **Eagle.** Gravity is almost nothing and drag is low for 80 ticks; after that the arrow falls like any other.
  Spread is 0.3x (golden arrows 0.6x).
* **Potions.** A potion's effects last 1/8 as long on an arrow, as on vanilla tipped arrows. A glow coat (glowstone)
  gives Glowing for 10 s. As on vanilla arrows, the coat dries off 30 s after the arrow lands.

In flight, eagle arrows leave air rings, golden arrows gold sparks and parrot arrows down in their feather's colour:

![Arrows in flight with their trails](../screenshots/fletching_flight.png)

## The table

* **Slots.**
  * Feathers: the `#winterworks:fletching/feathers`, `/parrot_feathers`, `/golden_feathers` and `/eagle_feathers`
    tags.
  * Arrowheads: or finished, uncoated arrows to tip.
  * Coating: potions, splash and lingering potions stack to 16 here, or glowstone dust. Only potions with an effect
    are taken: water, awkward, mundane, thick and Blood bottles would tip arrows with nothing.
  * Output.

  All slots stack, and shift-click sends each item to its own slot.
* **Quills.** One feather splits into 4 quills, one quill per arrow. Leftover quills stay in the table's quill holder
  and are used first. The screen shows them as pips; shift-click the holder to throw them away.
* **The vial.** One bottle pours 16 doses, so one potion tips 16 arrows, and the glass bottle comes back to you. One
  glowstone dust pours 4 doses, which make spectral arrows: vanilla `minecraft:spectral_arrow` for plain arrows, a
  glow coat on ours. Leftover doses stay in the vial and are used first; shift-click the vial to pour it away.
* **Saved per table.** The quills and the vial are saved in `TableStore` (SavedData `winterworks_fletching_tables`,
  keyed by position). They are cleared when the table is broken.
* **Working.** The button starts and stops the table. Each arrow takes 16 ticks; then the fletcher finds a rhythm, 2
  ticks faster per arrow, down to 6. The table stops when it runs out of materials, and waits while the output can't
  take the next arrow. When the vial runs dry the next arrows come out plain, so they wait behind the tipped ones in
  the output. Closing the screen finishes the arrow on the rack into your inventory and gives the slots back.
* **Server-authoritative.** The menu ticks once per game tick (in `broadcastChanges`). It sends its state as data
  slots (progress, duration, doses, the vial's colour, quills, problem, blocked...). The next arrow and the arrow on
  the rack are two hidden slots. The screen only animates what the server says.

## The screen

The screen is 176 x 190, in vanilla's style: a warm grey frame and the standard inventory below. The work area is a
birch work-top (vanilla-style planks: 4 px planks, staggered joints, short grain dashes, 5 flat tones) drawn from
`textures/gui/fletching_table.png`:

* **Rack.** A dark-oak plank jig with a brass ruler and clips. Each arrow is built on it:
  * 0–22 %: the shaft slides in;
  * 22–40 %: the head drops and seats, with a tap and a few chips;
  * 40–62 %: the vanes are laid from the nock forwards, shedding fluff;
  * 56–80 %: a drop forms at the siphon's nozzle, falls and splashes, and the coat spreads over the head;
  * 80–100 %: the finished arrow lifts off the rack and flies in an arc into the output, which flashes.

  When the table is idle, the next arrow shows faintly on the rack as a plan.
* **Vial.** A glass vial with a brass cap and foot, 2 px a dose. It drains as arrows are dipped and refills with
  bubbles when a bottle pours. The glass siphon fills with the potion's colour, and a bright pulse runs along it to
  the nozzle before each drop.
* **Card.** A parchment card shows the next arrow's icon, how many can be made, and its damage, speed and draw time,
  with a star if it has a trait. When something is missing it says what, and the missing slot's frame pulses red.
* **Feedback.**
  * Ghost icons fill the empty slots.
  * The button has normal, hover, running and stop states.
  * Tooltips cover the card (the full arrow tooltip), the rack, the button, the vial and the quills.
  * Sounds: a click, the head's tap, the drip and a soft twang. The server plays the pick-up sound as each arrow
    lands in the output.

## Villagers and loot

* **Fletcher trades** (the other areas' feathers are only offered once they exist):

  | level | sells | buys |
  |---|---|---|
  | 1 | 12 flint arrowheads | 16 feathers |
  | 2 | 8 iron and 8 golden arrowheads | 18 gold nuggets |
  | 3 | 6 gunpowder arrowheads, 2 parrot feathers, 8 iron arrows | |
  | 4 | 4 blast arrows, 8 gold-tipped arrows, an eagle feather | |
  | 5 | 8 parrot-fletched iron arrows; every master also sells 4 golden arrows for 6 emeralds (a `Villager.updateTrades` mixin) | |

* **Golden arrows in loot**, 2–5 per chest:

  | chest | chance |
  |---|---|
  | desert pyramid | 45 % |
  | jungle temple | 30 % |
  | woodland mansion | 30 % |
  | buried treasure | 25 % |
  | ancient city | 20 % |
  | end city | 20 % |

  Pillager outposts may hold iron or gunpowder arrowheads.
* **Dispensers** fire our arrows, curve and blast included.

## Tests (`FletchingTests`)

The feather behaviours are tested through `Fletching` with vanilla feathers, so the tests don't need the other
areas' items. The tests cover:

* one potion tips exactly 16 arrows, one at a time, and the bottle comes back;
* glowstone makes spectral arrows, and finished arrows get tipped;
* the vanilla arrow recipes are gone, and the arrowhead recipes work;
* the heads' numbers;
* the bow's draw and the crossbow's charge follow the head;
* the gunpowder blast breaks blocks for a player's arrow and leaves them for an ownerless one;
* golden homing;
* the parrot curve;
* eagle arrows flying flat;
* Infinity still works on plain arrows;
* the fletcher's trades and the master's golden arrows;
* golden arrows turn up in desert pyramids.
