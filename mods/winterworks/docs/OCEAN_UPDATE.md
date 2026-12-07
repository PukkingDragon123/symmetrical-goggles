# Winterworks: Tides & Treasures (design contract)

A full ocean overhaul that feels like a real vanilla update. Same rules as the other contracts: ids, bone and clip
names here are exact, every registration exists up front in `registry/Ocean*.java`, nothing beyond this file. New art
follows the newer standard (lowpix models at `density: 2`, 32 x 32 block/item textures for new blocks, vanilla-style
16 x 16 where a texture must sit beside vanilla's own, e.g. sand-like blocks; every block texture tiles evenly with no
standout spot). **In progress**: until it ships, its creative tab is hidden unless the game runs with `-Dwinterworks.ocean=true`
(set it in dev runs and screenshot harnesses). **Efficient**: worldgen work stays inside its chunk; per-tick work only near players; caches for
anything rendered every frame.

Packages and owners (one agent each; others call only the public APIs named here):
* `ocean/` **world**: terrain, biomes, vents, tube worms, ash sand and the building set, reefs, structures, monuments.
* `oceanmob/` **creatures**: anglerfish, lionfish, turtles, the Angler Light, night-vision brewing. (Our nautilus was
  removed in round 2: vanilla has one.)
* `oceangear/` **gear and the boss**: Turtle Shell armour, darts, the Elder Guardian boss, Eye of the Ocean, trust; and
  (round 2, in `ocean/CalmSeas`) ambergris and the Potion of Calm Seas.
* `whale/` **the whale**: the whale, its deck, belly dimension, barnacles, irritation, lure, song, Nautilus Horn, cannons.

## 1. Depth and terrain
* Oceans get far deeper and more varied, shaped by noise in the ocean biomes after the vanilla terrain is laid down
  (a per-chunk carving feature, no change to vanilla's noise router): continental-shelf **cliffs** dropping from the
  normal sea floor; deep ocean floors at y -10..-30; **trenches** to y -55; rolling **seafloor elevations**, ridges and
  basins; **rock formations** (stone and tuff pillars, arches, overhangs). Water fills everything carved; aquifers and
  lava never leak in; the edges blend into vanilla floors.
* Two new ocean biomes (deep-ocean climate slots, via the OverworldBiomeBuilder like the cave biomes):
  * `volcanic_depths` (warm and lukewarm deep oceans): **basalt seafloors**, **magma fields**, **Ash Sand**,
    **hydrothermal vents** with tube worms and ore deposits round them.
  * `abyssal_trench` (cold and normal deep oceans, the deepest): the great trenches and cliffs, near-total darkness,
    whale skeletons, female anglerfish.
* **What lives where** (spawn rules by depth): shallows (y > 45) turtles, lionfish (warm reefs), coral, sponges; mid
  water (y 20-45) guardians, shipwrecks; deep (y < 20) anglerfish (males and small
  ones), deep shipwrecks, sunken treasure, whale skeletons; the abyss (y < -10) female anglerfish, vents. Whales
  roam deep oceans and surface to breathe.
* **Spawn caps (0.5.1)**: anglerfish are `UNDERGROUND_WATER_CREATURE`s, counted with the glow squid (deep dark water):
  in the water-creature cap (5 a player) their tall deep band won nearly every slot and left deep oceans without
  squid, dolphins or whales near the surface. Weights: anglerfish 10 (2-4) in the deep oceans and the abyssal trench,
  8 in the volcanic depths, 2 in the shallow oceans (their caves); lionfish 15 (1-3) in warm oceans beside the
  pufferfish's 15, 5 (1-2) in lukewarm ones (water ambient); whales 1 in the deep oceans (water creature, and only 1
  in 8 good spots, never within 160 blocks of another whale). Every entry and a natural-spawn check at a typical spot
  are tested in `test.SpawnTests`.

## 2. Blocks
| id | what |
|---|---|
| `hydrothermal_vent` | a chimney of basalt and mineral crust; plumes hot black-smoker water (particles); water within 4 blocks is **poisonous** (Poison I while in it) and hot (no ice); ticks only near players |
| `tube_worms` | waterlogged cluster of red-plumed tube worms (`extended` true/false); **retract** when a player is within 4 blocks, re-extend after a few seconds; Silk Touch collects them for aquariums; they grow round vents |
| `raw_gold_block`, `raw_iron_block` deposits | vanilla blocks, generated in huge seams round vents (no new id) |
| `ash_sand` | falling, grey volcanic sand (16 x 16 vanilla style) |
| `ashstone`, `polished_ashstone`, `ashstone_bricks`, `cracked_ashstone_bricks`, `chiseled_ashstone`; `_stairs`/`_slab`/`_wall` for ashstone, polished and bricks | the underwater building set (2x2 chains, stonecutter, smelting ash sand -> ashstone) |
| `angler_light` | the glowing lure of a giant female anglerfish as a block: light 15, softly pulsing; players within 8 blocks get **Night Vision 30 s** (refreshed every 2 s) |
| `whale_lure` | crafted lure (block entity): animated bioluminescent blink and pulse visible through dark water; attracts whales (section 8) |
| `eye_of_the_ocean` | conduit-like magical block (block entity, owner); section 7 |
| `cannon` | aimable cannon (block entity); section 9 |
| `barnacles` | crusty barnacle block (hard: hardness 25, pickaxe); grows on whale backs, also on old wrecks |
| `whale_flesh`, `whale_hide` | the inside of a whale (belly dimension): flesh can be mined (it hurts the whale), hide is unbreakable |
| `nautilus_horn` | the horn placed as a decorative block (keeps its binding) |
Natural **sponges** (dry and wet) generate in coral reefs, and reefs get denser seagrass, kelp and sea pickles.

## 3. Anglerfish (`anglerfish`)
* Deep-sea predators with a glowing lure on a stalk. The lure **blinks and pulses** naturally (slow breaths of light,
  irregular flickers, a brighter flare when it hunts), seen from far away in dark water, and actually lights the water
  round it (a moving waterlogged light block, only near players, updated when it moves more than a block).
* **Females** (`variant` female, rare, below y -10): enormous (3 x 2 blocks), 80 health, extremely dangerous: they
  lure, lunge, **grab** a player in their jaws (held 3 s, 4 damage a second, struggle by attacking) and swallow small
  mobs. **Males** (common, below y 20): tiny (0.4 blocks), harmless, collectable in a bucket (`anglerfish_bucket`).
* Drops: `raw_anglerfish` (edible: Night Vision 20 s; `cooked_anglerfish` 40 s), `angler_lure` (Night Vision
  potions now brew from it: awkward potion + angler lure; the golden carrot recipe is **removed**). Females also drop an
  `angler_light` block (25%).
* **Males (round 2)**: they have no lure (and no light). They swim in **small groups** (natural spawns come 2-4 at a
  time, weight 10 in deep oceans, now and then with one female leading the group below y -10, never two; each male
  follows the nearest male of lower id within 12 blocks) and **seek out females**: a free male that finds a female with
  a free latch within 24 blocks swims to it and **latches on** with its jaws: it rides her (`startRiding`), its `bite`
  locator on her `latch_l`, `latch_r` or `latch_belly` (slots 0-2, one male each, saved as `Latch`), facing into her
  skin and a little forward so it trails back in her wake, playing `bite` then `latched`. It stays on until she dies
  (then it lets go and swims free; males and females never shove each other apart); a female that despawns takes her
  males with her. Locators and pivots are read from the model exports at runtime (`ocean.ModelPoints`), so they follow
  the art.
