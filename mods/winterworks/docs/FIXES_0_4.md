# Winterworks 0.4: fixes and remakes of earlier content

What the player asked for, made precise. Art (textures, lowpix models) is done by the art pass; this file is the
contract for the Java side.

## Amber
* **Amber blocks** need **Silk Touch**: with it they drop themselves (inclusion kept); without it they shatter into
  2-4 **Amber Shards** (`amber_shard`, new item) and release whatever was inside (a mosquito flies out, a seed
  inclusion drops an Amberwood Bloom). The **Amber Chunk** item is replaced by Amber Shards everywhere (recipes,
  loot, the mosquito amber farm, tags); 9 shards craft an amber block (and an amber block crafts back into 9 shards).
* The **Amber Fossil** stays; new texture (gravel with amber inside, vanilla suspicious-gravel style).
* **Amber Sand** and **Amber Gravel** (`amber_sand`, `amber_gravel`, new): sand and gravel with amber showing through,
  brushable like suspicious sand/gravel (4 dusting stages, turning into plain sand/gravel). Brushing gives amber: amber
  shards mostly, sometimes a whole amber block (with an inclusion now and then). They generate in cave deposits, the
  Dead Caves and Dig Sites, alongside suspicious sand and gravel.
* **Archaeology is richer**: suspicious sand and gravel (and the new amber blocks) generate in caves about three times
  as often, and amber turns up in them far more. **Sherds and decorated pots become much rarer** in all of this mod's
  loot (cave deposits, Dig Sites, sniffer digging): about a fifth of their old weight, so pots are a real find.
* **Amberwood**: a full vanilla-style wood set: log, wood, stripped log, stripped wood, planks, stairs, slab, fence,
  fence gate, door, trapdoor, button, pressure plate, sign and hanging sign (and boat and chest boat if the boat types
  can be registered cleanly). Vanilla behaviour throughout (stripping with an axe, sign editing, tags, recipes, fuel,
  creative tab order). Textures are 16 x 16 in vanilla's own style.
* **The Amberwood Bloom is the sapling**: plant it (sand, red sand, terracotta, dirt, grass) and it grows into an
  Amberwood (random ticks, bone meal). The tree's top blooms drop blooms. The separate Amberwood seed and sapling go
  (the amber seed inclusion and fossil loot give blooms instead).

## Cold Zone
* **Frost Mauler**: new head and eyes from the art pass; keep the soul-flame eyes and particles lined up.
* **Frost Mauler Skull**: remade model. Powered by redstone (rising edge) it **roars** and shakes loose every icicle and
  pointed dripstone within 12 blocks above, so they fall (vanilla falling dripstone; our falling icicles). 3 s cooldown.
* **Ancient Ice**: new texture (translucent, animated shimmer).
* **Fur armour** ("polar bear armour"): worn armour uses vanilla's armour rendering with the new
  `fur_layer_1/2` textures, so it looks like Minecraft armour; new item icons.
* **Fang Daggers**: the 3D model in first person too. Dual wield feel: **left click strikes with the left dagger,
  right click with the right dagger** (each its own swing animation, sounds and slash particles), with the existing
  fast-then-slow-then-recharge rhythm. Cooler feel: snappy swings, a little camera kick, crit sparks.
* **Snowball Launcher**: much bigger when held (first and third person).
* **Icebreaker**: about 25% smaller (new model) and much furrier. It attacks polar bears. Feeding it fish plays the
  new `eat` clip. It is far more hostile when its cubs are near: it charges players who come within 10 blocks of a cub. When it rams it
  points its horns at the target (the `ram` clip holds the head low with horn and tusks aimed ahead).
* **Icebreakers love water** (a fix: today they barely swim). They head for water often, swim fast and gracefully
  (porpoising at the surface, diving deep, rolling), haul out onto ice and shores to rest, and spend most of their
  time in or near water. They **sleep** lying flat on their bellies (new `sleep` clip, the cub too), mostly at night,
  waking when hurt or approached. They **hunt salmon (and cod) violently**: they chase them fast underwater, lunge,
  bite, shake and eat them (the `eat` clip), and go after salmon within 16 blocks whenever they're hungry (every
  couple of minutes).
* **Potion of Ramming**: when you reach top speed you get a battle cry (sound), a burst of snow and wind particles,
  speed lines on screen, a new running pose (leaning forward, arms swept back) and a further speed boost.

* **The cold bites harder, in four levels**: a cold meter (shown as the Cold effect I-IV): **Chilly** (shivers, frost
  breath, the frost overlay creeping in), **Cold** (Slowness, Mining Fatigue), **Freezing** (Slowness II, Weakness,
  fully frozen: vanilla freeze damage), **Frozen** (Slowness IV, Weakness II, extra freeze damage). It fills from the Ice
  Caves, cold water, standing on or touching ice, powder snow and snowstorms, much faster than before; warmth thaws you
  fast, leaving the cold slowly. Each leather or fur piece cuts the cold by a quarter (a full set keeps it out).

## The Winter Express
* The **Trailer Cart** is removed. **Normal minecarts** (and chest/hopper/furnace minecarts) couple to locomotives
  and to each other the way the trailer did, and get pulled.
* **Furnace minecarts power trains**: a furnace minecart coupled into a train with a locomotive drives the locomotive
  while the furnace burns (fed coal or charcoal as usual): the train runs by itself, no locomotive fuel needed. A
  burning furnace minecart also pulls a train of coupled minecarts on its own.
