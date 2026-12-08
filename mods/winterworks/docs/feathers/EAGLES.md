# Feathers & Flight: eagles

Bald eagles: they patrol the skies over mountains, windswept hills, taiga and savanna, stoop on rabbits, chickens and
anything that threatens them, and nest on treetops and high cliffs. Raise a chick from an egg, then fly it from a
Falconer's Glove.

![A bald eagle soaring](../screenshots/eagle_soar.png)
![Stooping](../screenshots/eagle_stoop.png)

## The eagle

* **Look.** A lowpix box model with a hand-painted texture at two texels per pixel (32x-pack density): rows of
  overlapping feathers with shaded bases and lit edges, shafted flight feathers, layered white on the head and tail,
  baked occlusion, a glossy bill and talons, an iris ring and catchlight, scaled feet, hue-shifted ramps of up to 8
  tones lit from the top (`examples/src/eagle.py`, exported to `assets/winterworks/lowpix/eagle.*`): a big
  square bright-white head under a heavy brow, a deep-set pale yellow eye, a massive hooked four-tone yellow bill (about
  a third of the head) with a cere and gape line, broad chocolate shoulders, a deep chest, feathered trousers, big
  yellow scaled feet with black talons, long broad wings with fingered primaries and a white wedge tail. It is drawn at
  0.78 scale: about 3 blocks of wingspan soaring and 1.2 blocks tall perched (0.55 on the glove). Chicks
  (`eagle_chick.*`) are soft layered grey-white down with a pale flat face, both eyes on it looking forward like an
  owlet's, and a dark bill. Clips: idle, preen, walk, flap, soar,
  stoop (wings swept back, talons thrown forward), strike, mantle (wings spread over a kill, played when it eats one),
  carry, sit, perch_arm, screech (beak wide, wings half open), feed; the chick has idle, cry, walk, eat and sleep. The renderer eases pitch and bank from
  the flight path and blends soaring into flapping by climb rate (`client.eagle.EagleRenderer`).
* **Spawns** in `#winterworks:eagle_habitat` (`#is_mountain`, `#is_taiga`, `#is_savanna`, the windswept biomes),
  weight 2, singly, on solid ground or leaves under open sky.
* **Wild behaviour** (`eagle.EagleEntity`, a small task machine run every tick, with any area search at most once a
  second):
  * *Soar:* circles 12-16 blocks out, about 16 above the ground over its nest or home.
  * *Hunt:* picks a rabbit or chicken within 28 blocks. It climbs above and behind the prey, stoops (up to 1.9 blocks a
    tick, steered all the way down), takes it in its talons and carries it home. A mother carries it to the nest and
    feeds her chicks (each grows a fifth); an eagle without chicks eats it.
  * *Brood:* sits on the eggs in its nest. A brooded nest incubates twice as fast.
  * *Defend:* a hostile mob within 14 blocks of the nest, or anyone who hurts it, gets repeated dives (5 damage, every
    3 s).
* **Enraged:** break a nest and the mother dives at whoever did it for two minutes (8 damage, every 1.5 s). Creative
  players are never attacked.
* **Molting:** now and then an eagle drops an eagle feather. Killed, it drops 0-2 feathers (+ Looting).

## Nests and eggs

* **Wild nests** (`eagle.EagleNestFeature`, placed features `eagle_nest_tree`, 1 chunk in 24 in the habitat, and
  `eagle_nest_cliff`, 1 in 16 in `#winterworks:eagle_cliffs`) sit on the crown of a tree at least 6 blocks tall, or on
  a cliff top at least 40 blocks above sea level with a 6-block drop beside it. Each holds 1-3 eggs and a mother
  sitting on them.
* **Nest block:** a woven stick bowl with a down lining, holding up to 4 eggs. They crack in two visible stages and
  then hatch, about 10 minutes in all (5 with the mother sitting). Eggs hatch **only** in a nest.
  * Craft: 3 eagle feathers on the top row, 3 sticks on the bottom row.
  * Breaking it drops 2-4 sticks and 1-2 feathers, smashes the eggs and enrages the mother.
* **Eggs:** a detailed 3D egg block, placed 1-4 to a block like turtle eggs. Used on a nest, an egg goes into the nest.
  * **Only a brush collects one whole**: brush a nest or eggs on the ground. Every fifth stroke (2.5 s) lifts out one
    egg and wears the brush by one.
  * Any other way of breaking them smashes them, and nothing drops.
  * Brushing a wild nest makes the chicks cry and brings the mother down on you.

![A mother on her eggs in a treetop nest](../screenshots/eagle_nest_mother.png)
![Eggs in a cliff nest and on the rock](../screenshots/eagle_nest_eggs.png)

## Chicks

* Hatched chicks belong to whoever put the eggs in the nest; chicks from wild eggs belong to no one.
* A chick gets hungry 3 minutes after its last meal and then cries for food. It also cries at once when a stranger
  (anyone but the player raising it) comes within 8 blocks, and that calls the mother down on the stranger.
* **Feeding:** raw rabbit or raw chicken (`#winterworks:eagle_food`). Each meal takes a fifth off the time it takes to
  grow up (40 minutes on its own), so five meals grow it up at once. The first player to feed a wild chick becomes
  its raiser.
* **Taming:** when the player who raised it feeds the grown eagle, each meal has a 1 in 3 chance to tame it (hearts).
  Wild eagles refuse food from anyone else. Feeding a tame eagle heals it.