* Bones: `body`, `head`, `jaw`, `teeth`, `stalk`, `stalk_tip`, `lure` (glow), `fin_l`, `fin_r`, `fin_top`, `tail`.
  Clips: `swim` (loop), `idle` (loop), `lunge` (0.6 s), `bite` (0.5 s), `hold` (loop), `lure_flash` (0.8 s).
  The female is `anglerfish` (drawn at 1.0); the male is its own model `anglerfish_male` (round 2, drawn at 0.3; clips
  `swim`, `idle`, `latched`, `bite`; locator `bite`), and latched males hang on the female's `latch_l`, `latch_r`,
  `latch_belly` locators.

## 4. Lionfish, turtles
* **Lionfish** (`lionfish`, warm reefs and shipwrecks): striped, frilled with venomous spines; hunts smaller fish
  (cod, tropical fish); touching it poisons (Poison 4 s). **Shears** collect 2-3 `lionfish_dart` (it regrows them in
  5 min); killed it drops `lionfish` (food; cooked `cooked_lionfish`). **Darts** are ammunition for bows and crossbows
  that fly straight and fast **underwater** (no drag) and poison (5 s); 1.44 base damage from a bow (an arrow's 2);
  thrown by hand too (weaker, 1.12). Bones: `body`,
  `fins`, `spines`, `tail`; clips `swim`, `hunt` (0.5 s), `flare` (spines out, 0.8 s).
* **Turtles** (vanilla turtles, overhauled in behaviour only): surfacing to breathe, basking on beaches; clutches of
  2-6 eggs (was 1-4) and more common spawns on beaches. Killing one drops 1-3 `turtle_shell_shard`; 9 shards craft a
  Turtle Shell (vanilla `turtle_helmet`). **Round 6 (the user: "Keep the turtle vanilla")**: turtles look like vanilla's
  again: vanilla's `TurtleRenderer`, `TurtleModel` and texture draw adults and babies (our `sea_turtle` and
  `sea_turtle_baby` models, renderer, textures and specs were removed). The only client change is the hide (below).
* **Hiding (round 2, `oceanmob.TurtleHiding`)**: turtles hide in their shells a lot. When hurt (any real hit), or when a
  hostile mob comes within 5 blocks or a player sprinting or swimming at it within 6 (checked every 10 ticks), a turtle
  pulls in head and flippers for 3-6 s, keeps still (a goal above vanilla's panic) and takes
  **80% less damage** and little knockback (`/kill` and the void still get through); while the danger stays near it stays in, then it
  peeks out (1.8 s, still keeping still) and carries on. Synced flags (hidden, peeking) on the turtle;
  `SeaTurtle.ww$isHidden()`. **The look on vanilla's model (round 6)**: on the client the flags ease a tuck value
  (`SeaTurtle.ww$tuck`, in over 5 ticks; peeking, half out; then out over 10), and
  `mixin.oceanmob.client.TurtleModelMixin` (at the end of `TurtleModel.setupAnim`) uses it: the head slides back 4.5
  px under the shell's front rim (only its face shows) at 0.85 scale, looking straight ahead; the front flippers
  shrink to 0.28 of their length (0.6 of their width) and the hind ones to 0.22, under the shell; their swing stops.
  Every frame starts from the parts' initial poses, so nothing sticks. Screenshots:
  `docs/screenshots/turtle_vanilla_turtles.png`, `turtle_vanilla_hidden.png`.

## 5. Turtle Shell armour
* A full set that looks like an actual turtle shell (3D armour models, not recoloured armour): the vanilla Turtle Shell
  helmet plus `turtle_shell_chestplate` (the carapace on your back and plastron in front), `turtle_shell_leggings`,
  `turtle_shell_boots` (scaled flipper boots). Recipes use Turtle Shells, shell shards and prismarine shards. Armour like
  iron, toughness 1; underwater swim speed +10% per piece.
* (Round 2: the **Retreat** was removed, with its closed-shell model and sound. The chestplate is the remodelled 3D
  `turtle_shell_armor`, read from its export at runtime.)
* **Round 3: the diving set** ("more like diving gear and prismarine"). **Round 6** (the user: "make the armour look
  like the vanilla turtle", then "a lot more like a turtle, a lot more textured"): the same construction and part
  layout, made of turtle. Every shell part (the helmet's dome and walls, the carapace and its spine, the shoulder
  plates, knee guards, hip plates, shin plates and toe caps) is **real turtle shell**: distinct scutes with a dark
  seam, a raised bevel (lit along the edges facing the light, shaded along the others), lighter growth-ring bands
  round a pale areola and a few worn chips, in the vanilla turtle's greens. The plastron is **cream scutes** with seam
  lines. Straps, belt, collar, hose, suit, gloves, leg wraps and boots are **turtle skin**: small scales in patches of
  the vanilla turtle's olive and green. Prismarine is only **small teal accents** (the porthole rim and studs, bolts,
  buckles, the valve and handwheel); no brass. Everything is textured (pixel clusters, top light, darker undersides;
  no flat areas). Colours studied from vanilla's `turtle` and `turtle_layer_1` textures (in a scratch folder only);
  every pixel is our own. Every piece is 3D (one lowpix model, `turtle_shell_armor`, section 11) over flat layers
  where they help:
  * `turtle_shell_helmet` (new): a turtle-shell diving helmet: a domed cap of scutes on walls of staggered side
    scutes, a round glass porthole in a prismarine rim with pale studs (the face shows through the glass), barred side
    ports, a collar of turtle skin with teal studs, a little scaled hose from a prismarine port at the back. Recipe
    `SSS` / `PGP`
    (S shell shard, P prismarine shard, G glass pane). Like vanilla's Turtle Shell it tops up Water Breathing to 10 s
    while your head is out of water (`TurtleShell.helmetTick`, from `Player.turtleHelmetTick`), and it counts toward the
    set; vanilla's Turtle Shell still counts too. Armour 2, toughness 1, durability 275, mended with turtle scutes.
  * the chestplate: a turtle's carapace on the back (costal and nuchal scutes in a ring of darker marginals) with a
    ridge of vertebral scutes down the spine where the round-3 air tank was (raised dark shell bands, a small
    prismarine valve and handwheel on top), the cream plastron in front, skin straps with pale prismarine buckles, a
    skin belt, two shell plates on each shoulder; under it the diving suit (layer 1: turtle skin, scute shoulders,
    scaled gloves with a darker cuff and a teal stud).
  * the leggings: scute thighs (layer 2) with 3D shell knee guards (a scute plate, a raised scute boss, a teal bolt,
    shell wings) and shell hip plates; a shell knee band, scaled skin leg wraps with a darker hem, a skin belt with a
    teal stud over scute tassets.
  * the boots: diving boots of scaled turtle skin with a darker rolled cuff and an ankle wrap, a scute shin plate and
    toe cap, a teal buckle, thick soles of dark horn with teal bolts.
  * Icons: four 32 x 32 originals in the same textured turtle look (the objects themselves, not vanilla's armour
    shapes recoloured; `examples/src/winterworks_ocean_art.py`), outlines in each material's own darkest shades, never
    black. Screenshots: `docs/screenshots/turtle_vanilla_armor_v2_{front,back,side,icons}.png`.
  * Still no retreat; the swim bonus stays.

## 6. Ocean monuments and the Elder Guardian boss
* Monuments are reworked after they generate: lit wings (sea lanterns, prismarine variants), treasure rooms with chests
  (`winterworks:chests/monument_*`), guardian patrol routes, and the core chamber made into a boss arena (pillars, the
  gold kept). One monument holds **one Elder Guardian boss** in the core; its other two elder spawns become guardians.
* **The outside (round 2, `ocean.MonumentExterior`, `ocean.MonumentCourtyard`)**, so a monument reads as an ancient
  ruin from far off: one wing's outer corner has **collapsed** (fallen in down a jagged slope, its room open to the sea,
  rubble round it); **four broken towers** at the corners (banded prismarine brick shafts with glowing windows and
  snapped, ragged tops; the one on the fallen wing a stump); two of the roof's four spires snapped; **coral crust** in
  patches of one colour on the roofs and ledges (coral blocks, plants, fans, sea pickles) and coral fans on the walls;
  **kelp** streaming up from the entrance arches and ledges; **sea-lantern windows** glowing in rows on the outer walls;
  and a **sunken outer courtyard**, a piece of its own (`winterworks:monument_courtyard`, added to every new monument;
  vanilla rebuilds a saved monument from its first piece on load and the courtyard is put back): a paved ring 14 blocks
  wide at the monument's foot, the sea floor dug out 10 blocks over it, rings of dark prismarine and sea lanterns in
  the paving, cracked slabs, rubble, kelp, seagrass and coral, prismarine footings where the floor falls away, and a
  broken brick rim with lantern posts. Old monuments are left as they were.
