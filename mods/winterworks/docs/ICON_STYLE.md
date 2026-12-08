# Item icon style: how Mojang draws items, in numbers

Winterworks' 2D item icons are 16 x 16, the resolution of every vanilla item, and are drawn by hand to the conventions
below. The user's verdicts that led here: the first 16 x 16 set was "drawn by a 3-year-old" (flat fills, generic
shapes), and the 32 x 32 set that followed "doesn't match Minecraft" (the wrong resolution, and still flat colour fills
inside an outline). So this file starts from vanilla's own item art, measured, and turns the measurements into rules
that the icon script and the tests check.

Vanilla was studied for technique and proportion only. No Mojang pixel is copied, traced or recoloured into our
textures; the study sheets live in the scratchpad and are never committed. A few items are vanilla's own icon on
purpose, recoloured by the game itself as it builds its texture atlas (the `paletted_permutations` source, as vanilla
does for armour trims): the Amberwood wood set (oak), the cursed and hexed books (the enchanted book) and the Wither
Bone (the bone). For those we ship only palette strips and a small mark of our own layered on top (the books' glowing
emblems, the bone's soul cracks), never Mojang's pixels (examples/src/winterworks_vanilla_icons.py).

## Sources

* The game itself: the 1.21.1 client jar's `assets/minecraft/textures/item/*.png` (from the Gradle cache), about 60
  items measured with the script's `--compare` sheet and `icon16_kit.metrics`: tools and weapons, food, mob drops,
  gems and crystals, armour, horse armour, books, bottles and potions, flowers.
* The Minecraft Wiki on Jasper Boerstra (JAPPA) and the 1.14 Texture Update: keep vanilla readable, less noise, clear
  silhouettes, a consistent top-left light, more deliberate texture than the old noisy pixels.
* The Faithful pack's texture guidelines: hue-shifted ramps, no pillow shading, keep the vanilla silhouette and angle,
  no single-pixel noise.
* Lospec's article on pixel-art outlines: selective outlines (lighter where the light hits, darker on the shaded side),
  outlines in a shade of the local colour rather than black.
* minecraft.net's own texture-update articles could not be fetched (the site returned 503), so they are not quoted.

## The numbers

Measured on the vanilla items (16 x 16, one frame):

| what | vanilla | what it means for us |
|---|---|---|
| distinct colours | 4-12, median 9 (the enchanted book 19, with its glint layer baked in) | one 4-6 tone ramp a material, two or three materials |
| fill (opaque share of the 256 pixels) | 0.18-0.62, median 0.41 | a full, readable silhouette; no tiny icon in a big empty slot |
| silhouette span (longer side) | 11-16 px | tools and long things corner to corner, round things 12-14 px |
| outline coverage (silhouette pixels darker than the inside by 20+ luma) | median 1.0 | every item is edged |
| lit edge (mean luma of top/left silhouette pixels minus bottom/right) | median +15, p10 +6 | the outline is selective: lighter facing the light |
| flat inside (share of inner pixels whose 4 neighbours are the same colour) | max 0.20, median 0 | no flat fills: the inside is always textured |
| highlight position (brightest 1/12 of pixels, rows below the centre) | median -1.3, p90 +0.5 | the light comes from above: highlights sit high |
| texture | tone changes every 1-3 px (mean run 1.1-2.5 px), 2-3 adjacent tones | texture is marks in neighbouring tones, not noise |
| hue shift along a ramp | small on organics (wood, leather, bone), large on crystals and magic | warm highlights and cooler shadows; stronger on gems |
| angle | swords, tools, rods and shards on the -45 degree diagonal, tip top right | the same for ours |
| outline value | can be as dark as luma 13-28 | ours never: the user's rule is no near-black outline (luma >= 44) |

## The rules we draw by

1. **16 x 16, one pixel a texel.** Hard alpha only (0 or 255), no anti-aliasing, no blur.
2. **Silhouette first.** Pick the vanilla item with the same job (a bone, a horn, a sword, a book, a potion, a horse
   armour) and match its scale, fill and angle; the shape itself is ours. Long things run bottom left to top right.
3. **A ramp a material.** 4-6 tones from the outline to the highlight, hue-shifted (`icon16_kit.ramp`, OKLCH): wood
   and leather warm and only a little shifted; ice, obsidian, amethyst-like gems and soul fire shifted strongly.
   Colour count lands in vanilla's range (we allow 4-18; our set runs 5-16, median 11; fill 0.18-0.65, median 0.38).
4. **Selective outline in the item's own colour.** The silhouette is the material's darkest tone on the shaded
   (bottom/right) side and a lighter tone on the lit (top/left) side. Never black or near-black: every silhouette pixel
   has luma >= 44.
5. **Light from the top left.** Highlights high on the form, the darkest tones low and right; each part shaded as a
   form (a ball, a slab, a tube) rather than pillow-shaded from its own outline.
6. **Texture, not fill.** Every material shows what it is with deliberate marks in adjacent tones: fur in locks, wood
   grain, horn growth ridges, bone with a knob at each end, stone as cobbles, metal with a bright edge and a specular
   pixel, glass as an outline with glints. No flat runs, no single-pixel noise, no dithering, no sawtooth or zigzag
   edges, no randomness anywhere.
7. **Vanilla's exceptions are ours too.** Glass bottles and flasks are hollow, so their "outline" is the glass
   itself and the empty neck counts as edge. That family is excused the rules vanilla's own bottles break, and nothing
   else is. (The books are no longer drawn: they are vanilla's enchanted book recoloured, above.)

## How the rules are checked

`examples/src/icon16_kit.py` measures an icon the way vanilla was measured (`metrics`) and lists every rule it breaks
(`problems`). The limits (`RULES`) are vanilla's range, widened slightly at the edges:

```
colours 4-18 · fill 0.13-0.66 · span 8-16 px · outline >= 0.5 · lit edge >= +2 · flat <= 0.22 · highlight <= 2.5 rows below centre
```

Against the 45 vanilla items our icons were studied beside, 35 pass every rule (the near-black check aside, which
vanilla does not keep). The 10 that don't are the bottles and the thinnest items: glass bottle and potion (hollow:
outline, lit edge), feather, string and pointed dripstone (one or two pixels wide), leather helmet and boots (lit edge
about 0), goat horn and the crossbow (outline 0.34 and 0.48), and the dandelion (fill 0.12). (Vanilla's books, with
the enchanted book's 19 colours, and its horse armour fail too; we no longer draw either.)

Ours: every frame of every icon passes `problems`, except that the four flasks are excused `outline` and `lit_edge`
(the vanilla precedent above). tests/test_winterworks_icons.py
(`Icons16Test`) runs all of it: the rules, the colour range, at most two single-pixel specks an icon, the near-black
check, the committed PNGs and .mcmeta equal to what the script draws, no randomness, and that the rules still pass at
least 65 % of the vanilla study set when the game's jar is in the Gradle cache.

## Workflow

```
python examples/src/winterworks_icons16.py                       # write every icon
python examples/src/winterworks_vanilla_icons.py                 # the recoloured ones: palettes, marks (the books' emblems), models
python examples/src/winterworks_icons16.py --no-write --only wither_bone --compare $SCRATCH   # beside vanilla, 8x and 1x
python examples/src/winterworks_icons16.py --no-write --preview $SCRATCH                    # the whole set at 8x
```

Each icon is sixteen strings of sixteen characters in tone letters (`draw(rows, palette)`), placed by hand. Draw the
silhouette, put it beside its vanilla counterparts at 1x and 8x, and redo it until it reads as if Mojang drew it; then
check it in game beside vanilla in a chest at GUI scale 3 (`-Dwinterworks.modiconshots=true`, client.icons.ModIconShots).