* **Coaster Rails** become full 3D track pieces (new models) that can be placed **floating**, with nothing under
  them, and still carry carts (straight, ascending, corners).

## Curses (Hexes & Havoc)
* **No trigger text** any more. Every curse instead plays a longer, stronger screen effect when it triggers, like
  Sloth's nod-off: its own colour, vignette, distortion and sound, a few seconds long.
* Tooltips show just the curse name: no description lines.
* **Soul fire looks like soul fire** (a fix): Wrath already sets victims alight with soul fire (double burn damage,
  soul sparks), but they're drawn with vanilla's orange flames. Anything burning with soul fire (Wrath, Envy, the Soul
  Bull's horns) must show **blue soul flames** on its body and, for the local player, on the first-person screen
  overlay. The soul-burning state is synced to clients (e.g. entity data or a payload), and soul fire also lasts its
  full time (8 s for Wrath).

## Torchflowers, pitcher plants, mosquitoes and sniffers (Amber Age)
* **Torchflowers burn mosquitoes**: a mosquito that touches or flies within 1 block of a torchflower (planted, potted
  or the crop) catches fire; mosquitoes avoid torchflowers.
* **Potion of Burning** (`burning`): awkward potion + torchflower. Whoever it touches burns for the duration, and water
  doesn't put them out (3:00 drink / splash / lingering / tipped arrows; redstone extends it). The existing Potion of
  Immunity recipe (blood + torchflower) stays.
* **Mosquitoes really harvest Amberwood**: empty mosquitoes find oozing Amberwood logs, sip the resin and become
  amber-full (fix: it doesn't happen today in game).
* **Torchflowers and pitcher plants glow**: they keep vanilla's own textures (the user asked for the old look) and
  glow: each crop stage gives a little more light (torchflower light 15 when grown, pitcher plant 12) and their
  luminous parts render full-bright at runtime from the game's own textures (an emissive pass, like the End Bloom's
  BloomGlowModel). No vanilla texture files are copied into the mod. Harvesting: use a grown torchflower or pitcher plant with an empty hand to pick it: torchflower seeds or
  pitcher pods (1-3) drop and it goes back to a young crop (like sweet berries). Breaking still works as in vanilla.
* **Pitcher plants attract bees** (they count as flowers for bees and pollination) and mosquitoes, and give off sweet
  golden-pink scent particles (`sweet_scent`).
* **Round 3: the scent feeds crops, torchflowers guard them** (`harvester.PlantDefence`, mixins
  `PlantDefenceMixin` / `PitcherCropScentMixin`). A grown pitcher plant or mature pitcher crop keeps a scheduled block
  tick every 40-60 ticks (started on placement or when it grows up; older ones start on their first random tick). Each
  tick, with a player within 64 blocks (scheduled ticks only run in chunks near players anyway), it puffs `sweet_scent`
  from its mouth and gives `9 x 9 x 3 x period x randomTickSpeed / 4096` random spots within 4 blocks (about 9) a crop
  random tick: as many as random ticks would hit there, so crops in range (`#minecraft:crops`) grow about 2x; a crop
  that grows puffs too. randomTickSpeed 0: nothing. Bees still visit them (`#minecraft:flowers`). A torchflower (and a
  torchflower crop at age 1, its flame bud out) sets any living thing that walks into it alight for 3 s
  (`entityInside`); players unless sneaking, spectating, invulnerable or with Fire Resistance. Never villagers or
  wandering traders, tamed pets/mounts (an owner: wolves, cats, horses, Harvesters) or tamed sniffers, bees, fire-immune
  mobs, or items. Mosquitoes still burn for 8 s within a block of any torchflower. Tooltips on torchflowers, their
  seeds, pitcher plants and pods say so. Tests: `pitcherPlantsSpeedUpNearbyCrops`, `torchflowersBurnTrespassersButNotFarmers`.
* **Sniffers water crops**: a tamed sniffer with water within 12 blocks walks over, drinks, then finds farmland near
  its owner and **sneezes** a spray over it (a sneeze animation, splash particles, a sneeze sound): farmland in a 3-block
  radius becomes fully moist and crops there get a growth tick. About once a minute.

## The Harvester (a new dinosaur, Amber Age)
* `harvester`: a big, gentle prehistoric herbivore. Redesigned in round 2 (docs/ROUND_2.md section 6): a **two-legged
  dinosaur like a therizinosaur**, blue and purple plumage, a deep body carried tipped up on two strong legs, a long
  neck, a small head whose face is a harvester (a broad scoop of a beak with comb ridges and horn tines), and long arms
  ending in huge sickle claws fanned like a harvester's reel. It is extinct: it does **not** spawn naturally.
* **Reviving it**: find a **Harvester Egg** (`harvester_egg`, a block like the sniffer egg). They are super rare:
  brushed out of suspicious sand and gravel (about 1 in 150 brushes) and sealed inside the amber blocks of Dig Sites
  (about 1 in 40 of those, as a new `egg` inclusion that drops the egg when the amber breaks). A placed egg only
  develops while **submerged in water** (water above it, or waterlogged); it cracks in three stages over about 20
  minutes (faster on moss, like sniffer eggs) and hatches a baby Harvester that grows up like other animals.
* A Harvester hatched near a player starts tame to that player; others are tamed with pitcher plants (1 in 3 per plant). Tamed: follows, sits, can be **ridden with a saddle** (walks,
  jumps 1.5 blocks) and wears a **chest** like a donkey (15 slots).
* **Harvests crops**: a tamed Harvester left near farmland (not sitting, not ridden) crops mature wheat, carrots,
  potatoes, beetroots, nether wart, melons, pumpkins, sweet berries, torchflowers and pitcher plants within 16 blocks of
  where it was left, replants them, and puts the harvest into its chest (or drops it when it has none or it's full).
  It rakes the crop in with its claws, an armful at a time (`rake`): everything ripe within its claws' sweep, about
  2.6 blocks wide, 1.1 to 2.1 blocks in front of it.
* **Herds animals**: while ridden, its lowered claws plough the animals in front of it along the way it walks, so you
  can drive herds into pens.
* **Threat display**: hurt by anything but its owner, or with a monster within 6 blocks (checked once a second), an
  adult that isn't ridden or sitting rears up with its arms flung wide, crest raised, and roars (2 s, standing its
  ground); at the peak the monsters within ~4.5 blocks are thrown back and cowed (Slowness II and Weakness, 4 s). Not
  again for 10 s. Babies flee instead.
* **Preening**: left idle it combs its flight feathers now and then.
* Drops nothing special (leather 1-3). Model (round 2): density 2, texture 512 x 512 (256 units), cards for the
  feathers, ruffs and the comb (draw `entityCutoutNoCull`). About 3.7 blocks to the top of the head, 4.4 to the crest
  tip; hitbox 1.8 x 2.8, eye height 2.6, the rider's seat at y 2.6, 0.31 back (the `rider` locator). Bones: `body`
  (root, the pelvis), `torso` (tipped up 16 degrees; rearing turns it), `neck_0..2`, `head`, `bill`, `jaw`, `crest`,
  `eye_l/r` (flat eye cards, squashed to blink), `arm_l/r`, `forearm_l/r`, `hand_l/r`, `claw_{l,r}{0,1,2}_{0..3}` (the
  blades), `thigh_l/r`, `shin_l/r`, `tarsus_l/r`, `foot_l/r`, `tail_0..2`, `chest_l`, `chest_r` (shown with a chest),
  `saddle` (shown when saddled), `rider`. Clips: `idle` (4 s), `walk` (1.4 s, feet planted by IK: an 18 px stride),
  `run` (0.8 s, 30 px), `graze` (1.5 s, also when fed), `rake` (1.0 s, harvesting), `shove` (0.8 s, herding),
  `threat` (2.0 s), `preen` (3.0 s), `sit` (resting on its belly, looped). Sounds: `entity.harvester.threat|rake|preen`
  join the old ones.
* **Round 3 joint pass (no unconnected parts)**: every limb, neck, tail and blade segment now uses one lateral frame
  (the forearms, hands, top neck segment, tail and two claw tips were twisted a quarter turn, so their x keys swung them
  sideways and the claw tips bent the wrong way), reaches back into its parent by about half its depth and ends on the
  next joint; the forearm, tarsus and top neck segment run into the hand, foot and head (the feet hovered 1.1 px).
  Feather/fur cards are rooted along their face (mane, throat ruff, spine row, thigh trousers, tail fringes, capes,
  coverts had floated up to 4 px off); crest plumes narrow to quills set into the crown; the blanket lies on the back
  and runs into the skirts (it was buried inside the torso); chests touch the hips, their strap runs down the outside
  (it stood up in the air); the cantle sits on the seat. `threat` flings the arms wide and high and `sit` folds them
  against the chest with the corrected frames; the tail sways sideways (it used to roll). The renderer's head look now
  turns the neck base (yRot) and the head (zRot/yRot mix) instead of counter-turning `neck_1` and rolling the head
  ~27 degrees; `spine_0/1` hide while saddled. A sampling checker over every clip, the clip stacks the game plays and
  the head look finds no part off its parent, no card root off the body and no joint hole over 0.31 px (before: 12
  hovering parts, 21 open joints, 26 floating cards). Screenshots: `docs/screenshots/harvester_v3_fixed_*.png`.

## Blood in hexing (Hexes & Havoc)
* The **Elixir of Greed** needs blood: the Elixir Jar brews it from a gold block only after a Potion of Blood has been
  poured in (the jar takes the blood first, then the gold).
* **Blood is a base potion**: besides the Elixir of Greed, the Potion of Blood is the base for Instant Damage and
  Regeneration in the brewing stand: Potion of Blood + fermented spider eye -> Potion of Harming; Potion of Blood +
  ghast tear -> Potion of Regeneration (the vanilla potions, which then extend/strengthen as usual). The vanilla
  recipes stay too.
* **Blood instead of yourself**: the Hexing Table gets a third slot for Potions of Blood. A lesser hex can take 1
  Potion of Blood instead of hexing you; a sin hex always needs 1 Potion of Blood, and takes 2 more instead of hexing
  you. With no blood offered, you are Hexed as before.

## Rails (Winter Express)
* **Booster Rails** are nerfed and buffed: they only run when a **redstone block** powers them (touching the rail or
  directly under it; levers, torches and dust do nothing), and then they push far harder than a powered rail (about 3x
  the speed gain, up to the cart's top speed).
* **Switch Rail** (`switch_rail`, new): a Y-junction for splitting paths. Placed where a track forks, it sends carts
  straight on when unpowered and onto the branch (left or right, set by where you place it) when powered. Whole trains
  follow their leader's route. Recipe: 6 iron + a rail + a redstone torch -> 2 (8 since round 2).

* **Coaster Loop** (removed in round 2, docs/ROUND_2.md section 4; old loops load as air): a full **360-degree vertical loop**. Placed in line with coaster rails, it
  shows a complete 3D loop of coaster track (radius 3 blocks, made of the 3D coaster rail pieces, rendered by the block)
  rising from it. A cart that enters fast enough (about 0.8 blocks/tick, e.g. off Booster Rails) rides all the way
  round, upside down at the top with its rider, and comes out the far side at the same speed; too slow and it falls back
  out of the loop. Whole trains loop one car after another. Recipe: 8 coaster rails round an iron block.

* **Every rail is 3D track** (the user's choice): vanilla's own rails are replaced by the new 3D track style through
  resource overrides of their blockstates and models (our own models and textures, no vanilla art copied):
  * **Rail**: the plain 3D track (steel rails, ties, the spine beam below when nothing is underneath), all 10 shapes.
  * **Powered Rail**: gold-plated ties and a redstone strip down the middle that glows when powered.
  * **Detector Rail**: a sensor plate between the rails with a lamp that lights when a cart is on it.
  * **Activator Rail**: red-trimmed ties with a fork that flips and lights when powered.
  * The Winterworks rails get matching 3D versions: Booster (its redstone-block plate), Lift, Trap, Drop (and open),
    Switch. The Coaster Rail stays the free-floating coaster piece.
  * Item icons show the 3D pieces. Behaviour is unchanged; only the look.

## 3D icons
* Blocks and items that have a 3D model show that model as their inventory icon too: the Hexing Table, Soul Tank,
  Elixir Jar and Hex Core, the locomotives and carts, the Snow Globe, and every new End block/item with a 3D model.

## Potions
* Every potion in the mod comes as drink, splash and lingering (vanilla brewing with gunpowder and dragon's breath),
  as tipped arrows, and in levels where it makes sense: long (redstone) and strong (glowstone) for Ramming, Immunity
  (long), Burning (long and strong), Decay (long and strong). All of them appear in the creative tabs.
* **Potion of Decay** (`decay`): awkward potion + Wither Bone. Gives the Wither effect (0:40; long 1:30; strong II 0:20).

## Cursed books and cursed gear (Hexes & Havoc)
* Enchanted books carrying a curse (any of ours, Binding or Vanishing) get their own **cursed book** textures instead of
  vanilla's enchanted book, in the same book form (violet with a soul flame for a curse, crimson with a horned gold eye
  for a sin), and every cursed item gets a new **soul glint**: three souls in soul-fire teal rising through soft
  swirls instead of the purple shimmer. The new art has no black outlines.
* The **elixir** items (bottle, Soul Elixir, Elixir of Greed, Cursed Elixir) get vanilla-style potion-bottle icons.

## The End
* **Phantoms are locals in the End**: they spawn in the outer End (our biomes and the vanilla highlands/midlands) in
  small flocks, regardless of insomnia.

## The Soul Bull (a new Nether mob)
* `soul_bull`: a bull that is a completely black skeleton, kept alive by soul fire burning inside its ribs and skull
  (blue flames in the eye sockets). Spawns in **Soul Sand Valleys** (herds of 1-3); sometimes a **Wither Skeleton
  rides it** (a jockey).
* Wild ones are hostile: they **ram**, catch you on their horns and **pin** you (held 1.5 s), dealing **soul fire**
  damage (it sets you alight with soul fire).
* Its **health is its soul energy**. Water and rain hurt it, like a blaze.
* **Drops** its **Soul Bull Skull** (always) and 1-3 **Wither Bones** (`wither_bone`). Wither Skeletons also drop a
  Wither Bone 25% of the time.
* **Taming**: a wild bull below half health can be tamed by feeding it a soul torch, soul lantern or soul campfire
  (1 in 3). Or **revive** one: place a Soul Bull Skull on soul sand in the middle of lit soul fire (soul fire on the
  4 sides at least); its eye sockets ignite. Then use 10-15 Wither Bones on it (the number is rolled per skull; each adds
  bones round it); the last one rebuilds the bull, alive and tamed to you.
* **Rising text** (round 3): whenever a bull rises (the skull ritual, or a summon such as the Piglin Witch's) every player
  within 32 blocks sees "The Soul Bull rises" on the action bar in soul-fire teal (`SoulBull.startRevive`). Before this,
  the ritual's last bone showed nothing at all (the bone counter returned early) and summons had no text.
* Tamed: it takes **horse armour** and a **saddle** and can be ridden. While riding, a **soul bar** replaces the
  experience bar and shows its soul energy (= its health). Its **ram** (the jump key, charged like a horse jump) charges
  forward, pinning and soul-burning what it hits, and costs a lot of soul energy.
* **Riding burns soul** (round 3): a ridden bull loses soul energy all the time, faster on the move: standing still a
  full bar lasts about 90 s, walking or galloping about 50 s (1.8x), charging, ramming or pinning about 20 s (4.5x, on top
  of the ram's own cost). It never drains below 5% (the rider is warned once: "Its soul fire gutters low").
* **Soul Bull armour** (round 3): Iron, Golden and Diamond Soul Bull Armor (armour 5, 7, 11), shapeless from the
  matching horse armour and two Wither Bones; vanilla horse armour still fits and looks the same. Worn, it is riveted
  plate in vanilla horse armour's shading language (a chanfron with a ridge, a crinet of lames, a peytral, upright flank
  lames and a crupper: examples/src/soul_bull.py "armour variants"); the icons are 16 x 16 originals in the manner of
  vanilla's horse armour icons (examples/src/soul_bull_armor_icons.py).
* **Armoured variant**: blackened, gilded blackstone plates bolted to its bones (more armour, +50% health). Armoured
  bulls are seen with **piglins**: round bastion remnants and in Hex Fortress pens (sometimes a piglin or brute rides
  one). The **unarmoured** wild bulls of the Soul Sand Valleys are the ones **Wither Skeletons** ride. The bones of every Soul Bull are the colour of
  a Wither Skeleton's (dark charcoal greys), not pure black.
* **Milking**: use an Elixir Bottle on a tamed Soul Bull to draw a **Soul Elixir** from its soul fire; it costs a
  quarter of its soul energy (it refuses below a quarter).
* **Soul bottles** (round 3): use a Soul Elixir (the mod's soul bottle) on your tamed Soul Bull to pour it back: 40% of
  its soul energy, soul flames and souls, a pouring sound, and the empty Elixir Bottle comes back. A full bull refuses.
* **Recharging**: use a soul torch, soul lantern or soul campfire on it (big refills), or let it suck the souls out of
  soul fire, soul torches, soul lanterns and soul campfires near it, which breaks or puts them out (soul fire gives a
  little, the others a lot more).
* Bones (model `soul_bull`): `body`, `ribs`, `soul_fire` (the flame inside, glow), `neck`, `head`, `jaw`, `horn_l`,
  `horn_r`, `tail`, `leg_fl`, `leg_fr`, `leg_bl`, `leg_br`, `saddle`, `rider` (locator). Clips: `idle`, `walk`, `run`,
  `ram` (1.0 s), `pin` (1.5 s), `drain` (souls flow in), `revive` (2.0 s). The skull block `soul_bull_skull` (3D, with
  lit eyes as a state).

## Sound events for this batch (namespace winterworks; registered by the Java side)
`entity.harvester.ambient|hurt|death|chomp|shove|step`, `entity.soul_bull.ambient|hurt|death|snort|ram|pin|step|drain|revive`,
`block.soul_bull_skull.ignite`, `entity.sniffer.sneeze`, `entity.player.ramming_cry`, `entity.player.ramming_wind`,
`block.frost_mauler_skull.roar`, `block.switch_rail.switch`, `item.fang_dagger.slash_left|slash_right`,
`curse.effect.lesser|sin|hidden`.

## The Pot Golem (Amber Age)
* **Fix**: building one must actually work in survival: four amber blocks in a T with a decorated pot placed on top
  becomes a Pot Golem, like an iron golem. It doesn't matter which way the pot (or the T) faces, or which block is
  placed last. Today it doesn't happen in game.
* **Four matching faces**: a head ability only works when **all four faces of the pot carry the same sherd**. A mixed
  pot still makes a golem, just without a head ability (the Echo Shard inside still gives the Echo Head).
* **The pattern glows** while its ability is active: the sherd pattern on the head is drawn full-bright in a soft
  colour per ability (the glow mask is made at runtime from the pattern texture, so no vanilla art is copied). The same
  glow shows on a **decorated pot item** whose four faces carry the same ability sherd (its inventory icon and in hand).
* **Six new head abilities** (on top of Howl and Danger), each from 4 matching sherds:
  * **Heart**: a healing aura: its owner and their pets within 8 blocks get Regeneration I.
  * **Burn**: burning fists (sets what it hits on fire) and Fire Resistance for its owner nearby.
  * **Flow**: a wind burst every 6 s that hurls enemies within 5 blocks away (like a breeze charge, no block damage).
  * **Shelter**: shields its owner: Resistance I within 6 blocks, and it steps in to block arrows aimed at them.
  * **Plenty**: vacuums up dropped items within 8 blocks into its pot (27 slots); use it with an empty hand to open it.
  * **Brewer**: throws splash potions: Healing at its owner when they're hurt, Weakness or Slowness at enemies.
* **Headshots**: the pot is the golem's head and its weak spot. A hit that lands on the head (arrows, tridents and
  other projectiles by where they strike; melee by where the attacker is looking, a ray against the head box) is a
  **headshot**: double damage, it always cracks the pot, and it shows a crit burst of pottery chips with a sharp clink.
  Body hits do normal damage and crack the pot only sometimes, as now.

## Art notes for the Java side (from the art pass)
* **Amberwood**: textures follow vanilla paths for WoodType `winterworks:amberwood` (`entity/signs/amberwood.png`,
  `entity/signs/hanging/amberwood.png`, `gui/hanging_signs/amberwood.png`, `entity/boat/amberwood.png`,
  `entity/chest_boat/amberwood.png`); blocks `amberwood_log(_top, _resin)`, `stripped_amberwood_log(_top)`,
  `amberwood_planks`, `amberwood_door_top/bottom`, `amberwood_trapdoor`, `amberwood_bloom(_top)`; items
  `amberwood_door`, `amberwood_sign`, `amberwood_hanging_sign`, `amberwood_boat`, `amberwood_chest_boat`, `amberwood_bloom`.
* **Amber**: `item/amber_shard`, `block/amber_sand_0..3`, `block/amber_gravel_0..3`; `amber_chunk` can go.
* **Coaster rail**: 3D models `coaster_rail_straight` (north_south 0 / east_west 90), `coaster_rail_ascending`
  (ascending_north/east/south/west 0/90/180/270), `coaster_rail_corner` (south_east/south_west/north_west/north_east
  0/90/180/270); the blockstate already maps them. Floating needs `canSurvive` overridden. `coaster_rail_loop_segment`
  is 19.6 px of rail centred on (8,8,8) along z with the ride surface in the plane y=8 facing +y: 16 of them at radius
  3 blocks, each turned so +y faces the loop centre, close the loop.
* **Fur armour**: vanilla layers `models/armor/fur_layer_1/2.png` (ArmorMaterial layer `winterworks:fur`).
* **Icebreaker**: 0.75 scale; hitbox 2.5 x 2.1 -> 1.875 x 1.575, eye height 1.35; new `eat` clip (1.2 s);
  `charge` (loop) holds the head low with the horn levelled; `ram` (0.8 s) thrusts and returns to rest. Don't play
  `ram` on top of `charge` (skip it while charging).
* **Frost Mauler / skull**: new eye glow parts already in the export; no Java changes needed.
* **Harvester**: `HarvesterModel`, redesigned in round 2 (see "The Harvester" above for the model, bones and clips).
* **Harvester Egg**: block models `harvester_egg_{not_cracked,slightly_cracked,very_cracked}` (sniffer-egg box) and
  `item/harvester_egg`; the blockstate (hatch 0-2) and item model are still to write. Amber egg inclusion:
  `AmberEggModel` + `entity/amber_egg.png` (register an `AMBER_EGG` layer in AmberClient and an `EGG` case in
  AmberInclusionRenderer like `seed`, fit ~0.6).
* **Hexing Table GUI** (already in `gui/hexing_table.png`): blood slot item at (74, 20) (frame at 73, 19), ghost
  blood potion at sheet (240, 64, 16, 16); the rows moved: `HexGui.ROW_X` 80 -> 95 and `ROW_W` 88 -> 73 (must change
  with the art, or the rows draw misaligned). The no-sheet fallback's 9-link chain must fit 73 px.
* `sweet_scent` particle: 5 frames, soft alpha (translucent sheet, setSpriteFromAge). `mob_effect/burning.png`.
* **Soul Bull**: `SoulBullModel` (density 2; ~2.05 x 2.6 x 4.65 blocks with horns and tail flame, the trunk and legs
  ~1.7 wide and 2.7 long, withers 2.0 blocks up, the hump's spine tips 2.6; a hitbox of about 1.7 x 2.5 fits); glow
  via `_glow` with RenderType.eyes. Textures: `soul_bull`, `soul_bull_armor_{iron,gold,diamond}` (horse armour),
  `soul_bull_armored` (the natural armoured variant). Hide `saddle` unless saddled; `rider` locator = MC model
  (0, -11.25, 3.5), seat top ~2.2 blocks. Optional: scale `soul_fire` with soul energy. Clips: idle 4.0, walk 1.2,
  run 0.6, drain 2.0 (loops); ram 1.0, pin 1.5, revive 2.0.
* **Soul Bull Skull** block: `SoulBullSkullModel` (bones `skull`, `jaw`, `horn_l/r`, `eye_fire`; ~0.5 render scale;
  hide `eye_fire` when unlit; idle 2 s loop); a renderer like FrostMaulerSkullRenderer.
* **Soul bar**: `gui/soul_bar.png` 182x25: background at v=0, full-bar frames at v=5,10,15,20 (182x5 each; frame
  (ticks/3)%4, width cropped to 182*soul/max); `gui/soul_bar_icon.png` 9x36 (4 frames at v=9i) drawn at (barX-10, barY-2).
* **Soul glint** (pixel art since Round 2, docs/ROUND_2.md section 1): `misc/soul_glint_item.png` 16x16 and
  `misc/soul_glint_entity.png` 32x16 (RGB, additive like vanilla's glint, three souls per tile, sampled nearest).
  `SoulGlint` scales item uvs by atlas size / 16 (read from the item atlas at runtime), so one glint texel is one pixel
  of a 16 px item; sprites bigger than 16 px get their glint uvs scaled by 16 / size, so the souls keep their size.
  The entity one is scaled by 2 (a texel = one pixel of a 64 x 32 armour texture). The glint only translates, in whole
  texels (souls rise a pixel at a time, sway a pixel each way).
* **Cursed books**: `item/cursed_book`, `item/cursed_book_sin` (item/generated, 32x32 and animated since Round 2);
  enchanted books carrying a curse use them via a model override. `item/wither_bone`.
* **Switch Rail**: models `block/switch_rail_{right,left}{,_on}` drawn toe-south (straight runs north; `_right`
  branches east, `_left` west); blockstate y: toe south 0, west 90, north 180, east 270. `item/switch_rail.json` exists.
  Add it to the rail colour providers (block tint 0 = RailPaint.tint; item 0xFF8A6B47) and the cutout layer.
* **Booster Rail**: art shows a redstone-block plate (dull unpowered, bright powered); same file names.

## The Hex Fortress, reworked (Hexes & Havoc)
* **Smaller, simpler and more common** (about 40 x 40, spacing about 20 chunks): a compact stronghold that looks like a
  real Nether fortress (nether-brick walls, a bridge or two on piers, corridors with fence windows, a stair tower) built
  onto a piece of bastion (blackstone, gilded blackstone, basalt). It keeps a brewing room, a wart farm, a storeroom,
  the witch's quarters and the Nether Portal.
* **The witch's crew**: **piglins and piglin brutes** walk about and **work for the witch**: brutes guard the gate and
  her quarters, piglins tend the wart, haul and brew. They are on her side: they defend her and each other and attack
  whoever attacks her. (Bartering and the gold rules still work for the piglins.)
* **Soul Bull pens**: soul-sand pens lit with soul fire holding 2-3 hostile **Soul Bulls** (sometimes armoured); you
  must defeat them to get past.
* **Golden Piglins** (her failed experiments, caged or wandering) and **weird experiments** about: caged half-turned
  creatures, bubbling cauldrons and Elixir Jars over soul fire, soul tanks wired to cages, a table with bones and a Soul
  Bull skull, potion stains. Chests hold the experiments' loot.
* **The Piglin Witch, super strong**: still neutral and still trades after an Elixir of Greed, but attack her (or her
  crew) and she fights with her **spellbook** (an open hexed book floats before her, glyphs circling): a boss bar,
  250 health, and spells:
  * **Hex bolts**: volleys of homing soul-fire bolts.
  * **Soul ring**: a ring of soul fire bursting outward along the ground (jump it).
  * **Hex**: curses you with Hexed (no natural regeneration) for 30 s, and Slowness.
  * **Potion barrage**: throws Harming, Weakness and Slowness potions.
  * **Summon**: calls her brutes, and raises a Soul Bull from a pile of bones.
  * **Blink**: when hit hard, she vanishes in smoke and reappears nearby.
  She drinks healing when low (once per fight). Killed, she drops her spellbook (a Hexed Book with a strong random
  hex) and her stash.
* Structure id stays `hex_fortress`; `/winterworks hexfortress` builds one.

## Piglins, hoglins and the Withered Commander (the Nether)
* **Brutes love the elixirs too**: piglin brutes want the Elixir of Greed and the Cursed Elixir like piglins do
  (they go after them, admire, fight for Greed, drink).
* **Turning to gold sooner**: a piglin or brute that drinks the Cursed Elixir starts gilding at once (the golden
  shimmer spreads over 20 s) and then **becomes a Golden Piglin** (a brute becomes a golden brute-sized Golden Piglin
  with a gilded axe). Golden Piglins also turn up more often (1 in 15 piglin spawns, up from 1 in 40).
* **Hoglin jockeys**: adult piglins ride adult hoglins (crimson forests, bastions, Hex Fortresses); piglins keep and use
  hoglins far more: they ride them into fights, and herd them in pens at bastions and Hex Fortresses.
* **Wither skeletons ride the unarmoured Soul Bulls** (as above).
* **The Withered Commander** (`withered_commander`, a new mob): a mini-boss of vanilla **Nether fortresses** (one per
  fortress, on a bridge crossing or courtyard), a towering wither skeleton soldier wielding a **netherite spear**,
  riding an unarmoured Soul Bull. Its look (round 4, "more soul-like, no armour, only a piece of gold"): a Wither
  Skeleton's bare charcoal bones a little larger, cracked and scarred (a scar across the skull, a plain mouth slot), with
  a soul trapped inside: soul-fire eyes, the soul burning in its ribcage and shining through cracks in the ribs, a faint
  soul-flame wisp over the skull and soul particles. A cracked horn-like brow ridge, a broken rib, tattered soul-wrap on
  the forearms, and its one piece of gold, a thin circlet.
  * Very strong: 150 health, armour 12, a boss bar; spear **lunges** (long reach, knockback, Wither II), a **sweeping
    spin**, and a **war cry** that rallies wither skeletons and blazes nearby (Strength I). Charges on its bull.
  * **When its bull dies it fights on** on foot (faster, angrier).
  * Drops 1-3 **Ancient Debris**, always its **Withered Spearhead** (the head of the Withered Javelin, below), wither
    bones and XP 150. (Until 0.4.2 it sometimes dropped a long-reach `netherite_spear`; that duplicated vanilla's
    newer spear and is gone: old saves' spears load as Withered Javelins.)
  * Model ("like the Piglin Brute and the Piglin"): the vanilla skeleton model at 1.4 x (a Wither Skeleton is 1.2),
    built in code from `HumanoidModel.createMesh` and the skeleton's limbs plus its own cubes (brow ridge, broken rib,
    the soul in the ribcage, forearm wraps and their loose ends, the wisp; client.nether.WitheredCommanderModel), drawn
    by a `SkeletonRenderer` so it walks, swings, raises its arms and rides like a skeleton; the soul fire is a
    full-bright glow layer. Texture 64 x 64 in vanilla style (tools/withered_commander.py, which also writes
    `blockbench/withered_commander.bbmodel`). Its spear is the held Withered Javelin; the lunge, spin, war cry and death
    are poses over the vanilla ones.

## The Withered Javelin (round 3: the Netherite Spear's replacement)

The Netherite Spear duplicated vanilla's newer spear. In its place the Withered Commander's weapon becomes a **javelin**
with its own way of fighting, like the mace: thrown, combo-driven, with a unique ability. Code: `nether.Javelin`
(the mechanics), `WitheredJavelinItem`, `ThrownJavelin`; client: `client.nether.JavelinClient`,
`WitheredJavelinRenderer`, `ThrownJavelinRenderer`; tests: `test.JavelinTests`.

* **Look.** Its own 3D model (round 3: `examples/src/withered_javelin.py`, model `withered_javelin`, density 4), about
  the old spear's length (42 px) but slimmer and lighter, in blaze, the Commander's wither-black netherite and gold, and
  soul fire: a **blaze-rod haft** glowing golden-orange down its core, with ember bands and tiny ember specks floating
  in its texture (emissive), wrapped at the grip in the **Gilded Binding** (crimson wound with gold wire); a **caged
  soul flame** between head and haft (a teal flame in a gold cage, emissive) trailing two gold-edged crimson ribbons;
  and the **Withered Spearhead**: a wither-skull socket with gem-like soul-fire eyes and small gold horns, and a
  slender wither-black netherite blade with gold trim, a channel of soul-fire runes and a soul-fire edge glow
  (emissive). Soul Heat makes the soul fire burn brighter and the caged flame swell, and lights the head teal. It is
  used in the hand, in flight, stuck in the ground or a wall, dropped and in item frames; the Commander keeps its own
  spear (part of its model). In slots it is a 32 x 32 icon of our own (`examples/src/withered_javelin_icons.py`), drawn
  to match: the blaze haft and binding, the caged flame and ribbons, the skull and the black-gold blade with teal
  runes, hotter per stack. The Withered Spearhead (skull socket and blade) and the Gilded Binding (a crimson sleeve
  wound with gold wire) are 32 x 32 icons too. No black outlines, no sawtooth.
* **Getting one.** Killing the Withered Commander always drops **one Withered Spearhead** (and still 1-3 Ancient
  Debris). Bastion remnant chests can hold a **Gilded Binding** (25% of treasure-room chests, 10% of the others: bridge,
  hoglin stable, other; added by loot table modification). Craft spearhead over binding over blaze rod, in one column.
  It repairs with blaze rods.
* **Throw.** Hold use to charge (0.3 s for a throw, 0.8 s for a full charge, which rings and trembles), let go to throw.
  It flies fast and flat (up to 3.2 blocks a tick, a fifth of an arrow's drop) on a soul-fire trail and sticks where it
  lands; only its thrower can pick it up, and it never despawns while it waits. Thrown hits deal 8.5 (less on a short
  charge); a melee jab deals 7.7 and drives the javelin straight out (no sword arc). (Round 4 nerf: was 10 and 9.)
* **Soul Heat (the combo).** Each hit (a strong jab or a thrown hit) within 4 s of the last adds a stack, up to 3,
  shown on the item (its icon and its 3D head glow soul-fire teal, hotter per stack) and as three small HUD pips under
  the crosshair (they pulse when a full charge is ready to spend them and blink in the window's last second). A
  **full-charge throw spends them all**: 1 sets the javelin and what it hits alight with soul fire; 2 also pierces
  through to a second target; 3 also detonates a **soul-fire burst** where it stops (up to 6.8 damage in 3 blocks,
  soul fire, knockback; never the thrower, their allies or pets; no block damage). A spending throw builds no heat.
* **The Plunge (its unique ability).** Throw it while airborne, looking steeply down: it drives straight down, you are
  pulled down after it, and you land in a **shockwave** scaled by the fall (85% of 4 damage plus 1.5 a block, up to 30;
  2.5 to 8 blocks across; knockback, the mace's dust, a ring of soul fire). That landing takes no fall damage, and you
  land on your javelin.
* **Recall.** Sneak-use with an empty main hand pulls every javelin of yours within 64 blocks home along a **chain of
  soul fire**; on the way it hurts (4) and sets alight each mob in its path once, then flies into your hand. Without
  Tether, pick it up or recall it.
* **Enchantments** (data-driven, javelin-only, `#winterworks:enchantable/withered_javelin`; from the enchanting table,
  books, trades and loot): **Tether** I-III (the recall is faster, +0.5 blocks a tick, and harder, +2 a level; at III
  it comes home by itself after a hit), **Skewer** I-III (every throw pierces one more target per level and pins the
  last in place for 1-2 s: no walking or jumping, the javelin stuck in it), **Pyre** I-III (bursts +1 block and +2
  damage a level; Soul Heat lasts 2 s longer a level), **Vault** I-II (sneak-jump to dash to your stuck javelin, up to 24
  or 40 blocks, no fall damage on the way; exclusive with Tether: `#winterworks:exclusive_set/javelin_return`). Plus
  vanilla Unbreaking and Mending.
* **Animations.** First person: the charge draws it back (vanilla's spear pose), it trembles and its ribbons stream
  when full, the jab thrusts it straight out, the empty hand reaches down after a plunge and is held out trembling
  during a recall, and a caught javelin spins into the hand. Third person (synced, everyone sees them): raised over
  the shoulder point-first while charging, the throw's follow-through, the jab, the plunge (one arm reaching down after
  it, the other flung up), the recall's outstretched arm, the catch, the vault.
* **Sounds**: re-pitched vanilla (trident throw, pierce, ground impact and return; the mace's heavy smash; explosions
  and wind bursts; soul speed; chains; netherite equip; fire and blaze breath), mapped in `assets/winterworks/sounds.json`
  by `tools/data_nether.py`. Particles are vanilla's soul fire, soul and smoke.
* **Compatibility.** The item is `winterworks:withered_javelin`; the old id `winterworks:netherite_spear` is an alias
  (`RegistryAliases`, a lookup-only mixin on MappedRegistry), so old saves keep their spears as javelins.
* Screenshots: `docs/screenshots/javelin_v2_*.png` (the round-3 model: the hotbar, held in first and third
  person, cold and with three stacks, thrown, in item frames, dropped and stuck in the ground) and the earlier
  `docs/screenshots/javelin_*.png` (held, charged, thrown with its trail, a 3-stack burst, a plunge's
  shockwave, the recall chain, the enchanting table offering the javelin's enchantments, the icons in the hotbar
  beside a vanilla trident, the Commander dropping its spearhead).