* **The Elder Guardian boss** (round 4, the user's decision: "keep it the same as vanilla, just make the boss fight a
  lot harder"). It **looks exactly like vanilla's**: vanilla's ElderGuardianRenderer, model, texture, spike animation, eye
  laser and death. Our model, renderer, lowpix spec, exports and textures are gone. What we add is particles, sounds, the
  `elder_bubble` and `elder_shard` projectiles and additive shapes (`client.oceangear.ElderFxLayer`, added to vanilla's
  renderer), all starting where vanilla's model has its eye and mouth (section 12). The AI is `oceangear.ElderBoss`, run
  from `mixin.oceangear.ElderGuardianMixin` (and `GuardianMixin` for the Guardian Link). Ticks below are phase 1;
  `ElderBoss` holds the per-phase arrays.
  * **Numbers**: 400 health, armour 12, toughness 4, knockback resistance 0.8, 80 xp. Its boss bar is blue, then purple in
    phase 2 and red in phase 3. It rests 20-33 ticks between attacks (phase 2: 12-21; phase 3: it chains 3 attacks 3-4
    ticks apart, then rests 10-17), and attacks 1.5 s after it first sees you.
  * **Mining Fatigue aura**: IV (vanilla: III), checked every 2 s within 50 blocks (vanilla: once a minute) and refreshed
    when under a minute is left, with vanilla's elder curse (the ghostly face) for whoever it reaches.
  * **It can't be cheesed from outside the core**. Its arena is 20 blocks around its home (the monument core, where vanilla
    restricts it) and 12 blocks up or down. When no player has been in it for 15 s it regenerates 2 health a tick, and
    back at full health the fight starts over (phase 1, with the roars again). A NoAI elder has no aura and doesn't
    regenerate.
  * **Phase 1** (100-60%): bubble barrage, stare, tail whip, Riptide Charge, Prismarine Volley.
  * **Phase 2** (from 60%; it replaces the old single roar at 50%): a roar brings 4 guardians, linked at once. Abyssal
    Pulse, Drowning Mark and Guardian Link join the pool. It swims 30% faster and every attack gets stronger: four fans
    of five bubbles, a stare that charges in 1.6 s and turns faster, a 6-block whip that hits for 14, a faster charge,
    9 shards a volley.
  * **Phase 3** (from 25%): the frenzy. A deeper roar brings 3 more guardians, then the Abyss Vortex. It swims 60%
    faster, chains its attacks, fires every volley twice, and its stare charges in 1.3 s.
  * **Attacks**. Each one is telegraphed by a sound and particles. Picks are weighted by range and sight and never
    repeat the last attack. Close in, it whips (in phase 2+, every other time it pulses instead). When it can't see
    you, it circles, or (phase 2+) pulses round the pillars.
    * **Bubble barrage** (1 s): a gulp of bubbles at its mouth, then three fans of three `elder_bubble`s that trap, drag
      and squeeze: 2 when one catches you, 2 drowning damage every half second for 2.5 s (armour doesn't help), and 6
      when it pops. Pop it from inside or out to escape.
    * **Stare**: the telegraph is vanilla's own charging laser and whine, locked on you. It lasts 2 s, and vanilla's
      laser charges for exactly that long. Then the burning beam (2.5 s, vanilla's full-charge gold gone white-hot)
      turns after you at 3 degrees a tick and deals 4 every half second through armour (5 in phase 2+). Blocks stop it:
      hide behind the pillars (or a shield).
    * **Tail whip** (close in): a growl and a ring of bubbles mark its 5-block reach (0.4 s). Then the whole fish spins
      once: 12 damage and a hard throw.
    * **Riptide Charge**: a growl, plus a lane of bubbles and light showing where it will go (1 s). Then it rushes 1
      block a tick for up to 22 blocks, dealing 14 damage and a throw to whatever is in the lane. Its wake drags players
      along the lane for 3 s. If it hits a wall it is dazed for 1.5 s: a window to hit back.
    * **Prismarine Volley**: a crystal hum and shards of light gathering at its eye (0.9 s). Then it fires a 70-degree
      fan of 7 spinning `elder_shard`s (they look like vanilla's prismarine shard): 6 damage on a hit. A shard that
      hits a block sticks, glints and hums, then bursts 1.2 s later (5 magic damage within 2.5 blocks). Hit a stuck
      shard to break it first.
    * **Abyssal Pulse** (phase 2+): a deep charge-up, the water drawn in, and a faint ring at its target's height
      (1.2 s). Then a pressure ring 1.1 blocks tall races out to 18 blocks: 5 damage through armour, Darkness for 7 s
      and a hard shove. Jump or swim up over it as it reaches you.
    * **Drowning Mark** (phase 2+): vanilla's elder curse on one player (0.8 s). Then that player's air drains 6 a tick
      while the elder can see them; with no air left they take 2 drowning damage every 0.75 s. An **air column**
      (rising bubbles and a pale shaft of light) appears elsewhere in the arena. Reach it for a full breath and the mark
      is gone, or stay out of the elder's sight for 2 s. The mark lasts at most 15 s.
    * **Guardian Link** (phase 2+): a conduit's hum and light drawn in from its guardians (1.2 s). Then up to 6 guardians
      within 20 blocks are linked: tethered to its eye by teal light, glowing, and set on its target. Their beams
      charge in 2 s (vanilla: 4 s) and hit 4 harder. **While one lives the elder takes half damage**, so kill the
      minions first.
    * **Abyss Vortex** (phase 3): the whirlpool's roar (1 s). Then for 8 s a whirlpool pulls players within 16 blocks in
      and round (harder near the middle) while the elder chains attacks with no rest. It comes again 15 s after it ends.
    * **The roar**, at each phase change (1.7 s): bubbles burst from it and the guardians arrive at 0.8 s.
  * It dies as vanilla's does (vanilla's one-second death).
* Drops the **Elder Guardian Eye** (`elder_guardian_eye`). Guardians drop 1-3 **Guardian Scales** (`guardian_scale`).
* **Eye of the Ocean** (`eye_of_the_ocean`): the Elder Guardian Eye in the centre of 8 Guardian Scales (a crafting
  grid holds 9). A placeable magical block like a Conduit (an animated floating eye in a cage of scales) that works
  underwater **and on land**: its owner and trusted players within 32 blocks get Conduit Power; anyone else who tries to
  break blocks in that range gets Mining Fatigue III. Placing it makes you its owner.
* **Trust**: one trust list per player: `/winterworks trust <player>` and `/winterworks untrust <player>` (no op
  needed); used by the Eye of the Ocean and the whale horn. API `ocean.Trust.isTrusted(UUID owner, Player p)`.

## 7. Reefs, shipwrecks, treasure, skeletons
* Coral reefs: natural sponge clusters, denser seagrass and kelp, more sea pickles.
* **Deep shipwrecks** (`deep_shipwreck`, deep and abyssal oceans): big, rare, barnacle-crusted galleons on the deep
  floor with better treasure (`chests/deep_shipwreck_*`).
* **Sunken treasure** (`sunken_treasure`): a lone chest half buried in the deep seafloor with rare loot, the Heart of
  the Sea possible (`chests/sunken_treasure`).
* **Whale skeletons** (`whale_skeleton`): huge bone-block skeletons on deep floors, with tube worms and anglerfish.

## 8. The Whale (`whale`)
A massive, neutral mob that behaves like a moving block structure.
* **Body** (round 4): two species on the same bones, clips and locators: a **blue whale** (`whale`, the default; 6.8
  wide at its widest, 6 tall, 41.9 long with the flukes, 13.6 across the flippers; whale.py) and the **sperm whale**
  (`sperm_whale`, the first box-built whale design kept as a second species; 26.9 long; sperm_whale.py); hitbox 9 x 5.5 (kept just under the deck plane);
  600 health; damage from outside is cut 90% (it's mostly blubber). Swims deep
  oceans, surfaces to breathe (a blowhole spout), dives, eats fish schools and food items in the water.
* **The deck**: a block grid over its back (9 wide, 6 high, 21 long), axis-aligned. Players can walk on its back, place
  blocks on it and on those blocks, and build houses, storage (chests, barrels) and cannons; everything moves with the
  whale and anyone standing on it is carried. While its deck has blocks the whale keeps its back at the surface and
  turns in 90-degree steps (the grid rotates with it). Rendered from a cached mesh, collisions from the grid, saved with
  the whale. Anyone can board.
* **Barnacles** appear on its back over time and slowly spread; they raise **irritation**. Mine them off (hard).
* **Irritation** (0-100) rises with barnacles, hunger, a dirty stomach and damage from inside; it falls when fed (drop
  fish or other food into the water near it) and cleaned. Above 70 it **shakes** violently now and then: throws
  everyone off, knocks loose and drops random deck blocks, hurts anyone inside. Kept clean and fed, its deck is safe.
  Care is separate from taming.
* **Swallowing**: when it lunge-feeds, a strong current pulls in what's in front of its mouth (12 blocks) and
  swallows players and mobs into its **belly** (dimension `winterworks:whale_belly`, one sealed room per whale: flesh
  walls on unbreakable hide, rib bones, a stomach pool). Inside: trapped fish, Drowned, unlucky mobs, sometimes
  treasure barrels (`chests/whale_belly`). To escape, wait for the mouth to open (a happy whale every 5-8 minutes, an
  irritated one only every 20-40); the chamber floods and a strong current runs to the mouth for 10 s before it snaps
  shut. You can be trapped for days. Mining the flesh hurts the whale from inside (where it is vulnerable), irritates
  it and makes it shake.
* **Whale Lure** (`whale_lure`: an Angler Light in the centre of 8 prismarine crystals): placed underwater, nearby
  whales (96 blocks) come and circle it and **sing** a pattern of 4-6 notes. Each note is one of the 8 goat horn
  sounds; repeat the song with the matching **Goat Horns** in rhythm (each note within its beat window). Success: a
  magical burst of light and song, the whale is **tamed** to you, advancement `winterworks:ocean/whale_song`. Fail: it
  swims off; try again later.
* **Ambergris and the Potion of Calm Seas (round 2, `ocean/CalmSeas`, owner OCEAN; the whale side is WHALE's)**:
  `ambergris` (item, uncommon) brews in a brewing stand: awkward potion + ambergris = **Potion of Calm Seas** (3:00);
  + redstone = long (8:00); + glowstone = Calm Seas II (1:30); gunpowder, dragon's breath and a lingering potion round
  8 arrows make the splash, lingering and tipped forms (vanilla's container recipes). Effect `winterworks:calm_seas`
  (colour `0x5FC9B8`), potions `calm_seas`, `long_calm_seas`, `strong_calm_seas` (`registry.OceanEffects`).
  **API for the whale** (whale/ calls only this):
  * `CalmSeas.isCalm(LivingEntity e)`: is `e` under Calm Seas? While it is, a whale must not attack that player (no
    lunge, no swallowing it on purpose, no targeting).
  * `CalmSeas.Calmable`: implement it on the whale; `calmSeas(@Nullable Entity source, boolean splash)` is called on the
    server whenever Calm Seas is put on the whale (a splash potion's hit: `splash` true; a lingering cloud, a tipped
    arrow or a command: false); `source` is the thrower or shooter. An angry whale calms down at once.
  * `CalmSeas.CALMED` (a Fabric event, `(LivingEntity target, @Nullable Entity source, boolean splash)`): the same moment
    for any living entity.
  * The whale drops ambergris (`OceanItems.AMBERGRIS`): a floating lump now and then, 1 when killed (WHALE wires it).
* **Nautilus Horn** (`nautilus_horn`: a Goat Horn in the centre of 8 Nautilus Shells): bind it by using it on your
  tamed whale (one horn per whale, one whale per horn). Blown (by its owner or a trusted player) within 96 blocks, the
  whale turns toward where you look and swims that way; sneak-blow stops it. Placeable as a decorative block (keeps its
  binding).
* Bones: `body`, `head`, `jaw`, `blowhole`, `fin_l`, `fin_r`, `fluke`, `tail_0`, `tail_1` (round 2: `tail_2` between
  `tail_1` and `fluke`), `eye_l`, `eye_r`. Models `whale` (textures `whale_{slate,blue,dusk,white}.png`, `whale.png` =
  slate; the blue whale), `whale_calf` (`whale_calf_{slate,blue,dusk,white}.png`) and (round 4) `sperm_whale`
  (`sperm_whale.png`, the same bone, clip and locator names); no glow layer. Clips:
  `swim` (loop), `idle` (loop), `breathe` (spout, 2 s), `mouth_open` (1.0 s), `mouth_close` (0.5 s), `lunge` (1.5 s),
  `shake` (2.0 s), `sing` (loop).
* **As built (round 2, `whale/`)**:
  * **Two species, one gameplay** (`WhaleSpecies`, synced and saved as `Species`): the blue whale (`whale`,
    `whale_calf`; colour variants slate 40%, blue 30%, dusk 27%, white 3%) and the sperm whale (`sperm_whale`,
    `sperm_whale_calf`; one texture each; deeper water: mostly where the sea is 50+ blocks deep and in the abyssal
    trench; cruises 24 blocks down and holds its breath twice as long). Every size and point is read at runtime from
    the exports (`WhaleShape`: body slices, `deck`, `spout`, `mouth`, `fluke`, `tail_1`, `body` pivot via
    ocean.ModelPoints); a species without an export yet borrows the blue whale's, a calf without its own its mother's.
  * **Hitbox** 9 x 6 (calves scaled by their height); the length is `WhalePart` boxes (7 slices, 4 for a calf) added to
    Level.getEntities like the Monolith's parts: solid, standable, hittable; hits and uses reach the whale, and the
    server's reach check measures to the nearest part (mixin.whale.WhaleReachMixin).
  * **Deck** (`WhaleDeck`): 9 x 6 x 21 cells on an invisible plane at the `deck` locator; plate and blocks collide via
    Entity.collide (mixin.whale.DeckCollisionMixin; only the cells round the mover; server-side players are left to their
    clients). Riders are carried tick to tick from the old body frame to the new (the server carries mobs and items, the
    client its own player). A deck with any non-barnacle block holds the whale level at the surface, squared to 90
    degrees, turning in 90-degree steps. Clients pick cells (mixin GameRenderer.pick), time the mining and send
    `whale_deck_use` / `whale_deck_break`; the server places (oriented, turned into the deck's frame), breaks (loot
    table + tool), opens deck chests/barrels/crafting tables, swings trapdoors/gates, and works deck cannons. Saved
    with the whale (`Deck`); clients get states and cannon aims only. Drawn by WhaleRenderer.DeckLayer in the body
    bone's frame from a cached quad list (DeckMesh, rebuilt on change), the body held at rest while decked.
  * **Care**: barnacles grow on empty plate cells every 2-6 min (mostly beside others, up to 40); irritation rises
    with barnacles, hunger (> 60) and dirt, falls when fed (food in the water by the head, or by hand) and cleaned
    (mining barnacles); above 70 it shakes now and then (throws riders off, drops 1-3 deck blocks, hurts the belly).
    Hungry whales lunge at fish schools: the current reaches 12 blocks in front; fish and food are eaten, mobs and
    players swallowed (never calm, creative or trusted players, other whales or bosses).
  * **Belly** (`WhaleBelly`): slot n of `winterworks:whale_belly` at x = 64 n, built on first use; the mouth opens every
    5-8 min (irritation < 50) or 20-40 min for 10 s: the room floods in three steps and the current carries whoever
    reaches its front 5 blocks out of the mouth. While anyone is inside, the whale's chunk is ticketed; a missing whale's
    last chunk is loaded, and after 90 s with no whale the trapped are let out. Mined flesh hurts the whale 6 (not cut).
  * **Song**: lures (waterlogged) are found from a list of active lures (every 2 s); 4-6 goat-horn notes on a 2 s beat;
    answers within 0.7 s of each beat; goat horns heard by a singing whale cool down in 1.2 s instead of 7.
  * **Anger and Calm Seas**: hit from outside it turns on its attacker for 30 s (lunges, tail slaps); a target under
    Calm Seas is dropped at once, and Calm Seas put on the whale (`CalmSeas.Calmable`) calms it (a splash also -25
    irritation). Ambergris: a floating lump every 15-30 min from `tail_1`; 1 on death.

## 9. Cannons
`cannon` (block): place it anywhere, a whale's deck included. Use with an empty hand to aim it where you look (pitch -10
to 60); use gunpowder to load (up to 4 shots); a redstone pulse or sneak-use fires a `cannonball` that arcs and bursts
(explosion power 2, obeying mobGriefing; never breaks whale decks). Pick it up with a pickaxe to move it. Bones:
`base`, `barrel` (pitch), `yoke` (yaw).

## 10. Ids
Blocks: section 2. Items (besides block items): `raw_anglerfish`, `cooked_anglerfish`, `angler_lure`,
`anglerfish_bucket`, `lionfish`, `cooked_lionfish`, `lionfish_dart`, `turtle_shell_shard`, `turtle_shell_chestplate`,
`turtle_shell_leggings`, `turtle_shell_boots`, `turtle_shell_helmet` (round 3), `guardian_scale`, `elder_guardian_eye`, `ambergris`, `nautilus_horn`
(block item), spawn eggs `anglerfish_`, `lionfish_`, `whale_spawn_egg`. Effect `calm_seas`; potions `calm_seas`,
`long_calm_seas`, `strong_calm_seas`. Entities: `anglerfish`, `lionfish`, `whale`, `lionfish_dart`, `cannonball`,
`elder_bubble`, `elder_shard`. Damage types `elder_stare`, `elder_pressure` (both through armour). Structure piece `monument_courtyard`. (Removed in round 2: `nautilus`, `nautilus_spawn_egg`.) Biomes: `volcanic_depths`, `abyssal_trench`.
Structures: `deep_shipwreck`, `sunken_treasure`, `whale_skeleton`. Dimension: `whale_belly`. Advancement:
`ocean/whale_song`.

## 11. Art notes for the Java side (blocks, items, armour)
* Java models (`client/lowpix/*Model.java`, `textures/entity/<name>.png` + `_glow`), block-entity transform like
  `HexRender.enterModel` (translate 0.5,0,0.5; rotate Y by yRot+180; translate 0,1.5,0; scale -1,-1,1), drawn with
  `entityCutoutNoCull`, glow full-bright (`RenderType.eyes`):
  * `whale_lure`: `frame` -> `stalk` (`stalk_0..2`) -> `bulb` (glow); `idle` 3 s loop.
  * `eye_of_the_ocean`: `cage` -> `scales`; `eye` (centre (0,8,0), looks +Z) -> `pupil` (glow card); `idle` 4 s loop.
  * `cannon`: `base` -> `yoke` (yaw: `yoke.yRot`) -> `barrel` (pitch: `barrel.xRot = -pitch`); clip `fire` 0.6 s.
  * `turtle_shell_armor` (round 3: the whole diving set, density 2, texture 256 x 256; round 6: repainted as textured
    turtle shell and skin, the same parts and UV layout): one root bone per piece, each
    built at the vanilla player part it rides on: `helmet` (head, pivot (0, 24, 0); its porthole glass is the bone
    `glass` with the translucent cards `glass_pane` and `glass_glint`), `carapace`, `plastron`, `harness` (body,
    (0, 24, 0)), `pauldron_r`/`_l` (arms, (-5, 22, 0) / (5, 22, 0)), `knee_r`/`_l` and `boot_r`/`_l` (legs,
    (-1.9, 12, 0) / (1.9, 12, 0)). One Fabric `ArmorRenderer` per item (`client.oceangear.TurtleShellRenderers`) copies
    the wearer's part pose onto its bones (`ModelPart.copyFrom`) and draws them with `RenderType.armorCutoutNoCull(
    winterworks:textures/entity/turtle_shell_armor.png)` (+ glint when enchanted); the helmet draws `glass` last with
    `RenderType.entityTranslucent`; baby humanoids get vanilla's baby scaling. Layers on the vanilla armour models:
    `turtle_shell_layer_1` (the diving suit: body and sleeves, drawn by the chestplate), `_layer_2` (the leggings).
  * `cannonball` (`ball`, `spin` 1 s): translate up 0.2, scale -1,-1,1.
* Blocks: `tube_worms` (cutout; blockstate on `extended`, random turns), `hydrothermal_vent` (solid; wrap
  `block/hydrothermal_vent_glow` in an emissive model like `client/endmob/BloomGlowModel` for a full-bright mouth),
  `nautilus_horn` (solid), `angler_light` (cube_all; texture animated 8 frames). Lure, eye, cannon have particle-only
  block models, `""` blockstates and `builtin/entity` item models (add facing variants if a `facing` is added).
* Particles (register types + providers; translucent sheet; frame 0 = birth): `vent_smoke` 6 (setSpriteFromAge over
  40-60 t), `bioluminescence` 4 (full-bright), `whale_spout` 5 (~20 t), `belly_current` 4 (loop (age/2)%4), `song_note`
  4 (loop (age/3)%4, full-bright, tint per note), `elder_bubble` 5 (0-3 shimmer, 4 pop).
* Projectiles: `entity/elder_bubble.png` (32x128, 4 frames, billboard, full-bright), `entity/projectiles/lionfish_dart.png`
  (arrow layout); `elder_shard` has no texture of its own: it draws vanilla's prismarine shard item (ItemRenderer, FIXED)
  the way arrows are turned, its point along its flight, spinning about it, flickering full-bright once stuck.
* Sounds: `entity.whale.note` is one clean tone at F#3 (note-block base): play at pitch 2^((note-12)/12) for melodies.
  `entity.whale.song` = three 12-13 s songs (streamed). Loops: `block.hydrothermal_vent.loop` (8 s),
  `ambient.whale_belly.loop` (16 s).

## 12. Art notes for the Java side (creatures)
Lowpix coordinates (Y up, front +Z, feet at y=0); MC model space is (x, 24-y, -z). Draw every creature with
`entityCutoutNoCull` (cards); glow layers with `RenderType.eyes(<name>_glow.png)` full-bright. **Round 5** (the
user: "Remove the blob fish, and the turtle more like the old design... make all models polished, detailed, high
quality, not lazy ugly texturing"; then "Turtle: start from 0", "the anglerfish is blind", "the whale eyes look
weird"): every ocean creature repainted to one
finish (`sea_detail_kit`: clean stroke clusters, no noise layers, one light from the top left and front, lit tops,
shaded sides, darker undersides, crisp lit edges and darker, never black, shaded ones, purposeful markings with a
painted bevel); the male anglerfish is a small anglerfish in the female's style (no more blob fish); the sea
turtles were a new design from scratch (round 6: removed, turtles are vanilla's again: section 4). Shapes, sizes,
render scales, bones, clips and locators are otherwise
unchanged (the whales' `deck`, `spout` and `mouth` included). Eyes are painted flat on the head, never a box
sticking out (`eye_l`/`eye_r` are empty bones at the painted eyes): the anglerfish have pure white blind eyes (the
user: "the anglerfish eyes need to be pure white": a flat white disc, a very light grey edge texel, no pupil, iris or
highlight); the whales small, dark, calm
eyes low and far back just above the corner of the mouth (in a slightly darker patch with a lid crease, one tiny
highlight; `sea_detail_kit.whale_eye`). Every part name of the earlier models still
exists (names no longer drawn are empty bones). Contact sheet: `docs/screenshots/ocean_round5_art.png`.
* Texture sizes below are the exported PNGs (at density 2 the PNG is twice the model's UV size,
  `<Name>Model.TEXTURE_WIDTH/HEIGHT`).
* **Render scales**: anglerfish female 1.0; the male is its own model `anglerfish_male` drawn at 0.3
  (`Anglerfish.MALE_SCALE`). Lionfish 0.6 (`LionfishRenderer.SCALE`). Turtles are vanilla's (round 6). The Elder
  Guardian is vanilla's (2.35). Whale and calf 1.0.
* **Anglerfish** (female, `anglerfish`, round 5: the round-3 model repainted (warm velvet skin, darker mottling,
  bevelled warts, pale freckle pores, a lateral line, lit edges): 37.6 x 35.1 x 58.2 px with the stalk and fins,
  texture 512x512, body pivot
  y 12 = `Anglerfish.PIVOT_Y`; every locator and pivot here is read from the export at runtime by `ocean.ModelPoints`): locators `mouth` (0,10.6,8) for the grabbed player (`Anglerfish.MOUTH`; the held
  player's eyes at `HOLD` (0,10.6,15), between the fangs), `lure` (0,28.4,17) for the moving light (`LURE`), and
  `latch_l` (9.5,12,-6), `latch_r` (-9.5,12,-6), `latch_belly` (0,2.5,-7) where latched males hang on (on the skin of
  the flanks over the pectoral fins, and under the belly); halo cards (`lure_halo_*`) drawn only by the eyes pass
  (pulse/flare by scaling the eyes-pass RGB). Bones body, head, jaw, teeth, stalk (`stalk_1`, `stalk_2`), stalk_tip
  (`stalk_tip_1`), lure (`lure_bulb`, `lure_core`), fin_l/r, fin_top, fin_anal, tail, tail_fin, eye_l/r. Clips swim
  1.6, idle 4.0 (loops), lunge 0.6, bite 0.5, hold 1.0 (loop), lure_flash 0.8.
* **Anglerfish male** (`anglerfish_male`, round 5: a small anglerfish in the female's style, no more blob fish;
  density 4, built at about 3x: 11.7 x 9.2 x 15.2 px with the fins, texture 256x256, body pivot y 3.37 =
  `Anglerfish.MALE_PIVOT_Y` (read from the export), drawn at 0.3): the female's construction at 0.32 of her size
  (`body`, `rump`, `head`, `crown`, `face`, `snout`, warts, brows) with her paint (`sea_detail_kit.angler_look`):
  dark velvet skin, warts, pale freckles, a lateral line; an underbite jaw with glassy hooked fangs (`teeth_front`,
  `teeth_l/r`, `teeth_up`); her pure white eyes painted flat (bigger for his size); ragged fins and a fan tail; a
  tiny stubby lure (`stalk`, `lure`, `lure_bulb`: a dull bulb, no glow). Bones body, head, jaw, teeth, fin_l/r,
  fin_top, fin_anal, tail, tail_fin, eye_l/r, stalk, lure; locator `bite` (0,2.6,5.1), the top of the lower jaw's
  tip. Clips swim 1.0, idle 2.5, latched 2.0 (loops: clamped on by the jaw, the body trailing back and down about
  30 degrees), bite 0.4 (latching on). To ride a female: put its `bite` on one of her latch locators, facing into
  her skin.
* **Lionfish** (`lionfish`, round 5: the round-3 model at density 4 (cards redrawn at twice the texels), crisp
  coral and cream bands with a bevel and a dark hairline, banded rays over a pale spotted membrane; 22.8 x 20.8 x 18
  px with the fans and spines, texture 256x256, body pivot y 8.5): `fins` (fin_l/r), `spines` (spine_0..5), jaw, tail, tail_fin, fin_pelvic_l/r, fin_soft, fin_anal,
  eye_l/r. Clips swim 2.0 (loop), hunt 0.5, flare 0.8. Eyes (0.5.1): simple dot eyes, one dark pixel of the model
  (4 x 4 texels) painted flat on each cheek, like vanilla's fish.
* **Sea turtles**: round 6 removed our `sea_turtle` / `sea_turtle_baby` models (the round-5 design); turtles are drawn
  by vanilla's renderer, model and texture, with the hide tuck of section 4.
* **Elder Guardian** (round 4: vanilla's own look; there is no model, texture or renderer of ours). Its effects start on
  vanilla's model (GuardianModel at `ElderGuardian.ELDER_SIZE_SCALE`, 2.35). The body turns with the head about a pivot
  1.501 x 2.35 = 3.53 blocks above its feet and hangs 16 model px below it. The **eye** is on the front face at the
  body's centre (`ElderBoss.eye`: 16 px below the pivot and 8.6 px forward, so 1.18 blocks up and 1.26 forward at rest).
  The **mouth** is the lower front face below the eye (19.5 px below, 8.6 forward), where the bubbles come from. Both
  follow the head's yaw and pitch, as vanilla's model does (`ocean.ModelPoints` can't read vanilla models).
  `client.oceangear.ElderFxLayer`, added to vanilla's renderer, draws additive shapes from there: the stare's burning
  beam (after vanilla's laser has charged), the Abyssal Pulse's band, the charge's lane, the whip's reach, the air column
  and the vortex's edge (`GuardianRendererMixin` keeps the elder drawn while they reach past it). The tail whip spins
  the whole fish once (a client-side yaw turn). Vanilla's spikes move as vanilla's do (in while it swims, out while it
  waits); no attack changes them.
* **Whale** (round 4: a **blue whale**; round 5: repainted: crisp lit box edges, the dapple as clean clusters
  (darker clouds, paler bevelled mottles, small pale freckles, darker blotches over the pale belly), no airbrushed
  noise; density 1, texture 1024x2048; 216.8 x 98.3 x 671.1 px = 13.6 x 6.1 x 41.9
  blocks with the flippers and flukes, the body 6.8 blocks wide at its widest; the belly at y 0, the flippers hang to
  y -3.7): Minecraft-style box sections stepping down the body (`sec_<i>`, each three nested boxes, `_y` / `_m`),
  a broad, flat, U-shaped head of rostrum sections (`ros_<i>`, a stepped median `ridge_<i>` on each) on a bowed lower
  jaw (`jaw_<i>`), a splash guard before twin blowholes, the throat's pleats on a pleated pouch (`throat_<i>`, under
  the chest: scale `throat` in y to balloon it), long slim pointed flippers (`fin_l/r`, `_tip`, `_point`), a small
  dorsal fin far back, broad notched flukes; mottled blue-grey skin with light speckles, a paler belly, a few pale
  scars and barnacles; a small dark eye painted flat low on the jaw line (round 5). **No deck plate**: the back is shaped naturally; gameplay
  makes the 9 x 21 deck an invisible flat surface at `deck` (0,92,-2) = MC (0,-68,2), on the centreline at the top
  of the back, spanning z 166..-170 (between the blowholes in front and the dorsal fin behind). The back's top under
  each of the 21 block rows, front to back (centre z: top y): 158: 78, 142: 84.5, 126: 84.5, 110-78: 88.5,
  62-30: 91, 14 to -18: 92, -34 to -66: 91, -82 to -114: 88.5, -130 to -162: 85.5 (at most 14 px, under a block,
  below the deck; 4-8 px over most of it). Locators `spout` (0,79,180) (the blowholes' top), `mouth` (0,28,230)
  (inside the mouth, on the jaw). Bones body (0,46,0), head (0,46,150), rostrum, jaw (hinge (0,39,146)), jaw_bone,
  blowhole, throat, eye_l/r ((+-54.5,43.5,138)), fin_l/r (+`_tip`), dorsal, tail_0 (z -148), tail_1 (-200), tail_2
  (-250), fluke (-292), fluke_l/r (+`_tip`), baleen_l/r (cards inside the mouth). Four colour variants on the one
  model: `whale_{slate,blue,dusk,white}.png` (`whale.png` is slate; dusk has the yellowish "sulphur-bottom" belly,
  white is the rare pale one). No glow. Clips (unchanged names and timings): swim 4.0, idle 6.0, sing 8.0 (loops),
  breathe 2.0 (spout 0.55-1.0), mouth_open 1.0 (hold), mouth_close 0.5, lunge 1.5 (gape .3-.85, shut ~1.05), shake
  2.0 (rolls +-22 deg).
* **Whale calf** (`whale_calf`, round 4, repainted like the whale in round 5: the same build at 0.36 scale,
  stubbier (0.8 as long, 1.18 as wide) with bigger flippers and no scars or barnacles, density 1, texture 512x512; 97.6 x 37.7 x 190.5 px = 6.1 x 2.4 x 11.9
  blocks): the same bones and clips as the whale (swim 2.4 s), no deck; locators `spout` (0,29.1,51.8), `mouth`
  (0,10.1,66.2). Textures `whale_calf_{slate,blue,dusk,white}.png` (`whale_calf.png` = slate). It also serves as the
  sperm whale's calf.
* **Sperm whale** (`sperm_whale`, round 4: the first whale design (ff4192d) kept as a second species; round 5:
  repainted (clean strokes, bevelled pale mottles, darker blotches over the belly's wavy edge, long pale scars, the
  chin's barnacles painted as crusts (`chin_barnacles_*` are empty bones now), a smooth nicked fluke edge in place
  of the serrated one); density 1, texture 1024x2048; 183.2 x 102.4 x 428.1 px = 11.5 x 6.4 x 26.8 blocks, the lowest
  point at y 0): the box-built dark blue-grey whale with the flat back (y 96 over x -42..42, z -36..152), its small
  dark eyes painted flat on the skull's sides just above the jaw line (the eye patch boxes are gone: `eye_patch_l/r`
  are empty bones). Locators `deck` (0,96,20), `spout` (0,97,139), `mouth` (0,46,176). Bones body (pivot (0,52,30)),
  head (0,56,98), rostrum, jaw (hinge (0,40,98)), jaw_bone, blowhole, throat, eye_l/r (empty, (+-50,55,106)),
  fin_l/r (+`_tip`), dorsal, tail_0 (z -36), tail_1 (-122), tail_2 (empty, for the blue whale's name), fluke (-166),
  fluke_l/r (+`_tip`), baleen_l/r. The same clips as the whale. One texture (`sperm_whale.png`), no variants.
* **Calm Seas** (round 2): potion colour `0x5FC9B8` (a soft sea-foam teal); effect icon
  `textures/mob_effect/calm_seas.png` (18 x 18). Item `textures/item/ambergris.png`.

## 13. Oysters, sea glass and hermit crabs (package `oceanfarm/`)
Farm tech from the sea. Registries `registry/OceanFarm{Blocks,Items,Entities,Sounds,Particles}.java`, feature
`oceanfarm.OceanFarmFeature`, data `tools/data_ocean_farm.py`, art `examples/src/ocean_farm_blocks.py` (block models),
`hermit_crab.py` (entity) and `winterworks_ocean_farm_art.py` (32 x 32 icons, 16 x 16 block textures, particles), tests
`test.OceanFarmTests`, screenshots `docs/screenshots/ocean_more_*.png` (`-Dwinterworks.oceanfarmshots=true`) and
`ocean_more_v2_*.png` (`-Dwinterworks.oceanfarmshots2=true`: the round-4 oysters and crabs). Everything
is efficient: random ticks, scheduled ticks and vanilla's POI index (oysters are points of interest); nothing scans an
area every tick. (0.5.1: the pearl, the Pearl Compass, the Pearl Necklace and the Pearl Sprinkler are removed; oysters
give **Raw Oysters** instead. Old saves load the pearl items, and a compass's saved target, as Raw Oysters, the
sprinkler's item as a copper ingot and its block as air: registry aliases in `OceanFarmItems.init`.)

**Pearl oysters** (round 4: "placed like candles, can stack a lot, like sea lanterns, and just a block")
* `oyster_cluster` ("Pearl Oyster") is placed like sea pickles or candles: **1-4 oysters in one block space**
  (`oysters` 1-4; use an oyster on oysters to add one), each its own little model, sitting straight on whatever block
  is under them (any block with a top, a hopper's rim too; **no sand bed** in the model). Waterloggable; `pearl` 0-3
  (shut, ajar with the pearly lip showing, a small pearl, gaping over a big pearl) is shared by the block's oysters.
  **They glow like sea pickles**: light 6, 9, 12, 15 for 1-4 oysters under water, none dry.
* Underwater a random tick moves the oysters on a stage 1 time in 5 (about 17 minutes shut to ripe), on any block.
  **Shears** open ripe oysters: **a Raw Oyster each** (each 1 in 8: 2), back to stage 0, regrowing. Broken, the block
  drops every oyster, and a Raw Oyster each if they were ripe.
* **`raw_oyster`** (16 x 16, vanilla food style: a half shell with the oyster in it): food 2, saturation 0.4, eaten
  fast; like raw food, 15% Hunger 15 s and 10% Nausea 6 s. **`cooked_oyster`** (furnace, smoker, campfire; 0.35 xp):
  food 5, saturation 6, safe. Both sit right after the oysters in the creative tab. Advancement `husbandry/shucked`.
* **Oyster farms**: ripe oysters drop their Raw Oysters into a **hopper or dropper directly under them** (the moment
  they ripen, or their next random tick; one per oyster) and the oysters start over: rows of stacked oysters on hoppers under water.
* Worldgen: patches of 3-8 spots (1-4 oysters each, most often 2 or 3) on sand or gravel (`#winterworks:oyster_beds`)
  on warm and lukewarm reefs (2 a chunk) and the temperate ocean's shallow shelf (1 in 3 chunks), y 38 to sea level -
  3; they glow softly on the sea floor.
* **Filtered water** (`OysterFilter`): within 6 blocks of a waterlogged oyster, `#winterworks:filter_breeders`
  (turtles, axolotls, frogs, hermit crabs) get over their breeding cooldown and grow up twice as fast, and schooling
  fish (cod, salmon, tropical fish) multiply: a filtered fish with a mate of its kind within 6 blocks now and then
  spawns a fry (1 in 90 a look, a look every 2 s; at most 8 of the kind within 8 blocks; tropical fry keep the
  parent's pattern). Clear glints (`filtered_water` particles) drift in filtered water; ripe oysters glimmer.
* **Nacre set**: shell fragments in 4 calcite make 4 `polished_nacre` (2 x 2 iridescent pastel tiles); 4 polished make 4
  `nacre_bricks`; stairs, slabs and walls of both (crafting and stonecutter).

**Hermit crabs and sea glass**
* `hermit_crab` (creature, 8 health, armour 2; breathes underwater, walks the sea floor; spawns 2-4 on beaches and 1-3
  on the floor of warm and lukewarm shallows, on sand or gravel from 16 under sea level to 4 over it) wears a shell (`Shell` 0 moon shell,
  1 whelk, 2 green turban, 3 nautilus, 4 a block, 5 a Heart of the Sea, 6 none; `ShellItem` the block or heart) and
  scuttles sideways (the renderer turns it side-on as it walks). Hurt, it pulls into its shell for 3-5 s and takes half
  damage there; at night it sleeps in its shell. Every 1-2 days a grown crab **outgrows its sea shell**: it drops the
  old one as 1-2 `shell_fragments` and moves into another (it never outgrows a borrowed one). **Breeds with seagrass.**
* **Shells** (round 4). **Shears** pop it out of its shell: the shell drops (a sea shell as its decoration block
  `moon_shell` / `conch_shell` / `turban_shell`, a placeable, waterloggable little spiral shell; a borrowed block, the
  nautilus or the heart as itself). The naked crab is skittish: it flees players within 6 blocks and panics when hurt
  (it can't hide), until it is given a shell or finds one (a shell item lying within 8 blocks, or after 2 minutes a sea
  shell of its own). Given a sea shell block, a **Nautilus Shell** (worn as a real chambered nautilus), a Turtle Shell
  Shard (a turban) or a Heart of the Sea, it moves in at once; **any block item** (but kelp, seagrass and what it
  collects) becomes its shell too, drawn as that block on its back (block models and block-entity looks: pots,
  skulls, lanterns...); the shell it wore drops (fragments for a sea shell, anything else as itself). Saved, synced.
* **The Heart Crab** (in a Heart of the Sea): glows (drawn full-bright, glow particles) and works as a little conduit,
  checking every 2 s: **Conduit Power** for players in water or rain within 16 blocks, a 4-damage sting for hostile
  mobs (drowned, guardians) in the water within 8 blocks (a line of nautilus glints to each), and every 10 s a **beam of
  glints toward the nearest sunken treasure** (`oceanfarm.TreasureSearch`, run again only after it moves 64 blocks).
* **Tamed with kelp** (1 in 3; kelp heals it, an empty hand makes it sit), its home is the spot where it was tamed,
  or where its owner last told it to stay (sneak-use with an empty hand: it gets up and works from there). It
  collects dropped `#winterworks:hermit_crab_collects` (seeds, crops, saplings, kelp...) within 8 blocks of home one
  at a time, held in its big claw, and carries each to the nearest chest, barrel or hopper within 8 blocks of home; at
  night it goes home and sleeps. (Round 5 removed the Crab Burrow block: in old worlds a placed burrow loads as air,
  via a registry alias to `minecraft:air`, and its item is dropped; a crab tamed before keeps its old home spot.)
* `shell_grit` (1 shell fragments; 2 in a stonecutter): on farmland, or a crop on it, makes `enriched_farmland`
  (vanilla's farmland with pale grit speckled over it): a ripe crop on it drops one more of its produce, it never
  turns to dirt from trampling, crops and stems grow on it as on farmland. Underwater it is bone meal for the sea: it
  grows kelp, sea pickles and seagrass, and on the sea floor sprouts seagrass, kelp and coral in any ocean. Dispensers
  spread it too.
* **Sea glass** (`green_`, `aqua_`, `amber_`, `white_sea_glass`): smooth frosted pebbles, placed in piles of 1-3. They
  wash up on beach sand (1 in 5 chunks), sometimes over suspicious sand (`archaeology/beach_sand`), and turn up in warm
  and cold ocean ruins' suspicious sand. 8 glass round one pebble make 8 `<colour>_frosted_sea_glass` (translucent,
  frosted; tints beacon beams) and panes; 6 glass and 3 pebbles of any colour make 6 `greenhouse_glass` (and panes).
* **Greenhouse Glass** (`Greenhouse`): a crop or stem with greenhouse glass over it (up to 8 blocks, nothing solid
  between, full daylight over the glass) grows 25% faster and is safe from the cold. **The cold** (a Cold Zone rule
  for crops): under the open sky in a biome where snow falls crops grow at half speed (frost), and in a snowstorm an
  unripe crop's random tick may freeze it back a stage (1 in 6).
* **Loot**: sea glass in buried treasure, shipwreck treasure, sunken treasure and deep shipwreck treasure; sea glass and
  shell grit in shipwreck and deep shipwreck supplies. Advancements `husbandry/shucked`, `husbandry/crab_crew`.
* **Art**: block items show their 3D models. Round 5: the oyster, shell and pebble models (and the tube worms and
  the hydrothermal vent) are vanilla-style element models at 16 x 16 texels a face, like the lantern and the sea
  pickle, written by examples/src/winterworks_blocks16.py (the oysters: a rough, layered, frilled grey-brown lower
  valve and a hinged upper valve that opens 22.5 then 45 degrees as the oyster ripens, showing the pearly nacre
  inside, 1-4 to a block in the 16 models `oyster_cluster_<oysters>_<stage>`; the shells: the crab's three
  gastropods lying on their sides, mouth to the south, each on its own texture `moon_shell`, `conch_shell`,
  `turban_shell`). `hermit_crab` is a density-4 entity model
  (texture 512 x 256): a real hermit crab (an orange shield, small flat black pixel eyes on stalk tips, antennules and
  long banded antennae, a big and a small jointed claw, four banded walking legs with pointed tips, a soft curled
  abdomen) with four shell bones (`shell_moon`, `shell_conch`, `shell_turban`: lathe-turned gastropods with helical
  sutures and an aperture; `shell_nautilus`: a chambered nautilus), a `shell_seat` locator for a borrowed block or a
  Heart of the Sea and an `item` locator in the big claw; clips idle 2.0, walk 0.5 (loops), hide 0.5 (hold), swap 1.2,
  pick 0.4, drop 0.4. Sounds are re-pitched vanilla sounds.
* Ids: blocks `oyster_cluster`, `moon_shell`, `conch_shell`, `turban_shell`, `polished_nacre`(`_stairs`/`_slab`/`_wall`), `nacre_bricks`,
  `nacre_brick_stairs`/`_slab`/`_wall`, `enriched_farmland`, `<colour>_sea_glass`,
  `<colour>_frosted_sea_glass`(`_pane`), `greenhouse_glass`(`_pane`); items `raw_oyster`, `cooked_oyster`,
  `shell_fragments`, `shell_grit`, `hermit_crab_spawn_egg`; entity `hermit_crab`; POI `oyster_cluster`; particles
  `filtered_water`.
