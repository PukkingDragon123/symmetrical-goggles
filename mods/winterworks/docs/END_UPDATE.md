# Winterworks: The Living End (design contract)

The End becomes a living alien ecosystem. Same rules as COLD_UPDATE.md / HEXES_UPDATE.md: ids, bone and clip names
here are exact, every registration already exists in `registry/End*.java`, and no feature beyond this file.

**Eyes.** On the entity and 3D-item models eyes are flat pixels painted on the face, the vanilla way: a small eye
(1 x 1 to 2 x 2 px; the teen Dragonling's 3 x 2) under a darker lid or brow line, glowing enderman violet on the End's
creatures and gear (the Gucker's glow yellow), no 3D eyeballs, big round irises or catch-lights. Eye motifs on 2D
textures (the Monolith Eye item, chiseled obsidian) stay round; the Monolith's four eyes are the exception: 3D gem orbs
that turn in their sockets (round 3, section 11). Exception (round 3, the user's call): the Obolisk and the Obsidian
Shield are back to their high-resolution designs (density 2 and 4) with one big round glowing eye each (section 9).

**Resolution.** Entity and 3D-item models (the lowpix specs of section 15) are vanilla resolution: `density: 1` (one
texel per Minecraft pixel), chunky boxes sized so every face has room for its texture, cards only for wings and
membranes, and every texel shaded like a vanilla mob (a lit top, a shaded underside, light and dark lips on the
edges, a soft grain of a few close tones, simple markings); obsidian is painted like the obsidian and crying obsidian
blocks (the Monolith and its hands are the exception since round 3: `density: 2`, glassy painted obsidian, section
11). Block textures and item icons are **16 x 16 in vanilla style** (a few tones per material, soft even noise,
1-pixel item outlines in a darker shade of the item's own colour; `examples/src/winterworks_end_pixels.py`); the Chorus
Cocoon is a cocoa-like block model over one 16 x 16 texture (not a lowpix export); particles 16 x 16; the eclipse sky
textures 256 x 256.

Java packages and owners (one agent each; other agents only call the public API named here):
* `end/` **world**: biomes, terrain features, structures, the new blocks' behaviour, End City loot.
* `endmob/` **mobs**: Enderfly, Gucker, Obolisk, Chorus Cocoon, End Bloom, End Bulb, `end_glow`, Recall potion.
* `endgear/` **gear**: End Glider, Obsidian Shield, Monolith Wand, petrification (`end/Petrify` API), Dragon Egg cracking, Dragonling.
* `endboss/` **bosses**: the eclipse (`end/Eclipse` API, sky, lighting), the Ender Dragon rework, the Monolith.

## 1. Biomes and terrain
Two new End biomes, added with Fabric's `TheEndBiomes` as highlands (their midlands and barrens are themselves):
`chorus_meadows` (weight 8) and `dead_end` (weight 6). Both keep the End's sky and void.
* **Chorus Meadows**: purple **End Grass** over end stone, `end_grass` and `tall_end_grass`, **End Blooms**,
  **End Moss** patches, thick **chorus trees** (`chorus_stem` trunks and branches, chorus flowers and hanging
  **Chorus Cocoons**), vanilla chorus plants (also with cocoons). Ambient: drifting violet spores.
* **The Dead End**: a grey moon-like desert: **End Sand** over end stone, rock piles, giant end-stone pillars capped with
  obsidian, jagged obsidian formations, `dry_end_bush`, **Suspicious End Sand**, and very rare **meteorites** (a
  half-buried cluster of `meteorite` round a `meteorite_core`, in a shallow crater). Ambient: fine grey dust.
* In both: **floating islands** at different heights (y 70-150, radius 4-14, their own surface and vegetation) with big
  `chorus_roots` hanging under them, small **floating rocks**, terraced **cliffs** and overhangs at island edges, and
  **alien formations** (arches, rings and twisted spires of end stone, purpur and obsidian).
* Spawns. Chorus Meadows: enderfly (monster 8, 1-3), gucker (monster 4, 1), enderman (monster 10, 1-4). Dead End: gucker (monster 6, 1-2), obolisk (monster 2, 1; spawns disguised), enderfly
  (monster 2, 1-2), enderman (monster 10, 1-4).

## 2. Blocks
| id | what |
|---|---|
| `end_grass_block` | purple grass on end stone; spreads to end stone next to it, turns back to end stone under a full block; bone meal grows `end_grass`, `tall_end_grass` and (rarely) `end_bloom` round it |
| `end_grass`, `tall_end_grass` | plants (shears to collect); `end_grass` -> 1 purple dye, `tall_end_grass` -> 2 |
| `end_moss_block`, `end_moss_carpet` | alien moss; bone meal spreads it over end stone like moss |
| `end_bloom` | an End flower; states `open` (bool), `bulb` (bool). Opens only during an eclipse. Shearing an open bloom with a bulb gives an `end_bulb` and 1-2 `end_pollen` and clears `bulb`; the bulb regrows (random tick) when no eclipse is on |
| `chorus_stem` | thick chorus-tree trunk (pillar, axis) |
| `chorus_roots` | big hanging roots under floating islands (pillar, axis) |
| `chorus_cocoon` | hangs under chorus stems and chorus plants; `age` 0-3 (random ticks). Broken before maturity: an angry Endermite jumps out at the breaker. Mature (3): hatches into an Enderfly by itself or when broken. Drops 1-2 chorus fruit; silk touch drops the cocoon |
| `chorus_fruit_block` | 9 chorus fruit <-> 1 block, decorative |
| `end_sand` | falling block (grey) |
| `suspicious_end_sand` | brushable (vanilla BrushableBlockEntity), turns into end sand; loot `winterworks:archaeology/dead_end` and `.../obsidian_ruins` |
| `dry_end_bush` | breaks instantly, drops 0-2 sticks; on end sand / end stone |
| `meteorite` | hardness 80, resistance 1200, diamond pickaxe, light 15, drops itself. Furnace fuel for 48000 ticks (240 items) |
| `meteorite_core` | the heart of a meteorite: hardness 100, diamond pickaxe, light 15, drops itself (a wand ingredient) |
| `polished_meteorite`, `meteorite_bricks` (+ `_stairs`, `_slab`, `_wall` for the bricks) | decorative, light 12, hardness 30 |
| obsidian set: `polished_obsidian`, `obsidian_bricks`, `cracked_obsidian_bricks`, `obsidian_tiles`, `cracked_obsidian_tiles`, `chiseled_obsidian`, and `_stairs` / `_slab` / `_wall` for polished, bricks (`obsidian_brick_*`) and tiles (`obsidian_tile_*`) | like the deepslate set; obsidian's hardness and blast resistance; crafting 2x2 chains obsidian -> polished -> bricks -> tiles, chiseled from 2 brick slabs, cracked by smelting, all in the stonecutter |

## 3. Structures (loot tables `winterworks:chests/<id>`)
* `obsidian_ruins` (Dead End; spacing 28, separation 10): broken obsidian-brick shrines and arches half buried in end
  sand, crying obsidian, a chest, suspicious end sand, 1-2 disguised Obolisks nearby.
* `end_shrine` (Chorus Meadows; spacing 32, separation 12): an end-stone-brick and purpur ring temple overgrown with
  end moss and blooms, a chest on an altar, guarded by 2-3 disguised Obolisks.
* `monolith_tower` (Dead End; spacing 48, separation 20): a 60+ block obsidian-brick tower, spiral stairs inside,
  floors with chests and disguised Obolisks, and on top an open arena (radius 12) with obsidian pillars for cover, where
  the Monolith stands at the centre on solid floor (the stair comes up beside its footing). A treasure chest (`chests/monolith_tower_treasure`) under the arena.
* The `void_rod` (the wand's rod) is found in `obsidian_ruins` (25%), `monolith_tower` (50%) and End City (5%) chests.
  End City chests also gain obsidian shards and meteorites.

## 4. Enderflies (`enderfly`)
Moth-like evolutions of Endermites, 0.7 x 0.6, flying, 10 health. Born from mature Chorus Cocoons; also spawn.
* They teleport about at random, dodge projectiles (75%: teleport away, no damage), and **dive** into players: on
  contact the player is teleported up to 12 blocks (chorus-fruit style, safe ground) and takes 1 damage, then the
  Enderfly flutters off (10 s cooldown).
* During an eclipse they swarm round open End Blooms (24 blocks). They secretly prefer players with `end_glow` (32
  blocks).
* Drop `enderfly_wing` 25% (+5% per Looting level). Awkward potion + wing -> **Potion of Recall** (`recall`,
  instant): teleports you to your spawn point (bed/anchor, else world spawn; across dimensions).
* Bones: `body`, `thorax`, `abdomen`, `head`, `antenna_l`, `antenna_r`, `wing_fl`, `wing_fr`, `wing_bl`, `wing_br`,
  `legs`. Clips: `fly` (loop), `hover` (loop), `dive` (0.6 s), `teleport` (0.3 s). Glow: eyes and wing eye-spots.

## 5. The eclipse (`end/Eclipse`)
* End only. At the start of every 24000-tick day there is a 1-in-8 chance of an eclipse lasting 6000 ticks, with
  600-tick fades. The Ender Dragon's second phase starts one (see 10). `/winterworks eclipse start [seconds]|stop`.
* A massive moon rises in the End sky: a dark disc with a blazing violet-gold corona, the sky shading from deep violet
  to magenta, the End lit brighter with a violet-gold tint and matching fog. A soft ambient chime.
* End Blooms open; Enderflies swarm them. End gear in a player's inventory recharges fast (full in 2 minutes; section 19).
* API: `Eclipse.isActive(Level)`, `Eclipse.fraction(Level)` (0..1 with fades; client and server),
  `Eclipse.start(ServerLevel, int ticks)`, `Eclipse.stop(ServerLevel)`.

## 6. End Bulbs and `end_glow`
`end_bulb`: food (2 hunger, always edible). Eating it gives `end_glow` for 8 minutes: you **shine like a held torch**
(real block light 14 from an invisible, replaceable `glow_light` block that follows your head, in air or water, and
removes itself within half a second once nobody glowing is beside it), are drawn at full brightness, and violet motes
and sparks drift round you. Its tooltip mentions the glow, and that it tops up End Gliders (eating one anywhere adds a
quarter of a full charge to every glider in your inventory, section 12); secretly, Enderflies are drawn to you.

**End Pollen** (`end_pollen`, round 2): glowing gold pollen shorn from an open End Bloom along with its bulb (1-2);
not food. Open blooms shed it as drifting particles (`end_pollen`). **Stew of Eclipse** (`stew_of_eclipse`, shapeless:
end_pollen + chorus_fruit + bowl; stacks to 1; always edible, the bowl comes back): eaten **during an End Eclipse** it
grants a boss-fight feast for 3 minutes: Strength II, Resistance II, Regeneration II, Speed II, Jump Boost II,
Absorption IV and Fire Resistance. Outside an eclipse it is just a weak stew: 6 hunger and Regeneration I for 5 s.
Its tooltip hints that its power wakes only beneath an eclipse.

## 7. Guckers (`gucker`)
Big salamander-like predators, 1.6 x 0.9, 40 health, with breathing holes along the back.
* Idle, they **burrow** into end stone, end sand or end grass: only the back shows, the holes puffing dust. Prey within
  7 blocks (Endermen, players) makes them burst out and lunge (bite 8).
* At 6-14 blocks they **inflate** (1.2 s) and **spit** a ball of blinding dust (`gucker_spit`): a dust cloud that
  gives Blindness 4 s.
* Drop `gucker_meat` 1-3 (cooked if burning; cook it to `cooked_gucker_meat`: 3 / 8 hunger) and `gucker_gland` 0-1
  (+Looting).
* Bones: `body`, `head`, `jaw`, `throat` (the sac, scaled when inflating), `vents` (the breathing holes), `tail_0`,
  `tail_1`, `tail_2`, `leg_fl`, `leg_fr`, `leg_bl`, `leg_br`. Clips: `idle`, `walk`, `run`, `burrowed` (loop),
  `emerge` (0.8 s), `bite` (0.5 s), `inflate` (1.2 s), `spit` (0.5 s). Glow: eyes, a faint glow in the vents.

## 8. (removed: the Endling)
The Endling is gone (ROUND_2.md section 3.1). Old worlds drop saved Endlings and their eggs.

## 9. Obolisks (`obolisk`) and the Obsidian Shield
Giant one-eyed obsidian monoliths on four thick clawed legs, 1.8 x 3.6 (eye height 2.25), 100 health, armour 15: the
high-resolution design (density 2) made into a boss of a mob (round 3): glassy faceted plates, massive sloping shoulders
and a jagged crown bristling with crystals that burn violet at the core, a ridge of crystal spines, a frowning brow over
one big round eye (a glowing violet gem, not flesh), crying-obsidian veins, specks and tears glowing through every face.
It breathes, glares, treads heavily, and rears high before it slams.
* They **disguise** themselves as obsidian rock (legs folded out, shoulders slumped, eye shut, motionless) and **rise**
  (2 s) when a survival player comes within 6 blocks or they are hit. After 30 s without a target they settle back down.
* **Slam**: rears up and slams (range 3.5): 14 damage, heavy knockback, and breaks blocks in radius 2 round the impact
  (hardness < 50, not in `winterworks:obolisk_unbreakable`; obeys mobGriefing).
* Only pickaxes hurt them properly: a melee hit with a pickaxe does full damage, everything else 15%.
* Drop `obsidian_shard` 2-4 (+Looting).
* API: `Obolisk.spawnDisguised(ServerLevel, BlockPos)`, `Obolisk.spawnAwake(ServerLevel, BlockPos, LivingEntity target)`.
* Bones: `body`, `eye`, `eyelid`, `leg_fl`, `leg_fr`, `leg_bl`, `leg_br`; also `core`, `pupil` (the iris card), `lids`,
  `brow_l/r`, `shoulder_l/r`, `crown` (spires `crown_4`, `crown_5`), `shard_*`, `spine_*`, `foot_*`. Clips: `disguised`
  (loop), `rise` (2.0 s), `idle`, `walk`, `slam` (1.2 s, the impact at 0.68 s), `settle` (1.5 s). Glow: the iris and
  every crying-obsidian texel.
* **Obsidian Shield** (`obsidian_shield`; 6 shards + 1 iron ingot, shield shape, or `SPS` / `SPS` / ` S ` with
  S obsidian_shard and P `monolith_plate` (section 18); End Power, not durability: section 19): a shield that
  reflects 50% of blocked damage back at the attacker, and when you start blocking while sneaking, releases a knockback
  shockwave (radius 4.5, 3.4 damage, no block damage; 5 s cooldown). The high-resolution 3D model (density 4, vanilla
  shield size and layout: fitted obsidian plates with glowing seams in a riveted iron rim, a round gold-ringed boss with
  the Obolisk's eye) in the hands, on the ground and in frames; a 32 x 32 icon in slots. Bones: `shield`, `handle`,
  `eye`, `crest`.

## 10. The Ender Dragon, harder
* **Dives**: every 10-16 s it dives at a player (a faster charge).
* **Grab and throw**: a dive that reaches a player grabs them (8 damage), carries them in its jaws for 2.5 s (hitting
  the head frees you), then hurls them away from the island.
* **Second phase at half health** (once):
  * it starts an eclipse that lasts until it dies;
  * it grows a second pair of wings;
  * it fires **blinding light beams** (`dragon_light_beam`): a 1.5 s warning line, then a 1 s beam, 10 damage every
    half second and Blindness 6 s;
  * it **regenerates End Crystals** (one every 40 s, up to 4);
  * the **obsidian towers grow** 10 blocks taller over 10 s, carrying their crystals up;
  * it **summons Obolisks** (2 at once, then 1 every 60 s, at most 4 alive).

## 11. The Monolith (`monolith`) and the Monolith Wand
A living pillar of obsidian on top of the Monolith Tower (remade in Round 2, ROUND_2.md section 3.2): about 5 x 5 blocks
and 16 tall, a stack of great block masses, each set off the one below so their edges make ledges. It stands on the
arena floor, never moves and never turns. 600 health, armour 20, immune to knockback and fire, a purple boss bar.
No legs, no floating body: it is the pillar.
* **Solid.** Every mass is a solid box (`endboss.MonolithPart`, the boat/shulker way plus the Ender Dragon's multi-part
  trick: `mixin.endboss.MonolithPartsMixin` adds them to `Level.getEntities`): players and mobs collide with it, stand on
  its ledges and hit it anywhere. Masses (blocks, from its feet at the block centre): footing x/z +-2.5, y 0-2; a fallen
  step x 2.5..3.625, z 0.75..2, y 0-1 (the first step up); lower x -2.25..1.75, z -1.75..2.25, y 2-6.5; middle
  x -1.75..2.25, z -2.25..1.75, y 6.5-9.5; the eye stone x/z +-2.5, y 9.5-13.5; the cap x/z +-1.75, y 13.5-15.5. Its
  entity box (7.5 x 17.5) holds them all but neither collides nor is picked. Dead, it stops being solid.
* **Four eyes, one per side** of the eye stone (centre 11.5 up): `eye_0` south, `eye_1` east, `eye_2` north, `eye_3`
  west. Each is a glowing gem orb (round 3) in a carved, gilded socket that turns to follow its prey (see its look).
  An eye sees you when you are in front of its face, within 53 degrees of straight out (seen from above), not right
  under it hugging the stone, within 32 blocks and in sight.
* **Stare**: an open eye that sees you locks on: Slowness builds (a step a second) and 4 s of unbroken stare from that
  eye (3 s below 33%) petrifies you for 3 s (vulnerable), then a hand comes for the statue. If that eye loses you for
  0.4 s (cover, or you circle round the corner) the stare breaks; after a stare the eye shuts to rest for 5 s, so
  circling to a resting eye's side buys time. One stare at a time.
* **The hands** (`monolith_hand`, entities, not saved; at most 1 / 2 / 4 at once by phase) burst out of the floor with
  cracks and debris, do one move and sink back:
  * **slam**: the floor cracks for 1 s, the hand rises 6 blocks from you (preferably between you and the pole), rears
    back while it turns to follow you, then topples forward and claps flat: 14 damage and knockback over the strip
    3.4-8.7 blocks out (a violet strip shows where);
  * **sweep**: it rises at the pole's foot, falls flat outward (8 damage under it) and sweeps round the pole like a
    clock hand through where you are, a knee-high bar (0.85) from the pole to the arena's edge: 10 damage and flung
    along. Jump it, or be on a pillar or a ledge;
  * **grab** (from 66%): a ring of cracks (radius 1.7) under your feet for 1.2 s: step out. Still on it, you are caught,
    lifted 5.5 blocks in the fist, crushed (2 every half second for 2 s) and hurled away from the pole. Three hits on
    the hand make it let go;
  * **quake** (below 33%, when no hand is up): four hands rise on its four sides, topple outward together, and a
    shockwave ring runs out over the floor from the pole (10 damage; jump it; anyone a block up is safe).
* **The shrug**: stand on its ledges for 5 s (3.5 s from 66%, 2.5 s below 33%) and it shudders (0.8 s), then throws
  everyone off (4 damage, flung outward). The hands don't reach you up there.
* **Weak spots**: a hit on an open eye (an arrow, or a blade aimed at it) does double damage and makes that eye flinch
  shut for 3 s (ending its stare). Other projectiles do half.
* **Summons** 2 Obolisks at 66% and 33% and every 45 s below 66% (at most 4 summons alive); in its second phase a
  Monolith Brute (section 18) comes in place of one of them (one Brute at a time).
* **Its serpents attack** (round 4). The four crown cobras and the great serpent (below) each sit at a fixed place
  (`Monolith.SNAKE_ROOT` / `SNAKE_HEAD`, from the model's bones: examples/src/monolith.py `LOCATORS`). Every attack is
  telegraphed: the attacker's hood flares and it rears (clip `rear_k`), a hiss, violet motes and crying-obsidian drops
  at its jaws. One serpent attack at a time, on its own timer (held by `holdActions`):
  * **Cobra Strike**: when its prey is on or near the pillar (its ledges, more than 2.5 blocks up within 12 of it, or
    within 5.5 of its axis at its foot) and within 16 blocks of a serpent's root, the nearest serpent that reaches strikes
    (from the second phase the great serpent's head can lead it). 1.1 s of warning (it follows you, then locks on
    0.3 s before the lunge), a 0.25 s lunge: the renderer drives it, the segments flying out along an arc onto the target,
    coming apart and held together by bands of violet light; the bite: 12 damage within 1.8 blocks and a hard knock away
    from the stone; then it snaps back. Every 4 / 3 / 2.25 s by phase.
  * **Venom Spit**: prey out on the arena (more than 6 blocks from its axis) in sight of a cobra: the nearest cobra
    rears, then spits 1 / 2 / 3 arcing globs (`monolith_venom`, 0.3 s apart) at where you will be: 3 damage, Poison II
    for 5 s and Slowness II for 2 s to whoever it hits and anyone within 2.25 blocks of the splash. Every 6 / 4.5 / 3.5 s.
  * **Coil Sweep** (last phase, when someone is on its ledges or up round its crown): every hood flares (1.2 s, light
    runs up the coils), then the great serpent's coils tighten round the stone, a swell running up its body, while the
    four cobras lean out and sweep round the crown (clip `coil`, 1.6 s): everyone on its ledges or within 7 blocks of
    its axis above 12.5 blocks takes 8 and is flung off. 5 s before the next.
* Phases: 100-66% stares, slams and sweeps, one hand at a time; 66-33% plus grabs and summons, two hands, faster;
  below 33% plus the quake, four hands, faster stares, fastest.
* It sleeps (eyes narrowed to glowing slits) until a player comes within 22 blocks in sight of an eye or within 7
  blocks, or hits it; it wakes with its eyes opening one by one (2 s).
* **Death** (4 s): the eyes gutter out, the chunks rain down, the stack breaks apart: the cap topples off, the eye stone
  slides off and crashes down, the rest lurches into a heap. Then it drops 4 `monolith_eye`, a `meteorite_core`, a
  `monolith_crest` (only it drops one: the Bulwark's template, section 19), and
  `winterworks:entities/monolith` loot; 500 XP.
* **Its look (round 3)**: a temple statue, majestic rather than monstrous, in glassy obsidian with gold and meteorite,
  painted at density 2 like the first Monolith (git 7593339): conchoidal facets bevelled by the light, fractures with
  lit lips, worn glassy edges, glints, hair-thin crying-obsidian seams (examples/src/monolith_kit.py). Its masses are
  the statue (the collision is unchanged): a stepped plinth (a gilded meteorite step, a rune band, diamond corner
  stones each bearing a caged End crystal); a serene **Medusa** rising from it, her robe falling in deep folds with a
  gilded neckline, a belt of gold and crystal and a hem band, her shoulders and sleeved arms cradling a caged End
  crystal before her breast; her head on the middle mass, a calm face (closed eyes glowing softly under arched
  brows, a carved nose, full lips) framed by carved hair and a gold fillet, four small serpent locks curling from her
  hair to her shoulders. **Round 4 (the user: "remove the Medusa and the men's faces, and add a snake wrapping around
  instead")**: Medusa and the ten atlantes are gone (and the ring they stood on); their stone keeps carved bands of
  gold, crystal and runes, the crystal she held floats in a gilded niche on the front of the lower mass, and **one great
  obsidian serpent** coils round the pillar: its tail along the plinth's north ledge, its body winding twice round the
  lower and middle masses (rising and dipping as it goes, riding over each step), up the eye stone's north face between
  its eye and the north-east pilaster, over the ledge under the cap, and its neck rearing up behind the crown, its head
  over the great End crystal among the cobras, looking out across the arena. A smooth chain of angled segments, each
  rounded by a diamond along it into an octagon: stylised scales, a ribbed meteorite belly, a glowing dorsal line, gold
  bands and meteorite and crystal inlays on the side that faces out; the head with a crest, gold scutes, two fangs and
  glowing gem eyes on its brow, no fleshy details. It breathes (a slow swell runs up its coils, in `idle`). It is
  visual only: the collision is the masses' as before; its body segments hang from the mass they lie on (so they fall
  with it), its neck from the cap. The paragraph below describes round 3; where it speaks of Medusa and the bearers,
  read the great serpent. Round her neck a gilded ring (inlaid with a crystal line) bears **ten atlantes**, spaced
  evenly with a gap before her face and behind her: men of polished obsidian standing with their backs to her, heads
  bowed, arms raised, holding up the crown on their hands, muscles shaded, veins of crying obsidian pulsing in their
  limbs. The **crown** is the eye stone and the cap: gilded pilasters, rune columns, a diadem of runes between inlaid
  crystal lines, caged End crystals at its four top corners, and its four eyes (the front one the jewel above her brow,
  the others medallions on its sides): 3D gem orbs (a cluster of rotated boxes in glowing violet-magenta with polished
  facets) with a clean glowing iris, a simple dark slit and a highlight, set in ringed sockets of carved, gold-trimmed
  stone (an upper and a lower lid that close on them, cheek and corner stones) under calm level brows. Four regal
  cobras (her hair rising through the crown) rise from the cap's corners in a graceful S, hoods spread with a gold-ringed
  crystal inlaid in each, heads level, round a great caged End crystal on a plinth. No sawtooth, zigzag or rows of
  teeth anywhere. The game turns each eye in its socket (32 degrees either way, 22 up and down): the staring eye locks
  on its prey, an eye with the watching player in front of it follows them, the others dart about calmly; the lids
  close to blink, rest and sleep and narrow as a stare nears petrification. The serpents sway slowly and with dignity,
  the cobras turn towards its prey (or the player watching, up to 35 degrees) and only strike in attacks (as an eye
  locks on and as a hand erupts). The hands keep the old detail: cracked obsidian skin banded like stacked stone,
  glowing veins and fissures up the arm, a cuff of runes, palm lines, a veined back round a glowing rune, knuckles,
  plated fingers with glowing joints, pale glassy claws with burning violet tips.
* **Its aura (round 3)**: it is lit from within, never darker than block light 11 asleep and 15 awake (the End
  Glow way: `MonolithRenderer.getBlockLightLevel`), so its stone reads in the End's normal light. Its glow texture
  burns in passes: a pulse of light climbs its veins band by band (faster by phase), the runes shimmer, the eyes burn
  with a soft halo and a pool of violet light lies round its foot. A ring of floating shards turns round its foot, a
  halo of shards round its crown and two rings of glowing runes (glyph cards joined by a band of light) circle it the
  other way, slowly (a turn every 34-46 s), faster by phase, and are gone while it sleeps. Its scars (`scar_0..5`)
  split open and throb from 66% (three) and 33% (all). Near players only (48 blocks, client side), violet motes
  (`monolith_mote`) rise off the stone and smoulder off the crown, ender sparks rise from its foot and are drawn into
  its open eyes, and a luminous violet haze (`monolith_haze`) pools round its foot; 1, 2, 3 motes a tick and a haze puff
  every 4, 3, 2 ticks by phase, a whisper of it asleep. When an eye locks on it flares (a white-violet burst, ender
  light pulled into it); when a hand erupts the hand throws up a column of violet light, a flash and a ring over the
  floor, and a surge of light climbs the Monolith's veins (`EVENT_ERUPT`) with a burst of motes.
* Model `monolith` (round 4 replaces Medusa's and the bearers' bones with the great serpent: `serpent_0..N` (body
  segments, each with `_r`, under the mass they lie on), `serpent_neck_0..6` (a chain from `cap`), `serpent_head` with
  `serpent_snout`, `serpent_jaw`, `serpent_crest`, `serpent_eye_l/r`, `serpent_scute_l/r`; the niche `niche`,
  `niche_back`; new clips `rear_0..4` (1.0 s, held: 0..3 the cobras, 4 the great serpent) and `coil` (1.6 s)) (examples/src/monolith.py, density 2): bones `body`, the masses `base` (`plinth_step`,
  `corner_0..3`), `step`, `lower` (her robe: `neck`, `shoulder_l/r`, `arm_l/r` > `forearm_l/r` > `hand_l/r`, and the
  `stylobate` ring holding `atlas_0..9`, each with `_leg_l/r`, `_hips`, `_waist`, `_torso`, `_neck`, `_head`,
  `_arm_l/r` > `_forearm_l/r`), `middle` (her head: `face` with `nose`, `brow`, `lips`; `hair_l/r`; the serpent locks
  `lock_l`, `lock_r`, `lock_l2`, `lock_r2`), `head` (the crown: `pillar_0..3`) and `cap` (`plinth`, `plinth_post`);
  `face_0..3` holding `eye_k` (the orb's pivot, turned by the game: `eye_k_ball`, `_ball_v`, `_ball_f`, `_ball_y`,
  `_ball_x` and the iris card `iris_k`), the lids `lid_k_u` (moved down to close) and `lid_k_d` (moved up),
  `cheek_k_l/r`, `rim_k_0..3` and `brow_k_l/r`; `snake_0..3` (the cobras' root pivots, turned by the game:
  `snake_k_0..5`, `_hood`, `_hood2`, `_head`, `_snout`, `_jaw`); `endcrystal_0..9` (turned by the game, each with
  `_core` and `_cage`: 0 the crown's great one, with `endcrystal_0_outer` > `endcrystal_0_cage2` turning the other way;
  1-4 the plinth's corners; 5 in her hands; 6-9 the crown's corners); `scar_0..5` (cards); and the separate roots
  `shards` (`shard_0..9`), `halo` (`halo_0..5`), `runes_0` and `runes_1` (`rune_r_k` glyph cards and `arc_r_k`
  bands of light). Clips: `idle` (6 s loop), `sleep` (loop), `wake` (2.0 s), `stare_0`..`stare_3` (1.0 s loops),
  `strike` (1.2 s overlay), `shudder` (0.8 s), `summon` (2.0 s), `death` (4.0 s). Glow: irises, runes, scars, crystal
  hearts, the bearers' veins and every crying-obsidian, eye, magma and crystal texel. Its textures are 2048 x 2048.
* Model `monolith_hand` (examples/src/monolith_hand.py, density 2): bones `crater` (`crack` card, `slab_0..7`,
  `rubble_0..5`), `arm` (forearm, cuff, spikes), `wrist`, `palm`, `hand_back`, `knuckles` (`knuckle_0..3`),
  `finger_0..3` (+ `_plate`, `_tip`, `_tip_plate`, `_claw`, `_claw_tip`), `thumb` (+ `_plate`, `_tip`, `_claw`,
  `_claw_tip`). Clips: `telegraph` (1.0 s), `rise` (0.6 s), `idle` (loop), `slam` (1.2 s, lands at 0.8 s, ends flat),
  `sweep` (loop, over slam's end), `grab` (0.5 s), `hold` (loop), `throw` (0.6 s, opens at 0.38 s), `sink` (0.8 s).
  Glow: crying obsidian (veins, runes, joints, claw tips, cracks).
* **Monolith Wand** (`monolith_wand`; recipe ` E ` / `OCO` / ` R ` with E monolith_eye, O obsidian, C meteorite_core,
  R void_rod; End Power, section 19; 3 s cooldown): use it on a mob within 24 blocks to petrify it for 8 s. Petrified mobs
  can't move, act or be damaged. Bosses are immune (`winterworks:petrify_immune`). Bones: `rod`, `head`, `eye`.
* Petrification (`end/Petrify`, effect `petrified`): the entity is encased in an obsidian crust (section 20: it grows
  up over the body in a second, with glowing cracks and crystal shards) that shatters when it ends. Amplifier 0 = invulnerable (the wand), 1 = vulnerable (the Monolith).
  API: `Petrify.freeze(LivingEntity, int ticks, boolean invulnerable)`, `Petrify.isFrozen(Entity)`.

## 12. The End Glider (the asteroid glider, remade in round 2)
`end_glider`: recipe `WSW` / `GMG` / `PSP` (W enderfly_wing, S shulker_shell, G gucker_gland, M meteorite,
P phantom_membrane). No durability: it runs on **charge**, its End Power (section 19; ROUND_2.md section 3.3).
* An **asteroid glider**: wings of floating asteroid and meteorite fragments (a chain of them along each leading edge,
  a few scattered behind, each cracked with glowing violet seams) held together by translucent, glowing violet energy
  membranes threaded with filaments, a smaller hindwing lobe trailing each wing; a rocky handle bar with hide-bound
  grips, two crusted struts and a keel of asteroid with a glowing core crystal. At each wing root an energy vent (a
  crystal in a turning ring) whose plume flares when boosting. Density 2.
* **Momentum and skill, not an engine** (unchanged from 0.4.1).
* **Alone**: hold it while falling and hold use to **hang-glide**. Elytra-like physics, slower and draggier: level flight
  settles near 0.32 blocks/tick sinking 0.064 (about 5:1); looking down trades height for speed (at most 0.75), pulling
  up trades speed for a zoom climb of a few blocks; below 0.18 the wings stall until you dive again. Steady glides take
  no fall damage; a steep dive (sinking faster than 0.5) into the ground does.
* **With an Elytra** (fall-flying with it in hand): ordinary Elytra physics plus a **wing beat** on each press of use: a
  push of 0.32 blocks/tick along your look that can't take you past 1.2 (never slowing a faster dive), then a 1.4 s
  cooldown. Timed beats on a gentle climb hold your height; diving and zooming between beats gains it.
* **Charge** (End Power, component `winterworks:end_power`, 0..36000, section 19; old saves' `glider_charge` carries
  over; a new glider is full): hang-gliding drains 4 a tick (7.5 minutes of flight from full), flying on an Elytra
  with it 2 a tick, a wing beat 80. At 0 it is Depleted: it won't glide or beat until repaired with Enderfly Wings.
  The item bar is the charge: a glowing purple that pulses (faster and dimmer below 15%; ember red while overheated).
  It **recharges only in the End**, 1 a tick while it is anywhere in your inventory and not carrying you (empty to full
  in 30 minutes; under an eclipse 15 a tick, full in 2 minutes). **Eating an End Bulb** anywhere tops up every End
  item in your inventory by a quarter. Repaired with Enderfly Wings (+25% each); no Unbreaking or Mending.
* **Heat** (`winterworks:glider_heat`, thousandths): while it carries you faster than 0.45 blocks/tick alone (1.0 on an
  Elytra) it warms by 0.004 a tick plus 0.02 per block/tick over the line (a flat-out dive overheats it in about 5
  s); otherwise it cools 0.003 a tick in the air and 0.006 landed. A heat gauge (an upright thermometer beside the
  hotbar, ember red to white-hot, a notch at 40%) shows while the glider in your hand is warm, and the wings glow
  red-hot as it rises (an additive overlay, `entity/end_glider_heat`). At 100% it **overheats**
  (`winterworks:glider_overheated`): you are set on fire for 4 s, the glider cuts out (smoke and flame burst off it),
  and it can't be used until it has cooled to 40%; it smokes in your hand meanwhile.
* **Fading wings**: as the charge drops the membranes get dimmer and more see-through, the glow fades, and the
  fragments drift apart (out along the wing, up and down, slowly turning); below 15% the wings flicker.
* **The asteroid trail**: in flight the wings shed small tumbling chips of meteorite (`glider_rock`) and violet sparks
  (`glider_spark`); near and above the heat line, hot embers stream off as streaks (`glider_ember`); hot gliders smoke and
  spit flame. The server updates charge and heat every 4 ticks (EndGliderItem.inventoryTick) from the player's speed,
  which it tracks cheaply from their movement.
* `boosting` (the vents flare, the `boost` clip) shows for half a second after a beat.
* Held overhead in both hands while gliding or flying. Bones: `frame`, `handle`, `wing_l`, `wing_r` (each with its
  membrane `fore_*`, fragments `frag_*_0..7` and the `hind_*` joint with `hind_*_m` and `hfrag_*_0..2`), and `jet_l`,
  `jet_r`, `jet_flame_l`, `jet_flame_r` (the vents and their plumes). Clips: `flap` (loop: the beat, the fragments
  bobbing), `boost` (loop). Glow: membrane filaments and rims, the rock's seams, the core crystal, vents and plumes.
* Sounds: `item.end_glider.overheat`, `.cooled`, `.empty` (ran flat), `.recharge` (full again, or a bulb eaten).

## 13. Dragonlings
* **Hatching**: throw the Dragon Egg into the void in the End. It comes back (falling onto whoever threw it, else onto
  the exit portal) with a crack: `winterworks:egg_cracks` 1, then 2; the third time it hatches into a baby Dragonling.
  Cracked eggs have their own item textures.
* **Dragonling** (`dragonling`): baby 0.8 x 0.7 (20 health), teen 2.2 x 1.6 (60 health). Feed chorus fruit to tame
  (1 in 3). Tamed babies follow you and hunt Endermites and small mobs (silverfish, chickens, rabbits, bats, enderflies);
  every meal grows them (Endermite 4, others 2); at 40 they become **teens**.
* Teens: sit / follow, fly after you, **rideable** with a saddle (fly where you look; jump climbs), and wear iron,
  golden or diamond horse armour. **Fire breath** (rider key, default R): a cone of dragon fire (8 blocks, 6 damage,
  fire). It needs Dragon's Breath: a bottle gives 6 breaths (max 24).
* Models `dragonling_baby` and `dragonling_teen`; armour textures `dragonling_teen_armor_{iron,gold,diamond}`.
  Bones: `body`, `neck`, `head`, `jaw`, `wing_l`, `wing_r`, `wing_l_tip`, `wing_r_tip`, `tail_0`..`tail_3`, `leg_fl`,
  `leg_fr`, `leg_bl`, `leg_br`, and on the teen `saddle`. Clips: `idle`, `walk`, `fly`, `glide`, `eat` (0.8 s),
  `breath` (1.0 s), `sit`; baby also `hatch` (1.5 s).

## 14. Ids
Blocks: section 2. Items (besides block items): `end_bulb`, `enderfly_wing`, `gucker_meat`, `cooked_gucker_meat`,
`gucker_gland`, `obsidian_shard`, `obsidian_shield`, `end_glider`, `monolith_eye`, `void_rod`, `monolith_wand`, spawn
eggs `enderfly_`, `gucker_`, `obolisk_`, `dragonling_`, `monolith_spawn_egg`. Entities: `enderfly`,
`gucker`, `gucker_spit`, `obolisk`, `monolith`, `monolith_hand`, `dragonling`, `dragon_light_beam`. Effects: `end_glow`,
`petrified`, `recall` (instant). Potion: `recall`. Component: `egg_cracks`. Biomes: `chorus_meadows`, `dead_end`.
Structures: `obsidian_ruins`, `end_shrine`, `monolith_tower`. Particles: `end_spore`, `end_dust`, `eclipse_mote`,
`blinding_dust`, `gucker_breath`, `enderfly_scale`, `obsidian_crack`, `meteor_spark`. Key: `key.winterworks.dragon_breath`.
Round 2 adds the items `end_pollen` and `stew_of_eclipse`, the components `glider_charge`, `glider_heat` and
`glider_overheated`, and the particles `glider_rock`, `glider_spark`, `glider_ember` and `end_pollen`. Round 3 adds
the Monolith's aura particles `monolith_mote` and `monolith_haze`. Round 4 adds the entities `monolith_brute` and
`monolith_venom`, the items `monolith_plate`, `monolith_crest`, `monolith_bulwark` and `monolith_brute_spawn_egg`,
and the components `end_power` and `end_depleted` (section 19; `glider_charge` stays registered for old saves only).

## 15. Art files (exact paths under `assets/winterworks/textures/`)
* Blocks (16 x 16, vanilla style): `block/end_grass_block_top`, `block/end_grass_block_side`, `block/end_grass`,
  `block/tall_end_grass_top`, `block/tall_end_grass_bottom`, `block/end_moss_block`, `block/end_bloom_closed`,
  `block/end_bloom_open`, `block/end_bloom_open_bare` (no bulb), `block/end_bloom_glow` (emissive overlay of the open
  bloom), `block/chorus_stem`, `block/chorus_stem_top`, `block/chorus_roots`, `block/chorus_roots_top`,
  `block/chorus_fruit_block`, `block/chorus_fruit_block_top`, `block/end_sand`, `block/suspicious_end_sand_0..3`,
  `block/dry_end_bush`, `block/meteorite`, `block/meteorite_core`, `block/polished_meteorite`, `block/meteorite_bricks`,
  `block/polished_obsidian`, `block/obsidian_bricks`, `block/cracked_obsidian_bricks`, `block/obsidian_tiles`,
  `block/cracked_obsidian_tiles`, `block/chiseled_obsidian`, `block/chiseled_obsidian_top`. The Chorus Cocoon is a
  vanilla-style block model like cocoa (`models/block/chorus_cocoon_age0..3`: a few boxes over the one 16 x 16
  `block/chorus_cocoon`), written by winterworks_end_pixels.py.
* Items (16 x 16, vanilla style): `item/end_bulb`, `item/enderfly_wing`, `item/gucker_meat`, `item/cooked_gucker_meat`,
  `item/gucker_gland`, `item/obsidian_shard`, `item/monolith_eye`, `item/void_rod`, `item/dragon_egg_cracked_1`,
  `item/dragon_egg_cracked_2`, `item/end_bloom` (the flower's inventory icon). The shield, glider and wand are 3D
  models everywhere (GUI included), with 16 x 16 2D icons `item/obsidian_shield_icon`, `item/end_glider_icon`,
  `item/monolith_wand_icon` for first person if a renderer wants them. Round 2: `item/end_pollen`,
  `item/stew_of_eclipse`, and the End Bloom (every stage, its glow and icon), End Bulb and glider icon redrawn as the
  alien root bloom and the asteroid glider, all by `examples/src/winterworks_end_gear_pixels.py`. The glider also has
  `entity/end_glider_heat` (its red-hot overlay, drawn from its texture by `end_glider.py --heat`).
* Particles (16 x 16, frames `_0.._n`): `particle/end_spore`, `end_dust`, `eclipse_mote`, `blinding_dust`,
  `gucker_breath`, `enderfly_scale`, `obsidian_crack`, `meteor_spark`; round 2: `glider_rock`, `glider_spark`,
  `glider_ember`, `end_pollen`; round 3: `monolith_mote_0..4`, `monolith_haze_0..3` (examples/src/monolith_aura_pixels.py).
* Sky (256 x 256): `environment/eclipse_moon` (the dark disc with its lit rim), `environment/eclipse_corona` (the glow
  round it, additive).
* Effects: `entity/dragon_light_beam` (a vertical strip for the beam), `entity/obsidian_shell` (32 x 32 tileable
  obsidian crust with crying-obsidian cracks, for petrified entities), `mob_effect/end_glow`, `mob_effect/petrified`,
  `mob_effect/recall` (18 x 18 effect icons).
* Entity models (lowpix specs in `examples/src/`, exported with `python -m lowpix mc export` to
  `client/lowpix/<Name>Model.java` and `entity/<name>.png` + `_glow` / `_tint`): `enderfly`, `gucker`,
  `obolisk`, `dragonling_baby`, `dragonling_teen` (+ `dragonling_teen_armor_iron|gold|diamond` texture variants),
  `monolith`, `monolith_hand`, `end_glider`, `obsidian_shield`, `monolith_wand`.

## 16. Additions after review
* **The Monolith Wand, cooler and more meteorite**: a remade 3D model: the round Monolith eye held in a crown of jagged,
  glowing meteorite shards with molten seams and orbiting meteorite embers, a meteorite-banded void-rod shaft and a
  meteorite-core pommel; a stronger beam with meteor sparks and a hot impact flash.
* **Falling meteorites**: now and then a meteor streaks down through the End sky (a flaming rock with a long glowing
  trail and smoke, a rising whistle) and crashes into the outer islands, about 30-90 blocks from a player: a bright
  impact flash, a shockwave that knocks back and burns what is near (no damage to the main island or structures), and
  a fresh smoking crater of `meteorite` blocks round a glowing core (a `meteorite_core` one time in three). About one
  every 10-15 minutes per player in the outer End, three times as often in the Dead End and during an eclipse.
  `/winterworks meteor` drops one ahead of you. Entity `falling_meteorite`.

## 17. The Monolith Wand, v3: the Medusa staff (round 3)
The wand is made from the Monolith's eyes, so it shares the remade Monolith's language: a majestic petrified Medusa, an
ancient divine statue of obsidian and meteorite rock with glowing violet and magma seams, caged End crystals and carved
serpents. Majestic, not grotesque; no sawtooth, zigzag or serrated pattern anywhere on it or in its effects (smooth
bands, carved runes and inlaid crystal lines instead). This section replaces section 16's wand model and adds its
charge and meteorite; section 11's petrifying use stays.
* **Model** (`examples/src/monolith_wand.py`, density 4, 121 parts): a polished obsidian shaft with an inlaid crystal
  line up each face and carved runes under the crown, smooth meteorite bands with molten seams, two carved obsidian
  serpents coiling up it (clean stylised scales, a crystal line down each back, pale banded bellies, heads resting under
  the crown); a banded obsidian grip; a pommel of raw meteorite with a molten seam and a glowing magma core. The crown:
  a carved cup and meteorite rim, four slender cage bars curving round a slowly turning **End crystal** (two nested
  glassy frames standing on their corners, the inner one turning the other way) and in it **the Monolith's eye, a
  glowing crystal orb with a simple slit** (the one 3D eye in the End's art, by the user's wish), which turns to look
  where its holder aims; round it rise **six sculpted serpents** (a Medusa crown, three tall, three short), each a
  chain of four segments with a regal hood bearing an inlaid crystal drop, a head with glowing eyes and a hinged jaw (a
  glowing mouth, no teeth). Bones: `rod`, `head`, `crystal` (+ `crystal_spin`), `eye`, `snake_<k>_0..3`,
  `snake_<k>_hood`, `snake_<k>_head`, `snake_<k>_jaw`, `coil_<s>_*`. Clips: `idle` (6 s loop: the serpents sway, the
  crystal turns, the eye glances), `charge` (1 s, posed by the charge: the serpents rear back, jaws wide), `strike`
  (0.6 s: they lunge and snap), `release` (0.9 s: they stretch up to the sky and settle).
* **Icon**: 32 x 32 (`item/monolith_wand_icon`), drawn as pixel art on the tool diagonal by the same script: the eye in
  its crystal between two framing serpents, the staff, the pommel. No black outline.
* **Charging: sneak and hold use.** The wand gathers the Monolith's violet energy for 3 s (`CHARGE_TICKS` 60):
  energy streams spiral in from all round into the crystal, violet motes ride the spirals in (`wand_mote`), sparks and
  embers crackle off the crystal and rune glyphs rise round your feet (`wand_rune`); the serpents rear back and hiss
  (`item.monolith_wand.hiss`), the crystal races and swells, the eye blazes (extra emissive passes and a halo), the
  staff rises toward the middle of the view and trembles when full; a rising hum (`item.monolith_wand.charge`, a
  looping drone whose pitch climbs) and a chime at full charge (`item.monolith_wand.charged`); the wand lights its
  holder (real light, `impact_light`). The charge meter is a ring of pixels round the crosshair that fills violet,
  pulses pale when ready and is grey while nothing is in reach. In third person the staff is held up before you, the
  other hand reaching out.
* **Release at full charge: a meteorite.** It falls on the block you look at, up to 48 blocks away (on the ground in
  front of a wall you hit): first a **targeting ring of violet runes** lights up there glyph by glyph (two circles,
  ten turning runes, a pulsing heart, a faint column of light, rune glyphs rising off it; `item.monolith_wand.runes`),
  a pillar of violet light shoots from the crystal to the sky and the serpents thrust skyward
  (`item.monolith_wand.summon`); then a burning meteorite (the `falling_meteorite` entity, its **wand** kind) streaks
  down steeply from beyond the target toward you, a smaller rock without flame cards, wrapped in violet, trailing fire,
  smoke, violet sparks and motes, its trail cooling from white-gold through rose into violet. **Impact**: an explosion,
  a shockwave ring and a violet ring racing out, chunks of the ground and meteorite chips flung up, sparks, embers,
  rolling smoke, a softer screen flash, a subtle shake within 40 blocks, and real light (`impact_light` blocks, which
  fade by themselves in about half a second). The blast (`MeteorImpact.wandImpact`): radius 6, 12 damage at the heart
  to 3 at the edge (damage type `winterworks:meteorite`, credited to the caster), burning and knockback; the caster is
  spared. A small scorched crater (a bowl about 5 across and up to 2 deep, a magma heart, blackstone and basalt
  flecks, a few flames; no meteorite blocks, so the wand is no meteorite farm) only if mobGriefing allows and the
  caster may build there; sturdy blocks (hardness 50+), blast-proof blocks, fluids and blocks with contents are left
  alone. **Cooldown 16 s** (`METEOR_COOLDOWN` 320) and **1200 End Power** (charging drains 4 a tick; section 19).
* **Releasing early** (or with nothing in reach) fizzles: a sputter of smoke and dying motes, `item.monolith_wand.fizzle`;
  no cooldown, nothing but the charging's trickle of power.
* **Normal use** (no sneak) still petrifies (section 11), now with the serpents lunging and snapping (`strike`), the
  eye flaring, the beam leaving the eye wherever the hand holds it, and a hiss.
* Code: `endgear.MonolithWandItem`, `endgear.ImpactLightBlock`, `end.FallingMeteorite` (`summon`, `WAND` kind),
  `end.MeteorImpact.wandImpact`; client `client.endgear.MonolithWandRenderer`, `WandFx`, `WandParticle`, `WandShots`
  (`-Dwinterworks.wandshots=true`: screenshots `docs/screenshots/wand_v3_*.png`), mixins `WandHolderMixin`,
  `WandArmsMixin`; sounds synthesised in `tools/sounds/recipes.json`; particle art `examples/src/monolith_wand_fx.py`.
  GameTests `EndGearTests.wandChargeTimingAndEarlyRelease`, `wandSummonsMeteoriteOnTarget`.

## 18. The Monolith Brute (`monolith_brute`), Monolith Plates and the Monolith Bulwark (round 4)
The user: "Use the old Monolith model, the one with hands, and make it a brute version with really cool hands ... it
uses shields"; after a humanoid golem was tried: "the old one is better" ... "use the old one, from the first version
of the End update you pushed, but make it 100x cooler" and "make it run on purple energy too".
* **Look** (examples/src/monolith_brute.py, density 2): the first Monolith (git 7593339) restored and grown to about
  2 x 4 blocks (entity box 2 x 4, eye height 3): a hovering slab of glassy obsidian on a jagged point, stepped bevelled
  flanks, a gold-trimmed brow band under a crown of obsidian spires with crystal hearts, a lump of meteorite fused into
  its chest in a gold setting, rune columns and a great glowing crack, three gem eyes (faceted violet gems with a clean
  glowing iris, in carved sockets) under heavy gold-edged lids, and a ring of floating shards of obsidian, meteorite and
  crystal. In its chest its energy core: a cracked shell in a gold setting with violet energy pouring through the
  cracks, and bright veins running from it across the face and along the flanks toward the hands. Beside it float its
  two great stone gauntlets (1.2 times the first brute's, a ring of debris orbiting each wrist): meteorite-stone palms
  armoured in obsidian, a glowing violet
  seam round each hand, a back plate carved with a glowing rune ring, a knuckle bar with four knuckle plates each set
  with a meteorite stud, armoured fingers with crystal claws (burning tips), a thumb, a banded bracer with a glowing
  torn stump. No sawtooth trims. Bones: `body` (the slab, crown, chest core, eyes `eye_0..2` with
  `eye_k_gem`, `_gem2`, `_gem3`, `iris_k`), `crown` (`spire_*`), `hand_l/r` (roots: `palm_`, `back_`, `seam_`,
  `knuckles_`, `knuckle_<n>_0..3`, `stud_<n>_0..3`, `finger_<n>_0..3` with `_plate`, `_tip`, `_claw`, `_claw_tip`,
  `thumb_<n>` with `_plate`, `_tip`, `_claw`, `cuff_`, `band_`, `stump_`, `orbit_<n>` with `orbit_<n>_0..3`), `shards`
  (root, `shard_0..10`; it and the wrists' rings spin three times as fast while it fights). Clips: `idle` (4 s), `walk` (1.6 s, a heavy hovering glide), `guard` (the gauntlets
  locked before it as a shield wall, backs out, little fingers meeting, its top eye over the knuckles), `block` (0.4 s),
  `bash` (0.9 s, the wall rams forward at 0.45 s), `stagger` (1.2 s), `punch` (0.8 s, a wind-up, lands at 0.42 s),
  `slam` (1.2 s, both fists raised high and driven into the floor at 0.75 s, the slab rearing and tilting into it),
  `grab` (0.6 s), `hold` (loop), `throw` (0.8 s, lets go at 0.42 s), `death` (2.5 s: the gauntlets drop like stones,
  the shards rain down, the slab keels over). Glow: irises, gems, core, veins, seams, runes, stumps, claw tips,
  crystals, magma.
* **Purple energy** (client.endmob.MonolithBruteRenderer; the violet of the Monolith's aura and the wand). Over the glow
  pass its core beats like a heart, its veins and gem eyes glow and the crown's crystals flicker each to their own beat;
  its gem eyes follow you (the irises slide, the gems turn). Arcs of energy crackle from its flanks to the gauntlets'
  stumps. On every wind-up (punch, bash, slam, grab, throw) the core, veins, eyes and arcs surge, peaking as the blow
  lands. In its guard an energy barrier spans the locked gauntlets, bowed and rippling; a blow on it sends a flash
  rippling out across it, and an axe that breaks the guard shatters it (its cells fly apart, glass shards and sparks).
  Hurt or staggered, its energy sputters and leaks out in arcs of sparks; dying, the core overloads in a growing flare
  as the hands drop and it collapses. Every slam cracks the floor: glowing cracks run out from the impact and cool
  over 3 s, under a flash and a shockwave ring running out to its reach, with energy bursting up out of the cracks.
  Particles (client, only near players): wisps trailing the gauntlets, sparks thrown off the debris ring while it
  fights, the leaks, the barrier's shards, the slam's burst.
* **Stats**: 240 health, armour 16 (toughness 6), knockback resistance 0.95, fire immune, 120 XP; a purple boss bar
  for the players within 32 blocks while it fights. Its gem eyes and crystals glow; it is lit from within a little
  (block light 7 at least).
* **Guard and punish.** With a target within 16 blocks it locks its gauntlets before it as a shield wall (`guard`, up
  to 4 s): it glides forward and turns slowly behind it (4 degrees a tick: circle it). Every blow and projectile from the front (within 70 degrees
  of where it faces) is blocked the vanilla way (arrows bounce off, a melee attacker is pushed back); piercing arrows and
  blows nothing blocks get through, and so does everything from the sides and back. An axe blow on the shield (vanilla's
  rule) or any blocked blow of 10 or more breaks its guard: it staggers for 1.2 s, open and taking 1.5 times the damage,
  and can't raise its guard for 5 s. Having blocked two blows with you in reach it answers with a bash. When its guard
  drops it punishes, each blow after a heavy wind-up: a **punch** (12; then often a bash), a **bash** of the locked
  gauntlets (9 and a hard shove), a **slam** of both fists that shakes the floor (14 within 4 blocks and knocked up),
  or a **grab** from close in front: held up in its fist and crushed (3 every half second for 1.5 s), then thrown (6).
* **Spawns**: a Brute keeps the Monolith Tower's door and the Obsidian Ruins (`end.EndGuards`, queued like the Obolisk
  guards, persistent), rare in the Dead End (weight 1 of the monsters), and one joins the Monolith's second phase.
* **Drops** (`entities/monolith_brute`): 2-3 `monolith_plate` (+Looting) and a
  `monolith_eye` 12% of the time (15% +3% per Looting level).
* **Monolith Plate** (`monolith_plate`): a thick faceted obsidian armour plate with a glowing rune, gold trim and
  meteorite studs (32 x 32 icon). The Obsidian Shield's second recipe; the Bulwark's upgrade material; repairs both.
* **Monolith Crest** (`monolith_crest`): a gem eye in a gold setting (32 x 32 icon): the Bulwark's smithing template.
  It drops only from the Monolith (always one; section 19), not from the Brute.
* **Monolith Bulwark** (`monolith_bulwark`; smithing table: `monolith_crest` + `obsidian_shield` + `monolith_plate`,
  keeping the shield's enchantments and power; End Power, section 19, lasting longer than the shield's; rare, fire
  resistant): a tower shield that does all the Obsidian Shield does (half of every blocked hit thrown back, wear, axes
  knock it down) and
  more: it covers a wider arc (blows from up to 120 degrees off where you face; vanilla's shield 90;
  `mixin.endgear.EndGearLivingEntityMixin`) and its sneak-block shockwave is stronger (radius 6, 5.1 damage, a harder
  shove; 5 s cooldown). The 3D model (examples/src/monolith_bulwark.py, density 4, the vanilla shield's layout, 14 x 28
  px) is grown from the Obsidian Shield of the first release (git 2ab4d5c): its fitted mosaic of glassy obsidian plates
  (eight, two with a meteorite inlay with a molten heart) with violet energy burning in the seams, its round domed boss
  in a violet-gold ring with the round eye looking out (eyeball, a round glowing iris, a heavy obsidian lid), and, grown
  up, a banded meteorite rim with gold bands and rivets, gold corner caps, ten crystal studs round the edge, two stone
  gauntlets in relief gripping the rim (wrists meeting over the eye, armoured fingers curling round the rim's edges,
  crystal claws, knuckle bars with meteorite studs, a glowing seam under each), a crest with a crystal, a pointed foot,
  and behind, the side you see in first person, the grip and violet energy in channels between banded meteorite straps,
  so the pulses, surges and flashes show from behind too (bones `shield`, `handle`, `block_0..7`, `seam_0..4`,
  `stud_0..9`, `gauntlet_l/r`, `eye` with `eye_ball`, `eye_iris`, `eye_lid`, `crest`).
  It is alive in the hand (client.endgear.ObsidianShieldRenderer, from the holder's state): idle, the eye looks about
  and blinks slowly, the seams breathe violet energy course by course and the studs shimmer (clip `idle`); raised to
  block, energy surges through the seams, the gauntlets clench round the rim and the eye opens wide and blazes
  (`block`); taking a blow (the holder's hurt time, or a blow its shield stopped: entity event 29,
  `mixin.endgear.client.ShieldHitMixin`), a flash ripples down the seams and the gauntlets flare and clench (`flex`);
  the shockwave, the plates part and violet energy bursts out (`burst`). The Obsidian Shield gets the light version:
  its idle eye glances and blinks, its seams breathe, and the same energy surges through them on the block, a blow and
  the shockwave. The 32 x 32 icon in slots, grown from the Obsidian Shield's.

## 19. End Power, Depleted gear and repairs (round 4)
The user: "Make the Bulwark only craftable by defeating the boss, and make all End items use End power like the glider.
When it runs out it breaks"; then "to repair, use things like obsidian shards or wings".
* **The Bulwark is earned from the boss.** The Monolith Crest (its smithing template) drops only from the Monolith
  (always one, with its eyes and core); the Brute no longer drops it (it keeps its plates and the odd eye).
* **End Power** (`endgear.EndPower`; components `winterworks:end_power`, 0..36000, absent = full, and
  `winterworks:end_depleted`): the glider's charge, grown into what every End gear item runs on instead of durability:
  the End Glider, the Monolith Wand, the Obsidian Shield and the Monolith Bulwark (interface `endgear.EndPowered`; no
  other End tool or weapon exists). No durability, so no Unbreaking or Mending. The item bar is the power, the
  glider's glowing purple that pulses (faster and dimmer below 15%); the tooltip reads `End Power: n%`, what repairs
  it, and how it recharges.
* **Use drains it.** Glider: as section 12 (4 a tick hang-gliding, 2 on an Elytra, 80 a beat). Wand: 4 a tick while
  charging (up to the full 3 s), 300 a petrification (120 from full; a resisted one costs nothing), 1200 a meteorite.
  Obsidian Shield: 36 per point a vanilla shield would wear (a blocked hit of 3 or more: 1 + its damage), 900 a
  shockwave. Bulwark: 21 a point (it lasts longer), 720 a shockwave. Creative players spend nothing.
* **At 0 the item breaks: it becomes Depleted.** It is not destroyed: it stays where it is, unusable (the glider won't
  glide or beat, the wand won't charge or petrify, the shields won't rise, so no blocking, reflection or shockwave), a
  crack sounds, and it looks dead: a full bar in dull violet-grey, a dark bold `Depleted` line in its tooltip, and a
  dark veil over its slot (`mixin.endgear.client.DepletedSlotMixin`, whatever the icon is). A Depleted item takes no
  recharge: it needs at least one repair unit before it works again.
* **Repair with the item's own material**, in an anvil (`mixin.endgear.EndPowerAnvilMixin`: as many units as it takes
  to fill it, one level each, a rename one more) or by right-clicking the material onto it in an inventory (one unit):
  Obsidian Shield and Bulwark: Obsidian Shards (+25%) or Monolith Plates (+50%); End Glider: Enderfly Wings (+25%);
  Monolith Wand: a Monolith Eye (full; there is no meteorite fragment item). End Pollen repairs nothing.
* **Recharge**, while it sits in a player's inventory and isn't in use (server, every 4 ticks): in the End slowly, 1 a
  tick (empty to full in 30 minutes, the glider's old rate); **under an End Eclipse fast**, 15 a tick (full in 2
  minutes), the only quick way to fill one. An End Bulb eaten anywhere adds a quarter to every End item you carry
  (not a Depleted one).
* **Old saves**: an item from before End Power reads its old durability as the same share of power (shield 1008, Bulwark
  1680, wand 128), a glider its old `glider_charge`; each is rewritten in End Power on its next inventory tick.
* GameTests: `EndGearTests.everyEndItemRunsOnEndPower`, `endItemsBreakIntoDepletedNotDeleted`,
  `endItemsRepairWithTheirOwnMaterials`, `eclipseRechargesEndItemsFast`; the crest:
  `EndBossTests` (the Monolith's drops) and `EndMobTests.bruteDropsPlatesButNoCrest`.

## 20. The obsidian crust and the weapon nerf (round 4)
* **Petrification, redrawn** ("it just makes the whole mob texture obsidian"; client.endgear.PetrifyShell,
  mixin.endgear.client.EndGearLivingEntityRendererMixin). The mob is drawn as it is; over it grows an obsidian
  **crust**: a second copy of its own posed model, every face pushed 0.032 blocks out along its normal and edges (a
  cube deformation that fits any mob or player), drawn through vanilla's dissolve shader (`entity_alpha`, the dragon's
  death): each texel of a generated obsidian texture (faceted shades, glassy specks) carries a noise alpha, and each
  vertex a threshold that falls from the feet up as the effect's blend factor rises (`PetrifiedEffect` blends over
  20 ticks), so the crust spreads up the body in about a second in ragged islands, the mob's own texture showing
  through the gaps until it closes. **Glowing violet cracks** run over it (an additive `eyes` pass on the same faces,
  breathing; in the last second they flare and flicker), and **crystal shards** (five, seven on big mobs; small
  four-sided pale-violet crystals, full bright) jut out of it as the front passes them. When it ends the crust
  shatters: obsidian chips and `obsidian_crack` particles, the shatter sound and a glassy crack (`glass.break`, high).
  Players in third person get the same; a petrified player in first person still sees the crust round the screen's
  edges. The textures are generated once in code; the filters and maths reuse their buffers (no per-frame
  allocation). The old tinted body and the box shell are gone.
* **Weapons, about 10-20% weaker**: Monolith Wand meteor 16 -> 12 at the heart (edge 4 -> 3), its cooldown 12 -> 16 s,
  petrification 10 -> 8 s; Withered Javelin jab 9 -> 7.7, thrown 10 -> 8.5, Soul Heat burst 8 -> 6.8 (Pyre +2 ->
  +1.7 a level), Plunge shockwave 85% of before; Fang Daggers 5 -> 4.5, frenzy and pounce 3 -> 2.7; Obsidian Shield
  shockwave 4 -> 3.4 and knockback 1.8 -> 1.53; Bulwark shockwave 6 -> 5.1 and 2.4 -> 2.04; Snowball Launcher ice
  shot 1 -> 0.9 (blazes 4 -> 3.6), cobble 7 + 5 x power -> 6.3 + 4.5 x power; Lionfish Dart 1.6 -> 1.44 from a bow,
  1.25 -> 1.12 thrown.
