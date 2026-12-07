# Feathers & Flight: parrots

Vanilla's parrot keeps its model, its sounds, its dancing and its shoulder riding. Winterworks adds feathers, rare
breeds, an alarm, breeding with inherited stats, and a bundle post between players. All of it is added to vanilla's
`Parrot` by mixins (`mixin/parrot/`). The logic lives in the `parrot` package and the client side in `client/parrot`.

![The ten breeds on a jungle log, a baby lutino at the end; below, close-ups of the vanilla and the rare colours](../screenshots/parrots_variants.png)

## Feathers

| item | what |
|---|---|
| `winterworks:parrot_feather` | Coloured like the parrot that dropped it. The colour is the `minecraft:dyed_color` component (RGB), and the icon is tinted from it. |
| `winterworks:golden_feather` | Dropped only by golden parrots. Uncommon rarity. |

* **Drops:** a parrot drops 0-2 feathers when it dies, plus 0-1 more per Looting level. They are added to vanilla's
  parrot loot table as a new pool (`LootTableEvents.MODIFY`). The loot function `winterworks:parrot_feather_colour`
  colours them from `this_entity`, or swaps them for golden feathers if the parrot is golden. Vanilla's own feather
  drop is unchanged.
* **Shedding:** every 10-20 minutes an adult parrot that is not on a delivery drops one feather. It works like a
  chicken laying an egg, with a soft "plop" (subtitle "Parrot sheds a feather").
* **Colours:** red `#E8221C`, blue `#1F3FD6`, green `#86C514`, cyan `#1FB8F2`, gray `#A3A3A3`, albino `#F2F0EA`,
  lutino `#F7D93A`, hyacinth `#2E3BA6`, scarlet `#C8142E` (from `ParrotBreed`). The tooltip names the breed.
* **Fletching:** the fletching area owns the tags `winterworks:fletching/parrot_feathers` and `/golden_feathers`.
  This area only makes the items.
* **Creative:** all nine colours, the golden feather and a bundle are in the Winterworks tab. A red feather and the
  golden feather are also in Ingredients, after the vanilla feather.

![The nine feather colours, the golden feather, vanilla's feather and a bundle in a chest](../screenshots/parrots_feathers.png)

**The icon** follows `docs/ICON_STYLE.md`. It is 16 x 16 with hard alpha. A diagonal quill runs from bottom left to
top right, with a lit leading vane and a broad trailing vane. The outline is selective: a shade tone on the top-left
edge and a darker rim on the bottom-right edge, never near-black. The model (`item/parrot_feather`) stacks four white
masks with tint indexes 0-3 (mid, shade, light, rim) and an untinted ivory quill (`layer4`). The four tones come from
the dyed colour (`ParrotFeatherColors`, the same maths as `ramp` in `examples/src/winterworks_parrot_art.py`):

* lights shift warm and shadows shift cool;
* white and gray feathers get lavender shadows;
* dark or saturated colours have their rim value raised until its luma is at least 50 (pure blues are also washed out
  a little).

Any dyed colour, including one from a data pack, therefore gets a ramp that follows the rules. The golden feather is
its own texture: polished gold with a gilded shaft and a twinkle. `tests/test_winterworks_parrots.py` checks all of
the following:

* the textures are exactly what the script draws;
* every breed colour passes the edge rules;
* the masks cover the feather exactly once.

## Rare breeds

| breed | looks | vanilla variant underneath |
|---|---|---|
| albino | white all over, lavender-grey shadows, pink beak and feet, red eyes | gray |
| lutino | buttercup yellow, pale face, orange cheek | yellow-blue |
| hyacinth | deep cobalt with yellow eye rings and cheeks, a dark beak | blue |
| scarlet | scarlet with blue wings, a pale beak | red-blue |
| golden | metallic gold with a pale crest and gold twinkles around it (`parrot_glint` particle) | yellow-blue |

* **Textures:** each breed has its own 32 x 32 texture in vanilla's parrot UV layout
  (`textures/entity/parrot/parrot_<breed>.png`). They are drawn tone by tone in
  `examples/src/winterworks_parrot_art.py`. Vanilla's textures were used only to study the layout; no pixel is copied.
* **Storage:** the breed is a synced byte. It is saved as `WinterworksParrot.Breed`, and vanilla's `Variant` is set
  to the base colour above. Clients or data packs that only know vanilla therefore still see a sensible parrot.
* **Shoulders:** a rare parrot keeps its texture when it rides a shoulder (`ParrotOnShoulderLayerMixin`).
* **Wild spawns:** in a jungle, 0.4 % of spawned parrots are golden and 2 % are one of the four rare colours. Outside
  jungles both chances are halved.
* **Inheritance:**
  * a chick takes one parent's colour;
  * one chick in 40 mutates to a random rare colour (never golden);
  * golden x golden always gives a golden chick;
  * golden x any other gives a golden chick 10 % of the time, and otherwise the other parent's colour (which can
    still mutate).

## Breeding, babies and stats

