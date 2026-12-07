# Round 2 rework (0.4.2 and Tides & Treasures 0.5)

Everything the user asked for after 0.4.1. Each section has an owner (an agent); read §0 first, then your sections, and
skim the rest so you don't collide. Older contracts still apply where this file doesn't change them: END_UPDATE.md,
FIXES_0_4.md, OCEAN_UPDATE.md, HEXES_UPDATE.md, docs/MINECRAFT.md.

## 0. Rules for every agent

* Work in your own git worktree; small commits; don't push. Before finishing, merge the local branch
  `claude/gallant-feynman-6zi9x7` (and `origin/claude/gallant-feynman-6zi9x7`) into yours and re-test.
* Commit messages end with exactly these two lines and never name an AI model:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_016xGrUtxvg6MUjyoz7Uxi84`.
* Before every commit, run the private-strings check from your brief; it must print nothing.
* Original art only. Never copy or trace anyone's models, textures or sprites, Mojang's included (look at vanilla for
  style and proportions only; never ship a Mojang texture). The user's reference images
  (`/tmp/claude-0/-home-user-symmetrical-goggles/4e2a9742-8eab-5c71-b027-2e2945c3194a/images/9.jpg`..`12.jpg`) are
  style references only and never go in the repo. No trademarked characters. Sounds CC0/PD only, with credits.
* Tests: `python -m unittest discover -s tests` (lowpix) and, in mods/winterworks,
  `JAVA_TOOL_OPTIONS=-Xmx2500m ./gradlew runGametest --offline` (add `-Dwinterworks.ocean=true` for ocean content;
  results in build/gametest/junit.xml). Delete `build/gametest/world` after every run (the disk has filled up before).
  The full suite must pass both with and without the ocean flag. Never write eula.txt; never run a dedicated server.
* Look at what you make: lowpix sheets for models, 8x previews for sprites, and for gameplay a few in-game screenshots
  (`xvfb-run -a -s "-screen 0 1280x720x24" env LIBGL_ALWAYS_SOFTWARE=1 ./gradlew runClient --offline` with a
  system-property-switched harness, like client/*/…Shots.java). Commit the best shots to `docs/screenshots/`. Keep
  client runs small: memory is tight and 4-5 agents share the machine.
* **Quality bar (the user's words: "absolutely detailed and perfect", "Monster Hunter monster", "not AI slop").**
  Minecraft-style models built from boxes, but rich: big creatures may use `density: 2` where the user asks for
  detail or fur; cubes may be rotated (any axis, any angle) to build beautiful advanced shapes; no odd stacked slabs
  or "stairs" of parts. Every texel shaded with intent (light from above, shaded undersides, edge highlights, fur
  strands, scales, scars). Eyes are painted flat on the face, never a separate eye block sticking out, unless this
  file says otherwise. Item icons are 32 x 32 in Mojang's item style (section 10) and block sprites 16 x 16: clean silhouette, **never a black outline** (outline pixels
  are a darker shade of the item's own colour), top-left light, no blur, no anti-aliasing, no noise soup.
* Efficiency is a user requirement: nothing scans big areas each tick; heavy logic only near players; cache.
* Registries: add what you need in the registry class of your area. If you touch a shared file
  (`winterworks.mixins.json`, tags, `tools/gen_data.py` areas, lang), add your lines without disturbing others'.
* Removals clean up everything: registry entries, items, spawn eggs, spawns, loot, recipes, advancements, lang, sounds,
  models, textures, tests, docs, and the creative tabs. Old worlds must still load (unknown entities are dropped by
  vanilla; unknown blocks/items become air; never crash).

## 1. Soul glint, books and the 2D icon pack (owner: ICONS)

1. **Soul glint as pixel art.** Rework `textures/misc/soul_glint_item.png` and `soul_glint_entity.png` and
   `client/hex/SoulGlint.java`: crisp pixel-art souls (hard 1-texel edges, 3-4 teal tones of soul fire, 2-px dark eyes,
   a pixel tail), no blur and no soft glow. Scale so one glint texel is one item pixel on a 16-px item (nearest
   filtering; check the item atlas size at runtime rather than assuming). Keep exactly 3 souls per item, rising and
   swaying; tileable; additive.
2. **Books** (cursed_book, cursed_book_sin, hexed_book_lesser, hexed_book_sin, hexed_book_hidden). The last version
   "looks bad". Match the proportions and silhouette of vanilla's book / enchanted book exactly (study them side by
   side at 1x and 8x, in the scratchpad only), redrawn with our own pixels: cover colour and one small clean emblem per
   kind; nothing else differs. Subtle animation only on the emblem.
3. **(Withdrawn: the user did not want vanilla icons remade; the pack was removed.)** ~~The Winterworks icon pack.~~ Restyled 2D pixel-art icons for vanilla things, as a built-in resource pack that is
   ON by default and can be switched off in the Resource Packs screen
   (`ResourceManagerHelper.registerBuiltinResourcePack(..., ResourcePackActivationType.DEFAULT_ENABLED)`, folder
   `resourcepacks/winterworks_icons`). Our own drawings, 16 x 16, overriding vanilla texture paths. At least:
   * every book: book, writable_book, written_book, enchanted_book, knowledge_book;
   * every boat and chest boat, the bamboo raft and chest raft;
   * every sapling, propagule and the azaleas;
   * every flower (small flowers, tall flowers' item icons, wither rose, torchflower, pitcher plant, spore blossom);
   * then as many more everyday icons as time allows, in this order: food, tools, weapons and armour, potions and
     bottles, buckets, music discs, dyes, ores and ingots, mob drops.
   Where a texture is both an item icon and a block in the world (saplings, flowers), the world look changes too:
   that is fine, keep it vanilla-readable.
4. **Our icons (round 3; what the user meant by 3).** The user's final rules: "higher res, more detailed, and don't copy
   Minecraft 1:1"; recolour vanilla only for true variants ("just boats"); "some items can use 3D models, like most
   blocks and cores"; "NO black outline"; creature drops "based a lot more on the real models and animals". So:
   * **32 x 32 original icons** for every 2D Winterworks item (36 of them, `examples/src/winterworks_icons32.py`): lowpix
     sprite specs (shapes, hue-shifted material ramps, form-following strokes, the outline in a darker shade of the local
     colour) with hand pixels for details, and a rim pass that keeps every outline above ~22 % value. Creature drops come
     from our own mobs' models and colours: the anglerfish (its maroon head, gape of needle teeth, single pale eye and
     cyan lure), the lionfish
     (red and cream bars, banded spines, gold eye), the Enderfly's lavender wing, the Elder Guardian's amber eye, the
     Icebreaker's pale spiral horn, the Frost Mauler's ivory fang. The fur and turtle shell armour are our own designs
     (thick white fur with bone toggles and leather straps; green scute plating), not vanilla armour recoloured.
     docs/screenshots/icons32_sample.png is the approved sample.
   * **Recoloured variants only for the Amberwood wood set** (vanilla's oak set in another wood): the boat, chest boat,
     sign, hanging sign and door icons and the door and trapdoor block textures, recoloured by vanilla's own
     `paletted_permutations` atlas source as the atlas is built (a palette key of vanilla colour values and our palette
     in `textures/palette/icons/`), so no Mojang pixel ships. The cracked dragon eggs are vanilla's 3D egg with our calm
     violet cracks stacked on its texture (`winterworks:overlay`, client.icons.OverlaySource).
   * **3D**: block items show their block's own model in slots with vanilla's block display (the Harvester Egg, Tube
     Worms and the Nautilus Horn moved from flat to 3D; the hex blocks, Hex Core, skulls and snow globe were 3D already).
     Plants (the Amberwood Bloom's block, End grasses and dry bush, the End Bloom) keep their own art.
   * **No black outlines** anywhere (tests/test_winterworks_icons.py checks every icon, animation frame and spawn egg);
     dark spawn egg colours are lifted so vanilla's tinted rim stays a colour. **No sawtooth** rows of teeth or spines.
   * **The book emblems lie on the cover** (the 32 px animated cursed and hexed books): each emblem is laid onto the
     slanted cover like a decal (`decal` in winterworks_hex_art.py), every frame alike; their outlines are a dark tone of
     the cover.
   * Not ours: the elixirs (their owner restores their first design), weapon icons, the javelin, spearhead and Gilded
     Binding. `tools/data_icons.py` writes our atlas entries and item models last in gen_data.py, keeping every other
     area's atlas sources; the older art scripts still draw their old icons for their previews but no longer write them.
     In game: `-Dwinterworks.modiconshots=true` (client.icons.ModIconShots) -> docs/screenshots/mod_icons_*.png.

## 2. 3D weapons (owner: WEAPONS)

Every Winterworks weapon is drawn as a 3D model in hand (first and third person, item frames, dropped), with a
16 x 16 pixel-art icon in the GUI (the vanilla trident and spyglass approach). Inventory them (grep for weapon-like
items: daggers, spear, launcher, wand, any sword/axe/bow-likes, the ocean darts' launcher if any) and give each one that
is still flat a lowpix model (density 2 or 4, rich detail) and its renderer, plus first-person animations where the
item is used (swing, charge, fire). Keep the existing 3D ones; fix any that look worse than the rest.

## 3. The End (owners: END-BOSS for 3.1-3.2, END-GEAR for 3.3-3.4)

1. **Remove the Endling** completely (see §0 removals). Anything that depended on it (Enderfly targets, structures,
   tests, Dragonling hunting lists, docs) moves on without it.
2. **The Monolith boss, remade.** A huge obsidian monolith: a tall square pole of stacked block masses (about 5 wide x
   5 deep x 16 tall), with **full collision** (players and mobs can't walk through it, can stand on its ledges; use
   the shulker/boat style `canBeCollidedWith` plus a proper multi-part hitbox), and **four eyes, one on each side**,
   each a big glowing violet eye set into the stone (flat-painted iris and pupil, not a separate ball). **Four giant
   hands** burst out of the ground around it (separate parts or entities that rise, slam, sweep and grab, then sink),
   with cracks and debris where they emerge. Its attacks use whichever eyes face you (petrifying stare from each side,
   so circling it is a strategy). Remake model, animation, AI, boss bar, death, drops (Monolith Eye x4 now), tower
   arena fit, tests and screenshots. No legs: "the 3-legged one looks dumb".
3. **The End Glider, remade as an asteroid glider.**
   * Look: wings of floating asteroid and meteorite fragments held together by glowing violet energy membranes; a
     rocky handle bar. It leaves an **asteroid trail** in flight (small tumbling rock-chunk particles, violet sparks,
     ember streaks at high speed).
   * **Charge instead of durability.** The item bar is a **glowing purple charge bar** (pulsing colour). Flight
     drains charge. At 0 it can't glide. (Round 4: the charge is now End Power, shared by all End gear, and at 0 the
     glider is Depleted until repaired with Enderfly Wings: END_UPDATE.md section 19.)
   * **Recharge** is slow by design: it only recharges **in the End**, while in your inventory, from empty to full in
     about 30 real minutes. **Eating an End Bulb** anywhere restores 25% to every glider in your inventory. No repair
     with phantom membrane.
   * **The wings fade** as charge drops: the membranes get dimmer and more transparent, the fragments drift apart,
     and below 15% they flicker.
   * **Overheating.** Heat builds while you fly fast (above 0.45 blocks/tick alone, above 1.0 with an Elytra; faster
     builds more) and cools when slower or landed. A heat gauge shows near the hotbar while it's warm; the wings glow
     red-hot as heat rises. At 100% it **overheats**: you are set on fire (4 s), the glider cuts out, and it can't be
     used until it cools to 40%.
   * The momentum physics from 0.4.1 stay (dive for speed, pull up to climb, stall, wing beats on an Elytra).
4. **End Bulb, End Pollen and the Stew of Eclipse.**
   * Redraw the End Bulb (item) and the End Bloom (block, all stages) as a weird alien root bloom: a tangle of pale
     roots and tendrils around a bulbous violet bloom, dusted with glowing pollen.
   * New item **End Pollen**: shearing an open End Bloom also drops 1-2; it can't be eaten.
   * New item **Stew of Eclipse**: crafted from End Pollen + chorus fruit + a bowl (shapeless). Eating it **during an
     End Eclipse** grants a big boss-fight buff for 3 minutes: Strength II, Resistance II, Regeneration II, Speed II,
     Jump Boost II, Absorption IV, Fire Resistance. Outside an eclipse it is just a weak stew (6 hunger, Regeneration I
     for 5 s). The bowl comes back. The tooltip hints at the eclipse.

## 4. Rails and trains (owner: RAILS)

* **Remove the Coaster Loop** (360° rail) and its payloads, models, recipes, tests and docs.
* **Rails are far cheaper**: every Winterworks rail recipe yields 4x its current output; train parts (locomotive,
  wagons, couplings) cost about half. Vanilla rail recipes are untouched.
* **The Locomotive Engineer villager profession.** Job site: a plain `minecraft:rail` (a villager that claims a placed
  rail takes the job). Its own clothing overlay (our art: engineer cap, goggles, soot, red scarf) for every biome type
  and level badges. Trades over 5 levels: rails, powered/detector/activator rails, minecarts, our rails (booster,
  switch, coaster), train parts, coal and charcoal, furnace minecarts, and at master level a locomotive. Work sound.
* **Minecarts get a cool design and animation**: a new 3D model for every vanilla minecart (minecart, chest, furnace,
  hopper, TNT, command block, spawner): riveted plates, spoked wheels that spin with speed, a gentle bounce and
  sway on rails and a lean through curves, sparks under hard braking. The cargo (chest, furnace etc.) sits in it
  properly.

## 5. The Cold Zone (owner: MAULER)

* **Frost Mauler remodel**: far more detailed fur (layered strands, frost-tipped, matted), beastly and dangerous:
  bigger shoulders, heavier jaw, scars, icicles growing from its back, glowing eyes painted flat. Density 2. Keep the
  fight's clips (or improve them) and every locator the boss code uses.
* **A much bigger den** (the frozen tomb): at least 3x the floor area, with an ice cavern antechamber, collapsed
  pillars, a frozen waterfall, bones, and the boss chamber. A **den chest**: opening it makes the ice start to crack
  (sounds, crack particles, cracks spreading across the ceiling blocks for ~2 s), then icicles break off and fall
  around the player (telegraphed by dripping, as in the boss fight).
* **Ancient Ice** gets a far better texture (deep blue-cyan with trapped bubbles and frozen streaks, tiling evenly).
  Breaking Ancient Ice makes icicles fall from the ceiling above and around it.
* **Taming**: the Mauler stays hostile. A new item, the **Frost Crystal** (a rare find in the den chest, and dropped by
  Ice Cave crystal clusters if any), tames it: use it on a Mauler that is below 25% health or stunned. A tamed Mauler
  follows, sits (sneak-use), fights for its owner, regenerates slowly, and keeps its roars and icicle rain against
  the owner's enemies (never hurting the owner).

## 6. The Harvester, redesigned (owner: HARVESTER)

A completely new design: a **two-legged dinosaur with a chicken-like posture, like a therizinosaurus**: a deep body
carried on two strong legs, a long neck, a small head whose **face is shaped like a harvester** (a broad scoop-like
beak with comb-like ridges), and **long arms ending in huge plow and harvester blades** (curved sickle claws arranged
like a harvester's reel). Colours **blue and purple**, with **super detailed fur and feathers** (layered plumage, a
crest, banded tail feathers), a Monster Hunter monster's presence. Density 2.
Keep every gameplay feature (eggs and hatching, taming, riding with a saddle seat on the back, chest, harvesting,
herding) but re-rig and re-animate for two legs: walk and run with a bird-like gait, the arms rake crops in a reel-like
motion when harvesting, idle preening, a threat display with the arms spread. Update the egg item too.

## 7. Tides & Treasures, round 2 (owners: OCEAN-ART, OCEAN, WHALE)

1. **Remove our nautilus** (vanilla has one): entity, items, spawns, model, tests, docs.
2. **Eyes**: on every sea creature, eyes are painted flat on the head, never a box sticking out; several (turtle,
   lionfish, anglerfish male) get vanilla-like eyes.
3. **Elder Guardian**: a Monster Hunter-style ancient sea beast: massive, armoured plates and spikes, old scars and
   barnacled wounds, a fin crest, and **one giant fantasy eye** (stylised, glowing, painted iris rings and a slit
   pupil; not a realistic eyeball). Density 2. Keep the boss code's locators (`mouth`, `laser`) meaningful.
4. **Turtles**: fully remade, fatter and very detailed (a domed shell built from rotated plates, a beaked head,
   wrinkled skin, flipper scales); the baby to match. **Turtles hide in their shells a lot**: when hurt or when a
   hostile mob or a player sprinting at them comes near, they pull in head and flippers for 3-6 s and take 80% less
   damage while hidden, so they are hard to kill. New `hide` clip.
5. **Turtle Shell armour**: remodelled and very detailed. **The retreat ability is removed** (the swim speed bonus
   stays).
6. **Anglerfish**: the male must be clearly visible and its own design: a small, pale, big-eyed fish that swims in
   small groups and latches onto females (riding them). Both sexes keep their behaviours.
7. **The Whale**: a little more fantasy, but more whale-like: still built from big blocks, textured with real whale
   features (blowhole, throat grooves, a long jaw with teeth, flukes, flippers, barnacle patches, scars). **Colour
   variants** (slate grey, deep blue, dusk brown, rare white) and a **baby (calf)** that follows its mother. Keep the
   flat 9 x 21 deck at y = 96 px on the adult and the `deck`, `spout` and `mouth` locators.
8. **Ambergris**: a rare drop (whales occasionally leave a floating lump; killed whales drop 1). Brewed (awkward potion
   + ambergris) into the **Potion of Calm Seas** (normal, splash, lingering, longer and stronger forms): while it
   lasts, whales won't attack you and an angry whale hit by the splash calms down at once.
9. **Ocean monuments must look different from vanilla from the outside too**: the user saw no change. Rework the
   exterior: broken and coral-crusted towers, kelp-draped arches, glowing sea-lantern windows, collapsed wings, a
   sunken outer courtyard, and keep the reworked interior. Verify natural monuments in a fresh world.
10. **The whale's gameplay** (section 8 of OCEAN_UPDATE.md: deck, belly, barnacles, irritation, feeding, lure and song
   taming, Nautilus Horn, cannons) is still to be built (the first attempt was lost). The WHALE owner builds it on the
   new model, with variants, the calf and Calm Seas.

## 8. Round 3 corrections (the user's verdicts)

* No black outlines on any icon or sprite, anywhere.
* No sawtooth, zigzag or row-of-triangles ("teeth saw") patterns or serrated trims on any model, texture or effect.
* Bosses read as majestic, not creepy: stylised gem-like eyes, no fleshy or veiny details.
* The vanilla icon pack is withdrawn. (Superseded by section 9, which section 10 supersedes in turn: 32 x 32 in Mojang's item style.) ~~**Mod item icons are 32 x 32, detailed, original designs**~~ with a crisp
  Minecraft pixel-art feel (never 1:1 copies of vanilla icons). Only true wood-set variants (boat, chest boat, sign,
  hanging sign, door, trapdoor) are vanilla recolours. Blocks and block-like items (cores, skulls, eggs) show their 3D
  models in the inventory.
* The ocean creatures use the old detailed high-res designs, and the whale is a natural-looking whale with a calf.
  (Round 4: the Elder Guardian looks exactly like vanilla's again and only its fight changed, much harder: see
  OCEAN_UPDATE.md section 6. This replaces 7.3 and "the old model made cooler".)
* The Obsidian Shield and the Obolisk go back to their old high-resolution models.
* The Netherite Spear duplicated a vanilla item: it becomes the **Withered Javelin** (the user's later design, which
  replaces the "Withered Glaive"): see FIXES_0_4.md "The Withered Javelin".
* The Monolith keeps its pillar concept, but with the old model's detail and a strong aura.
* **Turtles** (later verdict: "Keep the turtle vanilla, and make the armour look like the vanilla turtle"): turtles are
  drawn by vanilla's renderer, model and texture again (this replaces 7.4's new models; the hiding, clutches, basking,
  surfacing and shard drops stay; hidden, vanilla's head and flippers tuck in). The Turtle Shell diving set keeps its
  construction, made of textured turtle ("a lot more like a turtle, a lot more textured"): real scutes (seams, raised
  bevels, growth rings, worn chips) in the vanilla turtle's greens, a cream plastron, olive and green skin scales,
  prismarine only as small teal accents, no brass; its four icons are 32 x 32 originals in that look (section 10). See OCEAN_UPDATE.md sections 4 and 5.

## 9. Round 4: every icon 16 x 16 in exact vanilla style; weapons 3D in slots (owner: ICONS)

(The 16 x 16 icons were rejected and are replaced by section 10's 32 x 32 icons. Everything else here stands: the 3D weapons and elixirs in slots, the Elder Guardian Eye, the books' animation.)

The user's final direction (it overrides the 32 x 32 rule of sections 1.4 and 8): "Remake ALL icons in exact Minecraft
style. Weapons etc. use 3D models. No slop, no lazy."

* **Every flat item icon is 16 x 16, exactly vanilla's size and style**, drawn pixel by pixel as grid strings in
  `examples/src/winterworks_icons16.py` (no procedural noise). Each was drawn after studying the 3-5 most similar vanilla
  icons side by side (scratchpad only; no Mojang pixel is copied or shipped): the same silhouette scale in the frame,
  4-7 tones a material, light from the top left, a 1 px outline in a darker shade of the colour it borders (never black:
  every silhouette pixel keeps a luma of at least 44), vanilla's sparse dithering. The cursed and hexed books are 16 x 16
  too, on vanilla's book build, their one emblem glowing up and down (8 frames). The Amberwood wood set stays vanilla's
  oak recoloured; block items keep their block models; plants (the End Bloom, End grasses) keep their own art.
* **Weapons and the like show their 3D models in slots too**: the Fang Dagger, Withered Javelin, Monolith Wand, Lionfish
  Dart, Obsidian Shield, Monolith Bulwark, Snowball Launcher and the four elixirs (the End Glider, hex blocks, carts,
  skulls and the Eye of the Ocean already were). `client.weapons.WeaponIcons#gui` measures the renderer's own layout once
  (its vertices, through a bounds-only vertex consumer) in a three-quarter view (blades and the javelin turned like a
  presented sword, shields at vanilla's shield angle, the launcher side on, flasks from above) and scales and centres it
  so it fills the slot; the item models are lit from the side (`gui_light: side`). The flat 16 x 16 textures of these
  items are only their particles and the fallback while a model is missing. The javelin's Soul Heat shows on its model,
  so the heat icons are gone.
* **The Elder Guardian Eye** is vanilla's elder guardian eye: a cube-ish pale cream-grey eye with ridges, an orange-red
  iris band and a dark rectangular pupil in a fragment of its pale prismarine body. The **Eye of the Ocean** holds the
  same eye (its texture and glow repainted: examples/src/eye_of_the_ocean.py, exported with `--texture-only`).
* The Gucker Dust request was dropped (the Gucker and its drops are being removed in another change); the Pearl items
  and oysters are their owners'. Those textures are left as they are.
* Tests and screenshots: see section 10.

## 10. Round 5: 32 x 32 icons in Mojang's item style (owner: ICONS)

The user on the 16 x 16 icons: "items still look very weird, a little higher res and Mojang style; this feels like a
3-year-old drew it." Every 2D item icon is redrawn at **32 x 32**, with the craft of Mojang's item artists (vanilla 1.21
was studied for technique only; no vanilla pixel is copied or shipped).