![Hungry chicks crying, their mother beside the nest](../screenshots/eagle_chicks.png)

## The Falconer's Glove

Crafted from 3 leather, a string and an eagle feather (` F ` / `LSL` / ` L `).

* **Held in either hand,** that arm is held out level in front of the shoulder, like a crossbow hold, and your tame
  eagle flies to it and stands on the gauntlet's pad, facing forward, riding along. The arm stays steady while you walk
  and sneak.
* **Put away,** they take off and circle about 7 blocks above you.
* **Right-click whistles** (64 blocks, aimed along your view):
  * at a dropped item: the eagle flies out, takes it and brings it back to your inventory;
  * at a mob or player: the eagle attacks with repeated dives (8 damage, one every 2 s, for up to 30 s);
  * at anything else: the eagle comes back.
* A tame eagle never attacks its owner, the owner's pets (anything they own), their allies, creative players, or
  players PvP spares. Hurt, it strikes back at the attacker under the same rules.
* **Look.** In slots it is a 16 x 16 vanilla-style icon of a gloved fist (curled fingers with worn knuckles, the thumb
  across them, a strap with a brass rivet and buckle, a stitched flared cuff and a small feather tassel). Everywhere
  else it is a blocky undyed-leather gauntlet with no fingers, painted on a 64 x 64 texture at two texels per pixel
  in vanilla leather browns (`examples/src/winterworks_eagle_art.py`):
  * a snug sleeve over the forearm and hand, half a pixel bigger than the arm cube and closed over the fist, with
    stitched seams, creases, fine grain and scuffed knuckles, and a padded perch block on top quilted in rolled
    channels, with talon gouges;
  * a darker rolled cuff band with stitching, and a riveted strap with a brass buckle;
  * a layered feather tassel tied with cord.

  The gauntlet wraps the arm that holds it, in third person (item models `falconers_glove_gauntlet` and `_left`, put
  where vanilla's item layer puts the forearm; `mixin.client.eagle.GloveArmPoseMixin` holds the arm out) and in first
  person (`mixin.client.eagle.GloveHandRendererMixin` draws the bare arm and puts the gauntlet on it, the raised fist
  at the lower right, or lower left for the off hand). The perched eagle is drawn standing on the pad from the arm's
  own pose (`client.eagle.GlovePerchLayer` in third person), so it stays on the fist while walking and sneaking.

![Perched on the glove](../screenshots/eagle_perch_glove.png)
![The glove arm held out, from behind](../screenshots/eagle_perch_glove_back.png)
![First person, the eagle items in the hotbar](../screenshots/eagle_glove_first_person.png)

## Items

| item | id |
|---|---|
| Eagle Feather | `winterworks:eagle_feather` (dark brown, white tip) |
| Eagle Egg | `winterworks:eagle_egg` (block and item) |
| Eagle Nest | `winterworks:eagle_nest` |
| Falconer's Glove | `winterworks:falconers_glove` |
| Eagle Spawn Egg | `winterworks:eagle_spawn_egg` (chocolate and white) |

## Code and data

* Server: `eagle/` (Eagles registry, EagleEntity, EagleNestBlock and its block entity, EagleEggBlock, EagleEggItem,
  EagleEggs, FalconersGloveItem, EagleNestFeature, EagleFeature), `mixin/eagle/BrushItemEagleMixin`.
* Client: `client/eagle/` (EagleClient, EagleRenderer, FalconersGloveRenderer, GlovePerchLayer, EagleShots),
  `mixin/client/eagle/`
  (GloveHandRendererMixin, GloveArmPoseMixin), `client/lowpix/EagleModel`, `EagleChickModel`.
* Art: `examples/src/eagle.py` (models, `python examples/src/eagle.py` then `python -m lowpix mc export`),
  `examples/src/winterworks_eagle_art.py` (icons, egg and nest block models, gauntlet).
* Data: `tools/data_eagle.py` (blockstates, item models, recipes, loot, tags, worldgen, sounds, `lang/eagle.json`).
* Tests: `test/EagleTests.java` (`./gradlew runGametest`).
* Model samples: `../screenshots/eagle_model_v2_sample.png` (shape, poses, vanilla parrot comparison) and
  `eagle_model_v3_sample.png` (the two-texel texture: chick face and adult; the glove there is an earlier draft). Screenshots: `-Dwinterworks.eagleshots=all` (or `soar,stoop,perch,nest,eggs,chick`) with `./gradlew runClient`
  saves `run/client/screenshots/winterworks_eagle_*.png`.

## Sounds

All placeholders are vanilla Minecraft sounds re-pitched in `sounds.json` (no new audio files, so no outside credits):

| event | vanilla source | pitch |
|---|---|---|
| eagle ambient / screech | `mob/fox/screech1-4` | 1.3-1.5 |
| eagle hurt / death | `mob/parrot/hurt`, `mob/parrot/death` | 0.6 / 0.55 |
| eagle flap / dive | `mob/phantom/flap`, `mob/phantom/swoop` | 1.4 / 1.2 |
| eagle feed | `mob/parrot/eat` | 0.8 |
| chick ambient / cry | `mob/chicken/say` | 1.7-2.0 |
| glove whistle | `note/flute` | 1.8-2.0 |
| egg crack / break / hatch | `mob/turtle/egg/egg_crack`, `egg_break` | 1.0-1.1 |
| egg brushed out | `item/brush/brush_sand_complete` | 1.3 |