* **Breeding:** parrots breed like horses. Both must be tamed and not sitting, and each is fed its food: seeds for
  normal parrots, golden carrots (and nothing else) for golden ones. Each parrot then shows hearts and looks for its
  mate (`BreedGoal`).
* **Golden parrots:** a wild golden parrot turns seeds down with a head shake. It is tamed only with golden carrots,
  each with a 1 in 3 chance.
* **Babies:** the chick belongs to its parents' owner. It takes 20 minutes to grow up, which feeding speeds up. It is
  drawn at 60 % size with a bigger head. Until it grows up it can't ride a shoulder, carry a bundle or learn a note.
* **Stats:** each parrot has its own stats, rolled in the wild (usually near the lower middle of the range):

  | stat | range |
  |---|---|
  | flight speed | 0.55-1.15 blocks/tick (11-23 blocks/s) |
  | delivery range | 400-3000 blocks |
  | health | 3-6 hearts |

  A chick gets its parents' mean, moved by up to half of (their difference + 30 % of the range). Two fast parents
  therefore usually have a fast chick, and an odd one can beat both. The flight speed also scales the parrot's vanilla
  flying attribute.
* **Checking stats:** the owner sneak-right-clicks with an empty hand. The action bar shows breed, speed, range,
  hearts and "knows n of 3 notes". The chat lists the notes it knows and whose they are.

## The alarm

A parrot screams at anything unfamiliar nearby. A scream is a shrill re-pitched parrot cry, a small "!" over its head
(`parrot_alarm`) and a startled hop.

* **Tamed parrots** scream at players who are not their owner or trusted, and at monsters, within 12 blocks.
* **Wild parrots** scream only at monsters, within 8 blocks.
* **Not counted as unfamiliar:** pets of the owner or of a trusted player.
* **Cooldown:** after a scream the parrot waits 5 s. It screams at the same intruder again only after 30 s.
* **Cost:** each parrot looks once a second (staggered across parrots), and only while a player is within 32 blocks.
* **Trust:** the owner feeds the parrot while the other player stands within 4 blocks of the owner. Both players get
  a message and the parrot shows hearts. A parrot remembers up to 16 trusted players. A recipient it has learned is
  trusted too.

## The bundle post