* **How they are drawn**: `examples/src/winterworks_icons32.py`, on the small painter in `examples/src/icon32_kit.py`.
  Each icon is built the way an item artist works: a bold silhouette angled like vanilla's tools and food, flat parts,
  then light. Every material has its own ramp of 4-5 tones plus an outline and a highlight, hue-shifted in OKLCH (cooler,
  more violet shadows; warmer, yellower highlights). Each part is shaded as a form (dome, slab, tube, flat face or cut
  facets) from one top-left light, so there is no pillow shading; see-through materials (amber, ice, sea glass, liquids)
  gather the light on the far side. The 1 px outline is the darkest shade of the part's own ramp, never black (no
  silhouette pixel has a luma under 48), and it breaks to a lighter tone on edges facing the light; a part over another
  gets an inner outline. Metal, gems and glass get crisp specular pixels. Texture is drawn as deliberate marks (fur
  locks, scute seams, rings, ridges, rays), never noise, random dithering or single-pixel speckle, and the recipes use
  no randomness. A last pass merges lone shading pixels into their neighbours.
* **Which icons**: all 67 flat item textures (foods and meats, fur and turtle armour, Soul Bull armour, shells, sea glass,
  books, mob drops and the End's items, plus the particle and fallback textures of the 3D weapons and elixirs). The books
  keep their 8-frame emblem glow. Not redrawn: the Nautilus Horn, the whale lure, angler light and spotlight (other
  areas'), block items, and the Amberwood wood set (vanilla's oak recoloured).
* **Kept from section 9**: weapons, shields, the launcher, the glider and the elixirs draw their 3D models in slots; the
  Elder Guardian Eye.
* Tests: tests/test_winterworks_icons.py (`Icons32Test`: every item texture 32 px wide outside the list above, the
  recipes match the committed textures and .mcmeta, hard alpha, at most 36 colours, no black or near-black outline, no
  single-pixel speckle, no randomness). Screenshots: docs/screenshots/icons32_*.png (`-Dwinterworks.modiconshots=true`,
  client.icons.ModIconShots; ours beside vanilla's at GUI scale 2, where a 32 x 32 icon is drawn pixel for pixel).