![Learning a note: the parrot mimics the note block's note, then sings a confirming run and nods](../screenshots/parrots_note_learning.png)

1. **Give it a bundle.** The owner right-clicks the tamed parrot with a bundle. The parrot holds it in its feet, where
   it is drawn (`ParrotBundleLayer`). A parrot holding a bundle can't ride a shoulder. To take the bundle back, the
   owner right-clicks with an empty hand while the parrot is at home. Bundles are experimental in 1.21.1, so
   Winterworks adds a recipe for them (string over leather) and lists them in its creative tab.
2. **Register a recipient.** The recipient plays a note block within 16 blocks of the parrot, with a left click or by
   tuning it. Parrots riding shoulders nearby hop down to listen.
   * **Who can teach it:** the recipient must be a player the owner trusts, or the owner must be within 16 blocks to
     introduce them. Otherwise the parrot shakes its head. The owner can't teach their own parrot a note; the owner is
     who it comes home to.
   * **Confirming:** the parrot mimics the exact note (instrument and pitch, as the note block plays it) 8 ticks
     later, with a bob of its head. It then sings a confirming run of the major third, fifth and octave above that
     note, with note particles, nodding along. The recipient sees "learned your note" and the owner is told too.
   * **Pitch:** mob-head instruments have no pitch, so only the instrument counts for them.
3. **The three-note memory.** A parrot remembers three notes, each a recipient with an instrument and a pitch.
   * **Decision: a fourth note replaces the oldest.** Refusing new notes would make a parrot useless once it was full,
     and the owner can't clear its memory any other way. The owner is told which recipient was forgotten.
   * A player has one note per parrot, so learning a new note replaces their old one.
   * A note calls one player, so if someone else teaches a note the parrot already knows, it now calls them.
4. **Send it.** The owner plays that note within 16 blocks. The nearest of the owner's parrots that knows the note
   and carries a bundle sings it back and flies off. If the parrot knows the note but has no bundle, it sings and
   shakes its head. The parrot also shakes its head and stays home when the delivery can't happen:
   * **offline:** the recipient is not online;
   * **elsewhere:** the recipient is in another dimension, or spectating;
   * **too far:** the recipient is beyond this parrot's range;
   * **busy:** 16 parrots are already flying on the server.

   The owner sees the reason.
5. **The flight.** The parrot flies straight towards the recipient at its own speed, 6 blocks above the highest
   ground at its position and 6 and 14 blocks ahead. It descends in the last 48 blocks.
   * **Chunk loading:** the parrot keeps only its own chunk and the chunk 16 blocks ahead loaded. Each is a short
     region ticket, just enough to tick entities, renewed each second and expiring 3 s after the parrot stops renewing
     it. If the chunk ahead is not ready, the parrot hovers until it is.
   * **Restarts:** flights are written to a small saved-data file (`winterworks_parrot_flights`). After a restart
     their chunks are loaded for 15 s so the parrot can carry on.
6. **Delivering.** Within 14 blocks of the recipient (and less than 20 blocks above or below), the parrot pathfinds
   to them. It hovers beside them for 2 seconds, then drops the bundle at their feet. Only the recipient can pick it
   up, and it never despawns. The recipient can also right-click the parrot at any point to take the bundle straight
   into their inventory.
7. **Coming home.** The parrot flies back to its owner, or to the spot it left from if the owner has gone. If the
   owner is shut in, it teleports to them as tamed pets do. Back home, it sits if the owner isn't there. The owner is
   told it is back.
8. **Recipient unreachable.** If no path reaches the recipient (a house, a cave, a deep mine more than 20 blocks
   down), the parrot goes to the nearest spot it can reach: the end of its best path, or the open sky above them.
   * **Announcing:** it screams once and the recipient gets "brought you a bundle and waits outside for 5 minutes".
     It calls again every 30 s and checks every 3 s whether they have come out.
   * **Collecting:** the recipient can come out (the parrot then delivers as usual) or right-click it.
   * **Timeout:** after 5 minutes the parrot flies home with the bundle, shakes its head and tells its owner.
9. **The bundle is never lost.** A parrot that dies drops the bundle it carries. A failed delivery brings the bundle
   home, still in its feet.

![A parrot with a bundle in its feet, cruising to its recipient](../screenshots/parrots_bundle_flight.png)

## Sounds

All parrot sounds are re-pitched vanilla sound files, so there is no new audio. They are mapped in `sounds.json` by
`tools/data_parrots.py`:

| event | vanilla files (pitch) |
|---|---|
| `entity.parrot.scream` | parrot hurt1/hurt2/idle5 (1.55-1.7) |
| `entity.parrot.call` | parrot idle1-3 (1.3) |
| `entity.parrot.grumble` (head shake) | parrot idle4/idle6 (0.7) |
| `entity.parrot.deliver` | bundle drop_contents1 (1.2), parrot idle2 (1.5) |
| `entity.parrot.shed` | chicken plop (1.6) |

The mimicked notes are the note block's own instrument sounds at the note's pitch.

## Files

* **Common** (`dev.lowpix.winterworks.parrot`):
  * `ParrotFeature` (init, loot, death drop, creative tabs);
  * `ParrotBreed`, `ParrotStats`, `ParrotData` (memory, trust, delivery state, saved with the parrot);
  * `ParrotLogic` (spawning, breeding, shedding, the alarm, right-clicks);
  * `ParrotPost` (notes and the delivery state machine);
  * `ParrotFlights` (saved flights);
  * `ParrotDeliveryGoal`, `ParrotFeatherItem`, `ParrotFeatherColors`, `ParrotFeatherFunction`, `ParrotItems`,
    `ParrotSounds`, `ParrotParticles`, `WWParrot` (what the mixin adds to `Parrot`).
* **Mixins** (`mixin.parrot`):
  * `ParrotMixin`;
  * `NoteBlockMixin` (a played note reaches the parrots);
  * `PlayerShoulderInvoker`;
  * client: `ParrotRendererMixin`, `ParrotModelMixin` (head shake, nod, baby head), `ParrotOnShoulderLayerMixin`,
    `ParrotBabyScaleMixin`.
* **Client** (`client.parrot`): `ParrotClient`, `ParrotBundleLayer`, `ParrotAlarmParticle`, `ParrotGlintParticle`,
  and `ParrotShots` (dev-only screenshots: `-Dwinterworks.parrotshots=all`).
* **Data:** `tools/data_parrots.py` (item models, particles, sounds, the bundle recipe, the GameTest field,
  `lang/parrots.json`).
* **Art:** `examples/src/winterworks_parrot_art.py`. `--preview DIR` writes 3D turnarounds and an 8x icon sheet.

## Tests

`test.ParrotTests` (`./gradlew runGametest`):

* **Feathers:** they drop in the parrot's colour, golden parrots drop golden feathers, and shedding works.
* **Breeds:** rare breeds save, inherit and mutate rarely, and stats inherit within bounds.
* **Breeding:** tamed parrots breed babies that can't ride shoulders.
* **Golden rules:** golden carrots only, taming, golden x golden, and golden x normal about 10 %.
* **Memory:** the three-note memory (oldest forgotten, one note per player, one player per note, saved).
* **Learning:** learning from a trusted player through a real note block. A stranger can't teach without the owner,
  and neither can the owner.
* **Alarm:** strangers, trusted players, monsters and wild parrots.
* **Delivery:** learn, give the bundle, send with the note, fly, deliver at the feet, fly home.
* **Unreachable recipient:** wait outside a sealed hut, scream, time out, bring the bundle home.
* **Errors:** a right-click hand-over by the recipient (and not by the owner mid-delivery); head shakes for offline
  and out-of-range recipients; a dead parrot drops its bundle.

Tests that play notes or fly get a batch of their own, so no other test's parrot hears them.
`tests/test_winterworks_parrots.py` checks the art.
