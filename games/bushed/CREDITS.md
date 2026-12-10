# BUSHED credits

## Sound

Every file in `public/assets/sfx/` is made by `tools/sounds/build_sounds.py` from the recordings below (trimmed, layered, re-pitched, filtered, reverberated, loudness-normalised; recipes in `tools/sounds/recipes.json`), plus a little procedural synthesis (numpy noise, tones, thumps). Only CC0 and public-domain sources are used. Rebuild: `python3 tools/sounds/build_sounds.py fetch` then `... build` (downloads are checked against the sha256 in recipes.json).

### archive.org

| Source | Author | Licence | Used by |
|---|---|---|---|
| [American Black Bear](https://archive.org/details/AmericanBlackBear) (`usfws_americanblackbear`) | U.S. Fish and Wildlife Service | Public domain (US FWS) | `hound_growl` |
| [Common Loon](https://archive.org/details/CommonLoon) (`usfws_commonloon`) | U.S. Fish and Wildlife Service | Public domain (US FWS) | `bird_loon` |
| [Frogs Sounds](https://archive.org/details/FrogsSounds) (`usfws_frogssounds`) | U.S. Fish and Wildlife Service | Public domain (US FWS) | `animal_frogs` |
| [Wolves Howl](https://archive.org/details/WolvesHowl_571) (`usfws_wolveshowl_571`) | U.S. Fish and Wildlife Service | Public domain (US FWS) | `animal_wolves`, `bigfoot_whoop` |

### archive.org (Radio Aporee ::: Maps)

| Source | Author | Licence | Used by |
|---|---|---|---|
| [Dawn chorus (Kagawong, ON, Canada)](https://archive.org/details/aporee_32614_37493) (`ia_32614_37493`) | Matt Rogalsky | Public Domain Mark 1.0 | `bird_songbird` |
| [DawnBirds_20200502_Reveil (3785 Eagle Lake Rd, South River, ON P0A 1X0, Canada)](https://archive.org/details/aporee_50102_57160) (`ia_50102_57160`) | darren | Public Domain Mark 1.0 | `amb_forest_day` |
| [Early morning forest soundscape with White Throated Sparrow and Hermit Thrush (Pevensy Road, Strong Township, Ontario, Canada)](https://archive.org/details/aporee_67870_78562) (`ia_67870_78562`) | NAISA | Public Domain Mark 1.0 | `amb_forest_day` |
| [Great Horned Owl Duet at Canaveral Seashore (Leeper House ACA Soundscape Fieldstation)](https://archive.org/details/aporee_55185_63075) (`ia_55185_63075`) | Felix BLUME | Public Domain Mark 1.0 | `bird_owl_horned` |
| [Hermit thrush (Mikisew Provincial Park, Ontario, Canada)](https://archive.org/details/aporee_32684_37566) (`ia_32684_37566`) | Matt Rogalsky | Public Domain Mark 1.0 | `bird_thrush` |
| [Hermit thrushes (Mikisew Provincial Park, Canada)](https://archive.org/details/aporee_32701_37584) (`ia_32701_37584`) | Matt Rogalsky | Public Domain Mark 1.0 | `amb_forest_dusk` |
| [Late night summer insects (The Funny Farm, Meaford, ON, Canada)](https://archive.org/details/aporee_32988_37901) (`ia_32988_37901`) | Matt Rogalsky | Public Domain Mark 1.0 | `amb_forest_dusk`, `amb_forest_night` |
| [Light rain near pond (Taylor Creek Park, East York, ON, Canada)](https://archive.org/details/aporee_59181_67910) (`ia_59181_67910`) | James Bailey | Public Domain Mark 1.0 | `amb_rain` |
| [Lithuania, Utena, woodpecker (Lithuania, Utena, woodpecker)](https://archive.org/details/aporee_16829_19576) (`ia_16829_19576`) | alas23/sala | Public Domain Mark 1.0 | `bird_woodpecker` |
| [loons, frogs, wind, Lake Insula, boundary waters Minnesota (Lake Insula, MN, USA)](https://archive.org/details/aporee_29901_34384) (`ia_29901_34384`) | Radio Aporee ::: Maps contributor | Public Domain Mark 1.0 | `bird_loon` |
| [Luknės, Lithuania, woodpecker work (Luknės, Lithuania, woodpecker work)](https://archive.org/details/aporee_58550_67180) (`ia_58550_67180`) | alas23/sala | Public Domain Mark 1.0 | `bird_woodpecker` |
| [Shubie Stream (Shubie Park, Dartmouth, NS B2X 2M1, Canada)](https://archive.org/details/aporee_24290_28198) (`ia_24290_28198`) | Radio Aporee ::: Maps contributor | Public Domain Mark 1.0 | `amb_creek` |
| [Spring Peepers, Tree Frogs and Loons (Warbler's Roost, Ontario, Canada)](https://archive.org/details/aporee_32726_57050) (`ia_32726_57050`) | darren | Public Domain Mark 1.0 | `amb_forest_night` |
| [Utena, Lithuania, sounding pine tree (Utena, Lithuania, sounding pine tree)](https://archive.org/details/aporee_54529_62366) (`ia_54529_62366`) | alas23/sala | Public Domain Mark 1.0 | `amb_drone`, `tree_creak` |

### bigsoundbank.com

| Source | Author | Licence | Used by |
|---|---|---|---|
| [2 small dogs bark and growl](https://bigsoundbank.com/small-dogs-bark-growl-s1060.html) (`bsb_1060`) | Joseph Sardin | CC0 1.0 | `hound_snarl`, `hound_whine`, `hound_yip` |
| [Air leak](https://bigsoundbank.com/air-leak-s1486.html) (`bsb_1486`) | Joseph Sardin | CC0 1.0 | `gumberoo_deflate` |
| [Aluminum lid 20 cm](https://bigsoundbank.com/couvercle-en-aluminium-20cm-sample-s0379.html) (`bsb_0379`) | Joseph Sardin | CC0 1.0 | `pot_lid` |
| [Anvil #1](https://bigsoundbank.com/anvil-1-s3589.html) (`bsb_3589`) | Joseph Sardin | CC0 1.0 | `hound_ting` |
| [Apartment Door, Closing #1](https://bigsoundbank.com/apartment-door-closing-1-s1704.html) (`bsb_1704`) | Joseph Sardin | CC0 1.0 | `door_creak_close` |
| [Apartment Door, Opening #1](https://bigsoundbank.com/apartment-door-opening-1-s1702.html) (`bsb_1702`) | Joseph Sardin | CC0 1.0 | `door_creak_open` |
| [Apple crunched #1](https://bigsoundbank.com/apple-crunched-1-s1113.html) (`bsb_1113`) | Joseph Sardin | CC0 1.0 | `eat_crunch` |
| [Apple crunched #2](https://bigsoundbank.com/apple-crunched-2-s1114.html) (`bsb_1114`) | Joseph Sardin | CC0 1.0 | `eat_crunch` |
| [Apple crunched #3](https://bigsoundbank.com/apple-crunched-3-s3081.html) (`bsb_3081`) | Joseph Sardin | CC0 1.0 | `eat_crunch` |
| [Ax on axe wedge](https://bigsoundbank.com/ax-on-axe-wedge-s0706.html) (`bsb_0706`) | Joseph Sardin | CC0 1.0 | `axe_glance`, `hound_ting` |
| [Ax on log](https://bigsoundbank.com/ax-on-log-s0705.html) (`bsb_0705`) | Joseph Sardin | CC0 1.0 | `axe_chop`, `axe_stuck` |
| [Ax on Wood](https://bigsoundbank.com/ax-on-wood-s0536.html) (`bsb_0536`) | Joseph Sardin | CC0 1.0 | `axe_chop`, `axe_chop_hard`, `axe_glance` |
| [Balloon, inflation #1](https://bigsoundbank.com/balloon-inflation-1-s1129.html) (`bsb_1129`) | Joseph Sardin | CC0 1.0 | `gumberoo_deflate` |
| [Barking dog #1](https://bigsoundbank.com/barking-dog-s0916.html) (`bsb_0916`) | Joseph Sardin | CC0 1.0 | `hound_bark` |
| [Barking Dog #2](https://bigsoundbank.com/barking-dog-2-s2954.html) (`bsb_2954`) | Joseph Sardin | CC0 1.0 | `hound_bark`, `hound_snarl` |
| [Barking of a Spitz](https://bigsoundbank.com/barking-of-a-spitz-s0682.html) (`bsb_0682`) | Joseph Sardin | CC0 1.0 | `hound_snarl` |
| [Big Branching Fire #1](https://bigsoundbank.com/big-branching-fire-1-s0987.html) (`bsb_0987`) | Joseph Sardin | CC0 1.0 | `fire_camp` |
| [Big diesel engine](https://bigsoundbank.com/big-diesel-engine-s0967.html) (`bsb_0967`) | Joseph Sardin | CC0 1.0 | `veh_start`, `veh_stop` |
| [Bike on gravel (MTB) #1](https://bigsoundbank.com/bike-on-gravel-mtb-1-s1284.html) (`bsb_1284`) | Joseph Sardin | CC0 1.0 | `log_drag`, `log_roll` |
| [Bike on Path (MTB)](https://bigsoundbank.com/bike-on-path-mtb-s1283.html) (`bsb_1283`) | Joseph Sardin | CC0 1.0 | `veh_gravel` |
| [Blow hard #1](https://bigsoundbank.com/blow-hard-1-s1602.html) (`bsb_1602`) | Joseph Sardin | CC0 1.0 | `deer_snort`, `grunt_effort` |
| [Blow Hard #2](https://bigsoundbank.com/blow-hard-2-s1603.html) (`bsb_1603`) | Joseph Sardin | CC0 1.0 | `grunt_effort` |
| [Blow on hand](https://bigsoundbank.com/blow-on-hand-s0747.html) (`bsb_0747`) | Joseph Sardin | CC0 1.0 | `breath_cold` |
| [Body Fall #1](https://bigsoundbank.com/body-fall-1-s2452.html) (`bsb_2452`) | Joseph Sardin | CC0 1.0 | `bigfoot_step`, `bullet_hit`, `deer_stomp`, `log_thud`, `tree_fall_big` |
| [Body Fall #2](https://bigsoundbank.com/body-fall-2-s2453.html) (`bsb_2453`) | Joseph Sardin | CC0 1.0 | `bigfoot_step`, `log_thud`, `tree_fall_small` |
| [Body fall #3](https://bigsoundbank.com/body-fall-3-s2454.html) (`bsb_2454`) | Joseph Sardin | CC0 1.0 | `bigfoot_step`, `log_roll`, `log_thud`, `tree_fall_big` |
| [Body fall #4](https://bigsoundbank.com/body-fall-4-s2455.html) (`bsb_2455`) | Joseph Sardin | CC0 1.0 | `bigfoot_step`, `log_thud`, `tree_fall_small` |
| [Boiling water](https://bigsoundbank.com/boiling-water-s0149.html) (`bsb_0149`) | Joseph Sardin | CC0 1.0 | `pot_boil` |
| [Bones cracking #1](https://bigsoundbank.com/bones-cracking-s0596.html) (`bsb_0596`) | Joseph Sardin | CC0 1.0 | `bigfoot_branch_break`, `branch_break_big`, `branch_snap`, `tree_fall_big` |
| [Bones cracking #2](https://bigsoundbank.com/bones-cracking-2-s1408.html) (`bsb_1408`) | Joseph Sardin | CC0 1.0 | `branch_snap` |
| [Bones cracking #3](https://bigsoundbank.com/bones-cracking-3-s1409.html) (`bsb_1409`) | Joseph Sardin | CC0 1.0 | `branch_break_big` |
| [Bottle Caps](https://bigsoundbank.com/bottle-caps-s1392.html) (`bsb_1392`) | Joseph Sardin | CC0 1.0 | `bottle_clink` |
| [Bottle of beer, opening #1](https://bigsoundbank.com/bottle-of-beer-opening-s1390.html) (`bsb_1390`) | Joseph Sardin | CC0 1.0 | `bottle_open` |
| [Bottle of beer, opening #2](https://bigsoundbank.com/bottle-of-beer-opening-2-s1931.html) (`bsb_1931`) | Joseph Sardin | CC0 1.0 | `bottle_open` |
| [Bottle of beer, opening #3](https://bigsoundbank.com/bottle-of-beer-opening-3-s1932.html) (`bsb_1932`) | Joseph Sardin | CC0 1.0 | `bottle_open` |
| [Bottle of beer, shocks #1](https://bigsoundbank.com/bottle-of-beer-shocks-1-s1935.html) (`bsb_1935`) | Joseph Sardin | CC0 1.0 | `bottle_clink`, `bottle_set` |
| [Bottle of beer, shocks #2](https://bigsoundbank.com/bottle-of-beer-shocks-2-s1936.html) (`bsb_1936`) | Joseph Sardin | CC0 1.0 | `bottle_clink` |
| [Bottles of beer, shocks #1](https://bigsoundbank.com/bottles-of-beer-shocks-1-s1393.html) (`bsb_1393`) | Joseph Sardin | CC0 1.0 | `bottle_clink`, `bottle_set` |
| [Bread knife #1](https://bigsoundbank.com/bread-knife-1-s1247.html) (`bsb_1247`) | Joseph Sardin | CC0 1.0 | `field_dress` |
| [Breath horse #4](https://bigsoundbank.com/breath-horse-4-s1543.html) (`bsb_1543`) | Joseph Sardin | CC0 1.0 | `deer_snort` |
| [Breath of a horse #1](https://bigsoundbank.com/breath-of-a-horse-1-s0285.html) (`bsb_0285`) | Joseph Sardin | CC0 1.0 | `deer_snort` |
| [Breath of a horse #2](https://bigsoundbank.com/breath-of-a-horse-2-s0286.html) (`bsb_0286`) | Joseph Sardin | CC0 1.0 | `deer_snort` |
| [Breathless Man](https://bigsoundbank.com/breathless-man-s1103.html) (`bsb_1103`) | Joseph Sardin | CC0 1.0 | `breath_heavy` |
| [Broken twigs #1](https://bigsoundbank.com/broken-twigs-1-s1299.html) (`bsb_1299`) | Joseph Sardin | CC0 1.0 | `bigfoot_branch_break`, `branch_break_big`, `branch_snap`, `tree_fall_big`, `tree_fall_small` |
| [Broken twigs #2](https://bigsoundbank.com/broken-twigs-2-s1300.html) (`bsb_1300`) | Joseph Sardin | CC0 1.0 | `axe_pull`, `branch_break_big`, `branch_snap` |
| [Bullet case 7.62mm on concrete #1](https://bigsoundbank.com/bullet-case-7-62mm-on-concrete-1-s1367.html) (`bsb_1367`) | Joseph Sardin | CC0 1.0 | `shell_drop` |
| [Bullet case 7.62mm on concrete #2](https://bigsoundbank.com/bullet-case-7-62mm-on-concrete-2-s1368.html) (`bsb_1368`) | Joseph Sardin | CC0 1.0 | `shell_drop` |
| [Car door #1](https://bigsoundbank.com/car-door-1-s0971.html) (`bsb_0971`) | Joseph Sardin | CC0 1.0 | `veh_door_close` |
| [Car door #2](https://bigsoundbank.com/car-door-2-s1276.html) (`bsb_1276`) | Joseph Sardin | CC0 1.0 | `veh_door_close`, `veh_door_open` |
| [Car door #3](https://bigsoundbank.com/car-door-3-s1524.html) (`bsb_1524`) | Joseph Sardin | CC0 1.0 | `veh_door_open` |
| [Car hood (Closing)](https://bigsoundbank.com/car-hood-closing-s0119.html) (`bsb_0119`) | Joseph Sardin | CC0 1.0 | `veh_suspension` |
| [Car interior, 80 km/h](https://bigsoundbank.com/car-interior-80-km-h-s3098.html) (`bsb_3098`) | Joseph Sardin | CC0 1.0 | `veh_interior` |
| [Car: Difficult Start](https://bigsoundbank.com/car-difficult-start-s0872.html) (`bsb_0872`) | Joseph Sardin | CC0 1.0 | `veh_crank_fail`, `veh_start` |
| [Chainsaw #2](https://bigsoundbank.com/chainsaw-2-s0707.html) (`bsb_0707`) | Joseph Sardin | CC0 1.0 | `chainsaw_cut`, `chainsaw_stop` |
| [Chainsaw (Starting)](https://bigsoundbank.com/chainsaw-starting-s0982.html) (`bsb_0982`) | Joseph Sardin | CC0 1.0 | `chainsaw_idle`, `chainsaw_start` |
| [Chainsaw and falling tree](https://bigsoundbank.com/chainsaw-and-falling-tree-s2750.html) (`bsb_2750`) | Joseph Sardin | CC0 1.0 | `tree_fall_big`, `tree_fall_small` |
| [Chattering teeth #1](https://bigsoundbank.com/chattering-teeth-s0789.html) (`bsb_0789`) | Joseph Sardin | CC0 1.0 | `teeth_chatter` |
| [Chattering teeth #2](https://bigsoundbank.com/chattering-teeth-2-s2190.html) (`bsb_2190`) | Joseph Sardin | CC0 1.0 | `teeth_chatter` |
| [Coin in cup #1](https://bigsoundbank.com/coin-in-cup-1-s0339.html) (`bsb_0339`) | Joseph Sardin | CC0 1.0 | `cash_register`, `coins` |
| [Coin in cup #2](https://bigsoundbank.com/coin-in-cup-2-s0340.html) (`bsb_0340`) | Joseph Sardin | CC0 1.0 | `coins` |
| [Coin-Coin (Toy)](https://bigsoundbank.com/coin-coin-toy-s0364.html) (`bsb_0364`) | Joseph Sardin | CC0 1.0 | `gumberoo_boing` |
| [Coins #1](https://bigsoundbank.com/coins-1-s0193.html) (`bsb_0193`) | Joseph Sardin | CC0 1.0 | `coins` |
| [Couinement jouet #1](https://bigsoundbank.com/couinement-jouet-1-s3331.html) (`bsb_3331`) | Joseph Sardin | CC0 1.0 | `gumberoo_boing`, `gumberoo_squeak` |
| [Couinement jouet #3](https://bigsoundbank.com/couinement-jouet-3-s3333.html) (`bsb_3333`) | Joseph Sardin | CC0 1.0 | `gumberoo_deflate`, `gumberoo_squeak` |
| [Couinement jouet #6](https://bigsoundbank.com/couinement-jouet-6-s3336.html) (`bsb_3336`) | Joseph Sardin | CC0 1.0 | `gumberoo_deflate`, `gumberoo_squeak` |
| [Cow moos](https://bigsoundbank.com/cow-moos-s0546.html) (`bsb_0546`) | Joseph Sardin | CC0 1.0 | `moose_call`, `moose_grunt` |
| [Creaking Door #2](https://bigsoundbank.com/creaking-door-2-s3205.html) (`bsb_3205`) | Joseph Sardin | CC0 1.0 | `door_creak_open` |
| [Creaking door #3](https://bigsoundbank.com/creaking-door-3-s3206.html) (`bsb_3206`) | Joseph Sardin | CC0 1.0 | `door_creak_close` |
| [Creaking Door #4](https://bigsoundbank.com/creaking-door-4-s3207.html) (`bsb_3207`) | Joseph Sardin | CC0 1.0 | `door_creak_close` |
| [Creaking door #5](https://bigsoundbank.com/creaking-door-5-s3208.html) (`bsb_3208`) | Joseph Sardin | CC0 1.0 | `door_creak_open` |
| [Cries of bats](https://bigsoundbank.com/cries-of-bats-s0458.html) (`bsb_0458`) | Joseph Sardin | CC0 1.0 | `creature_distant_scream`, `dingbat_screech` |
| [Cry of Pain](https://bigsoundbank.com/cry-of-pain-s2361.html) (`bsb_2361`) | Joseph Sardin | CC0 1.0 | `hurt` |
| [Cutting board, zucchini #1](https://bigsoundbank.com/cutting-board-zucchini-1-s2068.html) (`bsb_2068`) | Joseph Sardin | CC0 1.0 | `knife_chop` |
| [Cutting Board, Zucchini #3](https://bigsoundbank.com/cutting-board-zucchini-3-s2070.html) (`bsb_2070`) | Joseph Sardin | CC0 1.0 | `knife_chop` |
| [Damaged muffler 1 (Moving car)](https://bigsoundbank.com/damaged-muffler-1-moving-car-s0676.html) (`bsb_0676`) | Joseph Sardin | CC0 1.0 | `veh_drive` |
| [Damaged muffler 2 (parked car)](https://bigsoundbank.com/damaged-muffler-2-parked-car-s0674.html) (`bsb_0674`) | Joseph Sardin | CC0 1.0 | `veh_idle`, `veh_stop` |
| [Dogs Breathing](https://bigsoundbank.com/dogs-breathing-s1547.html) (`bsb_1547`) | Joseph Sardin | CC0 1.0 | `hound_pant` |
| [Drops of water #1](https://bigsoundbank.com/drops-of-water-1-s1384.html) (`bsb_1384`) | Joseph Sardin | CC0 1.0 | `rain_drip` |
| [Drops of water #2](https://bigsoundbank.com/drops-of-water-2-s1385.html) (`bsb_1385`) | Joseph Sardin | CC0 1.0 | `rain_drip` |
| [Drops, metal pan](https://bigsoundbank.com/drops-metal-pan-s1382.html) (`bsb_1382`) | Joseph Sardin | CC0 1.0 | `rain_drip` |
| [Drumsticks #1](https://bigsoundbank.com/drumsticks-1-s1488.html) (`bsb_1488`) | Joseph Sardin | CC0 1.0 | `wood_stack` |
| [Eat a Rusk](https://bigsoundbank.com/eat-a-rusk-s0407.html) (`bsb_0407`) | Joseph Sardin | CC0 1.0 | `eat_crunch` |
| [Eating potato chips #1](https://bigsoundbank.com/eating-potato-chips-1-s1430.html) (`bsb_1430`) | Joseph Sardin | CC0 1.0 | `eat_chew` |
| [Electric circuit breaker](https://bigsoundbank.com/electric-circuit-breaker-s1092.html) (`bsb_1092`) | Joseph Sardin | CC0 1.0 | `breaker_switch` |
| [Electric kettle #1](https://bigsoundbank.com/electric-kettle-s0660.html) (`bsb_0660`) | Joseph Sardin | CC0 1.0 | `kettle_boil` |
| [Electric switch](https://bigsoundbank.com/electric-switch-s0026.html) (`bsb_0026`) | Joseph Sardin | CC0 1.0 | `light_switch` |
| [Electric transformer #1](https://bigsoundbank.com/electric-transformer-1-s0064.html) (`bsb_0064`) | Joseph Sardin | CC0 1.0 | `power_hum` |
| [Electronic switch](https://bigsoundbank.com/electronic-switch-s0025.html) (`bsb_0025`) | Joseph Sardin | CC0 1.0 | `flashlight_click` |
| [Feet in Leaves #1](https://bigsoundbank.com/feet-in-leaves-s0137.html) (`bsb_0137`) | Joseph Sardin | CC0 1.0 | `bigfoot_step`, `foot_forest` |
| [Feet in leaves #2](https://bigsoundbank.com/feet-in-leaves-2-s2889.html) (`bsb_2889`) | Joseph Sardin | CC0 1.0 | `foliage_rustle`, `log_drag` |
| [Fireplace #3](https://bigsoundbank.com/fireplace-3-s2855.html) (`bsb_2855`) | Joseph Sardin | CC0 1.0 | `fire_camp`, `fire_ember_pop`, `fire_ignite` |
| [Flag #1](https://bigsoundbank.com/flag-1-s1787.html) (`bsb_1787`) | Joseph Sardin | CC0 1.0 | `dingbat_flutter` |
| [Flashing light bulb #1](https://bigsoundbank.com/flashing-light-bulb-1-s2143.html) (`bsb_2143`) | Joseph Sardin | CC0 1.0 | `bulb_flicker` |
| [Flashing light bulb #2](https://bigsoundbank.com/flashing-light-bulb-2-s2144.html) (`bsb_2144`) | Joseph Sardin | CC0 1.0 | `bulb_flicker` |
| [Flight Bird #1](https://bigsoundbank.com/flight-bird-1-s2891.html) (`bsb_2891`) | Joseph Sardin | CC0 1.0 | `dingbat_flutter` |
| [Flight of a pigeon](https://bigsoundbank.com/flight-of-a-pigeon-s0476.html) (`bsb_0476`) | Joseph Sardin | CC0 1.0 | `dingbat_flutter` |
| [Floating Floor Squeaks](https://bigsoundbank.com/floating-floor-squeaks-s0518.html) (`bsb_0518`) | Joseph Sardin | CC0 1.0 | `floor_creak` |
| [Footstep in the Snow #1](https://bigsoundbank.com/on-snow-s0208.html) (`bsb_0208`) | Joseph Sardin | CC0 1.0 | `foot_snow` |
| [Footsteps on gravels #1](https://bigsoundbank.com/steps-on-gravels-s0510.html) (`bsb_0510`) | Joseph Sardin | CC0 1.0 | `foot_gravel` |
| [Footsteps on Gravels #4](https://bigsoundbank.com/footsteps-on-gravels-4-s3216.html) (`bsb_3216`) | Joseph Sardin | CC0 1.0 | `foot_gravel` |
| [Fridge](https://bigsoundbank.com/fridge-s1157.html) (`bsb_1157`) | Joseph Sardin | CC0 1.0 | `fridge_hum` |
| [Fridge door](https://bigsoundbank.com/fridge-door-s1158.html) (`bsb_1158`) | Joseph Sardin | CC0 1.0 | `fridge_door` |
| [Frying bath #3](https://bigsoundbank.com/frying-bath-3-s2507.html) (`bsb_2507`) | Joseph Sardin | CC0 1.0 | `pan_fry` |
| [Frying pan #2](https://bigsoundbank.com/frying-pan-2-s0144.html) (`bsb_0144`) | Joseph Sardin | CC0 1.0 | `pan_fry` |
| [Gasoline fire #1](https://bigsoundbank.com/gasoline-fire-1-s1340.html) (`bsb_1340`) | Joseph Sardin | CC0 1.0 | `fire_ignite` |
| [Gavel, 3 Blows](https://bigsoundbank.com/gavel-3-blows-s1590.html) (`bsb_1590`) | Joseph Sardin | CC0 1.0 | `wood_stack` |
| [Generator 1 kW](https://bigsoundbank.com/generator-1-kw-s0115.html) (`bsb_0115`) | Joseph Sardin | CC0 1.0 | `gen_run`, `gen_stop` |
| [Generator: Attempts to start](https://bigsoundbank.com/generator-attempts-to-start-s0761.html) (`bsb_0761`) | Joseph Sardin | CC0 1.0 | `gen_sputter` |
| [Great Page that Turns #1](https://bigsoundbank.com/great-page-that-turns-1-s0362.html) (`bsb_0362`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Great page that turns #1](https://bigsoundbank.com/great-page-that-turns-1-s0363.html) (`bsb_0363`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Growling cat #1](https://bigsoundbank.com/growling-cat-1-s1885.html) (`bsb_1885`) | Joseph Sardin | CC0 1.0 | `hound_growl`, `hound_snarl` |
| [Growling cat #3](https://bigsoundbank.com/growling-cat-3-s1887.html) (`bsb_1887`) | Joseph Sardin | CC0 1.0 | `hound_growl` |
| [Growling cat #4](https://bigsoundbank.com/growling-cat-4-s1888.html) (`bsb_1888`) | Joseph Sardin | CC0 1.0 | `hound_growl` |
| [Gun loading #1](https://bigsoundbank.com/gun-loading-1-s1988.html) (`bsb_1988`) | Joseph Sardin | CC0 1.0 | `rifle_load` |
| [Hand brake](https://bigsoundbank.com/hand-brake-s0091.html) (`bsb_0091`) | Joseph Sardin | CC0 1.0 | `veh_handbrake_off`, `veh_handbrake_on` |
| [Handbrake #3](https://bigsoundbank.com/handbrake-3-s3509.html) (`bsb_3509`) | Joseph Sardin | CC0 1.0 | `veh_handbrake_on` |
| [Handbrake, activated #1](https://bigsoundbank.com/handbrake-activated-1-s3100.html) (`bsb_3100`) | Joseph Sardin | CC0 1.0 | `veh_handbrake_on` |
| [Handbrake, released #1](https://bigsoundbank.com/handbrake-released-1-s3104.html) (`bsb_3104`) | Joseph Sardin | CC0 1.0 | `veh_handbrake_off` |
| [Horse chewing hay](https://bigsoundbank.com/horse-chewing-hay-s0497.html) (`bsb_0497`) | Joseph Sardin | CC0 1.0 | `hound_chew` |
| [Horse eats carrot #1](https://bigsoundbank.com/horse-eats-carrot-s0862.html) (`bsb_0862`) | Joseph Sardin | CC0 1.0 | `hound_chew` |
| [Industrial switch #2](https://bigsoundbank.com/industrial-switch-2-s3062.html) (`bsb_3062`) | Joseph Sardin | CC0 1.0 | `breaker_switch` |
| [Jumping on dirt road #1](https://bigsoundbank.com/jumping-on-dirt-road-1-s1837.html) (`bsb_1837`) | Joseph Sardin | CC0 1.0 | `foot_land` |
| [Jumping on dirt road #2](https://bigsoundbank.com/jumping-on-dirt-road-2-s1838.html) (`bsb_1838`) | Joseph Sardin | CC0 1.0 | `foot_land` |
| [Jumping on Grass #1](https://bigsoundbank.com/jumping-on-grass-1-s1839.html) (`bsb_1839`) | Joseph Sardin | CC0 1.0 | `foot_land` |
| [Jumping on grass #2](https://bigsoundbank.com/jumping-on-grass-2-s1840.html) (`bsb_1840`) | Joseph Sardin | CC0 1.0 | `foot_land` |
| [Jumping on wooden pontoon #1](https://bigsoundbank.com/jumping-on-wooden-pontoon-1-s1841.html) (`bsb_1841`) | Joseph Sardin | CC0 1.0 | `foot_land_wood` |
| [Jumping on wooden pontoon #2](https://bigsoundbank.com/jumping-on-wooden-pontoon-2-s1842.html) (`bsb_1842`) | Joseph Sardin | CC0 1.0 | `foot_land_wood` |
| [Liquid flowing over the soil](https://bigsoundbank.com/liquid-flowing-over-the-soil-s0563.html) (`bsb_0563`) | Joseph Sardin | CC0 1.0 | `fuel_pour` |
| [Man Breathing](https://bigsoundbank.com/man-breathing-s2195.html) (`bsb_2195`) | Joseph Sardin | CC0 1.0 | `breath_cold` |
| [Man sniffing](https://bigsoundbank.com/man-sniffing-s1095.html) (`bsb_1095`) | Joseph Sardin | CC0 1.0 | `hound_sniff` |
| [Match #1](https://bigsoundbank.com/match-s0004.html) (`bsb_0004`) | Joseph Sardin | CC0 1.0 | `match_strike` |
| [Match #2](https://bigsoundbank.com/match-2-s1271.html) (`bsb_1271`) | Joseph Sardin | CC0 1.0 | `match_strike` |
| [Metal canister](https://bigsoundbank.com/metal-canister-s0796.html) (`bsb_0796`) | Joseph Sardin | CC0 1.0 | `fuel_can` |
| [Metal drawer #1](https://bigsoundbank.com/metal-drawers-1-s0792.html) (`bsb_0792`) | Joseph Sardin | CC0 1.0 | `cash_register` |
| [Metal filing cabinet](https://bigsoundbank.com/metal-filing-cabinet-s0773.html) (`bsb_0773`) | Joseph Sardin | CC0 1.0 | `panel_door` |
| [Metal grinding #2](https://bigsoundbank.com/metal-grinding-2-s0857.html) (`bsb_0857`) | Joseph Sardin | CC0 1.0 | `stove_door_close`, `stove_door_open` |
| [Microwave Bell](https://bigsoundbank.com/microwave-bell-s1631.html) (`bsb_1631`) | Joseph Sardin | CC0 1.0 | `cash_register` |
| [Mountain stream #1](https://bigsoundbank.com/mountain-stream-1-s2754.html) (`bsb_2754`) | Joseph Sardin | CC0 1.0 | `amb_creek` |
| [Mouth Noises #1](https://bigsoundbank.com/mouth-noises-1-s0352.html) (`bsb_0352`) | Joseph Sardin | CC0 1.0 | `drink_gulp` |
| [Mouth noises #2](https://bigsoundbank.com/mouth-noises-2-s0353.html) (`bsb_0353`) | Joseph Sardin | CC0 1.0 | `drink_gulp` |
| [Mower: Attempts to start](https://bigsoundbank.com/mower-attempts-to-start-s0762.html) (`bsb_0762`) | Joseph Sardin | CC0 1.0 | `gen_pull` |
| [Newspaper page](https://bigsoundbank.com/newspaper-page-s0669.html) (`bsb_0669`) | Joseph Sardin | CC0 1.0 | `paper_rustle` |
| [Old car horn #1](https://bigsoundbank.com/old-car-horn-1-s0254.html) (`bsb_0254`) | Joseph Sardin | CC0 1.0 | `veh_horn` |
| [Old car horn #2](https://bigsoundbank.com/old-car-horn-2-s0255.html) (`bsb_0255`) | Joseph Sardin | CC0 1.0 | `veh_horn` |
| [Old car horn #3](https://bigsoundbank.com/old-car-horn-3-s0256.html) (`bsb_0256`) | Joseph Sardin | CC0 1.0 | `veh_horn` |
| [Old dog barking #2](https://bigsoundbank.com/old-dog-barking-2-s2353.html) (`bsb_2353`) | Joseph Sardin | CC0 1.0 | `hound_whine`, `hound_yip` |
| [Old switch](https://bigsoundbank.com/old-switch-s0540.html) (`bsb_0540`) | Joseph Sardin | CC0 1.0 | `flashlight_click` |
| [Pack of chips, manipulation #1](https://bigsoundbank.com/pack-of-chips-manipulation-1-s1433.html) (`bsb_1433`) | Joseph Sardin | CC0 1.0 | `bag_rustle` |
| [Pack of chips, manipulation #2](https://bigsoundbank.com/pack-of-chips-manipulation-2-s1434.html) (`bsb_1434`) | Joseph Sardin | CC0 1.0 | `bag_rustle` |
| [Pack of chips, opening](https://bigsoundbank.com/pack-of-chips-opening-s1431.html) (`bsb_1431`) | Joseph Sardin | CC0 1.0 | `bag_rustle` |
| [Paella pan, outside](https://bigsoundbank.com/paella-pan-outside-s1581.html) (`bsb_1581`) | Joseph Sardin | CC0 1.0 | `stove_door_close`, `stove_door_open` |
| [Pages that turn #3](https://bigsoundbank.com/pages-that-turn-3-s2210.html) (`bsb_2210`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Pages that Turn #5](https://bigsoundbank.com/pages-that-turn-5-s2212.html) (`bsb_2212`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Pages that turn #7](https://bigsoundbank.com/pages-that-turn-7-s2214.html) (`bsb_2214`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Pencil #1](https://bigsoundbank.com/pencil-s0221.html) (`bsb_0221`) | Joseph Sardin | CC0 1.0 | `pencil_scribble` |
| [Pencil #2](https://bigsoundbank.com/pencil-2-s3233.html) (`bsb_3233`) | Joseph Sardin | CC0 1.0 | `pencil_scribble` |
| [Pistol cocking #1](https://bigsoundbank.com/pistol-cocking-1-s1984.html) (`bsb_1984`) | Joseph Sardin | CC0 1.0 | `rifle_bolt_close`, `rifle_bolt_open` |
| [Pistol cocking #2](https://bigsoundbank.com/pistol-cocking-2-s1985.html) (`bsb_1985`) | Joseph Sardin | CC0 1.0 | `rifle_bolt_open` |
| [Pistol disarming hammer #1](https://bigsoundbank.com/pistol-disarming-hammer-1-s1994.html) (`bsb_1994`) | Joseph Sardin | CC0 1.0 | `rifle_bolt_close`, `rifle_dry` |
| [Plant a wooden picket](https://bigsoundbank.com/plant-a-wooden-picket-s1389.html) (`bsb_1389`) | Joseph Sardin | CC0 1.0 | `axe_chop_hard`, `bigfoot_wood_knock`, `log_roll`, `log_thud`, `wood_stack` |
| [Rain and thunder in a tent](https://bigsoundbank.com/rain-and-storm-in-a-tent-s0820.html) (`bsb_0820`) | Joseph Sardin | CC0 1.0 | `amb_rain_roof` |
| [Rain on car roof](https://bigsoundbank.com/rain-on-car-roof-s1293.html) (`bsb_1293`) | Joseph Sardin | CC0 1.0 | `amb_rain_roof` |
| [Rain on car windshield #2](https://bigsoundbank.com/rain-on-car-windshield-2-s1297.html) (`bsb_1297`) | Joseph Sardin | CC0 1.0 | `amb_rain_window` |
| [Rain on Puddle](https://bigsoundbank.com/rain-on-puddle-s1290.html) (`bsb_1290`) | Joseph Sardin | CC0 1.0 | `amb_rain` |
| [Raw carrot crunched #1](https://bigsoundbank.com/raw-carrot-crunched-1-s1594.html) (`bsb_1594`) | Joseph Sardin | CC0 1.0 | `eat_crunch` |
| [Repetitive squeaking #1](https://bigsoundbank.com/repetitive-squeaking-1-s3323.html) (`bsb_3323`) | Joseph Sardin | CC0 1.0 | `gumberoo_squeak` |
| [Rifle shot #1](https://bigsoundbank.com/rifle-shot-1-s2853.html) (`bsb_2853`) | Joseph Sardin | CC0 1.0 | `rifle_echo`, `rifle_shot` |
| [Rifle shot #2](https://bigsoundbank.com/rifle-shot-2-s2854.html) (`bsb_2854`) | Joseph Sardin | CC0 1.0 | `rifle_echo`, `rifle_shot` |
| [Running in the tall grass](https://bigsoundbank.com/running-in-the-tall-grass-s1844.html) (`bsb_1844`) | Joseph Sardin | CC0 1.0 | `branch_swish`, `foliage_rustle` |
| [Running in the Tall Grass](https://bigsoundbank.com/running-in-the-tall-grass-s1843.html) (`bsb_1843`) | Joseph Sardin | CC0 1.0 | `branch_swish`, `foliage_rustle` |
| [Saw Wood](https://bigsoundbank.com/saw-wood-s0559.html) (`bsb_0559`) | Joseph Sardin | CC0 1.0 | `saw_hand` |
| [Shoes in the Water](https://bigsoundbank.com/shoes-in-the-water-s0690.html) (`bsb_0690`) | Joseph Sardin | CC0 1.0 | `foot_mud` |
| [Shot of Winchester Magnum XTR](https://bigsoundbank.com/shot-of-winchester-magnum-xtr-s0397.html) (`bsb_0397`) | Joseph Sardin | CC0 1.0 | `rifle_shot` |
| [Sigh by the Mouth](https://bigsoundbank.com/sigh-by-the-mouth-s1405.html) (`bsb_1405`) | Joseph Sardin | CC0 1.0 | `sigh_satisfied` |
| [Sigh by the nose](https://bigsoundbank.com/sigh-by-the-nose-s1404.html) (`bsb_1404`) | Joseph Sardin | CC0 1.0 | `sigh_satisfied` |
| [Small bell](https://bigsoundbank.com/small-bell-s0010.html) (`bsb_0010`) | Joseph Sardin | CC0 1.0 | `shop_bell` |
| [Small gasoline engine](https://bigsoundbank.com/small-gasoline-engine-s0966.html) (`bsb_0966`) | Joseph Sardin | CC0 1.0 | `gen_start` |
| [Small waves and beach #1](https://bigsoundbank.com/small-waves-and-beach-1-s1446.html) (`bsb_1446`) | Joseph Sardin | CC0 1.0 | `amb_lake` |
| [Sniff](https://bigsoundbank.com/sniff-s0784.html) (`bsb_0784`) | Joseph Sardin | CC0 1.0 | `hound_sniff` |
| [Sound Atmosphere in a House](https://bigsoundbank.com/sound-atmosphere-in-a-house-s2458.html) (`bsb_2458`) | Joseph Sardin | CC0 1.0 | `amb_cabin`, `amb_store` |
| [Squeaker toy #2](https://bigsoundbank.com/squeaker-toy-2-s0879.html) (`bsb_0879`) | Joseph Sardin | CC0 1.0 | `gumberoo_squeak` |
| [Squeaking parquet #1](https://bigsoundbank.com/squeaking-parquet-1-s3051.html) (`bsb_3051`) | Joseph Sardin | CC0 1.0 | `axe_stuck`, `floor_creak` |
| [Squeaking Parquet #10](https://bigsoundbank.com/squeaking-parquet-10-s3060.html) (`bsb_3060`) | Joseph Sardin | CC0 1.0 | `axe_pull`, `axe_stuck`, `tree_creak` |
| [Squeaking parquet #3](https://bigsoundbank.com/squeaking-parquet-3-s3053.html) (`bsb_3053`) | Joseph Sardin | CC0 1.0 | `axe_stuck`, `floor_creak` |
| [Squeaking parquet #5](https://bigsoundbank.com/squeaking-parquet-5-s3055.html) (`bsb_3055`) | Joseph Sardin | CC0 1.0 | `axe_pull`, `floor_creak` |
| [Squeaking parquet #7](https://bigsoundbank.com/squeaking-parquet-7-s3057.html) (`bsb_3057`) | Joseph Sardin | CC0 1.0 | `axe_pull`, `floor_creak` |
| [Squeaks of trailer handbrake](https://bigsoundbank.com/squeaks-of-trailer-handbrake-s1231.html) (`bsb_1231`) | Joseph Sardin | CC0 1.0 | `veh_door_open`, `veh_suspension` |
| [Steps in the Grass, Slow](https://bigsoundbank.com/steps-in-the-grass-slow-s1253.html) (`bsb_1253`) | Joseph Sardin | CC0 1.0 | `foot_grass` |
| [Steps in the Mud](https://bigsoundbank.com/steps-in-the-mud-s0495.html) (`bsb_0495`) | Joseph Sardin | CC0 1.0 | `foot_mud` |
| [Steps in the short grass](https://bigsoundbank.com/steps-in-the-short-grass-s0854.html) (`bsb_0854`) | Joseph Sardin | CC0 1.0 | `foot_grass` |
| [Steps in the snow #3](https://bigsoundbank.com/steps-in-the-snow-3-s3363.html) (`bsb_3363`) | Joseph Sardin | CC0 1.0 | `foot_snow` |
| [Steps in the tall grass](https://bigsoundbank.com/steps-in-the-tall-grass-s1024.html) (`bsb_1024`) | Joseph Sardin | CC0 1.0 | `branch_swish`, `foot_grass` |
| [Steps on a Wooden Floor #1](https://bigsoundbank.com/steps-on-a-wooden-floor-1-s1515.html) (`bsb_1515`) | Joseph Sardin | CC0 1.0 | `foot_wood` |
| [Steps on a wooden floor #2](https://bigsoundbank.com/steps-on-a-wooden-floor-2-s1516.html) (`bsb_1516`) | Joseph Sardin | CC0 1.0 | `foot_wood` |
| [Steps on a wooden floor #4](https://bigsoundbank.com/steps-on-a-wooden-floor-4-s1518.html) (`bsb_1518`) | Joseph Sardin | CC0 1.0 | `foot_wood` |
| [Steps on the Twigs](https://bigsoundbank.com/steps-on-the-twigs-s1301.html) (`bsb_1301`) | Joseph Sardin | CC0 1.0 | `foot_forest` |
| [Strangled man #1](https://bigsoundbank.com/strangled-man-1-s1639.html) (`bsb_1639`) | Joseph Sardin | CC0 1.0 | `grunt_effort`, `hurt` |
| [Strong Wind #1](https://bigsoundbank.com/strong-wind-1-s0146.html) (`bsb_0146`) | Joseph Sardin | CC0 1.0 | `amb_wind` |
| [Strong wind and trees #1](https://bigsoundbank.com/strong-wind-and-trees-1-s1450.html) (`bsb_1450`) | Joseph Sardin | CC0 1.0 | `amb_wind` |
| [Strong wind and trees #2](https://bigsoundbank.com/strong-wind-and-trees-2-s1451.html) (`bsb_1451`) | Joseph Sardin | CC0 1.0 | `amb_wind_storm` |
| [Switch](https://bigsoundbank.com/switch-s0780.html) (`bsb_0780`) | Joseph Sardin | CC0 1.0 | `flashlight_click` |
| [Switch desk lamp](https://bigsoundbank.com/switch-desk-lamp-s0036.html) (`bsb_0036`) | Joseph Sardin | CC0 1.0 | `flashlight_click` |
| [Sword Through the Air](https://bigsoundbank.com/sword-through-the-air-s0128.html) (`bsb_0128`) | Joseph Sardin | CC0 1.0 | `axe_glance`, `axe_pull`, `axe_whoosh`, `branch_swish`, `hound_snarl`, `tree_fall_small` |
| [Thunder #1](https://bigsoundbank.com/thunder-s2718.html) (`bsb_2718`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #2](https://bigsoundbank.com/thunder-2-s3113.html) (`bsb_3113`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #3](https://bigsoundbank.com/thunder-3-s3114.html) (`bsb_3114`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #4](https://bigsoundbank.com/thunder-4-s3115.html) (`bsb_3115`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #5](https://bigsoundbank.com/thunder-5-s3116.html) (`bsb_3116`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #6](https://bigsoundbank.com/thunder-6-s3179.html) (`bsb_3179`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #7](https://bigsoundbank.com/thunder-7-s3180.html) (`bsb_3180`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Thunder #8](https://bigsoundbank.com/thunder-8-s3181.html) (`bsb_3181`) | Joseph Sardin | CC0 1.0 | `weather_thunder` |
| [Torn and creased page #1](https://bigsoundbank.com/torn-and-creased-page-1-s1225.html) (`bsb_1225`) | Joseph Sardin | CC0 1.0 | `paper_rustle` |
| [Truck engine, big accelerations](https://bigsoundbank.com/truck-engine-big-accelerations-s1147.html) (`bsb_1147`) | Joseph Sardin | CC0 1.0 | `veh_rev` |
| [Turned Page](https://bigsoundbank.com/turned-page-s0164.html) (`bsb_0164`) | Joseph Sardin | CC0 1.0 | `page_turn` |
| [Walk on Pontoon](https://bigsoundbank.com/walk-on-pontoon-s1845.html) (`bsb_1845`) | Joseph Sardin | CC0 1.0 | `foot_porch` |
| [Water flowing down a sewer #2](https://bigsoundbank.com/water-flowing-down-a-sewer-2-s2438.html) (`bsb_2438`) | Joseph Sardin | CC0 1.0 | `rain_gutter` |
| [Whistling kettle #1](https://bigsoundbank.com/whistling-kettle-1-s1351.html) (`bsb_1351`) | Joseph Sardin | CC0 1.0 | `kettle_whistle` |
| [Whoosh #4](https://bigsoundbank.com/whoosh-4-s1796.html) (`bsb_1796`) | Joseph Sardin | CC0 1.0 | `axe_whoosh`, `branch_swish` |
| [Whoosh #5](https://bigsoundbank.com/whoosh-5-s1797.html) (`bsb_1797`) | Joseph Sardin | CC0 1.0 | `axe_glance`, `axe_whoosh`, `branch_swish`, `tree_fall_small` |
| [Wind from inside #1](https://bigsoundbank.com/wind-from-inside-1-s1714.html) (`bsb_1714`) | Joseph Sardin | CC0 1.0 | `amb_cabin` |
| [Wind in the Trees](https://bigsoundbank.com/forest-wind-in-the-trees-s0904.html) (`bsb_0904`) | Joseph Sardin | CC0 1.0 | `amb_forest_day`, `amb_forest_dusk`, `amb_forest_night` |
| [Wood stove "devil"](https://bigsoundbank.com/wood-stove-devil-s0217.html) (`bsb_0217`) | Joseph Sardin | CC0 1.0 | `fire_stove` |
| [Wooden barn door](https://bigsoundbank.com/wooden-barn-door-s0538.html) (`bsb_0538`) | Joseph Sardin | CC0 1.0 | `door_shut` |
| [Wooden drawer #1](https://bigsoundbank.com/wooden-drawer-1-s1267.html) (`bsb_1267`) | Joseph Sardin | CC0 1.0 | `drawer_close`, `drawer_open` |
| [Wooden drawer, closing](https://bigsoundbank.com/wooden-drawer-closing-s1500.html) (`bsb_1500`) | Joseph Sardin | CC0 1.0 | `drawer_close` |
| [Wooden drawer, opening](https://bigsoundbank.com/wooden-drawer-opening-s1499.html) (`bsb_1499`) | Joseph Sardin | CC0 1.0 | `drawer_open` |
| [Zip #1](https://bigsoundbank.com/zip-1-s0014.html) (`bsb_0014`) | Joseph Sardin | CC0 1.0 | `zip` |
| [Zip #5](https://bigsoundbank.com/zip-5-s0626.html) (`bsb_0626`) | Joseph Sardin | CC0 1.0 | `zip` |
| [Zip #6](https://bigsoundbank.com/zip-6-s1861.html) (`bsb_1861`) | Joseph Sardin | CC0 1.0 | `zip` |
| [Zip #7](https://bigsoundbank.com/zip-7-s1862.html) (`bsb_1862`) | Joseph Sardin | CC0 1.0 | `zip` |
| [Zip #8](https://bigsoundbank.com/zip-8-s1863.html) (`bsb_1863`) | Joseph Sardin | CC0 1.0 | `zip` |

### nps.gov

| Source | Author | Licence | Used by |
|---|---|---|---|
| [Boreal Chorus Frogs (yell-ChorusFrogs.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-chorusfrogs.htm) (`nps_chorusfrogs`) | NPS/Neal Herbert | Public domain (US NPS) | `animal_frogs` |
| [Bull Elk Bugling (yell-YELLLakeElkRut20160913T004ms1.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-elk.htm) (`nps_lakeelkrut20160913t004ms1`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `bigfoot_whoop`, `creature_distant_scream` |
| [Chopping Kindling (yell-YELLChopKindling20160913T0011.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-soundscapes.htm) (`nps_chopkindling20160913t0011`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `wood_chop_kindling`, `wood_split` |
| [Chorus of Wolves (yell-YELLWolves20160111T20ms2.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-wolves.htm) (`nps_wolves20160111t20ms2`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `animal_wolves` |
| [Common Raven (nri-CommonRavenGRTE.mp3)](https://www.nps.gov/subjects/sound/sounds-common-raven.htm) (`nps_commonravengrte`) | NPS | Public domain (US NPS) | `bird_raven` |
| [Common Raven (yell-RavenBlackSandBasin.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-raven.htm) (`nps_ravenblacksandbasin`) | NPS/David Restivo | Public domain (US NPS) | `bird_raven` |
| [Coyotes Howling (yell-Coyotes.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-coyote.htm) (`nps_coyotes`) | NPS/Neal Herbert | Public domain (US NPS) | `animal_coyotes` |
| [Coyotes Howling (yell-YELLCoyotes150315.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-coyote.htm) (`nps_coyotes150315`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `animal_coyotes`, `bigfoot_whoop` |
| [Grizzly Bear (vocalizations) (yell-YELLGrizzlyBearVocalizations20160520Android1.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/grizzlysounds.htm) (`nps_grizzlybearvocalizations2016`) | NPS/Dan Bergum | Public domain (US NPS) | `bigfoot_grunt` |
| [Grizzly Bear Eating (yell-YELLgrizzlyB20160624SM3031431.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/grizzlysounds.htm) (`nps_grizzlyb20160624sm3031431`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `hound_chew` |
| [Maple Fire, late afternoon (yell-YELLMapleFire20160814T12ms.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-fire.htm) (`nps_maplefire20160814t12ms`) | NPS/Jennifer Jerrett | Public domain (US NPS) | `fire_camp` |
| [Northern Flicker (nri-NorthernFlickerYOSE.mp3)](https://www.nps.gov/subjects/sound/sounds-northern-flicker.htm) (`nps_northernflickeryose`) | NPS | Public domain (US NPS) | `bird_woodpecker` |
| [Red Fox (yell-YELLMJ23200837redfox.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-redfox.htm) (`nps_mj23200837redfox`) | NPS / Shan Burson | Public domain (US NPS) | `creature_distant_scream` |
| [Red Squirrel (yell-YELLSGYredsquirrel2004320.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-redsquirrel.htm) (`nps_sgyredsquirrel2004320`) | NPS / Shan Burson | Public domain (US NPS) | `animal_red_squirrel` |
| [Ruffed Grouse (yell-RuffedGrouse.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-ruffedgrouse.htm) (`nps_ruffedgrouse`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `bird_grouse_drum` |
| [Singing Lake (yell-YellowstoneLakeSings.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-singinglake.htm) (`nps_yellowstonelakesings`) | NPS/Jennifer Jerrett | Public domain (US NPS) | `amb_drone` |
| [Soundscape - Lake (yell-YELLLakeSoundscape20160913T01ms.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-soundscapes.htm) (`nps_lakesoundscape20160913t01ms`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `amb_lake` |
| [Splitting Wood (yell-YELLSplitLogs20160913T002.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-soundscapes.htm) (`nps_splitlogs20160913t002`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `wood_split` |
| [Spotted Bat (nri-SpottedBatYOSE.mp3)](https://www.nps.gov/subjects/sound/sounds-spotted-bat.htm) (`nps_spottedbatyose`) | NPS | Public domain (US NPS) | `dingbat_screech` |
| [Spotted Owl (nri-SpottedOwlYOSE.mp3)](https://www.nps.gov/subjects/sound/sounds-spotted-owl.htm) (`nps_spottedowlyose`) | NPS | Public domain (US NPS) | `bird_owl_barred` |
| [Squirrel (nri-SquirrelYELL.mp3)](https://www.nps.gov/subjects/sound/sounds-squirrel.htm) (`nps_squirrelyell`) | NPS | Public domain (US NPS) | `animal_red_squirrel` |
| [Wolves (yell-YELLWolvesDec252013.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-wolves.htm) (`nps_wolvesdec252013`) | NPS & MSU Acoustic Atlas/Jennifer Jerrett | Public domain (US NPS) | `animal_wolves` |
| [Woodstove (yell-YELLPealeCabinWoodstove20160914T15ms.mp3)](https://www.nps.gov/yell/learn/photosmultimedia/sounds-soundscapes.htm) (`nps_pealecabinwoodstove20160914t`) | NPS & MSU Acoustic Atlas | Public domain (US NPS) | `fire_stove` |

### opengameart.org

| Source | Author | Licence | Used by |
|---|---|---|---|
| [80 CC0 creature SFX](https://opengameart.org/content/80-cc0-creature-sfx) (`oga_rd_creature`) | rubberduck | CC0 1.0 | `hound_whine` |
| [80 CC0 creture SFX #2](https://opengameart.org/content/80-cc0-creture-sfx-2) (`oga_rd_creature2`) | rubberduck | CC0 1.0 | `grunt_effort` |

Licences: CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/); Public Domain Mark 1.0 (https://creativecommons.org/publicdomain/mark/1.0/); US federal government works (NPS, USFWS) are in the public domain in the US (17 U.S.C. 105). BigSoundBank: every sound used is marked "License CC0 (public domain)" on its page (https://bigsoundbank.com/licenses.html).

## Creatures

All creature and wildlife models, textures and animations (`src/creatures/`) are generated procedurally at runtime;
no third-party model, texture or sound files are used.

| what | source | author | licence |
|---|---|---|---|
| Anatomy library (`src/creatures/anatomy/`: control cages, Catmull-Clark creases, chart packing, pixel painter, limbs, locks) | ported from the ODDWORLD project (`src/life/anatomy`, `kit.ts`, `cage.ts`, `art/palette.ts`) | the BUSHED project owner (own code) | project-internal |
| The Axehandle Hound, Gumberoo and Bigfoot lore | William T. Cox, *Fearsome Creatures of the Lumberwoods* (1910); North American folklore | William T. Cox | public domain |
| Dingbats (`dingbat.ts`, `dingbat/`) and Granny Tamarack (`granny.ts`, `granny/`): models, painted pages, card atlases for feathers, bark strips, lichen and larch needles (`cards.ts`), dithered fog dissolve (`fade.ts`), clips and AI | procedural, written for BUSHED; the dingbat after lumber-camp "fearsome critter" yarns, Granny Tamarack an original character | the BUSHED project (own code) | project-internal |
| The six cryptids (`cryptids/`: Hodag, Squonk, Hidebehind, Agropelter and its snag, Teakettler, Snow Wasset): models, painted pages, fur pages, clips, AI | procedural, written for BUSHED; original designs | the BUSHED project (own code) | project-internal |
| Cryptid lore: Squonk, Agropelter, Snow Wasset, Hidebehind; Hodag; Teakettler | William T. Cox, *Fearsome Creatures of the Lumberwoods* (1910); the Rhinelander (Wisconsin) Hodag yarns of Eugene Shepard (1893); Henry H. Tryon, *Fearsome Critters* (1939) and lumber-camp folklore | Cox, Shepard, Tryon; oral tradition | Cox 1910 and the 1893 newspaper yarns public domain; Tryon used for folklore only (no text or art copied) |

## Humans

* `src/humans/` (people: body plan, one-draw skinned mesh and painted atlas, face expressions, blinks and talking
  mouths, hair and hats, accessories, gestures, poses, walk with IK-planted feet) is a TypeScript port of the author's
  own **Gacha Garage** people system (`didactic-broccoli/src/people/`: body, mesh, paint, face, hair, acc, gestures,
  poses, Human) and its first-person hands (`src/game/FPBody.js`, `rig.js`). Same author, code only, no assets. Bush
  clothing (plaid and wool shirts, suspenders, parkas, mackinaws, vests, toques, trapper caps, logger boots, gloves),
  beards and the NPC clips were added for BUSHED. An earlier version used lofted humans from the author's
  **Limbophobia** by way of **Blobfish**. Round 9 (ART DIRECTION v4) brings these people back in place of the
  MakeHuman heads and bodies below (which stay behind `?mhheads`), rounder and pixel-painted: their cloth and skin
  take their texel-scale detail from the same Poly Haven fabric scans and MakeHuman skin photo (CC0) credited under
  "Bodies and clothes" (`src/humans/gg/photo.ts`).
* **Heads and faces (round 7, r7-faces: `public/assets/humans/`, `src/humans/head/`).** Every person's head, face,
  eyes, eyebrows, eyelashes, hair, teeth and tongue come from **MakeHuman** (makehumancommunity.org), all released
  under **CC0 1.0** (September 2020; copyright holders at release: Data Collection AB, Joel Palmius, Jonas Hauquier;
  original targets Manuel Bastioni):
  * the base mesh `hm08` (`makehuman/data/3dobjs/base.obj`), its shape targets (`targets/macrodetails`, `head`,
    `chin`, `cheek`, `nose`, `mouth`, `ears`, `eyes`, `eyebrows`, `forehead`, `neck`) and expression units
    (`targets/expression/units/caucasian`), and the low-poly eye (`eyes/low-poly`), from
    [github.com/makehumancommunity/makehuman](https://github.com/makehumancommunity/makehuman) (`LICENSE.ASSETS.md`: CC0);
  * the system assets pack `makehuman_system_assets_cc0.zip` from
    [files.makehumancommunity.org](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/): skins
    (young / middle-aged / old, caucasian, asian, african, male and female photo-based diffuse maps), eye textures,
    eyebrows 001, 009, 010, 012, eyelashes 01 and 02, hair short02, short03, short04, ponytail01 and bob02 (cards).
  Built by `tools/blender/heads/build_heads.py` (Blender: head cut at the neck, decimated to ~3.4k triangles, sparse
  shape and expression deltas, attachments bound to the decimated head) and `make_head_textures.py` (the head's UV
  islands repacked to 1024 px, the painted scalp hair cleaned off, alpha layers for scalp hair, stubble and ruddy
  skin, greyed hair cards, a procedural strand texture for beards). Glasses, hats (knit toque, ball cap, hunting cap),
  beard and moustache shells and the knit / twill textures are procedural (BUSHED code).
* **Bodies and clothes (round 7, r7-faces pass 2: `public/assets/humans/body.*`, `cloth_*.jpg`, `body_*.jpg`,
  `src/humans/body/`).** The body is the same **MakeHuman** base mesh (CC0) below the neck, with MakeHuman's
  macrodetails, stomach and torso targets and its skinning weights (`rigs/default_weights.mhw`, CC0, (c) 2021 Data
  Collection AB, Joel Palmius, Jonas Hauquier), built by `tools/blender/heads/build_body.py`; bare skin uses the
  MakeHuman skin photos at 1024 px. Clothing detail comes from **Poly Haven** fabric scans (CC0, photographed by
  colormass, processed by Rico Cilliers; leather by Rob Tuytel): `denim_fabric_05`, `denim_fabric_03`,
  `knitted_fleece`, `cotton_jersey`, `waffle_pique_cotton`, `rough_linen`, `hessian_230`, `brown_leather`, `caban`,
  `stretch_poplin`, `poly_wool_herringbone`, `fabric_leather_02` (polyhaven.com), made into grey tiles by
  `tools/blender/heads/make_cloth_textures.py`. Plaids are woven procedurally from each look's sett. Beard and
  moustache cards (`beardcards.png`) are procedural strands.
* The arms viewer on `humans.html?arms=1` loads the props listed above (`wooden_axe.glb`, `hatchet.glb`,
  `sledgehammer_01.glb`, `vintage_flashlight.glb`, `wine_bottle_bordeaux.glb`, `handsaw_wood.glb`) when present.
* The first-person hand system and movement feel (`src/player/arms.ts`, `src/player/fp/`, `src/player/player.ts`) are
  ported from the author's own game **Gacha Garage** (`didactic-broccoli/src/game/FPBody.js` hands, grips built from
  the held object's bounds, reach-to-target taps, free hands swinging with the stride, the body walking under the
  camera with head and arms hidden from the colour pass; `Held.js` look sway, walk bob, slot dip-and-rise, RMB inspect
  with mouse turn and wheel zoom; `Player.js` damped acceleration and footsteps by stride distance). Same author, code
  only, no assets; rewritten in TypeScript for BUSHED's Gacha Garage human, gloves and lumberjack clothes, with a
  joint-by-joint finger contact solver, mass-weighted springs, footstep-locked bob, strafe lean, landing squash,
  crouch leg IK and step-up smoothing added. Test page: `fp.html`.

## Forest

Trees, ground cover and their textures (`src/trees/`, `src/world/forest.ts`, `src/world/groundcover.ts`, `src/world/veg/`). All third-party sources are **CC0 1.0** from [Poly Haven](https://polyhaven.com) (credit appreciated, not required). Everything else (tree / plant / log / rock geometry, birch bark, cedar sprays, dead twigs, beard lichen, flowers, mushrooms, end grain) is procedural. Textures are re-made as high-resolution pixel art by `tools/forest/*.py` (download -> flatten light -> k-means photo palette -> quantise); models are converted with **lowpix** (`python -m lowpix convert polyhaven:<id> --style realistic`) and their atlases pixelised by `tools/forest/models.py`.

### Textures (`public/assets/textures/trees/`, `public/assets/textures/veg/`)

| Used for | Source | Author | Licence |
|---|---|---|---|
| `bark_spruce.png` (+ `_n`) | [Bark Platanus](https://polyhaven.com/a/bark_platanus) | Dimitrios Savva | CC0 |
| `bark_fir.png` (+ `_n`) | [Chinese Hackberry Bark](https://polyhaven.com/a/chinese_hackberry_bark) (+ procedural resin blisters, lichen) | Charlotte Baglioni | CC0 |
| `bark_pine.png` (+ `_n`) | [Pine Bark](https://polyhaven.com/a/pine_bark) | Dimitrios Savva | CC0 |
| `bark_cedar.png` (+ `_n`) | [Metasequoia Bark](https://polyhaven.com/a/metasequoia_bark) | Charlotte Baglioni | CC0 |
| `bark_birch.png` (+ `_n`) | procedural, surface detail from [Japanese Sycamore](https://polyhaven.com/a/japanese_sycamore) | Charlotte Baglioni | CC0 |
| `foliage_spruce/fir.png`, `veg_atlas.png` (juniper) | needle sprigs from [Fir Tree 01](https://polyhaven.com/a/fir_tree_01) twig maps | Rob Tuytel, Rico Cilliers | CC0 |
| `foliage_pine.png` | needle sprig from [Pine Tree 01](https://polyhaven.com/a/pine_tree_01) twig maps | Rob Tuytel, Rico Cilliers | CC0 |
| `foliage_birch.png` | leaf colour / veins from [Shrub 01](https://polyhaven.com/a/shrub_01) | Rico Cilliers | CC0 |
| `veg_atlas.png` (sword fern, bracken, ostrich fern) | fronds from [Fern 02](https://polyhaven.com/a/fern_02) | Rob Tuytel, Rico Cilliers | CC0 |
| `veg_atlas.png` (alder, blueberry, raspberry, wild sarsaparilla) | leaves from [Shrub 03](https://polyhaven.com/a/shrub_03), [Shrub 04](https://polyhaven.com/a/shrub_04) | Rico Cilliers | CC0 |
| `veg/moss.png` | colour from [Concrete Moss](https://polyhaven.com/a/concrete_moss) (+ procedural cushions) | Rob Tuytel | CC0 |
| `veg/forest_floor.png` (+ `_n`, test page ground) | [Forest Leaves 02](https://polyhaven.com/a/forest_leaves_02) | Rob Tuytel | CC0 |
| `veg/mossy_rock.png` (+ `_n`, boulders) | [Mossy Rock](https://polyhaven.com/a/mossy_rock) | Rob Tuytel | CC0 |
| `veg/litter.png` | [Forrest Ground 03](https://polyhaven.com/a/forrest_ground_03) | Rob Tuytel | CC0 |

### Photoreal HD textures (round 7: `public/assets/textures/terrain_hd/`, `trees/*_hd.*`, `veg/veg_atlas_hd.png`)

Made by `tools/look/hd_textures.py` from the CC0 Poly Haven photoscans below: full colour (no palette), seamless,
unstylised; 1024 px terrain PBR layers (albedo, normal, roughness, AO, height for height blending), 384-768 px bark
tiles, the foliage atlases of `tools/forest/foliage.py` re-rendered at twice the resolution with soft alpha, and the
ground-cover atlas of `tools/forest/veg.py` without its palette. The opt-in pixel-art look keeps the older sets.

| file | source | author(s) | licence |
|---|---|---|---|
| `terrain_hd/dirt_*.jpg` | [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) | Rico Cilliers, Rob Tuytel | CC0 |
| `terrain_hd/grass_*.jpg` | [Forrest Ground 01](https://polyhaven.com/a/forrest_ground_01) | Rob Tuytel | CC0 |
| `terrain_hd/gravel_*.jpg` | [Gravel Ground 01](https://polyhaven.com/a/gravel_ground_01) | Rob Tuytel | CC0 |
| `terrain_hd/leaves_*.jpg` | [Leaves Forest Ground](https://polyhaven.com/a/leaves_forest_ground) | Dario Barresi, Dimitrios Savva | CC0 |
| `terrain_hd/lichen_*.jpg` | [Mossy Rock](https://polyhaven.com/a/mossy_rock) | Rob Tuytel | CC0 |
| `terrain_hd/moss_*.jpg` | [Forest Leaves 02](https://polyhaven.com/a/forest_leaves_02) | Rob Tuytel | CC0 |
| `terrain_hd/mud_*.jpg` | [Mud Forest](https://polyhaven.com/a/mud_forest) | eye-candy.xyz | CC0 |
| `terrain_hd/mudruts_*.jpg` | [Muddy Tracks](https://polyhaven.com/a/muddy_tracks) | Amal Kumar | CC0 |
| `terrain_hd/needles_*.jpg` | [Forest Leaves 04](https://polyhaven.com/a/forest_leaves_04) | Rob Tuytel | CC0 |
| `terrain_hd/pebbles_*.jpg` | [River Small Rocks](https://polyhaven.com/a/river_small_rocks) | Rico Cilliers, Rob Tuytel | CC0 |
| `terrain_hd/roadruts_*.jpg` | [Gravel Ground 01](https://polyhaven.com/a/gravel_ground_01), [Forest Ground 04](https://polyhaven.com/a/forest_ground_04), [Forrest Ground 01](https://polyhaven.com/a/forrest_ground_01) | Rico Cilliers, Rob Tuytel | CC0 |
| `terrain_hd/rock_*.jpg` | [Rock 08](https://polyhaven.com/a/rock_08) | Rob Tuytel | CC0 |
| `trees/bark_birch_hd*.jpg` | procedural (as `bark_birch.png`), detail from [Japanese Sycamore](https://polyhaven.com/a/japanese_sycamore) | Charlotte Baglioni | CC0 |
| `trees/bark_cedar_hd*.jpg` | [Metasequoia Bark](https://polyhaven.com/a/metasequoia_bark) | Charlotte Baglioni | CC0 |
| `trees/bark_fir_hd*.jpg` | [Chinese Hackberry Bark](https://polyhaven.com/a/chinese_hackberry_bark) | Charlotte Baglioni | CC0 |
| `trees/bark_pine_hd*.jpg` | [Pine Bark](https://polyhaven.com/a/pine_bark) | Dimitrios Savva | CC0 |
| `trees/bark_spruce_hd*.jpg` | [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) | Rob Tuytel | CC0 |
| `trees/foliage_*_hd.png` | as `foliage_*.png` above ([Fir Tree 01](https://polyhaven.com/a/fir_tree_01), [Pine Tree 01](https://polyhaven.com/a/pine_tree_01), [Shrub 01](https://polyhaven.com/a/shrub_01)) | Rob Tuytel, Rico Cilliers | CC0 |

### Models (`public/assets/models/nature/`, converted with lowpix, atlases pixelised)

| File | Source | Author | Licence |
|---|---|---|---|
| `tree_stump_01.glb`, `tree_stump_02.glb` | [Tree Stump 01](https://polyhaven.com/a/tree_stump_01), [Tree Stump 02](https://polyhaven.com/a/tree_stump_02) | Rob Tuytel | CC0 |
| `dead_tree_trunk.glb` | [Dead Tree Trunk](https://polyhaven.com/a/dead_tree_trunk) | Rob Tuytel | CC0 |
| `dead_tree_trunk_02.glb` | [Dead Tree Trunk 02](https://polyhaven.com/a/dead_tree_trunk_02) | Jenelle van Heerden, Rico Cilliers | CC0 |
| `dry_branches_medium_01.glb` | [Dry Branches Medium 01](https://polyhaven.com/a/dry_branches_medium_01) | Rico Cilliers | CC0 |
| `bark_debris_01.glb` | [Bark Debris 01](https://polyhaven.com/a/bark_debris_01) | Greg Zaal, Jenelle van Heerden | CC0 |
| `boulder_01.glb` | [Boulder 01](https://polyhaven.com/a/boulder_01) | Rico Cilliers | CC0 |
| `rock_07.glb`, `rock_09.glb` | [Rock 07](https://polyhaven.com/a/rock_07), [Rock 09](https://polyhaven.com/a/rock_09) | Jenelle van Heerden | CC0 |
| `stone_01.glb` | [Stone 01](https://polyhaven.com/a/stone_01) | Dario Barresi, Rico Cilliers | CC0 |
| `rock_moss_set_01.glb`, `rock_moss_set_02.glb` | [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01), [Rock Moss Set 02](https://polyhaven.com/a/rock_moss_set_02) | Kless Gyzen | CC0 |

## Fonts (`public/assets/fonts`) <!-- r13-fonts -->

Round 13 (the owner: "always and only use high res pixel art fonts"): every word the game draws at runtime, in the DOM
and on canvases, is set in these high-resolution pixel faces, at whole multiples of each face's native grid, with no
smoothing, kerning, faux bold/italic or blur (tokens in `src/ui/type.ts`, the canvas engine in `src/ui/typeset.ts`). The
`.woff2` files are subsets (Latin, punctuation, arrows, a few symbols) cut from the authors' TTFs with fontTools by
`tools/fonts/pixel_subset.py`; glyph outlines unchanged. They replace round 12's smooth faces (Inter, Source Serif 4,
Overpass, Oswald, Courier Prime, Caveat, Alfa Slab One, Lilita One), which are no longer shipped.

| Font | Used for | Author | Licence |
|---|---|---|---|
| Pixel Operator, Pixel Operator Bold (`PixelOperator.woff2`, `PixelOperator-Bold.woff2`; 16 px grid, caps 9) | the UI body: HUD, objectives, subtitles, dialogue and choices, menus, phone, inventory, notebook, the Book's text, labels | Jayvee Enaguas (HarvettFox96), from the release on dafont.com (pixel-operator); the font name table states CC0 | CC0 1.0 (`PixelOperator-LICENSE.txt`) |
| Pixel Operator 8 (`PixelOperator8.woff2`; 8 px grid, caps 7) | small print: kickers, speaker names, key caps, hints, the slips' small print | Jayvee Enaguas | CC0 1.0 (same file) |
| Pixel Operator Mono (`PixelOperatorMono.woff2`; 16 px grid) | the typewriter: the radio log, typed papers, receipts, date stamps | Jayvee Enaguas | CC0 1.0 (same file) |
| Jacquard 24 (`Jacquard24.woff2`; 43 px em, caps 25) | titles (blackletter): chapter cards, floating titles, notebook and Book titles | Sarah Cadigan-Fried, The Soft Type Project Authors (github.com/scfried/soft-type-jacquard) | SIL OFL 1.1 (`Jacquard-OFL.txt`) |
| Jacquard 12 (`Jacquard12.woff2`; 21 px em, caps 12) | headings: the pause title, recipe card titles, chapter objectives, notebook headings | Sarah Cadigan-Fried, The Soft Type Project Authors | SIL OFL 1.1 (`Jacquard-OFL.txt`) |
| Jacquarda Bastarda 9 (`JacquardaBastarda9.woff2`; 13 px em, caps 9) | the hand: notes, diaries, chalk, pencilled words, a chapter card's epigraph | Sarah Cadigan-Fried, The Soft Type Project Authors (github.com/scfried/soft-type-jacquarda-bastarda) | SIL OFL 1.1 (`JacquardaBastarda9-OFL.txt`) |
| Jersey 10, 15, 20, 25 (`Jersey10.woff2` ... `Jersey25.woff2`; caps 10 / 15 / 20 / 25) | signs, labels, big numbers, gauges, the BUSHED wordmark (menu and loading screen), titles in capitals | Sarah Cadigan-Fried, The Soft Type Project Authors (github.com/scfried/soft-type-jersey) | SIL OFL 1.1 (`Jersey-OFL.txt`) |
| BUSHED Glyphs (`BushedGlyphs.woff2`; 16 px grid) | the symbols the faces lack (arrows, note, hearts, stars, pencil, fractions...), last in every stack | drawn for BUSHED (`tools/fonts/bushed_glyphs.py`) | CC0 1.0 (`BushedGlyphs-LICENSE.txt`) |

Looked at and not used: Alagard (custom "credit me" licence, not CC0 / CC-BY / OFL / PD), Silver (CC-BY 4.0, the download
could not be fetched), Pixelify Sans, DotGothic16, Handjet and VT323 (outlines off their pixel grid: grey edge pixels at
their native size), Departure Mono (Pixel Operator Mono was cleaner).

Known gap: textures BAKED in earlier rounds (printed posters and flyers, packaging and grocery labels, the plaque and
museum labels, `src/places/tools/print/realtype.py`, `src/places/packaging/tools/pk.py`) still carry round 12's smooth
type in their image files (those faces stay credited in the textures' own sections below: SIL OFL 1.1); the bake tools
load their own TTF cache, not these files.

## Code

* Rendering: [three.js](https://threejs.org) (MIT). Physics: [Rapier](https://rapier.rs) (`@dimforge/rapier3d-compat`, Apache 2.0).
* The renderer, post chain, sky, terrain, chopping (notches, hinge felling, limbing, bucking, splitting), wood pieces,
  physics props, hands, survival, Jeep driving and game flow were written for BUSHED.
* Humans and first-person hands: ported from the user's **Gacha Garage** (see "Humans").
  Creature anatomy: ported from the user's **ODDWORLD** (see "Creatures"). Props converted with the user's **lowpix**.
* The opening's cinematic camera, letterbox, fades and title/chapter cards (`src/game/cinematic/`), and the objective
  line with its world pin (`src/ui/objective.ts`, `src/ui/objectives.ts`): ported from the author's own game
  หลอนยันปลายทาง (effective-octo-train/src/game/Cinematic.js, src/game/opening/common.js, src/core/CameraRig.js,
  src/ui/Chapter.js, src/ui/Subtitles.js, src/ui/Objective.js, src/game/systems/Objectives.js).
* Voices (`src/audio/voice/`: the Klatt formant synthesiser, the syllable/segment rules, the ghost layers, levels and
  the synth worker): ported from the author's own game หลอนยันปลายทาง (effective-octo-train/src/audio/Voice.js,
  src/audio/VoiceFX.js, src/audio/Synth/vox.js, speech.js, gibberish.js, dsp.js, worker.js); the English front end,
  the per-character "wrongness" and the cryptid layers are new. No recorded voices are used.
* Music (`src/audio/music/`): "Kettle Lake Waltz", an original composition synthesised in code (fiddle, guitar,
  harmonium/accordion, reed drone, frame drum, loon); the plan-then-render approach is ported from หลอนยันปลายทาง
  (effective-octo-train/src/audio/Synth/songs.js, instruments.js). No samples.
* The logging truck (`src/vehicles/`): driving model, smoothed pedals and steering, autopilot, lights, crash damage
  (dents, cracked windshield, failing headlamps, hanging bumper, steam) and the realtime engine sound (piston pulse
  model, exhaust resonances, intake, gear whine) ported from the author's own game หลอนยันปลายทาง
  (effective-octo-train/src/vehicle/CarPhysics.js, Taxi.js, TaxiControls.js, Lights.js, Damage.js,
  src/game/systems/CameraFeel.js, src/audio/EngineSound.js, src/audio/Synth/engineModel.js, src/audio/Synth/dsp.js);
  the truck tuning, cargo, loading, winch, repairs and the BUSHED terrain/physics adaptation are new.
* Dialogue scenes, subtitles and choices (`src/game/talk/`): presentation after หลอนยันปลายทาง
  (effective-octo-train/src/game/Dialogue.js, src/game/Cinematic.js converse(), src/game/systems/CameraFeel.js
  handheld drift, src/ui/Choice.js); the objective line after its src/ui/Objective.js.
* The first night (round 13, r13-opening: `src/game/stories/prologue.ts`, `src/game/cinematic/scene.ts`,
  `sfx.ts`, `staging.ts`, `cb.ts`, the logging-road opening in `opening.ts` / `tutorial.ts`): the cutscene runner,
  hold-to-skip, the flash, vignette and masked-blur "focus" overlays, and every cue it adds (stingers, the heartbeat,
  the low drone, the fridge and generator hum, the power dying and coming back, the breaker clunk, the knocks on the
  door and the taps on the glass, the ring in the ears, the CB radio's hiss, squelch and crackle) were
  written for BUSHED and are synthesised in code with WebAudio (no samples). The prints in the mud and the hand on the
  glass are painted in code. Recorded sounds it plays (rain, thunder, steps, the door, breath) are the bank's, credited
  above; the wash tub and the jerrycan are the Poly Haven props credited under "Props".

## Places

The cabin, the woodyard and Pruneau's General Store (`src/places/`). Building and furniture textures in
`public/assets/textures/places/` are made by `src/places/tools/make_textures.py` from the Poly Haven (CC0) photo
textures below (downsampled to 256 px/m, lighting flattened, quantised onto photo palettes, procedural layouts for
shakes, end grain, siding paint, plaid wool, grime). Signs, posters, labels and product surfaces (`signs.png`,
`labels.png`) are original pixel art drawn by `src/places/tools/make_print.py`; every brand, slogan and character on
them is invented. Their text was set in DejaVu Serif/Sans (Bitstream Vera licence), Caladea and Carlito (SIL OFL 1.1)
and FreeSerif (GPL with font exception), rasterised to pixels; since round 12 it is set in the game's real OFL faces, antialiased
(see Fonts; round 11 had pixel faces). Firewood bark (`bark_light`) is the trees module's
`textures/trees/bark_spruce.png` (Poly Haven `bark_platanus`, Dimitrios Savva, CC0) brightened. Furniture props (stools, lanterns, rocker, register, barrels, crates...) are the
converted Poly Haven models credited with the props.

| Source | Author | Licence | Used by |
|---|---|---|---|
| [Brown Leather](https://polyhaven.com/a/brown_leather) (`brown_leather`) | Rob Tuytel | CC0 1.0 | `leather` |
| [Fine Grained Wood](https://polyhaven.com/a/fine_grained_wood) (`fine_grained_wood`) | Rob Tuytel | CC0 1.0 | `board_warm`, `wood_fresh` |
| [Mossy Rock](https://polyhaven.com/a/mossy_rock) (`mossy_rock`) | Rob Tuytel | CC0 1.0 | `shakes` |
| [Old Stone Wall](https://polyhaven.com/a/old_stone_wall) (`old_stone_wall`) | Charlotte Baglioni | CC0 1.0 | `stone` |
| [Old Wood Floor](https://polyhaven.com/a/old_wood_floor) (`old_wood_floor`) | Guillaume Monsergent | CC0 1.0 | `floor` |
| [Poly Wool Herringbone](https://polyhaven.com/a/poly_wool_herringbone) (`poly_wool_herringbone`) | colormass, Rico Cilliers | CC0 1.0 | `blanket`, `wool_grey` |
| [Rough Wood](https://polyhaven.com/a/rough_wood) (`rough_wood`) | Rob Tuytel | CC0 1.0 | `log_ext`, `shakes` |
| [Rust Coarse 01](https://polyhaven.com/a/rust_coarse_01) (`rust_coarse_01`) | Dimitrios Savva, Rico Cilliers | CC0 1.0 | `galv`, `iron` |
| [Rusty Corrugated Iron](https://polyhaven.com/a/rusty_corrugated_iron) (`rusty_corrugated_iron`) | Charlotte Baglioni | CC0 1.0 | `corrugated` |
| [Rusty Painted Metal](https://polyhaven.com/a/rusty_painted_metal) (`rusty_painted_metal`) | Amal Kumar | CC0 1.0 | `rusty_red` |
| [Weathered Plank Siding](https://polyhaven.com/a/weathered_plank_siding) (`weathered_plank_siding`) | Dimitrios Savva | CC0 1.0 | `siding_red` |
| [Weathered Planks](https://polyhaven.com/a/weathered_planks) (`weathered_planks`) | Dario Barresi, Dimitrios Savva | CC0 1.0 | `boards_green`, `trim_cream` |
| [White Rough Plaster](https://polyhaven.com/a/white_rough_plaster) (`white_rough_plaster`) | Rob Tuytel | CC0 1.0 | `chink` |
| [Wood Chips](https://polyhaven.com/a/wood_chips) (`wood_chips`) | eye-candy.xyz | CC0 1.0 | `woodchips` |
| [Wood Planks Grey](https://polyhaven.com/a/wood_planks_grey) (`wood_planks_grey`) | Rob Tuytel | CC0 1.0 | `planks_grey` |
| [Wood Table Worn](https://polyhaven.com/a/wood_table_worn) (`wood_table_worn`) | Dimitrios Savva, Rico Cilliers | CC0 1.0 | `board_grey`, `board_warm`, `log_int` |

### The reserve, round 11 (`src/world/reserve/`, r11-world)

Lac des Brumes, the park gate, ranger station, fire tower, campground, boat launch and lookout, the village homes, the
Motel du Huard, the dump and the Camp 7 ruins are built in code (low-poly, `src/world/reserve/kit.ts`) from scans that
are already credited in this file: the places textures above, the building and store scans (`textures/building/`,
`textures/store_pbr/`, Poly Haven, CC0) and the terrain HD set (gravel, dirt, mud). No new image files.
* All lettering (signs, notes, mailboxes, room numbers, the motel sign) is set in the game's real OFL faces (round 12, see Fonts)
  on supersampled, smooth decals; the Maple Leaf flag is original pixel art drawn in `sites.ts`. Round 12 cut almost
  every sign (and with them the made-up pictograms); the notice boards carry the printed flyers instead (see the
  community flyers below). <!-- r12-fonts -->
* The Motel du Huard roadside sign's loon (`public/assets/textures/reserve/motel_loon.jpg`, cropped and resized) is
  Robert Havell after John James Audubon, [Great Northern Diver or Loon](https://commons.wikimedia.org/wiki/File:Robert_Havell_after_John_James_Audubon,_Great_Northern_Diver_or_Loon,_1836,_NGA_32447.jpg)
  (Birds of America, plate 306, 1836), National Gallery of Art, Washington (NGA 32447), open access: CC0 1.0; the print
  is public domain. <!-- r12-fonts -->
* Sounds (`public/assets/sfx/reserve/*.ogg`: water splash and plop, oar strokes, dock and alarm bells, service bell,
  wind chimes, pump, radio static and tuning, creaks, pulley, vending, metal clanks, coin slot, Nessie's moan, blow,
  surfacing and dive) are synthesised from scratch by `tools/reserve/make_sfx.py` (numpy, no samples). Original, CC0.
* The Nessie of Lac des Brumes (`public/assets/models/reserve/nessie.glb`, ~12.4k triangles, 25-bone rig, clips
  swim / surface / look / dive) is an original design (a long-necked plesiosaur-like animal, not based on any film,
  brand or other artist's model). Sculpted as signed distance fields in numpy by
  `tools/blender/reserve/nessie_sculpt.py`, then decimated, unwrapped, baked (2k colour, normal and roughness maps
  from a procedural wet-skin material: no photos or source images), rigged and animated in Blender 4.2 by
  `tools/blender/reserve/nessie.py`. No third-party model was used; Sketchfab plesiosaur candidates were reviewed
  and rejected (game rips or unclear provenance). Original, CC0. <!-- r12-nessie -->

### Buildings, round 12 (`public/assets/models/buildings/`, r12-buildings)

The reserve's buildings (park gate booth, ranger station, comfort station, outhouse, the four homes, Esko's cabin, the
Motel du Huard, the fire tower, the Camp 7 ruins, the campground's canned-ham trailer) and Main Street's (Chez Ginette, the hardware, the post office, the
Hotel Grosnez, the bait shop, the old magasin general, the Gaz Bar kiosk and its canopy, the three houses, the Eglise Saint-Ignace)
are original models built in Blender 4.2 by `tools/blender/buildings/` (`build.py`, `arch.py`, `tower.py`,
`town.py`, `ruins.py`, `trailer.py`): no third-party meshes. They are textured in the game with the CC0 photo scans below
(`public/assets/textures/bld/`, made by `tools/blender/buildings/textures.py`: resized to 1024 px, colour lifted and
desaturated so the models' vertex colours paint them; sources and ids in `textures/bld/index.json`).

| Source | Author | Licence | Used as |
|---|---|---|---|
| [Painted Wood 004](https://ambientcg.com/view?id=PaintedWood004) (`PaintedWood004`) | ambientCG (Lennart Demes) | CC0 1.0 | `bld_paint` (siding, trim) |
| [Tree End 005](https://ambientcg.com/view?id=TreeEnd005) (`TreeEnd005`) | ambientCG (Lennart Demes) | CC0 1.0 | `bld_endgrain` (log ends) |
| [Grey Roof 01](https://polyhaven.com/a/grey_roof_01) (`grey_roof_01`) | Rob Tuytel | CC0 1.0 | `bld_shingle` |
| [Roof 09](https://polyhaven.com/a/roof_09) (`roof_09`) | Rob Tuytel | CC0 1.0 | `bld_shake` |
| [Corrugated Iron](https://polyhaven.com/a/corrugated_iron) (`corrugated_iron`) | Jenelle van Heerden, Dimitrios Savva | CC0 1.0 | `bld_corr` |
| [Rusty Corrugated Iron](https://polyhaven.com/a/rusty_corrugated_iron) (`rusty_corrugated_iron`) | Charlotte Baglioni | CC0 1.0 | `bld_corr_rust` |
| [Rough Wood](https://polyhaven.com/a/rough_wood) (`rough_wood`) | Rob Tuytel | CC0 1.0 | `bld_log` |
| [Concrete Block Wall](https://polyhaven.com/a/concrete_block_wall) (`concrete_block_wall`) | Charlotte Baglioni | CC0 1.0 | `bld_block` |
| [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02) (`concrete_floor_02`) | Rob Tuytel | CC0 1.0 | `bld_concrete` |
| [Old Stone Wall](https://polyhaven.com/a/old_stone_wall) (`old_stone_wall`) | Charlotte Baglioni | CC0 1.0 | `bld_stone` |
| [Brick Wall 02](https://polyhaven.com/a/brick_wall_02) (`brick_wall_02`) | Dimitrios Savva | CC0 1.0 | `bld_brick` |
| [Wood Planks Grey](https://polyhaven.com/a/wood_planks_grey) (`wood_planks_grey`) | Rob Tuytel | CC0 1.0 | `bld_deck` |
| [Weathered Planks](https://polyhaven.com/a/weathered_planks) (`weathered_planks`) | Dario Barresi, Dimitrios Savva | CC0 1.0 | `bld_board` |
| [Rough Pine Door](https://polyhaven.com/a/rough_pine_door) (`rough_pine_door`) | Dimitrios Savva | CC0 1.0 | `bld_door` (plank doors) |
| [Metal Plate 02](https://polyhaven.com/a/metal_plate_02) (`metal_plate_02`) | Rob Tuytel | CC0 1.0 | `bld_metal` |
| [Brown Planks 05](https://polyhaven.com/a/brown_planks_05) (`brown_planks_05`) | Rob Tuytel | CC0 1.0 | `bld_stain` |

<!-- r12-props -->
### Imported props, round 12 (`public/assets/models/imports/`, `src/places/imports/`, r12-props)

A hundred real-world props placed around the reserve, the village, the motel, the dump, Pruneau's yard, the cabin
and Grosnez's back lots, most of them physical (pick up, carry, throw). Downloaded by `tools/blender/imports/fetch.py`
and prepared in Blender by `tools/blender/imports/prep.py`: every model was **modified** (joined, re-oriented,
scaled to its real size, decimated to a game budget of at most 2,400 triangles with a coarser second mesh on the
heavy ones, origin moved to its base, textures downsized and re-encoded); `catalog.py` lists the 42 candidates that
were looked at and not used. Per-model sizes and triangle counts are in `imports.json`.

Poly Haven models, CC0 1.0 (public domain; credit given anyway):

| Model | Author(s) | Game id |
|---|---|---|
| [Adjustable Wrench](https://polyhaven.com/a/adjustable_wrench) | Mateusz Sadek | `adjustable_wrench` |
| [Cement Bag](https://polyhaven.com/a/cement_bag) | PierreB3D | `cement_bag` |
| [Compost Bags](https://polyhaven.com/a/compost_bags) | James Ray Cock | `compost_bags` |
| [Concrete Road Barrier](https://polyhaven.com/a/concrete_road_barrier) | Amal Kumar | `concrete_road_barrier` |
| [Cross Pein Hammer](https://polyhaven.com/a/cross_pein_hammer) | Tics | `cross_pein_hammer` |
| [Electric Stove](https://polyhaven.com/a/electric_stove) | Kuutti Siitonen | `electric_stove` |
| [Exterior Aircon Unit](https://polyhaven.com/a/exterior_aircon_unit) | Monsta3D | `exterior_aircon_unit` |
| [Garden Gnome](https://polyhaven.com/a/garden_gnome) | Bhargav Kubal | `garden_gnome` |
| [Garden Hose Wall Mounted 01](https://polyhaven.com/a/garden_hose_wall_mounted_01) | Kuutti Siitonen | `garden_hose_wall_mounted_01` |
| [Hand Truck](https://polyhaven.com/a/hand_truck) | Mutanzom3D | `hand_truck` |
| [Industrial Plastic Container](https://polyhaven.com/a/industrial_pastic_container) | Galo Benivegna | `industrial_pastic_container` |
| [Ladder Sectioned 01](https://polyhaven.com/a/ladder_sectioned_01) | MP | `ladder_sectioned_01` |
| [Lifebuoy](https://polyhaven.com/a/lifebuoy) | Hank Kaamura | `lifebuoy` |
| [Metal Jerrycan Green](https://polyhaven.com/a/metal_jerrycan_green) | Ulan Cabanilla | `metal_jerrycan_green` |
| [Metal Tool Chest](https://polyhaven.com/a/metal_tool_chest) | Yann Kervran, John Hutcheson | `metal_tool_chest` |
| [Metal Toolbox](https://polyhaven.com/a/metal_toolbox) | Mateusz Sadek | `metal_toolbox` |
| [Modified Thermos](https://polyhaven.com/a/modified_thermos) | Alex Weber | `modified_thermos` |
| [Outdoor Table Chair Set 01](https://polyhaven.com/a/outdoor_table_chair_set_01) | James Ray Cock | `outdoor_table_chair_set_01` |
| [Painted Wooden Chair 02](https://polyhaven.com/a/painted_wooden_chair_02) | Kirill Sannikov | `painted_wooden_chair_02` |
| [Painted Wooden Sofa](https://polyhaven.com/a/painted_wooden_sofa) | Kirill Sannikov | `painted_wooden_sofa` |
| [Painted Wooden Stool](https://polyhaven.com/a/painted_wooden_stool) | Kirill Sannikov | `painted_wooden_stool` |
| [Planter Box 01](https://polyhaven.com/a/planter_box_01) | James Ray Cock | `planter_box_01` |
| [Planter Pot Clay](https://polyhaven.com/a/planter_pot_clay) | Amal Kumar | `planter_pot_clay` |
| [Plastic Broom](https://polyhaven.com/a/plastic_broom) | L | `plastic_broom` |
| [Plastic Container](https://polyhaven.com/a/plastic_container) | PierreB3D | `plastic_container` |
| [Plastic Crate 01](https://polyhaven.com/a/plastic_crate_01) | PierreB3D | `plastic_crate_01` |
| [Plastic Crate 02](https://polyhaven.com/a/plastic_crate_02) | Fabi_G | `plastic_crate_02` |
| [Plastic Jerrycan](https://polyhaven.com/a/plastic_jerrycan) | Ulan Cabanilla | `plastic_jerrycan` |
| [Plastic Monobloc Chair 01](https://polyhaven.com/a/plastic_monobloc_chair_01) | Kuutti Siitonen | `plastic_monobloc_chair_01` |
| [Plastic Thermos](https://polyhaven.com/a/plastic_thermos) | PierreB3D | `plastic_thermos` |
| [Plastic Torch 6V](https://polyhaven.com/a/pastic_torch_6v) | James Cocks | `pastic_torch_6v` |
| [Portable Searchlight](https://polyhaven.com/a/portable_searchlight) | Elijah Cragg | `portable_searchlight` |
| [Power Box 01](https://polyhaven.com/a/power_box_01) | Rico Cilliers, Yann Kervran | `power_box_01` |
| [Rusted Wheel Rim 01](https://polyhaven.com/a/rusted_wheel_rim_01) | John Hutcheson | `rusted_wheel_rim_01` |
| [Television 01](https://polyhaven.com/a/Television_01) | Gabriel Radić | `Television_01` |
| [Tool Cart](https://polyhaven.com/a/tool_cart) | Savva Zakharov | `tool_cart` |
| [Trashbag](https://polyhaven.com/a/trashbag) | Benny Weimer | `trashbag` |
| [Vintage Binoculars](https://polyhaven.com/a/vintage_binocular) | Luke | `vintage_binocular` |
| [Vintage Microwave](https://polyhaven.com/a/vintage_microwave) | Adam Nekola | `vintage_microwave` |
| [Wooden Ladder 02](https://polyhaven.com/a/wooden_ladder_02) | JN_3DPRINTINGNERD | `wooden_ladder_02` |

Sketchfab models, **CC BY 4.0 (attribution required)**, https://creativecommons.org/licenses/by/4.0/ — each was
modified as described above:

| Model | Author | Game id |
|---|---|---|
| ["Adirondack Chair"](https://sketchfab.com/3d-models/adirondack-chair-e7ee61ce3f8448d39983edb5455c93c8) | [MoralesRandy](https://sketchfab.com/MoralesRandy) | `adirondack_old` |
| ["another tree trunk with axe"](https://sketchfab.com/3d-models/another-tree-trunk-with-axe-857e9948267a4c1a86b98708d872baa1) | [YouniqueĪdeaStudio](https://sketchfab.com/sinnervoncrawsz) | `stump_axe` |
| ["Apple Crate"](https://sketchfab.com/3d-models/apple-crate-4e5f481fd1894c788d94bc0f88254551) | [Becca Hallstedt](https://sketchfab.com/beccahallstedt) | `apple_crate` |
| ["Bicycle"](https://sketchfab.com/3d-models/bicycle-5539b4d5610b4f53858b88daa4f9a749) | [Justiinsa](https://sketchfab.com/Justiinsa) | `bicycle_red` |
| ["Blue Rain Barrel"](https://sketchfab.com/3d-models/blue-rain-barrel-cb1d88b0b3b548f6a1726351c3c43c19) | [Walor](https://sketchfab.com/Walor) | `rain_barrel` |
| ["Boat Oar"](https://sketchfab.com/3d-models/boat-oar-4ef4122011094310b3e8e415782d12da) | [Zach Varmette](https://sketchfab.com/zachvarmette) | `boat_oar` |
| ["Camping Chair"](https://sketchfab.com/3d-models/camping-chair-46b592f41c1f441ca19faadd2b4bb90a) | [lpfeffer](https://sketchfab.com/lpfeffer) | `camp_chair` |
| ["Camping Oil Lantern"](https://sketchfab.com/3d-models/camping-oil-lantern-105f179ea9414ef38989fc94f082a184) | [casey.farina.GCC](https://sketchfab.com/casey.farina.GCC) | `camp_oil_lantern` |
| ["Canoe"](https://sketchfab.com/3d-models/canoe-b2e32f87f5cc4d728404a62d6000f9ae) | [BoatUS Foundation](https://sketchfab.com/boatusfoundation) | `canoe_red` |
| ["Cast Iron Skillet"](https://sketchfab.com/3d-models/cast-iron-skillet-52a8cf585c3a409b94030d109a098da8) | [pityafinwe](https://sketchfab.com/pityafinwe) | `skillet` |
| ["Charcoal Grill"](https://sketchfab.com/3d-models/charcoal-grill-6dd3b89ed3314b00857b701574f4a195) | [cringecrimson](https://sketchfab.com/cringecrimson) | `kettle_grill` |
| ["Cooler Box"](https://sketchfab.com/3d-models/cooler-box-2d02192c6be8434f9bb74de4e8a67ca4) | [Guy in a Poncho](https://sketchfab.com/ponchoguy) | `cooler_blue` |
| ["CoolerBox"](https://sketchfab.com/3d-models/coolerbox-66b863640a69459b8995ea5897355218) | [chiwei](https://sketchfab.com/chiwei2333) | `cooler_box` |
| ["Deer Antler"](https://sketchfab.com/3d-models/deer-antler-4e2aea066b5c4ef79f81612203da0cde) | [Bortabetchia](https://sketchfab.com/Bortabetchia) | `deer_antler` |
| ["Dirty Modern Canoe"](https://sketchfab.com/3d-models/dirty-modern-canoe-1a0c1d88d5b6464a98e8b4e05233fc7e) | [Wesley Wanjohi](https://sketchfab.com/wwanj001) | `canoe_green` |
| ["Dirty Oil Drum"](https://sketchfab.com/3d-models/dirty-oil-drum-b9dd8ee3474443a2be1e1ad1b22aedf8) | [Ajay Kumar](https://sketchfab.com/arvansajay) | `oil_drum` |
| ["Dirty Shovel"](https://sketchfab.com/3d-models/dirty-shovel-7cf472435d454bbcad276fa4fc7ca832) | [tediuminteractive](https://sketchfab.com/tediuminteractive) | `shovel_dirty` |
| ["Dog House Free"](https://sketchfab.com/3d-models/dog-house-free-fc9e3897b3564f36be62748aaf46adb5) | [donnichols](https://sketchfab.com/donnichols) | `dog_house` |
| ["Dominican Foam Cooler (3D Scan)"](https://sketchfab.com/3d-models/dominican-foam-cooler-3d-scan-77a766a93b7d4a7baaa317770eab1278) | [Lino Valcarcel](https://sketchfab.com/linovalcarcel97) | `foam_cooler` |
| ["Firewood LOW POLY"](https://sketchfab.com/3d-models/firewood-low-poly-4929d9f83c4c465792dcdc07fa342e57) | [Igor Snitzer](https://sketchfab.com/IgorSnitzer) | `firewood_stack` |
| ["Firewood Pile (game ready asset)"](https://sketchfab.com/3d-models/firewood-pile-game-ready-asset-393e8b83dfdc455fa4f03dbd4f116e0c) | [Aparicio Silva 3D](https://sketchfab.com/apariciosilva3D) | `firewood_pile` |
| ["Firewood Pile Scan LOWPOLY"](https://sketchfab.com/3d-models/firewood-pile-scan-lowpoly-d0853858be5f41beb4600f3b96ac7ef0) | [sixonetwo](https://sketchfab.com/evan4129) | `firewood_scan` |
| ["Fishing Rod"](https://sketchfab.com/3d-models/fishing-rod-86c77e3d23d341cd90245c21402f68b9) | [emelyarules](https://sketchfab.com/emelyarules) | `fishing_rod` |
| ["Fishing Tackle Box"](https://sketchfab.com/3d-models/fishing-tackle-box-cdadbdff6b2c48c394d0120ec0e2370b) | [Sebastian Webster](https://sketchfab.com/Sebastian.Hamish.Webster) | `tackle_box` |
| ["Fruit Crate"](https://sketchfab.com/3d-models/fruit-crate-c26b14724fa7479f9e2dfb7a59ae9163) | [dgeraci](https://sketchfab.com/dgeraci) | `fruit_crate` |
| ["Gardener's Rake"](https://sketchfab.com/3d-models/gardeners-rake-dc7dbd5901c14b57afd08631f9d25572) | [Incg5764](https://sketchfab.com/incg5764) | `rake` |
| ["Hammock (low poly)"](https://sketchfab.com/3d-models/hammock-low-poly-c5fd4cef873f44f5a31db1fc6a04c572) | [AndreyUEDev](https://sketchfab.com/AndreyUEDev) | `hammock` |
| ["Hockey Stick"](https://sketchfab.com/3d-models/hockey-stick-3f6b365520474d6c8353b40afece41dd) | [Duznot](https://sketchfab.com/duz_vr) | `hockey_stick` |
| ["Lawn Mower"](https://sketchfab.com/3d-models/lawn-mower-0b63793c9cc44cd589938f940f9a0df6) | [sixpence](https://sketchfab.com/sixpence) | `lawn_mower` |
| ["Log Pile (Game Ready / 2K PBR)"](https://sketchfab.com/3d-models/log-pile-game-ready-2k-pbr-3f4205a30a7d4adda50c775fb8cce06c) | [Meerschaum Digital](https://sketchfab.com/meerschaumdigital) | `log_pile_b` |
| ["Log pile (game ready asset)"](https://sketchfab.com/3d-models/log-pile-game-ready-asset-0bad9fd158ab4cc187857609f710a440) | [Aparicio Silva 3D](https://sketchfab.com/apariciosilva3D) | `log_pile` |
| ["Metal Fishing Bait Bucket"](https://sketchfab.com/3d-models/metal-fishing-bait-bucket-97195a30f56443e18e14729bb3718832) | [mili.aiesecer](https://sketchfab.com/mili.aiesecer) | `bait_bucket` |
| ["Metal tub"](https://sketchfab.com/3d-models/metal-tub-a72cbe8056334c95ad41b54ee00537c0) | [DZs](https://sketchfab.com/DZs) | `washtub` |
| ["Military Stove"](https://sketchfab.com/3d-models/military-stove-0383483530294083b294e0747c601a75) | [takeboncog](https://sketchfab.com/takeboncog) | `military_stove` |
| ["Milk Can (Raw Scan)"](https://sketchfab.com/3d-models/milk-can-raw-scan-b29b378e04ee4da7b91158062b11becd) | [zmartin618](https://sketchfab.com/zmartin618) | `milk_can` |
| ["Modern Camping Tent"](https://sketchfab.com/3d-models/modern-camping-tent-3f624d58d582430595179bdf9a156be3) | [Guy in a Poncho](https://sketchfab.com/ponchoguy) | `dome_tent` |
| ["Moose skull"](https://sketchfab.com/3d-models/moose-skull-bb5923b5a837425b8de53a4dfe296886) | [Saralmai](https://sketchfab.com/solisti_earl_ahma) | `moose_skull` |
| ["Mossy Wooden Pallet"](https://sketchfab.com/3d-models/mossy-wooden-pallet-ea155feb0fc54d48a137b48667e412b5) | [T3](https://sketchfab.com/t3r3nc3101) | `pallet_mossy` |
| ["Oil Drum"](https://sketchfab.com/3d-models/oil-drum-b3ad1d2c0b03440eacacdee8478180ca) | [Heisenberg](https://sketchfab.com/Gertol) | `oil_drum_blue` |
| ["Old Boat"](https://sketchfab.com/3d-models/old-boat-a9ce4ca0cac14f448c72bb94ad193437) | [donnichols](https://sketchfab.com/donnichols) | `old_rowboat` |
| ["Old Lantern"](https://sketchfab.com/3d-models/old-lantern-689919de1fb646fcb90d5285a365cbe9) | [Cobernicus](https://sketchfab.com/Cobernicus) | `old_lantern_green` |
| ["Old Rusted Bucket v3"](https://sketchfab.com/3d-models/old-rusted-bucket-v3-ca0755cc9e2d4dfd920e51b6ca9e1243) | [Coozy](https://sketchfab.com/GameDevNick) | `bucket_old` |
| ["Old Shovel"](https://sketchfab.com/3d-models/old-shovel-5ea945cb4d9a4bd387fb9d6ed74527f1) | [Oliver Triplett](https://sketchfab.com/OliverTriplett) | `shovel_old` |
| ["Portable Gas Camping Stove"](https://sketchfab.com/3d-models/portable-gas-camping-stove-4737490cbb4845c48ce6643ac3ddba86) | [Coozy](https://sketchfab.com/GameDevNick) | `gas_camp_stove` |
| ["Propane Tank"](https://sketchfab.com/3d-models/propane-tank-0b9597d6959343409017ed7c96533f4a) | [CommonSpence](https://sketchfab.com/commonspence) | `propane_pig` |
| ["Public Use Grill"](https://sketchfab.com/3d-models/public-use-grill-86d2276fbe094e0a9102404ff76da748) | [Methyltheobromine](https://sketchfab.com/Methyltheobromine) | `park_grill` |
| ["Realism Study; Garbage Can / Trash can"](https://sketchfab.com/3d-models/realism-study-garbage-can-trash-can-f16b7d84113d4cba869412ee95769910) | [Lazaros Inepologlou](https://sketchfab.com/larry_3d) | `garbage_can` |
| ["Rusty Metal Bucket"](https://sketchfab.com/3d-models/rusty-metal-bucket-eaf96841066648b1aaa00d3d31b84630) | [MaX3Dd](https://sketchfab.com/MaX3Dd) | `bucket_rusty` |
| ["Rusty Wheelbarrow"](https://sketchfab.com/3d-models/rusty-wheelbarrow-2be2971dbfa742c292bfff11451d5bb8) | [MrM0lten](https://sketchfab.com/MrM0lten) | `wheelbarrow_rusty` |
| ["Sawhorse free download"](https://sketchfab.com/3d-models/sawhorse-free-download-db0e92694a3a4a478f089affbf64c228) | [blackmanticor](https://sketchfab.com/blackmanticor) | `sawhorse_log` |
| ["Skull elk"](https://sketchfab.com/3d-models/skull-elk-7a8fb3ce814f46d296ff92f7e775c867) | [Dudosinka](https://sketchfab.com/aveter526) | `elk_skull` |
| ["Sleeping bag"](https://sketchfab.com/3d-models/sleeping-bag-8098c046310445b6b15c0f1466509e35) | [Tactical_Beard](https://sketchfab.com/Tactical_Beard) | `sleeping_bag` |
| ["Stack of Wooden Planks / Crafted by jerovdl"](https://sketchfab.com/3d-models/stack-of-wooden-planks-crafted-by-jerovdl-cd90d0faee6b4f9699bdcd7984a52205) | [Jerovdl](https://sketchfab.com/Jerovdl) | `plank_stack` |
| ["Tarp-Covered Palettes"](https://sketchfab.com/3d-models/tarp-covered-palettes-f0eb9522edf14d94baf9f748f3a2e843) | [dayuchuu](https://sketchfab.com/dayuchuu) | `tarp_pallets` |
| ["Tent"](https://sketchfab.com/3d-models/tent-9006af5d7af4491dbb573fdddaf8b30b) | [Tactical_Beard](https://sketchfab.com/Tactical_Beard) | `tent_green` |
| ["Wood Bench Old 3D Scan - Retopo"](https://sketchfab.com/3d-models/wood-bench-old-3d-scan-retopo-d3abaaefbe434c0f9fe2c67ab3d5b710) | [grafi](https://sketchfab.com/zdenkoroman) | `bench_scan` |
| ["Wooden Kayak & Paddle"](https://sketchfab.com/3d-models/wooden-kayak-paddle-01cc514c5ace410ea4e5710cbfe89bb8) | [Dominik Biały](https://sketchfab.com/crazyyuan) | `wooden_kayak` |
| ["Wooden Pallet Low-poly"](https://sketchfab.com/3d-models/wooden-pallet-low-poly-2f1abd705d4f4118b4c8d0b275441505) | [MaX3Dd](https://sketchfab.com/MaX3Dd) | `pallet` |
| ["Wooden Picnic Table - 4096px²"](https://sketchfab.com/3d-models/wooden-picnic-table-4096px2-c7d39c0bcee04553894d0de081d3aa9c) | [Mark Peters](https://sketchfab.com/mark-peters) | `picnic_table` |
| ["Wooden Sawhorse Trestle - Construction"](https://sketchfab.com/3d-models/wooden-sawhorse-trestle-construction-08cbbc57d6464e0a8e0dbc4b37459dd5) | [zarrarabbas73](https://sketchfab.com/zarrarabbas73) | `sawhorse` |


### Pruneau's, round 10: modelled props and full-resolution scans

The store's props in `public/assets/models/store/` are the CC0 Poly Haven models below, prepared in Blender by
`tools/blender/store/props.py` (joined, decimated to a game budget, weighted normals, origin at the base, the source's
1k albedo / normal / AO-roughness-metal maps kept at full resolution); `tools/blender/store/fetch.py` downloads them.
The store's wood, paint, metal, concrete and felt surfaces use the full-resolution (1k, the floor 2k) Poly Haven
scans in `public/assets/textures/store_hd/`. All CC0 1.0.

| Model / texture | Author(s) |
|---|---|
| [Cash Register 01](https://polyhaven.com/a/CashRegister_01) | Joe Seabuhr |
| [Propane Tank](https://polyhaven.com/a/propane_tank) | Slinc |
| [Wine Barrel 01](https://polyhaven.com/a/wine_barrel_01), [Wooden Bucket 01](https://polyhaven.com/a/wooden_bucket_01), [Wooden Bucket 02](https://polyhaven.com/a/wooden_bucket_02), [Wooden Lantern 01](https://polyhaven.com/a/wooden_lantern_01) | James Ray Cock |
| [Painted Wooden Bench](https://polyhaven.com/a/painted_wooden_bench) | Kirill Sannikov |
| [Metal Jug](https://polyhaven.com/a/metal_jug) | Anzor Lezhava |
| [Standing Chalkboard 01](https://polyhaven.com/a/standing_chalkboard_01) | ParzivalCG |
| [Barrel 03](https://polyhaven.com/a/barrel_03) | Serhii Khromov |
| [Old Tyre](https://polyhaven.com/a/old_tyre) | MP |
| [Wooden Military Crate](https://polyhaven.com/a/wooden_military_crate) | Prabhjinder Singh |
| [Metal Trash Can](https://polyhaven.com/a/metal_trash_can) | GurJas Studios |
| [Wooden Ladder](https://polyhaven.com/a/wooden_ladder) | Miroslav Turura |
| [Wicker Basket 01](https://polyhaven.com/a/wicker_basket_01), [Wicker Basket 02](https://polyhaven.com/a/wicker_basket_02), [Painted Wooden Chair 01](https://polyhaven.com/a/painted_wooden_chair_01) | Kuutti Siitonen |
| [Rubber Boots](https://polyhaven.com/a/rubber_boots) | L |
| [Life Jacket](https://polyhaven.com/a/life_jacket) | PierreB3D |
| [Wooden Broom](https://polyhaven.com/a/wooden_broom), [Dustpan](https://polyhaven.com/a/dustpan) | Balen |
| [Folding Wooden Stool](https://polyhaven.com/a/folding_wooden_stool) | Ulan Cabanilla |
| [Wood Floor Worn](https://polyhaven.com/a/wood_floor_worn), [Wood Cabinet Worn Long](https://polyhaven.com/a/wood_cabinet_worn_long), [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) | Dimitrios Savva, Rico Cilliers |
| [Stained Pine](https://polyhaven.com/a/stained_pine) | Dario Barresi, Jenelle van Heerden |
| [Fine Grained Wood](https://polyhaven.com/a/fine_grained_wood), [White Planks Clean](https://polyhaven.com/a/white_planks_clean), [Wood Planks Grey](https://polyhaven.com/a/wood_planks_grey), [Plywood](https://polyhaven.com/a/plywood), [Rusty Metal 02](https://polyhaven.com/a/rusty_metal_02), [Distressed Painted Planks](https://polyhaven.com/a/distressed_painted_planks) | Rob Tuytel |
| [Worn Corrugated Iron](https://polyhaven.com/a/worn_corrugated_iron) | Jenelle van Heerden, Dimitrios Savva |
| [Rusty Painted Metal](https://polyhaven.com/a/rusty_painted_metal), [Rusty Metal Sheet](https://polyhaven.com/a/rusty_metal_sheet), [Chipped Concrete](https://polyhaven.com/a/chipped_concrete) | Amal Kumar |
| [Poly Wool Herringbone](https://polyhaven.com/a/poly_wool_herringbone) | colormass, Rico Cilliers |

Round 2 of round 10. The barrel stove, the drinks cooler's cabinet and the chainsaw (`barrel_stove_r10.glb`,
`drinks_cooler.glb`, `chainsaw_r10.glb`) are modelled for the game in Blender by `tools/blender/store/hero.py`. Their
surfaces are new sets that `tools/blender/store/derive_tex.py` derives from the CC0 scans below: stove black burned
through to rust, cast iron, stovepipe steel, white and red enamel, brushed aluminium, orange and black moulded plastic.
The same script makes the hemp rope, the lime chinking, the plaid blankets and the pelts' fur. All the scans are CC0 1.0.

| Texture | Author(s) | Used for |
|---|---|---|
| [Rusty Metal 04](https://polyhaven.com/a/rusty_metal_04), [Rusty Metal 05](https://polyhaven.com/a/rusty_metal_05), [Clay Plaster](https://polyhaven.com/a/clay_plaster) | Amal Kumar | the stove's drum, the stovepipe, the chinking |
| [Rust Coarse 01](https://polyhaven.com/a/rust_coarse_01) | Dimitrios Savva, Rico Cilliers | cast iron (stove legs, door, faceplate; the chain) |
| [Blue Metal Plate](https://polyhaven.com/a/blue_metal_plate) | Rob Tuytel | white and red enamel, aluminium trim, blue enamelware |
| [Rubberized Track](https://polyhaven.com/a/rubberized_track) | Charlotte Baglioni | the chainsaw's plastics, the cooler's grille |
| [Rough Linen](https://polyhaven.com/a/rough_linen), [Wool Boucle](https://polyhaven.com/a/wool_boucle), [Curly Teddy Natural](https://polyhaven.com/a/curly_teddy_natural) | colormass, Rico Cilliers | hemp rope; the blankets; the pelts' fur |
| [Brown Leather](https://polyhaven.com/a/brown_leather) | Rob Tuytel | the snowshoes' babiche lacing |

The shop cat (`public/assets/models/store/cat_orange.glb`) is the Gacha Garage's low-poly cat, Mikan, posed in her
curled sleep by the Gacha Garage's CatRig and exported skinned, with her coat repainted as a ginger tabby (fleece
grain from Curly Teddy Natural). Her body, head and skeleton are from "3d modelling my cat: Fripouille" by guillaume
bolis (https://sketchfab.com/3d-models/3d-modelling-my-cat-fripouille-0ab14bf98e754f8d90fe1bf1c84ca66c), licensed
CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The Gacha Garage reposed and decimated it and added her
eyes, eyelids and mouth.

### Pruneau's, round 12: the store in a house (r12-shop)

Pruneau's is now a two-storey clapboard farmhouse with the shop in its old front rooms and the Pruneaus' kitchen in
the back ell (`public/assets/models/store/house.glb`, `src/places/store/house.ts`). The house is modelled for the
game in Blender 4.2 by `tools/blender/store/house.py` (lapped clapboard, casings and 2-over-2 sashes, standing-seam
roofs, gutters and downspouts, the gallery with turned posts, scroll brackets, railings and lattice, two brick
chimneys, the fieldstone foundation, the shop's wainscot, wallpaper, beadboard ceiling and trim, the kitchen's
cabinets, sink and café curtains, the coats on the peg rail, the upstairs rooms seen through the windows, the doors,
the storm door and the mailbox). Its surfaces are derived from the CC0 Poly Haven scans below by
`tools/blender/store/house_tex.py` (recoloured, aged, cut to game sizes). Massing and details follow real rural
general stores in houses: the Commanda General Store (Commanda, Ontario, c. 1885, the owner's home over and behind the
store, a two-storey verandah with turned posts and scroll brackets; Ontario Heritage Trust / historicplaces.ca), the
Québec country stores that began in the ground floor of a farmhouse (historical markers, hmdb.org), and the Toronto
Public Library's photographs of Ontario general-store interiors.

| Model / texture | Source | Author(s) | Licence | Used for |
|---|---|---|---|---|
| `store/old_fridge.glb` | [Old Fridge](https://sketchfab.com/3d-models/old-fridge-68d173f205344455933f861042b99fe3) | dylanheyes | CC BY 4.0 | the kitchen's fridge (converted with `lowpix convert --style realistic`) |
| `store/sat_dish.glb` | [Rusty House Satellite Dish](https://sketchfab.com/3d-models/rusty-house-satellite-dish-929f056abe02416da19d7b1aa805d235) | TomasKiniulis | CC BY 4.0 | the dish on the left wall (lowpix, realistic) |
| `store/firewood_pile.glb` | [Firewood Pile Scan LOWPOLY](https://sketchfab.com/3d-models/firewood-pile-scan-lowpoly-d0853858be5f41beb4600f3b96ac7ef0) | sixonetwo (evan4129) | CC BY 4.0 | the woodpiles behind the ell (lowpix, realistic) |
| [Painted Wooden Table](https://polyhaven.com/a/painted_wooden_table), [Painted Wooden Chair 02](https://polyhaven.com/a/painted_wooden_chair_02), [Painted Wooden Cabinet](https://polyhaven.com/a/painted_wooden_cabinet), [Arm Chair 01](https://polyhaven.com/a/ArmChair_01) | Poly Haven | Kirill Sannikov | CC0 | the kitchen table and chairs, the hutch, the armchair |
| [Electric Stove](https://polyhaven.com/a/electric_stove), [Pot Enamel 01](https://polyhaven.com/a/pot_enamel_01), [Wooden Cutting Board](https://polyhaven.com/a/wooden_cutting_board) | Poly Haven | Kuutti Siitonen | CC0 | the kitchen range, the pot, the board |
| [Vintage Electric Kettle](https://polyhaven.com/a/vintage_electric_kettle) | Poly Haven | SV Garip | CC0 | the kettle |
| [Mantel Clock 01](https://polyhaven.com/a/mantel_clock_01) | Poly Haven | Yann Kervran, Rico Cilliers | CC0 | the clock on the hutch |
| [Planter Box 01](https://polyhaven.com/a/planter_box_01), [Side Table 01](https://polyhaven.com/a/side_table_01) | Poly Haven | James Ray Cock | CC0 | the flower boxes under the windows, the side table |
| [Potted Plant 01](https://polyhaven.com/a/potted_plant_01), [Potted Plant 02](https://polyhaven.com/a/potted_plant_02) | Poly Haven | Rico Cilliers | CC0 | the kitchen and porch plants |
| [Small LPG Tank](https://polyhaven.com/a/small_lpg_tank) | Poly Haven | Ulan Cabanilla | CC0 | the two propane cylinders on the ell (stretched to 100 lb cylinders) |
| [Security Light](https://polyhaven.com/a/security_light) | Poly Haven | Maximilian Schuster | CC0 | the yard light on the ell |
| [Watering Can Metal 01](https://polyhaven.com/a/watering_can_metal_01) | Poly Haven | Charles Nderitu | CC0 | the watering can |
| [Rubber Boots](https://polyhaven.com/a/rubber_boots) | Poly Haven | L | CC0 | the boots on the kitchen's boot tray |
| [Blue Painted Planks](https://polyhaven.com/a/blue_painted_planks), [Fine Grained Wood](https://polyhaven.com/a/fine_grained_wood), [Distressed Painted Planks](https://polyhaven.com/a/distressed_painted_planks), [Green Metal Rust](https://polyhaven.com/a/green_metal_rust), [Wood Planks Grey](https://polyhaven.com/a/wood_planks_grey), [Large Red Bricks](https://polyhaven.com/a/large_red_bricks), [White Planks Clean](https://polyhaven.com/a/white_planks_clean), [Kitchen Wood](https://polyhaven.com/a/kitchen_wood) | Poly Haven | Rob Tuytel | CC0 | clapboard, trim, door and sash paint, the tin roofs, the gallery deck, the chimneys, beadboard (wainscot, ceilings, cabinets), the peg rail |
| [Stacked Stone Wall](https://polyhaven.com/a/stacked_stone_wall), [Wood Floor Worn](https://polyhaven.com/a/wood_floor_worn) | Poly Haven | Dimitrios Savva | CC0 | the foundation and porch piers, the shop floor |
| [Chipped Concrete](https://polyhaven.com/a/chipped_concrete), [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Poly Haven | Amal Kumar | CC0 | the stoop, steps and splash blocks; plaster ceilings, roller blinds, the red arborite counter |
| [Old Linoleum Flooring 01](https://polyhaven.com/a/old_linoleum_flooring_01) | Poly Haven | Charlotte Baglioni | CC0 | the kitchen floor |
| [Rough Linen](https://polyhaven.com/a/rough_linen), [Gingham Check](https://polyhaven.com/a/gingham_check) | Poly Haven | colormass, Rico Cilliers | CC0 | sheer curtains, the kitchen's café curtains |
| Sidewall, 1905–1915, S.A. Maxwell & Co., Chicago, 1979-91-1317 ([Cooper Hewitt](https://collection.cooperhewitt.org/view/objects/asitem/id/160687)), Gift of Victorian Collectibles | Cooper Hewitt, Smithsonian Design Museum (Smithsonian Open Access) | S.A. Maxwell & Co. | CC0 | the shop's wallpaper (`textures/store_hd/wallpaper_shop_*`, tiled and aged by `tools/blender/store/wallpaper.py`) |
| Sidewall, ca. 1915, S.A. Maxwell & Co., 1992-157-6 ([Cooper Hewitt](https://collection.cooperhewitt.org/view/objects/asitem/id/194598)), Gift of Mr. Robert L. and Mrs. Jean L. Thompson | Cooper Hewitt, Smithsonian Design Museum (Smithsonian Open Access) | S.A. Maxwell & Co. | CC0 | the kitchen's wallpaper (`wallpaper_kitchen_*`) |

The plaid mackinaw, the olive work coat and the tuque on the kitchen's peg rail are modelled in `house.py` (their
cloth is the round-10 plaid blanket and Poly Wool Herringbone sets above).

### The cabin (round 7)

Pépère's cabin, its porch, woodshed, outhouse and yard (`src/places/cabin.ts`, `public/assets/models/cabin/`) are
built in Blender by `tools/blender/cabin/` (fetch.py, textures.py, then `blender -b --python build.py`). Geometry
(logs, chinking, gables, purlin roof, shakes, porch, windows, door, furniture) is modelled in those scripts; every
surface uses the photographed CC0 PBR sets below, the props are the photoscanned models listed, and a sky-light
map is baked with Cycles. Pépère's photographs are crops of the Poly Haven HDRI photos below, aged; his letters
are ink on the scanned paper.

| Source | Author | Licence | Used for |
|---|---|---|---|
| [Rough Wood](https://polyhaven.com/a/rough_wood) (`rough_wood`) | Rob Tuytel | CC0 1.0 | logs, boards, shakes, furniture (`wood`) |
| [Weathered Planks](https://polyhaven.com/a/weathered_planks) (`weathered_planks`) | Dario Barresi, Dimitrios Savva | CC0 1.0 | floor |
| [White Rough Plaster](https://polyhaven.com/a/white_rough_plaster) (`white_rough_plaster`) | Rob Tuytel | CC0 1.0 | chinking |
| [Stacked Stone Wall](https://polyhaven.com/a/stacked_stone_wall) (`stacked_stone_wall`) | Dimitrios Savva | CC0 1.0 | footing, hearth, heat shield (`stone`) |
| [Rusty Metal 02](https://polyhaven.com/a/rusty_metal_02) (`rusty_metal_02`) | Rob Tuytel | CC0 1.0 | stove, pipe, hinges, traps (`metal`) |
| [Pine Bark](https://polyhaven.com/a/pine_bark) (`pine_bark`) | Dimitrios Savva | CC0 1.0 | rounds, firewood bark (`bark`) |
| [Wood Chips](https://polyhaven.com/a/wood_chips) (`wood_chips`) | eye-candy.xyz | CC0 1.0 | woodyard chips |
| [Fabric Pattern 07](https://polyhaven.com/a/fabric_pattern_07) (`fabric_pattern_07`) | Rob Tuytel | CC0 1.0 | curtains, towel |
| [Fabric Pattern 05](https://polyhaven.com/a/fabric_pattern_05) (`fabric_pattern_05`) | Rob Tuytel | CC0 1.0 | mattress ticking |
| [Poly Wool Herringbone](https://polyhaven.com/a/poly_wool_herringbone) (`poly_wool_herringbone`) | colormass, Rico Cilliers | CC0 1.0 | army blanket |
| [Caban](https://polyhaven.com/a/caban) (`caban`) | colormass, Rico Cilliers | CC0 1.0 | wool (recoloured) |
| [Brown Leather](https://polyhaven.com/a/brown_leather) (`brown_leather`) | Rob Tuytel | CC0 1.0 | leather, rawhide, pelts |
| [Curly Teddy Natural](https://polyhaven.com/a/curly_teddy_natural) (`curly_teddy_natural`) | colormass, Rico Cilliers | CC0 1.0 | fur on the stretchers |
| [TreeEnd005](https://ambientcg.com/view?id=TreeEnd005) (`TreeEnd005`) | ambientCG (Lennart Demes) | CC0 1.0 | weathered log ends |
| [TreeEnd002](https://ambientcg.com/view?id=TreeEnd002) (`TreeEnd002`) | ambientCG (Lennart Demes) | CC0 1.0 | fresh log ends, rounds, splits |
| [Fabric080](https://ambientcg.com/view?id=Fabric080) (`Fabric080`) | ambientCG (Lennart Demes) | CC0 1.0 | plaid wool blanket |
| [Fabric016](https://ambientcg.com/view?id=Fabric016) (`Fabric016`) | ambientCG (Lennart Demes) | CC0 1.0 | red wool |
| [Fabric068](https://ambientcg.com/view?id=Fabric068) (`Fabric068`) | ambientCG (Lennart Demes) | CC0 1.0 | knitted toque |
| [Carpet001](https://ambientcg.com/view?id=Carpet001) (`Carpet001`) | ambientCG (Lennart Demes) | CC0 1.0 | woven rug |
| [Paper001](https://ambientcg.com/view?id=Paper001) (`Paper001`) | ambientCG (Lennart Demes) | CC0 1.0 | letters, notebook |
| [Lake Pier](https://polyhaven.com/a/lake_pier) (`lake_pier`, HDRI photo) | Alexander Scholten | CC0 1.0 | Pépère's photographs |
| [Frozen Lake](https://polyhaven.com/a/frozen_lake) (`frozen_lake`, HDRI photo) | Alexander Scholten | CC0 1.0 | Pépère's photographs |
| [Lakeside Dawn](https://polyhaven.com/a/lakeside_dawn) (`lakeside_dawn`, HDRI photo) | Greg Zaal, Jarod Guest | CC0 1.0 | Pépère's photographs |
| [Misty Pines](https://polyhaven.com/a/misty_pines) (`misty_pines`, HDRI photo) | Greg Zaal | CC0 1.0 | Pépère's photographs |
| [Snowy Forest Path 01](https://polyhaven.com/a/snowy_forest_path_01) (`snowy_forest_path_01`, HDRI photo) | Oliksiy Yakovlyev | CC0 1.0 | Pépère's photographs |
| [Winter Lake 01](https://polyhaven.com/a/winter_lake_01) (`winter_lake_01`, HDRI photo) | Sergej Majboroda | CC0 1.0 | Pépère's photographs |
| [Radkow Lake](https://polyhaven.com/a/radkow_lake) (`radkow_lake`, HDRI photo) | Grzegorz Wronkowski | CC0 1.0 | Pépère's photographs |
| [Autumn Forest 01](https://polyhaven.com/a/autumn_forest_01) (`autumn_forest_01`, HDRI photo) | Andreas Mischok | CC0 1.0 | Pépère's photographs |
| [Ojibwe Snowshoes](https://sketchfab.com/3d-models/ojibwe-snowshoes-871d7adf536b45c5b2c27f7e2f15e33e) | John Fino (tauricity) | CC BY 4.0 | the snowshoes on the wall (photoscan, decimated) |
| [REAL Army Jacket](https://sketchfab.com/3d-models/real-army-jacket-730e9269cdb647f1898b2b87190d6b4e) | csheffield | CC BY 4.0 | the jacket on the peg (photoscan, decimated, flattened to hang) |

Poly Haven models (CC0 1.0), decimated and packed into one texture atlas:

| Model | Author |
|---|---|
| [Barrel_01](https://polyhaven.com/a/Barrel_01) (`Barrel_01`) | Jorge Camacho |
| [Lantern 01](https://polyhaven.com/a/Lantern_01) (`Lantern_01`) | Rajil Jose Macatangay |
| [Rockingchair 01](https://polyhaven.com/a/Rockingchair_01) (`Rockingchair_01`) | Jorge Camacho |
| [Binoculars](https://polyhaven.com/a/binoculars) (`binoculars`) | Derek Wight |
| [Bolt Action Rifle 7.62](https://polyhaven.com/a/bolt_action_rifle_7_62) (`bolt_action_rifle_7_62`) | Mateusz Sadek |
| [Brass Pan 01](https://polyhaven.com/a/brass_pan_01) (`brass_pan_01`) | Rico Cilliers |
| [Brass Pot 01](https://polyhaven.com/a/brass_pot_01) (`brass_pot_01`) | Rico Cilliers |
| [Can Rusted](https://polyhaven.com/a/can_rusted) (`can_rusted`) | Rahul Chaudhary |
| [Cleaner Tin 01](https://polyhaven.com/a/cleaner_tin_01) (`cleaner_tin_01`) | Tom Phillips |
| [Fishermans Hat](https://polyhaven.com/a/fishermans_hat) (`fishermans_hat`) | PierreB3D |
| [Handsaw Wood](https://polyhaven.com/a/handsaw_wood) (`handsaw_wood`) | Konrad Szałankiewicz |
| [Hanging Picture Frame 01](https://polyhaven.com/a/hanging_picture_frame_01) (`hanging_picture_frame_01`) | James Ray Cock |
| [Hanging Picture Frame 02](https://polyhaven.com/a/hanging_picture_frame_02) (`hanging_picture_frame_02`) | James Ray Cock |
| [Hatchet](https://polyhaven.com/a/hatchet) (`hatchet`) | James Ray Cock, Ulan Cabanilla |
| [Jug 01](https://polyhaven.com/a/jug_01) (`jug_01`) | Kuutti Siitonen |
| [Long Life Food](https://polyhaven.com/a/long_life_food) (`long_life_food`) | Mia Pecina Zorko |
| [Book Encyclopedia Set 01](https://polyhaven.com/a/book_encyclopedia_set_01) (`book_encyclopedia_set_01`) | John Malcolm |
| [Mantel Clock 01](https://polyhaven.com/a/mantel_clock_01) (`mantel_clock_01`) | Yann Kervran, Rico Cilliers |
| [Metal Jerrycan](https://polyhaven.com/a/metal_jerrycan) (`metal_jerrycan`) | Sean Buckley |
| [Metal Jug](https://polyhaven.com/a/metal_jug) (`metal_jug`) | Anzor Lezhava |
| [Oil Tin](https://polyhaven.com/a/oil_tin) (`oil_tin`) | Niklas |
| [Pocket Watch](https://polyhaven.com/a/pocket_watch) (`pocket_watch`) | PierreB3D |
| [Pot Enamel 01](https://polyhaven.com/a/pot_enamel_01) (`pot_enamel_01`) | Kuutti Siitonen |
| [Round Spectacles](https://polyhaven.com/a/round_spectacles) (`round_spectacles`) | Sean Buckley |
| [Rubber Boots](https://polyhaven.com/a/rubber_boots) (`rubber_boots`) | L |
| [Rusted Spade 01](https://polyhaven.com/a/rusted_spade_01) (`rusted_spade_01`) | Blemonade |
| [Standing Picture Frame 01](https://polyhaven.com/a/standing_picture_frame_01) (`standing_picture_frame_01`) | James Ray Cock |
| [Stone Fire Pit](https://polyhaven.com/a/stone_fire_pit) (`stone_fire_pit`) | Sebastian Platen |
| [Vintage Oil Lamp](https://polyhaven.com/a/vintage_oil_lamp) (`vintage_oil_lamp`) | Monsta3D |
| [Vintage Suitcase](https://polyhaven.com/a/vintage_suitcase) (`vintage_suitcase`) | Maximilian Schuster |
| [Wicker Basket 01](https://polyhaven.com/a/wicker_basket_01) (`wicker_basket_01`) | Kuutti Siitonen |
| [Wooden Axe](https://polyhaven.com/a/wooden_axe) (`wooden_axe`) | Ulan Cabanilla |
| [Wooden Bowl 01](https://polyhaven.com/a/wooden_bowl_01) (`wooden_bowl_01`) | Oliver Harries |
| [Wooden Broom](https://polyhaven.com/a/wooden_broom) (`wooden_broom`) | Balen |
| [Wooden Bucket 01](https://polyhaven.com/a/wooden_bucket_01) (`wooden_bucket_01`) | James Ray Cock |
| [Wooden Bucket 02](https://polyhaven.com/a/wooden_bucket_02) (`wooden_bucket_02`) | James Ray Cock |
| [Wooden Candlestick](https://polyhaven.com/a/wooden_candlestick) (`wooden_candlestick`) | Josh Dean |
| [Wooden Crate 01](https://polyhaven.com/a/wooden_crate_01) (`wooden_crate_01`) | James Ray Cock |
| [Wooden Cutting Board](https://polyhaven.com/a/wooden_cutting_board) (`wooden_cutting_board`) | Kuutti Siitonen |
| [Mousetrap](https://polyhaven.com/a/mousetrap) (`mousetrap`) | GreenPixel |
| [Ammo Box](https://polyhaven.com/a/ammo_box) (`ammo_box`) | DanKit |
| [Wooden Spoon](https://polyhaven.com/a/wooden_spoon) (`wooden_spoon`) | Ronnie Barter |
| [Garden Gloves 01](https://polyhaven.com/a/garden_gloves_01) (`garden_gloves_01`) | Satyaki Mandal |
| [Wooden Stool 02](https://polyhaven.com/a/wooden_stool_02) (`wooden_stool_02`) | Kuutti Siitonen |
| [Postcard Set 01](https://polyhaven.com/a/postcard_set_01) (`postcard_set_01`) | James Ray Cock, Jurita Burger |
| [Watering Can Metal 01](https://polyhaven.com/a/watering_can_metal_01) (`watering_can_metal_01`) | Charles Nderitu |
| [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) (`rock_moss_set_01`) | Kless Gyzen |
| [Tree Stump 01](https://polyhaven.com/a/tree_stump_01) (`tree_stump_01`) | Rob Tuytel |
| [Dead Tree Trunk](https://polyhaven.com/a/dead_tree_trunk) (`dead_tree_trunk`) | Rob Tuytel |


### Stations: cooking and the forge lean-to

The stove-top cooking station (`src/game/cooking/`) and Ray's blacksmith lean-to (`src/places/forge.ts`,
`src/places/forge_parts.ts`, `src/game/forge/`) are modelled in code. Food, liquids and the slate are painted at
runtime (`src/game/cooking/paint.ts`, `food.ts`: original pixel art, no sources); everything else uses the places
textures above plus `public/assets/textures/forge/`, made by `src/game/forge/tools/make_textures.py` from these
Poly Haven (CC0) photo textures (same pipeline as the places set). Props reused: Poly Haven `Barrel_01`,
`Lantern_01`, `wooden_cutting_board`, `wooden_spoon` (credited with the props). Sounds are the bank's own.

| Source | Author | Licence | Used by |
|---|---|---|---|
| [Red Bricks 04](https://polyhaven.com/a/red_bricks_04) (`red_bricks_04`) | Rob Tuytel | CC0 1.0 | `brick`, `brick_soot`, `firebrick` |
| [Rust Coarse 01](https://polyhaven.com/a/rust_coarse_01) (`rust_coarse_01`) | Dimitrios Savva, Rico Cilliers | CC0 1.0 | `anvil` |
| [Metal Plate](https://polyhaven.com/a/metal_plate) (`metal_plate`) | Rob Tuytel | CC0 1.0 | `anvil_face` (normal map only) |
| [Dark Rock 02](https://polyhaven.com/a/dark_rock_02) (`dark_rock_02`) | Amal Kumar | CC0 1.0 | `coal` |
| [Burned Ground 01](https://polyhaven.com/a/burned_ground_01) (`burned_ground_01`) | Rob Tuytel | CC0 1.0 | `ash`, `cinder_floor` |
| [Dirt Floor](https://polyhaven.com/a/dirt_floor) (`dirt_floor`) | eye-candy.xyz | CC0 1.0 | `cinder_floor` |
| [Old Sandstone 02](https://polyhaven.com/a/old_sandstone_02) (`old_sandstone_02`) | Dimitrios Savva | CC0 1.0 | `sandstone` |

## Models and textures

Made by `tools/convert_props.py`, `tools/make_textures.py` and `tools/make_vehicle.py`: every model is converted to BUSHED's pixel-art look with lowpix (re-meshed, re-textured, rescaled), every texture is re-sampled and palette-quantised from the scans named here.

### Props (`public/assets/models/<id>.glb`) from Poly Haven

All CC0 1.0 (public domain). Thank you, Poly Haven and its artists.

| Prop id(s) | Source | Author(s) | Licence |
|---|---|---|---|
| `ammo_box` | [ammo_box](https://polyhaven.com/a/ammo_box) | DanKit | CC0 1.0 |
| `Barrel_01` | [Barrel_01](https://polyhaven.com/a/Barrel_01) | Jorge Camacho | CC0 1.0 |
| `Barrel_02` | [Barrel_02](https://polyhaven.com/a/Barrel_02) | Jorge Camacho | CC0 1.0 |
| `barrel_03` | [barrel_03](https://polyhaven.com/a/barrel_03) | Serhii Khromov | CC0 1.0 |
| `barrel_stove` | [barrel_stove](https://polyhaven.com/a/barrel_stove) | MP | CC0 1.0 |
| `binoculars` | [binoculars](https://polyhaven.com/a/binoculars) | Derek Wight | CC0 1.0 |
| `bolt_action_rifle_7_62`, `bolt_action_rifle_7_62_bolt`, `bolt_action_rifle_7_62_round` | [bolt_action_rifle_7_62](https://polyhaven.com/a/bolt_action_rifle_7_62) | Mateusz Sadek | CC0 1.0 |
| `bolt_cutters_01` | [bolt_cutters_01](https://polyhaven.com/a/bolt_cutters_01) | Yann Kervran, Antanas Kep | CC0 1.0 |
| `brass_pan_01` | [brass_pan_01](https://polyhaven.com/a/brass_pan_01) | Rico Cilliers | CC0 1.0 |
| `brass_pot_01` | [brass_pot_01](https://polyhaven.com/a/brass_pot_01) | Rico Cilliers | CC0 1.0 |
| `caged_hanging_light` | [caged_hanging_light](https://polyhaven.com/a/caged_hanging_light) | Ulan Cabanilla | CC0 1.0 |
| `can_rusted` | [can_rusted](https://polyhaven.com/a/can_rusted) | Rahul Chaudhary | CC0 1.0 |
| `cardboard_box_01` | [cardboard_box_01](https://polyhaven.com/a/cardboard_box_01) | Rahul Chaudhary | CC0 1.0 |
| `CashRegister_01` | [CashRegister_01](https://polyhaven.com/a/CashRegister_01) | Joe Seabuhr | CC0 1.0 |
| `CheeseBox_01` | [CheeseBox_01](https://polyhaven.com/a/CheeseBox_01) | Gabriel Radić | CC0 1.0 |
| `cleaner_tin_01` | [cleaner_tin_01](https://polyhaven.com/a/cleaner_tin_01) | Tom Phillips | CC0 1.0 |
| `crowbar_01` | [crowbar_01](https://polyhaven.com/a/crowbar_01) | Alexander Otterbeck | CC0 1.0 |
| `drawer_cabinet` | [drawer_cabinet](https://polyhaven.com/a/drawer_cabinet) | Ulan Cabanilla | CC0 1.0 |
| `electricity_pole_01`, `electricity_pole_02`, `electricity_pole_03` | [modular_electricity_poles](https://polyhaven.com/a/modular_electricity_poles) | James Ray Cock | CC0 1.0 |
| `fish_knife` | [fish_knife](https://polyhaven.com/a/fish_knife) | Mateusz Sadek | CC0 1.0 |
| `fishermans_hat` | [fishermans_hat](https://polyhaven.com/a/fishermans_hat) | PierreB3D | CC0 1.0 |
| `garden_gloves_01` | [garden_gloves_01](https://polyhaven.com/a/garden_gloves_01) | Satyaki Mandal | CC0 1.0 |
| `hand_plane_no4` | [hand_plane_no4](https://polyhaven.com/a/hand_plane_no4) | Satyaki Mandal | CC0 1.0 |
| `handsaw_wood` | [handsaw_wood](https://polyhaven.com/a/handsaw_wood) | Konrad Szałankiewicz | CC0 1.0 |
| `hatchet` | [hatchet](https://polyhaven.com/a/hatchet) | James Ray Cock, Ulan Cabanilla | CC0 1.0 |
| `industrial_wall_lamp` | [industrial_wall_lamp](https://polyhaven.com/a/industrial_wall_lamp) | Kuutti Siitonen | CC0 1.0 |
| `jug_01` | [jug_01](https://polyhaven.com/a/jug_01) | Kuutti Siitonen | CC0 1.0 |
| `Lantern_01` | [Lantern_01](https://polyhaven.com/a/Lantern_01) | Rajil Jose Macatangay | CC0 1.0 |
| `long_life_food_beans`, `long_life_food_milk`, `long_life_food_sardines`, `long_life_food_tomatoes` | [long_life_food](https://polyhaven.com/a/long_life_food) | Mia Pecina Zorko | CC0 1.0 |
| `machete` | [machete](https://polyhaven.com/a/machete) | Ulan Cabanilla | CC0 1.0 |
| `mantel_clock_01` | [mantel_clock_01](https://polyhaven.com/a/mantel_clock_01) | Yann Kervran, Rico Cilliers | CC0 1.0 |
| `measuring_tape_01` | [measuring_tape_01](https://polyhaven.com/a/measuring_tape_01) | Kuutti Siitonen | CC0 1.0 |
| `medical_box` | [medical_box](https://polyhaven.com/a/medical_box) | Ulan Cabanilla | CC0 1.0 |
| `medical_tape` | [medical_tape](https://polyhaven.com/a/medical_tape) | Miroslav Turura | CC0 1.0 |
| `metal_jerrycan` | [metal_jerrycan](https://polyhaven.com/a/metal_jerrycan) | Sean Buckley | CC0 1.0 |
| `metal_jug` | [metal_jug](https://polyhaven.com/a/metal_jug) | Anzor Lezhava | CC0 1.0 |
| `metal_trash_can`, `metal_trash_can_rust` | [metal_trash_can](https://polyhaven.com/a/metal_trash_can) | GurJas Studios | CC0 1.0 |
| `mousetrap` | [mousetrap](https://polyhaven.com/a/mousetrap) | GreenPixel | CC0 1.0 |
| `oil_tin` | [oil_tin](https://polyhaven.com/a/oil_tin) | Niklas | CC0 1.0 |
| `old_bed_frame` | [old_bed_frame](https://polyhaven.com/a/old_bed_frame) | Luca B | CC0 1.0 |
| `old_tyre` | [old_tyre](https://polyhaven.com/a/old_tyre) | MP | CC0 1.0 |
| `painted_wooden_bench` | [painted_wooden_bench](https://polyhaven.com/a/painted_wooden_bench) | Kirill Sannikov | CC0 1.0 |
| `painted_wooden_cabinet` | [painted_wooden_cabinet](https://polyhaven.com/a/painted_wooden_cabinet) | Kirill Sannikov | CC0 1.0 |
| `picke_dirty_01` | [picke_dirty_01](https://polyhaven.com/a/picke_dirty_01) | Dennis Halbeck | CC0 1.0 |
| `plastic_bottle_gallon` | [plastic_bottle_gallon](https://polyhaven.com/a/plastic_bottle_gallon) | Rahul Chaudhary | CC0 1.0 |
| `pliers` | [pliers](https://polyhaven.com/a/pliers) | PierreB3D | CC0 1.0 |
| `portable_generator` | [portable_generator](https://polyhaven.com/a/portable_generator) | James Ray Cock | CC0 1.0 |
| `pot_enamel_01` | [pot_enamel_01](https://polyhaven.com/a/pot_enamel_01) | Kuutti Siitonen | CC0 1.0 |
| `propane_tank` | [propane_tank](https://polyhaven.com/a/propane_tank) | Slinc | CC0 1.0 |
| `Rockingchair_01` | [Rockingchair_01](https://polyhaven.com/a/Rockingchair_01) | Jorge Camacho | CC0 1.0 |
| `rubber_boots`, `rubber_boots_clean` | [rubber_boots](https://polyhaven.com/a/rubber_boots) | L | CC0 1.0 |
| `rusted_hacksaw` | [rusted_hacksaw](https://polyhaven.com/a/rusted_hacksaw) | Dabou Master | CC0 1.0 |
| `rusted_spade_01` | [rusted_spade_01](https://polyhaven.com/a/rusted_spade_01) | Blemonade | CC0 1.0 |
| `seadogs_compass` | [seadogs_compass](https://polyhaven.com/a/seadogs_compass) | Benny Weimer | CC0 1.0 |
| `Shelf_01` | [Shelf_01](https://polyhaven.com/a/Shelf_01) | Gabriel Radić | CC0 1.0 |
| `signal_flashlight` | [signal_flashlight](https://polyhaven.com/a/signal_flashlight) | Jiří Ptáček | CC0 1.0 |
| `sledgehammer_01` | [sledgehammer_01](https://polyhaven.com/a/sledgehammer_01) | Dylan Guzman | CC0 1.0 |
| `small_lpg_tank` | [small_lpg_tank](https://polyhaven.com/a/small_lpg_tank) | Ulan Cabanilla | CC0 1.0 |
| `small_oil_can_01` | [small_oil_can_01](https://polyhaven.com/a/small_oil_can_01) | Raven van de Werken | CC0 1.0 |
| `steel_frame_shelves_01` | [steel_frame_shelves_01](https://polyhaven.com/a/steel_frame_shelves_01) | James Ray Cock | CC0 1.0 |
| `stone_fire_pit` | [stone_fire_pit](https://polyhaven.com/a/stone_fire_pit) | Sebastian Platen | CC0 1.0 |
| `street_lamp_01` | [street_lamp_01](https://polyhaven.com/a/street_lamp_01) | Josh Dean | CC0 1.0 |
| `tire_pump` | [tire_pump](https://polyhaven.com/a/tire_pump) | Garrison Gager | CC0 1.0 |
| `vintage_cabinet_01` | [vintage_cabinet_01](https://polyhaven.com/a/vintage_cabinet_01) | Rico Cilliers | CC0 1.0 |
| `vintage_day_bed` | [vintage_day_bed](https://polyhaven.com/a/vintage_day_bed) | Aron Łyczek | CC0 1.0 |
| `vintage_flashlight` | [vintage_flashlight](https://polyhaven.com/a/vintage_flashlight) | Omar M. El-Safy | CC0 1.0 |
| `vintage_lighter` | [vintage_lighter](https://polyhaven.com/a/vintage_lighter) | Slinc | CC0 1.0 |
| `vintage_oil_lamp` | [vintage_oil_lamp](https://polyhaven.com/a/vintage_oil_lamp) | Monsta3D | CC0 1.0 |
| `vintage_radio_transceiver` | [vintage_radio_transceiver](https://polyhaven.com/a/vintage_radio_transceiver) | Mateusz Sadek | CC0 1.0 |
| `vintage_suitcase`, `vintage_suitcase_02` | [vintage_suitcase](https://polyhaven.com/a/vintage_suitcase) | Maximilian Schuster | CC0 1.0 |
| `vintage_wooden_drawer_01` | [vintage_wooden_drawer_01](https://polyhaven.com/a/vintage_wooden_drawer_01) | James Ray Cock | CC0 1.0 |
| `wall_clock` | [wall_clock](https://polyhaven.com/a/wall_clock) | PierreB3D | CC0 1.0 |
| `wicker_basket_01` | [wicker_basket_01](https://polyhaven.com/a/wicker_basket_01) | Kuutti Siitonen | CC0 1.0 |
| `wicker_basket_02` | [wicker_basket_02](https://polyhaven.com/a/wicker_basket_02) | Kuutti Siitonen | CC0 1.0 |
| `wine_bottle_alsace`, `wine_bottle_bordeaux`, `wine_bottle_burgundy`, `wine_bottle_champagne` | [wine_bottles_01](https://polyhaven.com/a/wine_bottles_01) | Rico Cilliers, Jurita Burger | CC0 1.0 |
| `wooden_axe` | [wooden_axe](https://polyhaven.com/a/wooden_axe) | Ulan Cabanilla | CC0 1.0 |
| `wooden_axe_02` | [wooden_axe_02](https://polyhaven.com/a/wooden_axe_02) | Ulan Cabanilla | CC0 1.0 |
| `wooden_axe_03` | [wooden_axe_03](https://polyhaven.com/a/wooden_axe_03) | Ulan Cabanilla | CC0 1.0 |
| `wooden_bookshelf_worn` | [wooden_bookshelf_worn](https://polyhaven.com/a/wooden_bookshelf_worn) | Ulan Cabanilla | CC0 1.0 |
| `wooden_bowl_01` | [wooden_bowl_01](https://polyhaven.com/a/wooden_bowl_01) | Oliver Harries | CC0 1.0 |
| `wooden_bowl_02` | [wooden_bowl_02](https://polyhaven.com/a/wooden_bowl_02) | Kuutti Siitonen | CC0 1.0 |
| `wooden_bucket_01` | [wooden_bucket_01](https://polyhaven.com/a/wooden_bucket_01) | James Ray Cock | CC0 1.0 |
| `wooden_bucket_02` | [wooden_bucket_02](https://polyhaven.com/a/wooden_bucket_02) | James Ray Cock | CC0 1.0 |
| `wooden_candlestick` | [wooden_candlestick](https://polyhaven.com/a/wooden_candlestick) | Josh Dean | CC0 1.0 |
| `wooden_crate_01` | [wooden_crate_01](https://polyhaven.com/a/wooden_crate_01) | James Ray Cock | CC0 1.0 |
| `wooden_crate_02` | [wooden_crate_02](https://polyhaven.com/a/wooden_crate_02) | James Ray Cock, Jurita Burger | CC0 1.0 |
| `wooden_cutting_board` | [wooden_cutting_board](https://polyhaven.com/a/wooden_cutting_board) | Kuutti Siitonen | CC0 1.0 |
| `wooden_display_shelves_01` | [wooden_display_shelves_01](https://polyhaven.com/a/wooden_display_shelves_01) | James Ray Cock | CC0 1.0 |
| `wooden_hammer_01` | [wooden_hammer_01](https://polyhaven.com/a/wooden_hammer_01) | James Ray Cock | CC0 1.0 |
| `wooden_ladder` | [wooden_ladder](https://polyhaven.com/a/wooden_ladder) | Miroslav Turura | CC0 1.0 |
| `wooden_lantern_01` | [wooden_lantern_01](https://polyhaven.com/a/wooden_lantern_01) | James Ray Cock | CC0 1.0 |
| `wooden_military_crate` | [wooden_military_crate](https://polyhaven.com/a/wooden_military_crate) | Prabhjinder Singh | CC0 1.0 |
| `wooden_picnic_table` | [wooden_picnic_table](https://polyhaven.com/a/wooden_picnic_table) | Ulan Cabanilla | CC0 1.0 |
| `wooden_pier_section_01`, `wooden_pier_section_02`, `wooden_pier_section_03`, `wooden_pier_section_04`, `wooden_pier_section_05` | [modular_wooden_pier](https://polyhaven.com/a/modular_wooden_pier) | Rico Cilliers | CC0 1.0 |
| `wooden_spoon` | [wooden_spoon](https://polyhaven.com/a/wooden_spoon) | Ronnie Barter | CC0 1.0 |
| `wooden_stool_01` | [wooden_stool_01](https://polyhaven.com/a/wooden_stool_01) | Kuutti Siitonen | CC0 1.0 |
| `wooden_stool_02` | [wooden_stool_02](https://polyhaven.com/a/wooden_stool_02) | Kuutti Siitonen | CC0 1.0 |
| `WoodenChair_01` | [WoodenChair_01](https://polyhaven.com/a/WoodenChair_01) | Jake Mobley | CC0 1.0 |
| `WoodenTable_01` | [WoodenTable_01](https://polyhaven.com/a/WoodenTable_01) | Ethan Place | CC0 1.0 |
| `WoodenTable_02` | [WoodenTable_02](https://polyhaven.com/a/WoodenTable_02) | Fran Calvente | CC0 1.0 |
| `WoodenTable_03` | [WoodenTable_03](https://polyhaven.com/a/WoodenTable_03) | Gabriel Radić | CC0 1.0 |
| `worn_metal_rack` | [worn_metal_rack](https://polyhaven.com/a/worn_metal_rack) | Luca B | CC0 1.0 |

### Tiling textures (`public/assets/textures/`) from Poly Haven

| Texture | Source scan(s) | Author(s) | Licence |
|---|---|---|---|
| `terrain/forest_floor` | [forrest_ground_03](https://polyhaven.com/a/forrest_ground_03) | Rob Tuytel | CC0 1.0 |
| `terrain/dead_leaves` | [forest_leaves_02](https://polyhaven.com/a/forest_leaves_02) | Rob Tuytel | CC0 1.0 |
| `terrain/moss` | [sparse_grass](https://polyhaven.com/a/sparse_grass) | Amal Kumar | CC0 1.0 |
| `terrain/grass` | [forrest_ground_01](https://polyhaven.com/a/forrest_ground_01) | Rob Tuytel | CC0 1.0 |
| `terrain/dirt` | [dirt](https://polyhaven.com/a/dirt) | Charlotte Baglioni | CC0 1.0 |
| `terrain/mud` | [brown_mud_02](https://polyhaven.com/a/brown_mud_02) | Rob Tuytel | CC0 1.0 |
| `terrain/mud_ruts` | [muddy_tracks](https://polyhaven.com/a/muddy_tracks) | Amal Kumar | CC0 1.0 |
| `terrain/gravel_road` | [rocky_trail](https://polyhaven.com/a/rocky_trail) | Amal Kumar | CC0 1.0 |
| `terrain/granite` | [rock_08](https://polyhaven.com/a/rock_08) | Rob Tuytel | CC0 1.0 |
| `terrain/lichen_rock` | [lichen_rock](https://polyhaven.com/a/lichen_rock) | Rico Cilliers | CC0 1.0 |
| `terrain/pebbles` | [ganges_river_pebbles](https://polyhaven.com/a/ganges_river_pebbles) | Amal Kumar | CC0 1.0 |
| `terrain/gravel_road_ruts` | [rocky_trail](https://polyhaven.com/a/rocky_trail), [dirt](https://polyhaven.com/a/dirt), [forrest_ground_01](https://polyhaven.com/a/forrest_ground_01) | Amal Kumar, Charlotte Baglioni, Rob Tuytel | CC0 1.0 |
| `building/log_wall` | [wood_trunk_wall](https://polyhaven.com/a/wood_trunk_wall) | Amal Kumar | CC0 1.0 |
| `building/rough_planks` | [weathered_planks](https://polyhaven.com/a/weathered_planks) | Dario Barresi, Dimitrios Savva | CC0 1.0 |
| `building/floor_boards` | [wood_floor_worn](https://polyhaven.com/a/wood_floor_worn) | Dimitrios Savva | CC0 1.0 |
| `building/corrugated_rust` | [rusty_corrugated_iron](https://polyhaven.com/a/rusty_corrugated_iron) | Charlotte Baglioni | CC0 1.0 |
| `building/fieldstone` | [stone_wall](https://polyhaven.com/a/stone_wall) | Dario Barresi, Charlotte Baglioni | CC0 1.0 |
| `building/painted_siding` | [distressed_painted_planks](https://polyhaven.com/a/distressed_painted_planks) | Rob Tuytel | CC0 1.0 |
| `building/concrete` | [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | Rob Tuytel | CC0 1.0 |
| `building/cedar_shakes` | [weathered_planks](https://polyhaven.com/a/weathered_planks) | Dario Barresi, Dimitrios Savva | CC0 1.0 |
| `building/window_grime` | [dirty_concrete](https://polyhaven.com/a/dirty_concrete) | Rob Tuytel | CC0 1.0 |

### Vehicles from Sketchfab (CC BY 4.0, attribution required)

Converted, re-meshed, re-textured, split into parts (wheels, steering wheel, glass) and rescaled; the Jeep's insignia and the modeller's stencilled signature painted out. Changes were made.

| File | Source | Author | Licence |
|---|---|---|---|
| `jeep.glb` | [willys-jeep-d6e73ec5537e49269ec92b8ab78230c2](https://sketchfab.com/3d-models/willys-jeep-d6e73ec5537e49269ec92b8ab78230c2) | snjvsngh_negi | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `npc_pickup.glb` | [1962-willys-jeep-pick-up-43394652043a4387be183ef75d7af5a1](https://sketchfab.com/3d-models/1962-willys-jeep-pick-up-43394652043a4387be183ef75d7af5a1) | LxNazarov | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `trailer.glb` | [trailer-5a53a60a27144183ab825f559ed73a80](https://sketchfab.com/3d-models/trailer-5a53a60a27144183ab825f559ed73a80) | svartfilin | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution (reproduce it wherever the game's credits are shown):

* `jeep.glb`: This work is based on "Willys Jeep" (https://sketchfab.com/3d-models/willys-jeep-d6e73ec5537e49269ec92b8ab78230c2) by snjvsngh_negi (https://sketchfab.com/snjvsngh_negi) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (converted to pixel art, re-meshed, split into parts, markings painted out).
* `npc_pickup.glb`: This work is based on "1962 Willys Jeep Pick-Up" (https://sketchfab.com/3d-models/1962-willys-jeep-pick-up-43394652043a4387be183ef75d7af5a1) by LxNazarov (https://sketchfab.com/LxNazarov) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (converted to pixel art, re-meshed, split into parts).
* `trailer.glb`: This work is based on "Trailer" (https://sketchfab.com/3d-models/trailer-5a53a60a27144183ab825f559ed73a80) by svartfilin (https://sketchfab.com/svartfilin) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (converted to pixel art, re-meshed, split into parts).

### The pickup (round 7: `public/assets/vehicles/pickup.glb`, CC BY 4.0, attribution required)

Reworked in headless Blender by `tools/blender/vehicle/build_vehicle.py`: re-framed, the driver's door cut out and
hinged, hood / tailgate / bumper / wheels / steering wheel pivoted, lamps split, badges and numberplate atlas removed,
bed stakes, log bunks and a bed winch added, a far LOD made. Weathering (mud, dust, rust) is painted in the shader
(`src/vehicles/truck.ts`); the dash controls, gauges, radio, phone cradle and mirrors are built in code (`src/vehicles/cab.ts`).
Changes were made. Details in `public/assets/vehicles/ATTRIBUTION.json`.

| File | Source | Author | Licence |
|---|---|---|---|
| `pickup.glb` | ["Lightbody Lifted '85 - Low poly model"](https://sketchfab.com/3d-models/67beae18c3d24be68f9c8f0ec382d8e3) | [DanielZhabotinsky](https://sketchfab.com/DanielZhabotinsky) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

The photo layers the shader lays over the paint, trim, tyres and dash (`public/assets/vehicles/`):

| File | Source | Author | Licence |
|---|---|---|---|
| `mud.jpg` | [Brown Mud 02](https://polyhaven.com/a/brown_mud_02) | Rob Tuytel | CC0 1.0 |
| `dust.jpg` | [Dry Mud Field 001](https://polyhaven.com/a/dry_mud_field_001) | Rob Tuytel, Rico Cilliers | CC0 1.0 |
| `rust.jpg` (from `tools/blender/truck/photos/built/rust`) | [Rust Coarse 01](https://polyhaven.com/a/rust_coarse_01), ambientCG Rust004 | Dimitrios Savva, Rico Cilliers; Lennart Demes | CC0 1.0 |
| `dash_grain.jpg` (from `tools/blender/truck/photos/vehicle/dash_plastic`) | ambientCG Plastic012A, Scratches001 | Lennart Demes | CC0 1.0 |

* `pickup.glb`: This work is based on "Lightbody Lifted '85 - Low poly model" (https://sketchfab.com/3d-models/67beae18c3d24be68f9c8f0ec382d8e3) by DanielZhabotinsky (https://sketchfab.com/DanielZhabotinsky) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (split into parts, door cut and hinged, badges removed, logging kit added, weathered, far LOD).

### The logging truck (round 6, retired; its `truck.glb` was removed in round 7, the generator stays in `tools/blender/truck/`)

Modelled in headless Blender by `tools/blender/truck/` from the author's own taxi pipeline for หลอนยันปลายทาง
(effective-octo-train/tools/blender: vlib.py, taxi_body.py, taxi_exterior.py, taxi_parts.py, taxi_interior.py,
weather.py, render_glb.py): the taxi's front half became the cab; the flatbed, bunks, stakes, headache rack, winch
bumper, light bar, flaps and tyres are new (`truck_parts.py`, `build_truck.py`). The painter's CC0 photo detail
(`tools/blender/truck/photos/`, copied from the taxi pipeline) and BUSHED's own `places/board_grey` and `places/iron`
textures (credited above):

| File | Source | Author | Licence |
|---|---|---|---|
| `photos/vehicle/taxi_paint_*` (streaks, scratches, water spots, sill rust) | ambientCG Scratches001, Scratches004, SurfaceImperfections006, Leaking004, Rust004 | Lennart Demes | CC0 1.0 |
| `photos/vehicle/dash_plastic` | ambientCG Plastic012A, Scratches001 | Lennart Demes | CC0 1.0 |
| `photos/vehicle/fabric_seat` | ambientCG Fabric012 | Lennart Demes | CC0 1.0 |
| `photos/vehicle/leather_seat` | [brown_leather](https://polyhaven.com/a/brown_leather) | Rob Tuytel | CC0 1.0 |
| `photos/vehicle/headliner` | ambientCG Fabric062 | Lennart Demes | CC0 1.0 |
| `photos/vehicle/carpet` | [dirty_carpet](https://polyhaven.com/a/dirty_carpet) | Rohit Seervi | CC0 1.0 |
| `photos/built/rust` | [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01), ambientCG Rust004 | Dimitrios Savva, Rico Cilliers; Lennart Demes | CC0 1.0 |
| `photos/ground/soil` | [red_laterite_soil_stones](https://polyhaven.com/a/red_laterite_soil_stones), [forest_ground_04](https://polyhaven.com/a/forest_ground_04) | Amal Kumar; Rob Tuytel, Rico Cilliers | CC0 1.0 |

Truck sounds (`public/assets/sfx/truck/`, reused from หลอนยันปลายทาง with its credits; the engine itself is
synthesised in code, the idle / gravel / start / horn loops are BUSHED's own `vehicle/` recordings):

| File | Source | Author | Licence |
|---|---|---|---|
| `bush_scrape_1.mp3` | ["Rustling Bushes.wav"](https://freesound.org/people/KALeigh0218/sounds/655928/) | KALeigh0218 | CC0 1.0 |
| `bush_scrape_2.mp3` | ["Rustling Bushes"](https://freesound.org/people/nicholasolsen/sounds/178870/) | nicholasolsen | CC0 1.0 |
| `bush_scrape_3.mp3` | ["Rustling Foliage in Forest"](https://freesound.org/people/sillygrizzlies/sounds/635053/) | sillygrizzlies | CC0 1.0 |
| `metal_knock_1..4.mp3` | ["Knock on door metal"](https://freesound.org/people/MarcelWagner/sounds/639658/) | MarcelWagner | CC0 1.0 |
| `gear_shift_1..3.mp3` | [freesound 630543](https://freesound.org/people/mincedbeats/sounds/630543/) | mincedbeats | CC0 1.0 |
| `splash_1..2.mp3` | [freesound 524524](https://freesound.org/people/vero.marengere/sounds/524524/) | vero.marengere | CC0 1.0 |

### Camp-story cryptids from Sketchfab (CC BY 4.0, attribution required)

The sidehill gouger, hoop snake, splinter cat and goofus bird (`public/assets/models/creatures/cryptids/`), rebuilt by `tools/blender/cryptids4/*.py`: rebaked onto a game skeleton, rescaled, decimated or smoothed, textures merged into one atlas and recoloured, small bead eyes added, clips cut and renamed. The gouger is a kitbash (a doe with a goat's horns, its right legs shortened). Changes were made. Details in `ATTRIBUTION.json` there. The splinter cat and the hodag are the low-poly pass (`tools/blender/lowpoly/*.py`): decimated to a few thousand faceted triangles with the source detail baked into a new texture; the hodag is a kitbash (a Baurusuchus's body, legs, tail and teeth with a Poly Haven bull's horns, plates, a tail spear and a throat sac made in Blender), re-skinned to the game's procedural hodag rig.

| File | Source | Author | Licence |
|---|---|---|---|
| `gouger.glb` | [Realistic Animated Doe 3D Model](https://sketchfab.com/3d-models/realistic-animated-doe-3d-model-b6172618aa304473a4cf7b9246c0a218) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `gouger.glb` (horns) | [Goat](https://sketchfab.com/3d-models/goat-5d7431517b634f4e9e8c0f3729cd9c59) | [GerardoA400](https://sketchfab.com/GerardoA400) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `hoopsnake.glb` | [Black Mamba - Rigged Snake, 6 Science Anims](https://sketchfab.com/3d-models/black-mamba-rigged-snake-6-science-anims-7427c67d7c954cb3a05c0830a8de8da6) | [Animal Animator](https://sketchfab.com/animalanimator) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `splintercat.glb` | [lynx](https://sketchfab.com/3d-models/lynx-aff6767399cf4daca1a82b43ccaa1252) | [Paleo Modelist](https://sketchfab.com/victory_) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `hodag.glb` | [Animated Baurusuchus](https://sketchfab.com/3d-models/animated-baurusuchus-df9dfe0920d54faf99f94e88b33d7a8d) | [Anees Animates](https://sketchfab.com/AneesAnimates) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `hodag.glb` (horns) | [Bull Head](https://polyhaven.com/a/bull_head) | Poly Haven | CC0 1.0 |
| `roperite.glb` | [Realistic Animated Donkey 3D Model](https://sketchfab.com/3d-models/realistic-animated-donkey-3d-model-2b4086035df94d9e88fd0f18d34b3872) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `hugag.glb` | [Moose Animated Cel Shading 3D Model](https://sketchfab.com/3d-models/moose-animated-cel-shading-3d-model-33ce37106a24493ba4a6a6e2a9433bb6) (via the game's `moose/cow.glb`) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `billdad.glb` | [Rabbit Rigged](https://sketchfab.com/3d-models/rabbit-rigged-e7213589744d436b9d96e2dbb31198a5) (via the game's `hare/hare.glb`) | [FourthGreen](https://sketchfab.com/FourthGreen) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `wapaloosie.glb` | [Realistic_squirrel_3d_model](https://sketchfab.com/3d-models/realistic-squirrel-3d-model-b492079385ff407ab68aa7f72c88f828) (via the game's `squirrel/squirrel.glb`) | [mgddeldeen9020](https://sketchfab.com/mgddeldeen9020) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `goofus.glb` | [Crow](https://sketchfab.com/3d-models/crow-d5a9b0df4da3493688b63ce42c8a83e2) | [Alexei Ostapenko](https://sketchfab.com/alexanders823) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution:

* `gouger.glb`: This work is based on "Realistic Animated Doe 3D Model" (https://sketchfab.com/3d-models/realistic-animated-doe-3d-model-b6172618aa304473a4cf7b9246c0a218) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) and "Goat" (https://sketchfab.com/3d-models/goat-5d7431517b634f4e9e8c0f3729cd9c59) by GerardoA400 (https://sketchfab.com/GerardoA400), licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `hoopsnake.glb`: This work is based on "Black Mamba - Rigged Snake, 6 Science Anims" (https://sketchfab.com/3d-models/black-mamba-rigged-snake-6-science-anims-7427c67d7c954cb3a05c0830a8de8da6) by Animal Animator (https://sketchfab.com/animalanimator) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `splintercat.glb`: This work is based on "lynx" (https://sketchfab.com/3d-models/lynx-aff6767399cf4daca1a82b43ccaa1252) by Paleo Modelist (https://sketchfab.com/victory_) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `hodag.glb`: This work is based on "Animated Baurusuchus" (https://sketchfab.com/3d-models/animated-baurusuchus-df9dfe0920d54faf99f94e88b33d7a8d) by Anees Animates (https://sketchfab.com/AneesAnimates) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (kitbashed, reshaped, decimated, re-rigged, texture rebaked and repainted).
* `goofus.glb`: This work is based on "Crow" (https://sketchfab.com/3d-models/crow-d5a9b0df4da3493688b63ce42c8a83e2) by Alexei Ostapenko (https://sketchfab.com/alexanders823) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `roperite.glb`: This work is based on "Realistic Animated Donkey 3D Model" (https://sketchfab.com/3d-models/realistic-animated-donkey-3d-model-2b4086035df94d9e88fd0f18d34b3872) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (saddle and hair cards removed, a made tail and mane added, bead eyes, rebaked onto a game skeleton, decimated, texture rebaked and repainted; the rope snout is the game's own).
* `hugag.glb`: This work is based on "Moose Animated Cel Shading 3D Model" (https://sketchfab.com/3d-models/moose-animated-cel-shading-3d-model-33ce37106a24493ba4a6a6e2a9433bb6) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (scaled up, the upper lip pulled long, ears enlarged, legs thickened, bead eyes, decimated, texture rebaked and repainted).
* `billdad.glb`: This work is based on "Rabbit Rigged" (https://sketchfab.com/3d-models/rabbit-rigged-e7213589744d436b9d96e2dbb31198a5) by FourthGreen (https://sketchfab.com/FourthGreen) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (scaled up, ears shrunk, whiskers removed, hind feet spread, a made bill and paddle tail added, bead eyes, decimated, texture rebaked and repainted).
* `wapaloosie.glb`: This work is based on "Realistic_squirrel_3d_model" (https://sketchfab.com/3d-models/realistic-squirrel-3d-model-b492079385ff407ab68aa7f72c88f828) by mgddeldeen9020 (https://sketchfab.com/mgddeldeen9020) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (scaled up, the body stretched long, legs thickened, bead eyes, decimated, texture rebaked and repainted).

### Cryptids on scanned and sculpted real animals (CC BY 4.0, attribution required)

Bigfoot, squonk, snow wasset, teakettler and gumberoo (`public/assets/models/creatures/cryptids/baked/`), rebuilt by `tools/blender/lowpoly/real8b.py`: decimated to 7.5-12k triangles, colour and normals baked from the source in Blender, re-rigged to the game's existing skeleton (tools/blender/lowpoly/real8b.py). Each was reshaped and recoloured into its cryptid (details in `../cryptids/ATTRIBUTION.json`). Changes were made.

| File | Source | Author | Licence |
|---|---|---|---|
| `baked/bigfoot.glb` | [chimpanzee Monkey 3d model free](https://sketchfab.com/3d-models/chimpanzee-monkey-3d-model-free-24b5305fd671484d90d0f0c7f051ea17) | [iRahulRajput](https://sketchfab.com/rt699448) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `baked/squonk.glb` | [Naked_mole_rat](https://sketchfab.com/3d-models/naked-mole-rat-c64889cea3b94fbeb5e57a366b7cb500) | [barlarkey](https://sketchfab.com/barlarkey) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `baked/wasset.glb` | [Hermine (Mustela erminea) naturalisé](https://sketchfab.com/3d-models/hermine-mustela-erminea-naturalise-1d939ebad06448e0963896638b7f53ec) | [JChanteloupUPS](https://sketchfab.com/JChanteloupUPS) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `baked/teakettler.glb` | [Hermine (Mustela erminea) naturalisé](https://sketchfab.com/3d-models/hermine-mustela-erminea-naturalise-1d939ebad06448e0963896638b7f53ec) | [JChanteloupUPS](https://sketchfab.com/JChanteloupUPS) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `baked/gumberoo.glb` | [Realistic Animated Bear 3D Model](https://sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution:

* `baked/bigfoot.glb`: This work is based on "chimpanzee Monkey 3d model free" (https://sketchfab.com/3d-models/chimpanzee-monkey-3d-model-free-24b5305fd671484d90d0f0c7f051ea17) by iRahulRajput (https://sketchfab.com/rt699448) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `baked/squonk.glb`: This work is based on "Naked_mole_rat" (https://sketchfab.com/3d-models/naked-mole-rat-c64889cea3b94fbeb5e57a366b7cb500) by barlarkey (https://sketchfab.com/barlarkey) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `baked/wasset.glb`: This work is based on "Hermine (Mustela erminea) naturalisé" (https://sketchfab.com/3d-models/hermine-mustela-erminea-naturalise-1d939ebad06448e0963896638b7f53ec) by JChanteloupUPS (https://sketchfab.com/JChanteloupUPS) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `baked/teakettler.glb`: This work is based on "Hermine (Mustela erminea) naturalisé" (https://sketchfab.com/3d-models/hermine-mustela-erminea-naturalise-1d939ebad06448e0963896638b7f53ec) by JChanteloupUPS (https://sketchfab.com/JChanteloupUPS) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `baked/gumberoo.glb`: This work is based on "Realistic Animated Bear 3D Model" (https://sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.

### Real animals from Sketchfab (CC BY 4.0, attribution required)

The camp dog (the Axehandle Hound), the white-tailed deer and moose of the hunt, the red squirrel and the snowshoe hare (`public/assets/models/creatures/dog|deer|moose|squirrel|hare/`), rebuilt by `tools/blender/fauna/*.py`: rebaked onto game skeletons, rescaled, decimated, textures merged into one atlas and repainted where cel-shaded, eyes darkened to small beads, clips trimmed, renamed and (where missing) authored. Changes were made. Details in `ATTRIBUTION.json` in each folder.

| File | Source | Author | Licence |
|---|---|---|---|
| `dog/dog.glb` | [Police Dog](https://sketchfab.com/3d-models/police-dog-414a3970c7674bc0bedbab32350f56b6) | [Chenchanchong](https://sketchfab.com/Chenchanchong) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `deer/doe.glb, deer/buck.glb` | [Realistic Animated Doe 3D Model](https://sketchfab.com/3d-models/realistic-animated-doe-3d-model-b6172618aa304473a4cf7b9246c0a218) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `deer/buck.glb (antlers)` | [Deer Animated Cel Shading 3D Model](https://sketchfab.com/3d-models/deer-animated-cel-shading-3d-model-f798cc7ee1214ddcb3417329636c4433) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `moose/bull.glb, moose/cow.glb` | [Moose Animated Cel Shading 3D Model](https://sketchfab.com/3d-models/moose-animated-cel-shading-3d-model-33ce37106a24493ba4a6a6e2a9433bb6) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `squirrel/squirrel.glb` | [Realistic_squirrel_3d_model](https://sketchfab.com/3d-models/realistic-squirrel-3d-model-b492079385ff407ab68aa7f72c88f828) | [mgddeldeen9020](https://sketchfab.com/mgddeldeen9020) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `hare/hare.glb` | [Rabbit Rigged](https://sketchfab.com/3d-models/rabbit-rigged-e7213589744d436b9d96e2dbb31198a5) | [FourthGreen](https://sketchfab.com/FourthGreen) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `bear/bear.glb` (r7-wild: the black bear; the raccoon, beaver and porcupine are made from it, the red fox from `dog/dog.glb` and the chipmunk from `squirrel/squirrel.glb`, at load time) | [Realistic Animated Bear 3D Model](https://sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `fox/fox.glb` (r8-wild) | [Red Fox Standing Pose Realistic](https://sketchfab.com/3d-models/red-fox-standing-pose-realistic-3278bddb17024f3287aa374cc1e9f6f6) | [Pigcraft](https://sketchfab.com/s8819296) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `raccoon/raccoon.glb` (r8-wild) | [Realistic Raccoon 3D Model](https://sketchfab.com/3d-models/realistic-raccoon-3d-model-9adf6992732941c3bd1b2c591211749c) | [Pigcraft](https://sketchfab.com/s8819296) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `beaver/beaver.glb` (r8-wild) | [Medium Beaver Standing Realistic](https://sketchfab.com/3d-models/medium-beaver-standing-realistic-f8c13f8d81cf42789a9172b1f09c68ad) | [Pigcraft](https://sketchfab.com/s8819296) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `chipmunk/chipmunk.glb` (r8-wild) | [Animated Chipmunk](https://sketchfab.com/3d-models/animated-chipmunk-209cfae5e4c647df8fca2691647229ff) | [igor-lir](https://sketchfab.com/igor-lir) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution:

* `dog/dog.glb`: This work is based on "Police Dog" (https://sketchfab.com/3d-models/police-dog-414a3970c7674bc0bedbab32350f56b6) by Chenchanchong (https://sketchfab.com/Chenchanchong) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `deer/doe.glb, deer/buck.glb`: This work is based on "Realistic Animated Doe 3D Model" (https://sketchfab.com/3d-models/realistic-animated-doe-3d-model-b6172618aa304473a4cf7b9246c0a218) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `deer/buck.glb (antlers)`: This work is based on "Deer Animated Cel Shading 3D Model" (https://sketchfab.com/3d-models/deer-animated-cel-shading-3d-model-f798cc7ee1214ddcb3417329636c4433) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `moose/bull.glb, moose/cow.glb`: This work is based on "Moose Animated Cel Shading 3D Model" (https://sketchfab.com/3d-models/moose-animated-cel-shading-3d-model-33ce37106a24493ba4a6a6e2a9433bb6) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `squirrel/squirrel.glb`: This work is based on "Realistic_squirrel_3d_model" (https://sketchfab.com/3d-models/realistic-squirrel-3d-model-b492079385ff407ab68aa7f72c88f828) by mgddeldeen9020 (https://sketchfab.com/mgddeldeen9020) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `hare/hare.glb`: This work is based on "Rabbit Rigged" (https://sketchfab.com/3d-models/rabbit-rigged-e7213589744d436b9d96e2dbb31198a5) by FourthGreen (https://sketchfab.com/FourthGreen) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `bear/bear.glb` (and the raccoon, beaver and porcupine made from it): This work is based on "Realistic Animated Bear 3D Model" (https://sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1) by WildMesh 3D (https://sketchfab.com/WildMesh_3D) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (rebaked onto a game skeleton, recoloured as a black bear, reshaped and repainted for the smaller animals).
* `fox/fox.glb`: This work is based on "Red Fox Standing Pose Realistic" (https://sketchfab.com/3d-models/red-fox-standing-pose-realistic-3278bddb17024f3287aa374cc1e9f6f6) by Pigcraft (https://sketchfab.com/s8819296) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (decimated to 1.8-3k triangles, texture rebaked, rigged to the game's skeleton with the game's clips).
* `raccoon/raccoon.glb`: This work is based on "Realistic Raccoon 3D Model" (https://sketchfab.com/3d-models/realistic-raccoon-3d-model-9adf6992732941c3bd1b2c591211749c) by Pigcraft (https://sketchfab.com/s8819296) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (decimated to 1.8-3k triangles, texture rebaked, rigged to the game's skeleton with the game's clips).
* `beaver/beaver.glb`: This work is based on "Medium Beaver Standing Realistic" (https://sketchfab.com/3d-models/medium-beaver-standing-realistic-f8c13f8d81cf42789a9172b1f09c68ad) by Pigcraft (https://sketchfab.com/s8819296) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (decimated to 1.8-3k triangles, texture rebaked, rigged to the game's skeleton with the game's clips).
* `chipmunk/chipmunk.glb`: This work is based on "Animated Chipmunk" (https://sketchfab.com/3d-models/animated-chipmunk-209cfae5e4c647df8fca2691647229ff) by igor-lir (https://sketchfab.com/igor-lir) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (decimated to 1.8-3k triangles, texture rebaked, rigged to the game's skeleton with the game's clips).

### Photographed creature detail (r7-wild: `public/assets/textures/creatures/detail_*.png`)

High-passed luminance tiles laid over creature pages by `src/creatures/handpainted` (the photoreal pass) and the flock
birds' feathers (`src/creatures/birds/flockmesh.ts`). Made by r7-wild from assets already in the game:

| File | Cut from | Author | Licence |
|---|---|---|---|
| `detail_fur.png` | the body texture of [Realistic Animated Bear 3D Model](https://sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1) | [WildMesh 3D](https://sketchfab.com/WildMesh_3D) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `detail_skin.png` | [Brown Leather](https://polyhaven.com/a/brown_leather) (`places/leather.png`) | Rob Tuytel | CC0 1.0 |
| `detail_bark.png` | the fir bark (`trees/bark_fir_hd.jpg`, credited under Forest) | as credited there | as credited there |
| `detail_feather.png` | the wing of [Common Loon](https://sketchfab.com/3d-models/common-loon-c9663fb0a6ed4cc7aa60045459d4fa54) (`creatures/birds/loon.glb`) | [osuecampus](https://sketchfab.com/OSU.Multimedia) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

### Birds and bugs from Sketchfab (CC BY 4.0, attribution required)

The forest birds (`public/assets/models/creatures/birds/`) and the insect sprite atlas (`public/assets/models/bugs/bugs_atlas.png`), built by `tools/blender/birds_bugs/` (see `build_all.sh` there). Changes were made: listed per file in each folder's `ATTRIBUTION.json`.

| File | Source | Author | Licence |
|---|---|---|---|
| `songbird.glb, coat_*.webp` | [Robin_ Bird](https://sketchfab.com/3d-models/robin--bird-ec1c6e2250824c3987cde64ea29ccd52) | [Assets_Animated](https://sketchfab.com/Assets_Animated) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `raven` (wears `../cryptids/goofus.glb`, credited above) | [Crow](https://sketchfab.com/3d-models/crow-d5a9b0df4da3493688b63ce42c8a83e2) | [Alexei Ostapenko](https://sketchfab.com/alexanders823) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `woodpecker.glb` | [Hairy Woodpecker (Leuconotopicus villosus)](https://sketchfab.com/3d-models/hairy-woodpecker-leuconotopicus-villosus-c2347b204cfe45f8bc46886f006de9cd) | [oneillbeck](https://sketchfab.com/oneillbeck) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `grouse.glb` | [Ruffed Grouse](https://sketchfab.com/3d-models/ruffed-grouse-e0f2d244cdd74403a9a1796eb9951981) | [Innovation Studio](https://sketchfab.com/cmp_innovation_studio) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `loon.glb` | [Common Loon](https://sketchfab.com/3d-models/common-loon-c9663fb0a6ed4cc7aa60045459d4fa54) | [osuecampus](https://sketchfab.com/OSU.Multimedia) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `scan_mallard.glb` (r7-wild) | [Mallard Duck (Male)](https://sketchfab.com/3d-models/mallard-duck-male-16c14682b3414f34b26bf4d558d40a0f) | [ucdavisterc](https://sketchfab.com/ucdavisterc) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `scan_merganser.glb` (r7-wild) | [Hooded Merganser Duck Female](https://sketchfab.com/3d-models/hooded-merganser-duck-female-a9c6a0916b2e4ba3a9c9fe49508acd46) | [Grand Rapids Public Museum](https://sketchfab.com/grpm) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `scan_heron.glb` (r7-wild) | [Great blue heron](https://sketchfab.com/3d-models/great-blue-heron-52cffc22bf2441468739ac3ba6d599aa) | [Fayer Wildlife 3D](https://sketchfab.com/faerbogdan99) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `bugs_atlas.png cell 0 (monarch)` | [Monarch Butterfly](https://sketchfab.com/3d-models/monarch-butterfly-ed0a10f2aa4b41bb9b7a1bcb82cb369b) | [dudecon](https://sketchfab.com/dudecon) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cell 1 (tiger swallowtail)` | [Tiger Swallowtail](https://sketchfab.com/3d-models/tiger-swallowtail-4119ac2975e84a659f164b37025c558e) | [University Libraries at Virginia Tech](https://sketchfab.com/VirginiaTechUnivLibraries) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cell 2 (peppered moth)` | [Peppered Moth - Biston Betularia](https://sketchfab.com/3d-models/peppered-moth-biston-betularia-67fb9bcd3bc94bd89089430e0590a3d4) | [The Watt Institution](https://sketchfab.com/wattinstitution) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cell 3 (blue darner)` | [Blue Darner Dragonfly](https://sketchfab.com/3d-models/blue-darner-dragonfly-d509ecdc7f114380819d1a682c82292f) | [Ethan Cragun](https://sketchfab.com/EDIIIC) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cell 4 (honey bee)` | [Honey Bee](https://sketchfab.com/3d-models/honey-bee-aaf957992c1142bb8e3ad52c457ab014) | [Tony's Classics](https://sketchfab.com/marlborobenz) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cell 5 (ant)` | [Ant](https://sketchfab.com/3d-models/ant-6ea6dfb45845443b9f99b2fe4456f9a3) | [Ergin ERYILDIR](https://sketchfab.com/ergin3d.com) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| `cells 6-7 (ground beetle; the firefly is recoloured from it)` | [Carabus auronitens](https://sketchfab.com/3d-models/carabus-auronitens-138f12e0c10549bba03ec372e0e945dd) | [Digital Archive of Natural History (DiNArDa)](https://sketchfab.com/disc3d) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution:

* `songbird.glb, coat_*.webp`: This work is based on "Robin_ Bird" (https://sketchfab.com/3d-models/robin--bird-ec1c6e2250824c3987cde64ea29ccd52) by Assets_Animated (https://sketchfab.com/Assets_Animated) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `raven` (the goofus bird's `goofus.glb`, shown larger and blue-black): This work is based on "Crow" (https://sketchfab.com/3d-models/crow-d5a9b0df4da3493688b63ce42c8a83e2) by Alexei Ostapenko (https://sketchfab.com/alexanders823) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `woodpecker.glb`: This work is based on "Hairy Woodpecker (Leuconotopicus villosus)" (https://sketchfab.com/3d-models/hairy-woodpecker-leuconotopicus-villosus-c2347b204cfe45f8bc46886f006de9cd) by oneillbeck (https://sketchfab.com/oneillbeck) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `grouse.glb`: This work is based on "Ruffed Grouse" (https://sketchfab.com/3d-models/ruffed-grouse-e0f2d244cdd74403a9a1796eb9951981) by Innovation Studio (https://sketchfab.com/cmp_innovation_studio) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `loon.glb`: This work is based on "Common Loon" (https://sketchfab.com/3d-models/common-loon-c9663fb0a6ed4cc7aa60045459d4fa54) by osuecampus (https://sketchfab.com/OSU.Multimedia) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `scan_mallard.glb`: This work is based on "Mallard Duck (Male)" (https://sketchfab.com/3d-models/mallard-duck-male-16c14682b3414f34b26bf4d558d40a0f) by ucdavisterc (https://sketchfab.com/ucdavisterc) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `scan_merganser.glb`: This work is based on "Hooded Merganser Duck Female" (https://sketchfab.com/3d-models/hooded-merganser-duck-female-a9c6a0916b2e4ba3a9c9fe49508acd46) by the Grand Rapids Public Museum (https://sketchfab.com/grpm) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `scan_heron.glb`: This work is based on "Great blue heron" (https://sketchfab.com/3d-models/great-blue-heron-52cffc22bf2441468739ac3ba6d599aa) by Fayer Wildlife 3D (https://sketchfab.com/faerbogdan99) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `bugs_atlas.png cell 0 (monarch)`: This work is based on "Monarch Butterfly" (https://sketchfab.com/3d-models/monarch-butterfly-ed0a10f2aa4b41bb9b7a1bcb82cb369b) by dudecon (https://sketchfab.com/dudecon) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cell 1 (tiger swallowtail)`: This work is based on "Tiger Swallowtail" (https://sketchfab.com/3d-models/tiger-swallowtail-4119ac2975e84a659f164b37025c558e) by University Libraries at Virginia Tech (https://sketchfab.com/VirginiaTechUnivLibraries) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cell 2 (peppered moth)`: This work is based on "Peppered Moth - Biston Betularia" (https://sketchfab.com/3d-models/peppered-moth-biston-betularia-67fb9bcd3bc94bd89089430e0590a3d4) by The Watt Institution (https://sketchfab.com/wattinstitution) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cell 3 (blue darner)`: This work is based on "Blue Darner Dragonfly" (https://sketchfab.com/3d-models/blue-darner-dragonfly-d509ecdc7f114380819d1a682c82292f) by Ethan Cragun (https://sketchfab.com/EDIIIC) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cell 4 (honey bee)`: This work is based on "Honey Bee" (https://sketchfab.com/3d-models/honey-bee-aaf957992c1142bb8e3ad52c457ab014) by Tony's Classics (https://sketchfab.com/marlborobenz) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cell 5 (ant)`: This work is based on "Ant" (https://sketchfab.com/3d-models/ant-6ea6dfb45845443b9f99b2fe4456f9a3) by Ergin ERYILDIR (https://sketchfab.com/ergin3d.com) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.
* `cells 6-7 (ground beetle; the firefly is recoloured from it)`: This work is based on "Carabus auronitens" (https://sketchfab.com/3d-models/carabus-auronitens-138f12e0c10549bba03ec372e0e945dd) by Digital Archive of Natural History (DiNArDa) (https://sketchfab.com/disc3d) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED.

## Grosnez, Boog and the phone (round 7: `src/places/town/`, `src/phone/`)

Boog (the Boogle Maps mascot, the town's roadside giant) is an original character made for this game: the statue
(`public/assets/models/town/boog_statue.glb`) is built from metaballs by `tools/blender/mascot/build_boog.py` with baked
ambient occlusion in its vertex colours; the chibi app sprites are painted procedurally to canvas (`src/phone/boog.ts`).
The phone, its UI and the town's buildings, signs and window interiors are made in code. Town textures are fetched
(photo-scanned albedo with its AO, normal and roughness maps) by `tools/blender/town/fetch_textures.py`; street models
by `tools/blender/town/fetch_models.py`.

| file | source | author(s) | licence |
|---|---|---|---|
| `textures/town/asphalt*.jpg` | [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | CC0 |
| `textures/town/sidewalk*.jpg` | [Concrete Pavement 02](https://polyhaven.com/a/concrete_pavement_02) | Charlotte Baglioni | CC0 |
| `textures/town/apron*.jpg` | [Concrete Floor Worn 001](https://polyhaven.com/a/concrete_floor_worn_001) | Dimitrios Savva, Rico Cilliers | CC0 |
| `textures/town/lot*.jpg` | [Gravel Concrete](https://polyhaven.com/a/gravel_concrete) | Dario Barresi, Charlotte Baglioni | CC0 |
| `textures/town/clapboard*.jpg` (recoloured) | [Blue Painted Planks](https://polyhaven.com/a/blue_painted_planks) | Rob Tuytel | CC0 |
| `textures/town/boards*.jpg` | [White Planks Clean](https://polyhaven.com/a/white_planks_clean) | Rob Tuytel | CC0 |
| `textures/town/siding_old*.jpg` | [Weathered Plank Siding](https://polyhaven.com/a/weathered_plank_siding) | Dimitrios Savva | CC0 |
| `textures/town/brick*.jpg` | [Brick Wall 02](https://polyhaven.com/a/brick_wall_02) | Dimitrios Savva | CC0 |
| `textures/town/shingles*.jpg` | [Grey Roof 01](https://polyhaven.com/a/grey_roof_01) | Rob Tuytel | CC0 |
| `textures/town/tin*.jpg` | [Corrugated Iron 02](https://polyhaven.com/a/corrugated_iron_02) | Jenelle van Heerden, Sergej Majboroda | CC0 |
| `textures/town/tin_rust*.jpg` | [Rusty Corrugated Iron](https://polyhaven.com/a/rusty_corrugated_iron) | Charlotte Baglioni | CC0 |
| `textures/town/shutter*.jpg` | [Painted Metal Shutter](https://polyhaven.com/a/painted_metal_shutter) | Dario Barresi, Rico Cilliers, Charlotte Baglioni | CC0 |
| `models/town/covered_car.glb` | [Covered Car](https://polyhaven.com/a/covered_car) | MP | CC0 |
| `models/town/utility_box_01.glb` | [Utility Box 01](https://polyhaven.com/a/utility_box_01) | James Ray Cock | CC0 |
| `models/town/street_lamp_01.glb`, `painted_wooden_bench.glb`, `metal_trash_can.glb`, `propane_tank.glb`, `wooden_crate_01.glb`, `Barrel_01.glb`, `old_tyre.glb`, `wooden_picnic_table.glb` (the original scans, decimated) | Poly Haven ([Street Lamp 01](https://polyhaven.com/a/street_lamp_01), [Painted Wooden Bench](https://polyhaven.com/a/painted_wooden_bench), [Metal Trash Can](https://polyhaven.com/a/metal_trash_can), [Propane Tank](https://polyhaven.com/a/propane_tank), [Wooden Crate 01](https://polyhaven.com/a/wooden_crate_01), [Barrel 01](https://polyhaven.com/a/Barrel_01), [Old Tyre](https://polyhaven.com/a/old_tyre), [Wooden Picnic Table](https://polyhaven.com/a/wooden_picnic_table)) | see each asset page | CC0 |
| `models/town/willys_pickup.glb` (parked trucks; textures resized to 1k, decimated) | ["1962 Willys Jeep Pick-Up"](https://sketchfab.com/3d-models/1962-willys-jeep-pick-up-43394652043a4387be183ef75d7af5a1) | LxNazarov | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

## Groceries

Grocery labels (`public/assets/textures/cooking/groceries.png`) are original art made by
`src/game/cooking/tools/make_groceries.py`; the brands are invented.

Store dust motes (additive floating points in the lamplight, `src/places/store/`) are adapted from Gacha Garage
`src/world/Garage.js` buildDust (same author). Store signs, flyers, labels and grime (`store_print.png`,
`store_grime.png`, made by `src/places/store/make_store_print.py`) are original; the beer brands are invented.

## Packaging (round 7: `public/assets/textures/packaging/`, `src/places/packaging/`)

Every label, carton, tin lid, price sticker and produce surface in the store is drawn by
`src/places/packaging/tools/make_packaging.py` (designs in `designs.py`, sources and crops in `sources.json`) into
one 4096 atlas with normal and roughness/metalness maps. All brands, makers, slogans and barcodes are invented (Old
Stump, Café Bûcheron, Tante Rita, Cabane Lapointe, Mme Pruneau, Le Bœuf Têtu, Feu Follet, Voltigeur, Laiterie
Laurentide, Flakewhite, Moulin Bleu / Blue Mill, St-Laurent, Northern, Épices Boréales, Lift, Hearth, Épicerie
Boréale, Prairie Gold, Conserverie Niagara, Thé du Huard, Mère Gagnon, Munitions Boréales, Mouche Noire, Semences
Boréales, Carcajou). The pictures printed on them are public-domain works from museum open-access collections (CC0
images) and a Poly Haven texture; from the 1888 tobacco cards only the animal is used, never the card's brand text.
The package-design process is a reusable agent: `.claude/agents/package-designer.md`.

| used on | source | author, date | licence |
|---|---|---|---|
| Le Bœuf Têtu jerky pouch | [Young Bull](https://www.artic.edu/artworks/23506) | Albrecht Dürer, c. 1496 | CC0 (Art Institute of Chicago, public domain) |
| Laiterie Laurentide milk carton, evaporated milk | [Cow and Ass](https://clevelandart.org/art/1954.866) | Charles Meryon, 1849 | CC0 (Cleveland Museum of Art Open Access) |
| Laurentide butter | [The cow lying down near a tree](https://clevelandart.org/art/1974.9) | Paulus Potter, 1640-54 | CC0 (Cleveland Museum of Art Open Access) |
| Mme Pruneau cookie tin, Hearth oats, cheddar band | [Holland Cows](https://clevelandart.org/art/1921.1458) | Charles-Émile Jacque, 1864 | CC0 (Cleveland Museum of Art Open Access) |
| nightcrawler bait cup | [Leaping Trout](https://clevelandart.org/art/1973.142) | Winslow Homer, 1889 | CC0 (Cleveland Museum of Art Open Access) |
| sardine carton | [Lake Trout (Fishers and Fish series card)](https://www.metmuseum.org/art/collection/search/423296) | Knapp & Company, 1888 | CC0 (The Met Open Access) |
| Thé du Huard tea | [Great Northern Diver (Loon), Birds of America card](https://www.metmuseum.org/art/collection/search/422076) | Allen & Ginter (the bird only; no brand text is used), 1888 | CC0 (The Met Open Access) |
| egg carton label | [Rooster and Hen with Chicks](https://www.metmuseum.org/art/collection/search/54695) | Watanabe Seitei, ca. 1887 | CC0 (The Met Open Access) |
| split peas, pea soup, sweet pea seeds | [Perennial Pea](https://www.metmuseum.org/art/collection/search/367591) | Jan Jansz. van der Vinne, mid-18th - early 19th century | CC0 (The Met Open Access) |
| radish seeds | [A Radish Plant, Seed, and Flower](https://www.metmuseum.org/art/collection/search/456314) | unknown (Met, Islamic Art), late 18th century | CC0 (The Met Open Access) |
| rice bag | [Rice Plant and Butter-Burs](https://www.metmuseum.org/art/collection/search/55073) | Kubo Shunman, 19th century | CC0 (The Met Open Access) |
| diced tomatoes can, tomato seeds | [Still Life: Balsam Apple and Vegetables](https://www.metmuseum.org/art/collection/search/11734) | James Peale, ca. 1820s | CC0 (The Met Open Access) |
| Mère Gagnon vegetable soup | [Still Life: Balsam Apple and Vegetables](https://www.metmuseum.org/art/collection/search/11734) | James Peale, ca. 1820s | CC0 (The Met Open Access) |
| Old Stump lager, Café Bûcheron, Mme Pruneau cookie tin | [A Home in the Wilderness](https://clevelandart.org/art/1970.162) | Sanford Robinson Gifford, 1866 | CC0 (Cleveland Museum of Art Open Access) |
| Thé du Huard tea, Mouche Noire fly dope | [Mink Lake, Adirondacks](https://clevelandart.org/art/1954.833) | Winslow Homer, 1892 | CC0 (Cleveland Museum of Art Open Access) |
| Cabane Lapointe maple syrup tin | [Snow Field, Morning, Roxbury](https://www.artic.edu/artworks/62393) | John La Farge, 1864 | CC0 (Art Institute of Chicago, public domain) |
| coal sack | [Hessian 230](https://polyhaven.com/a/hessian_230) | Poly Haven | CC0 (Poly Haven) |

Label typefaces (since round 12 they only pick which of the game's eight real faces, see Fonts, sets each line; the
atlas is lettered in those faces, antialiased), all from the Google Fonts repository
(github.com/google/fonts): playfairdisplay (Claus Eggers Sorensen, SIL OFL 1.1); playfairdisplaysc (Claus Eggers Sorensen, SIL OFL 1.1); abrilfatface (TypeTogether, SIL OFL 1.1); rye (Nicole Fally, SIL OFL 1.1); sancreek (Vernon Adams, SIL OFL 1.1); ewert (Johan Kallas, Mihkel Virkus, SIL OFL 1.1); vastshadow (Nicole Fally, SIL OFL 1.1); bevan (Vernon Adams, SIL OFL 1.1); alfaslabone (JM Sole, SIL OFL 1.1); graduate (Eduardo Tunni, SIL OFL 1.1); oswald (Vernon Adams, Kalapi Gajjar, Cyreal, SIL OFL 1.1); bebasneue (Dharma Type, SIL OFL 1.1); fjallaone (Sorkin Type, SIL OFL 1.1); archivonarrow (Omnibus-Type, SIL OFL 1.1); robotocondensed (Christian Robertson, SIL OFL 1.1); archivoblack (Omnibus-Type, SIL OFL 1.1); inter (Rasmus Andersson, SIL OFL 1.1); imfellenglish (Igino Marini, SIL OFL 1.1); imfellenglishsc (Igino Marini, SIL OFL 1.1); imfelldwpica (Igino Marini, SIL OFL 1.1); oldstandardtt (Alexey Kryukov, SIL OFL 1.1); crimsontext (Sebastian Kosch, SIL OFL 1.1); cinzel (Natanael Gama, SIL OFL 1.1); yesteryear (Astigmatic, SIL OFL 1.1); lobster (Impallari Type, SIL OFL 1.1); pacifico (Vernon Adams, Jacques Le Bailly, SIL OFL 1.1); greatvibes (TypeSETit, SIL OFL 1.1); kaushanscript (Impallari Type, SIL OFL 1.1); courierprime (Alan Dague-Greene, SIL OFL 1.1); specialelite (Astigmatic, Apache 2.0); stardosstencil (Vernon Adams, SIL OFL 1.1); blackopsone (James Grieshaber, Eben Sorkin, SIL OFL 1.1); permanentmarker (Font Diner, Apache 2.0); caveat (Impallari Type, SIL OFL 1.1); limelight (Nicole Fally, SIL OFL 1.1); patuaone (LatinoType, SIL OFL 1.1); arvo (Anton Koovit, SIL OFL 1.1); sharetechmono (Carrois Apostrophe, SIL OFL 1.1).


### The snack displays (round 12: `public/assets/textures/packaging/snack_*.jpg`, `src/places/packaging/snacks.ts`) <!-- r12-snacks -->

Five snacks and their store displays, drawn by `src/places/packaging/tools/make_snacks.py` (designs in `snacks.py`, the
handmade print kit in `handmade.py`, pixel type in `pxtype.py`, sources in `sources.json`) on their own 4096 atlas.
Round 12 UPDATE 1 redrew them as small-batch general-store print: kraft and oatmeal stock, two or three muted inks,
woodcut plates in one ink, screen-printed pictures, rubber stamps, glued paper labels, and every word in
high-resolution pixel type set on whole texels. Brands, makers, addresses and barcodes are invented: Croustilles du
Brûlé (Gumberoo chips), Chocolaterie Grosnez (Sasquatch bar), Fumoir Gagnon & Fils (Hodag pepperoni stick),
Confiserie Boréale (Larmes de Squonk / Squonk Tears), Breuvages du Lac-des-Brumes (Brumes maple cream soda). The
mascots are the game's own cryptids in public-domain pictures of them.

| used on | source | author, date | licence |
|---|---|---|---|
| Gumberoo chips (bag front and back, rack header) | [The Gumberoo, in *Fearsome Creatures of the Lumberwoods*](https://archive.org/details/fearsomecreatur00coxgoog) | Coert Du Bois (ill.), William T. Cox, 1910 | Public domain (published 1910, US; archive.org NOT_IN_COPYRIGHT) |
| Hodag pepperoni stick and tray | [The Hodag, same book](https://archive.org/details/fearsomecreatur00coxgoog) | Coert Du Bois, 1910 | Public domain |
| Squonk Tears box and tray | [The Squonk, same book](https://archive.org/details/fearsomecreatur00coxgoog) | Coert Du Bois, 1910 | Public domain |
| Sasquatch bar roundel, tray | [Shield with Greyhound Held by Wild Man](https://www.metmuseum.org/art/collection/search/336194) | Martin Schongauer, 1470-91 | CC0 (The Met Open Access) |
| Brumes soda can (screen-printed in four inks) | [Lair of the Sea Serpent](https://www.metmuseum.org/art/collection/search/13065) | Elihu Vedder, ca. 1899 | CC0 (The Met Open Access) |
| Squonk Tears (side panel) | [Highbush Blueberry (Vaccinium corymbosum)](https://www.si.edu/object/saam_1970.355.566) | Mary Vaux Walcott, 1922 | CC0 (Smithsonian Open Access) |

Typefaces (Google Fonts repository, github.com/google/fonts, used unmodified to rasterise the atlas), all pixel-art
faces by Sarah Cadigan-Fried (Soft Type), SIL OFL 1.1: Jacquard 24 and Jacquard 12 (brand names), Jacquarda Bastarda 9
(makers' lines), Jersey 25, Jersey 15 and Jersey 10 (product names, descriptors, weights, story panels), Micro 5
(nutrition tables, ingredients, fine print). Share Tech Mono (Carrois Apostrophe, SIL OFL 1.1) is sampled into the
ink-jet dot codes. The same faces letter the BUSHED BOBBLERS series-1 blind box and its display card (below).

### Photoscans and scanned PBR in the store (round 7 photoreal pass)

Scans are decimated, scaled to real size and re-exported by `src/places/packaging/tools/scans_blender.py`
(`public/assets/models/store_scans/`). Store surfaces and fabrics are Poly Haven texture sets at 1k
(`public/assets/textures/store_pbr/`).

| file | source | author | licence |
|---|---|---|---|
| `store_scans/onion.glb` | [Yellow Onion](https://polyhaven.com/a/yellow_onion) | Poly Haven | CC0 |
| `store_scans/potato.glb` | [Low Poly Potato Game Ready](https://sketchfab.com/3d-models/low-poly-potato-game-ready-e5184bb3bf2a455c8872e759bb97e13b) | -Arthur- (.arthur) | CC BY 4.0 |
| `store_scans/carrot.glb` | [Scan Carrot-Freepoly.org](https://sketchfab.com/3d-models/scan-carrot-freepolyorg-4b7d0eacc1ae44cba343beaff6bf976b) | Freepoly.org (blackrray) | CC BY 4.0 |
| `store_scans/garlic.glb` | [Garlic, Knoblauch, Ajo, Foodscan](https://sketchfab.com/3d-models/garlic-knoblauch-ajo-foodscan-73ad279aa1744086a90399c9e9f4d643) | Adam de Kaminski | CC BY 4.0 |
| `store_scans/bread.glb` | [Bread Roll (Game Ready / 2K PBR)](https://sketchfab.com/3d-models/bread-roll-game-ready-2k-pbr-3aa235f727a6456b8170e06a2138798c) | Meerschaum Digital | CC BY 4.0 |
| `store_scans/meat.glb` | [Raw Meat 4](https://sketchfab.com/3d-models/cc0-raw-meat-4-f49758b8fde1451fa401edb8b86cd6f1) | plaggy | CC BY 4.0 (as listed on Sketchfab) |
| `store_scans/rucksack.glb` | [Military Tactical Backpack](https://sketchfab.com/3d-models/military-tactical-backpack-9fa2da2c42234b58896e8d23393cac24) | Liam3D (liamch) | CC BY 4.0 |
| `store_scans/sausage.glb` | [Pork Sausages](https://sketchfab.com/3d-models/pork-sausages-440993effb924aa098444dcc39c3f5da) | blenderguppy | CC BY 4.0 |
| `store_pbr/wood_floor_worn_*` | [Wood Floor Worn](https://polyhaven.com/a/wood_floor_worn) | Poly Haven | CC0 |
| `store_pbr/stained_pine_*` | [Stained Pine](https://polyhaven.com/a/stained_pine) | Poly Haven | CC0 |
| `store_pbr/wood_cabinet_worn_long_*` | [Wood Cabinet Worn Long](https://polyhaven.com/a/wood_cabinet_worn_long) | Poly Haven | CC0 |
| `store_pbr/white_planks_clean_*` (tinted cream and green) | [White Planks Clean](https://polyhaven.com/a/white_planks_clean) | Poly Haven | CC0 |
| `store_pbr/wood_planks_grey_*` | [Wood Planks Grey](https://polyhaven.com/a/wood_planks_grey) | Poly Haven | CC0 |
| `store_pbr/weathered_brown_planks_*` | [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) | Poly Haven | CC0 |
| `store_pbr/worn_corrugated_iron_*` | [Worn Corrugated Iron](https://polyhaven.com/a/worn_corrugated_iron) | Poly Haven | CC0 |
| `store_pbr/poly_wool_herringbone_*` (sleeping bag) | [Poly Wool Herringbone](https://polyhaven.com/a/poly_wool_herringbone) | Poly Haven | CC0 |
| `store_pbr/brown_leather_*` (straps) | [Brown Leather](https://polyhaven.com/a/brown_leather) | Poly Haven | CC0 |
| `store_pbr/rusty_metal_02_*` (iron in the store) | [Rusty Metal 02](https://polyhaven.com/a/rusty_metal_02) | Poly Haven | CC0 |
| `store_pbr/rusty_painted_metal_*` (painted drums, lanterns) | [Rusty Painted Metal](https://polyhaven.com/a/rusty_painted_metal) | Poly Haven | CC0 |
| `store_pbr/plywood_*` (the pegboard's hardboard) | [Plywood](https://polyhaven.com/a/plywood) | Poly Haven | CC0 |
| `store_pbr/blue_metal_plate_nor/arm` (micro-surface of painted and plastic props) | [Blue Metal Plate](https://polyhaven.com/a/blue_metal_plate) | Poly Haven | CC0 |
| `models/real/<id>_real.glb` (the store's props, original PBR, decimated by `tools/scans_blender.py`, `tools/real_props.json`): Lantern_01, pot_enamel_01, medical_box, garden_gloves_01, brass_pan_01, fish_knife, vintage_flashlight, wooden_axe, wooden_axe_02, hatchet, handsaw_wood, sledgehammer_01, wall_clock, CheeseBox_01, metal_jerrycan, Barrel_01, Rockingchair_01, wooden_crate_01, wooden_crate_02, wooden_stool_01 | [Poly Haven models](https://polyhaven.com/models) (each at polyhaven.com/a/<id>) | Poly Haven | CC0 |

### First-person hands (Sketchfab, CC BY 4.0, attribution required)

<!-- r7-hands: the scanned hand -->
Re-posed into the first-person rig's rest frame, rescaled, re-skinned to the rig's bones (Blender bone-heat weights),
its texture de-lit and a normal map derived from it; the right hand is the left mirrored. Changes were made.

| File | Source | Author | Licence |
|---|---|---|---|
| `src/player/fp/handscan.json`, `textures/fp_hand_albedo.jpg`, `textures/fp_hand_normal.jpg` | [male-hand-26b30d91fa114254a8defeca49042434](https://sketchfab.com/3d-models/male-hand-26b30d91fa114254a8defeca49042434) | Lassi Kaukonen (thesidekick) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |

Required attribution: This work is based on "Male Hand" (https://sketchfab.com/3d-models/male-hand-26b30d91fa114254a8defeca49042434) by Lassi Kaukonen (https://sketchfab.com/thesidekick) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/). Modified for BUSHED (re-posed, rescaled, re-skinned, texture de-lit, normal map derived).

## Posters, flyers, calendars, clippings and framed prints (round 10: `public/assets/textures/places/posters.webp`)

<!-- r10-posters -->
Every picture on the printed matter of the reserve (the tourist centre and store, its porch board, the forge, Camp
Kettle, the campground) is a real public-domain image; nothing is drawn by us. `src/places/tools/print/bake_posters.py`
crops them, prints them into real CC0 paper scans and ages them (sun fade, yellowing, folds, creases, rain runs,
masking tape, torn corners) with `paperkit.py` and `printkit.py`, copied from the Gacha Garage project
(`tools/paperkit.py`, `tools/printkit.py`), the owner's own game. The type on the community flyers, business
cards and calendars (names, dates, phone numbers: all invented, 555 numbers) was set at bake time in Oswald, Barlow
Condensed, Alfa Slab One, Caveat and Courier Prime (all SIL OFL 1.1, Google Fonts repository); since round 12 it is
set in the game's eight real faces (see Fonts; `realtype.py`), the original names only choosing the stand-in. Changes were made to
every image (cropped, resized, toned, aged). Machine-readable list: `src/places/tools/print/posters_sources.json`.

| Source | Author / agency | Date | Licence | Used by |
|---|---|---|---|---|
| [The national parks preserve wild life](https://www.loc.gov/pictures/item/98518597/) | Frank S. Nicholson, WPA Federal Art Project | between 1936 and 1939] | Public domain; LoC: "No known restrictions on publication." | `st_poster_a` |
| [Wild life The national parks preserve all life.](https://www.loc.gov/pictures/item/92522682/) | Nicholson, Frank S. | [between 1936 and 1940] | Public domain; LoC: "No known restrictions on publication." | `st_poster_b` |
| [Don't kill our wild life](https://www.loc.gov/pictures/item/92509203/) | WPA Federal Art Project | [between 1936 and 1940] | Public domain; LoC: "No known restrictions on publication." | `wpa_dontkill` |
| [Fire wrecks a forest](https://www.loc.gov/pictures/item/98508191/) | WPA Federal Art Project, New York City | [between 1936 and 1939] | Public domain; LoC: "No known restrictions on publication." | `fl_fireposter`, `kettle_poster` |
| [Protect your parks](https://www.loc.gov/pictures/item/98517128/) | Clough, Stanley Thomas, 1905- | 1938. | Public domain; LoC: "No known restrictions on publication." | `wpa_protect` |
| [A game crop is a community asset](https://www.loc.gov/pictures/item/98516769/) | WPA Federal Art Project, Pennsylvania | 1936 or 1937] | Public domain; LoC: "No known restrictions on publication." | `wpa_gamecrop` |
| [Let them grow](https://www.loc.gov/pictures/item/98517179/) | Clough, Stanley Thomas, 1905- | 1938. | Public domain; LoC: "No known restrictions on publication." | (spare) |
| [Please keep the park clean](https://www.loc.gov/pictures/item/98517123/) | Clough, Stanley Thomas, 1905- | 1938. | Public domain; LoC: "No known restrictions on publication." | `fl_faded` |
| [American brook trout](https://www.loc.gov/pictures/item/90708498/) | Currier & Ives. | c1872. | Public domain; LoC: "No known restrictions on publication." | `fl_derby`, `pr_brook_trout` |
| [Moose and wolves a narrow escape.](https://www.loc.gov/pictures/item/90708646/) | Currier & Ives. | [between 1850 and 1900] | Public domain; LoC: "No known restrictions on publication." | `pr_moose_wolves` |
| [Great loon or diver](https://www.loc.gov/pictures/item/2022654632/) | Haines, E. S. M. (Eugene S. M.) |  | Public domain; LoC: "No known restrictions on publication." | `pr_loon_stereo` |
| [Two baby moose](https://www.loc.gov/pictures/item/99614612/) | Detroit Publishing Co. | [between ca. 1900 and 1927] | Public domain; LoC: "No known restrictions on publication." | `fl_moose` |
| [Bingo game. Las Vegas, Nevada](https://tile.loc.gov/storage-services/service/pnp/fsa/8b19000/8b19700/8b19734v.jpg) | Arthur Rothstein (FSA) | 1940 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_bingo` <!-- r12-fonts --> |
| [Square dance, Skyline Farms, Alabama](https://tile.loc.gov/storage-services/service/pnp/fsa/8a17000/8a17100/8a17195v.jpg) | Ben Shahn (FSA) | 1937 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_dance` <!-- r12-fonts --> |
| [Scene at square dance, McIntosh County, Oklahoma](https://tile.loc.gov/storage-services/service/pnp/fsac/1a34000/1a34000/1a34093v.jpg) | Russell Lee (FSA), colour | 1939 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_dance` <!-- r12-fonts --> |
| [Ice fishing on Georgetown Lake, Granite County, Montana](https://tile.loc.gov/storage-services/service/pnp/fsa/8c21000/8c21600/8c21619v.jpg) | Russell Lee (FSA/OWI) | 1942 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_icefish` <!-- r12-fonts --> |
| [Lumberjack, Minnesota](https://tile.loc.gov/storage-services/service/pnp/fsa/8a04000/8a04500/8a04595v.jpg) | Russell Lee (FSA) | 1939 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_lumber` <!-- r12-fonts --> |
| [Deer hunter. Huntingdon County, Pennsylvania](https://tile.loc.gov/storage-services/service/pnp/fsa/8b16000/8b16800/8b16881v.jpg) | Ben Shahn (FSA) | 1937 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_moose` <!-- r12-fonts --> |
| [Lake Gogebic, Mich.](https://tile.loc.gov/storage-services/service/pnp/det/4a30000/4a32000/4a32900/4a32934v.jpg) | Detroit Publishing Co. | [1898] | Public domain; LoC: "No known restrictions on publication." | `fl_moose` <!-- r12-fonts --> |
| [Lake Gogebic, Mich., black bass fishing](https://tile.loc.gov/storage-services/service/pnp/det/4a00000/4a04000/4a04100/4a04182v.jpg) | Detroit Publishing Co. | [1898] | Public domain; LoC: "No known restrictions on publication." | `fl_derby` <!-- r12-fonts --> |
| [Snow carnival, Lancaster, New Hampshire](https://tile.loc.gov/storage-services/service/pnp/fsa/8a07000/8a07800/8a07873v.jpg) | Arthur Rothstein (FSA) | 1936 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_carnival` <!-- r12-fonts --> |
| [Snow carnival, Lancaster, New Hampshire](https://tile.loc.gov/storage-services/service/pnp/fsa/8b26000/8b26800/8b26884v.jpg) | Arthur Rothstein (FSA) | 1936 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_carnival` <!-- r12-fonts --> |
| [Son of Walter Gaylord putting on snowshoes before going to gather sap, Vermont](https://tile.loc.gov/storage-services/service/pnp/fsa/8a42000/8a42500/8a42540v.jpg) | Jack Delano (FSA) | 1940 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_carnival` <!-- r12-fonts --> |
| [Heads of deer shot by hunters. Mason, Texas](https://tile.loc.gov/storage-services/service/pnp/fsa/8b23000/8b23600/8b23696v.jpg) | Russell Lee (FSA) | 1939 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_card1` (taxidermy card) <!-- r12-fonts --> |
| [Dugout home of the Caudills, with the pickup truck, Pie Town, New Mexico](https://tile.loc.gov/storage-services/service/pnp/fsa/8b25000/8b25200/8b25223v.jpg) | Russell Lee (FSA) | 1940 | Public domain (U.S. government work: Farm Security Administration / Office of War Information); LoC: "No known restrictions on publication." | `fl_card2` (body shop card) <!-- r12-fonts --> |
| [See America. Visit the national parks](https://tile.loc.gov/storage-services/service/pnp/cph/3b40000/3b48000/3b48700/3b48733v.jpg) | WPA Federal Art Project | [between 1936 and 1939] | Public domain; LoC: "No known restrictions on publication." | `wpa_seeamerica` <!-- r12-fonts --> |
| [Yellowstone National Park, Ranger Naturalist Service](https://tile.loc.gov/storage-services/service/pnp/ppmsca/13300/13399v.jpg) | WPA Federal Art Project (C. Don Powell) | [1938] | Public domain; LoC: "No known restrictions on publication." | `wpa_yellowstone` (cropped above the seal) <!-- r12-fonts --> |
| [[Boy holding up 2 puppies]](https://www.loc.gov/pictures/item/2002699159/) | unknown photographer | [ca. 1900-1910] | Public domain; LoC: "No known restrictions on publication." | `fl_puppies` |
| [NATIONAL BEAGLE CLUB OF AMERICA. DOGS OWNED BY RAYMOND BELMONT](https://www.loc.gov/pictures/item/2016865901/) | Harris & Ewing | 1914. | Public domain; LoC: "No known restrictions on publication." | `fl_dog` |
| [ZOO, WASHINGTON, D.C.: BLACK BEAR](https://www.loc.gov/pictures/item/2016867185/) | Harris & Ewing | 1916. | Public domain; LoC: "No known restrictions on publication." | `ph_bear_1916` |
| [Moraine Lake, Alberta](https://www.loc.gov/pictures/item/2008679648/) | Detroit Photographic Co. | c1903. | Public domain; LoC: "No known restrictions on publication." | `st_calendar` |
| [Tadousac Landing and mouth of the Saguenay River](https://www.loc.gov/pictures/item/2008679511/) | Detroit Photographic Co. | c1901. | Public domain; LoC: "No known restrictions on publication." | `forge_cal` |
| [Emerald Lake and Van Horn [i.e., Horne] Range, British Columbia](https://www.loc.gov/pictures/item/2008679615/) | Detroit Photographic Co. | c1902. | Public domain; LoC: "No known restrictions on publication." | `kettle_cal` |
| ["Hairy Wild Man Is Captured in Mexico", Barbour County Index (Medicine Lodge, Kan.), 6 Feb 1907, p. 3](https://www.loc.gov/resource/sn82015080/1907-02-06/ed-1/?sp=3) | Barbour County Index (newspaper, syndicated story) | 1907-02-06 | Public domain (US, published 1907); Chronicling America, Library of Congress | `clip_wildman_1907` |
| ["The Hairy Man", Morning Appeal (Carson City, Nev.), 16 Jun 1885, p. 3](https://www.loc.gov/resource/sn86076999/1885-06-16/ed-1/?sp=3) | Morning Appeal (newspaper, reprinted from the San Francisco Examiner) | 1885-06-16 | Public domain (US, published 1885); Chronicling America, Library of Congress | `clip_hairyman_1885` |
| [Geographical Map of New France Made by Mr. de Champlain of Saintonge (Carte geographique de la Nouvelle Franse)](https://www.loc.gov/item/2021668652/) | Samuel de Champlain; engraved by David Pelletier | 1612 | Public domain (1612); LoC World Digital Library: no known restrictions | `st_map` |
| [Paper 001 (paper/grime scan)](https://ambientcg.com/view?id=Paper001) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Paper 002 (paper/grime scan)](https://ambientcg.com/view?id=Paper002) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Paper 003 (paper/grime scan)](https://ambientcg.com/view?id=Paper003) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Paper 004 (paper/grime scan)](https://ambientcg.com/view?id=Paper004) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Surface Imperfections 003 (paper/grime scan)](https://ambientcg.com/view?id=SurfaceImperfections003) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Surface Imperfections 005 (paper/grime scan)](https://ambientcg.com/view?id=SurfaceImperfections005) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |
| [Surface Imperfections 007 (paper/grime scan)](https://ambientcg.com/view?id=SurfaceImperfections007) | ambientCG (Lennart Demes) |  | CC0 1.0 | paper and grime for every print |

### Signs, the tourist-centre sign and trail map, the town signs and mural (round 10 follow-up: `public/assets/textures/places/signs.webp`, `public/assets/textures/town/`)

<!-- r10-posters -->
The lettered signs of the reserve (the tourist centre's fascia, its routed "Centre d'accueil · Réserve faunique" sign,
the bait, log, ice, phone, mail, post-office and pump signs, the job-board header and its notes, the camp rules, the
campsite number, the honour box, the forge board and job note, the Camp 3 stencil) are set in real type on real
scanned boards: painted planks, routed and stained wood, pokerwork, vitreous enamel on steel, cardboard and paper
(`src/places/tools/print/signkit.py`, `build_signs()` in `bake_posters.py`). The wording is ours. The paint wear,
enamel chips, rain runs and grime come from the CC0 scans below; nothing is hand-drawn. The trail-map board by the
entrance is the map page of the 1939 Laurentides park brochure (cropped to the park half, rotated, captioned and
aged); the "vous êtes ici" sticker is ours. The town's mural (it replaces the painted Boogle Maps mural) is the same
brochure's front and back cover art set into a sun-chalked painted wall advertisement. The town's canvas signs
(`src/places/town/signs.ts`) keep their own lettering but take their paint wear, enamel chips and grime from
`sign_wear.webp`, `enamel_chips.webp` and `sign_grime.webp`, cut from the same scans. The job board's contract notes
(`src/game/storeplay.ts`, painted at runtime by `src/ui/paper.ts` with `real: true`) lie on `places/paper_scan.webp`
(Paper001 with SurfaceImperfections007's specks), in Caveat, IM Fell English and Courier Prime.

Type, rendered into the bitmaps at bake time (the font files are not shipped), all from the Google Fonts repository
(github.com/google/fonts) under the SIL OFL 1.1: Oswald (Vernon Adams, Kalapi Gajjar, Cyreal), Barlow Condensed
(Jeremy Tribby), Alfa Slab One (JM Solé), Playfair Display (Claus Eggers Sørensen), Limelight (Nicole Fally),
Caveat and Caveat Brush (Impallari Type), Courier Prime (Alan Dague-Greene). Round 12: the lettering is set in
the game's eight real faces (see Fonts; Barlow Condensed, Limelight, Playfair Display and Caveat Brush only name the stand-in).

| Source | Author / agency | Date | Licence | Used by |
|---|---|---|---|---|
| [Le Parc national des Laurentides, Province de Québec: The fisherman's paradise](https://archive.org/details/leparcnationalde00queb), map spread, [page n13](https://archive.org/details/leparcnationalde00queb/page/n13/mode/1up) | Quebec (Province), Department of Mines and Fisheries (artist uncredited) | 1939 | Public domain: Quebec government publication of 1939 (Crown copyright, 50 years from publication, expired 1989; public domain in the US as it was public domain in Canada on the URAA date). Internet Archive copy from Queen's University Library, W.D. Jordan Special Collections (Edith and Lorne Pierce Collection of Canadiana) | `tc_map` (the trail-map board) |
| the same brochure, front cover art (the angler), [page n0](https://archive.org/details/leparcnationalde00queb/page/n0/mode/1up) | the same | 1939 | the same | `town/mural_laurentides.webp` |
| the same brochure, back cover art (the net and the cabin), [page n27](https://archive.org/details/leparcnationalde00queb/page/n27/mode/1up) | the same | 1939 | the same | `town/mural_laurentides.webp` |
| [Painted Wood 007 C](https://ambientcg.com/view?id=PaintedWood007C) | ambientCG (Lennart Demes) |  | CC0 1.0 | routed and pokerwork boards (`tc_sign`, `sg_forge`), raw wood under worn paint |
| [Painted Wood 008 A](https://ambientcg.com/view?id=PaintedWood008A) | ambientCG (Lennart Demes) |  | CC0 1.0 | plank grain of every painted board |
| [Painted Wood 009 B](https://ambientcg.com/view?id=PaintedWood009B) | ambientCG (Lennart Demes) |  | CC0 1.0 | paint-wear mask (painted boards, the mural, `town/sign_wear.webp`) |
| [Painted Metal 010](https://ambientcg.com/view?id=PaintedMetal010) | ambientCG (Lennart Demes) |  | CC0 1.0 | enamel chips (`sg_ice`, `sg_phone`, `sg_mail`, `sg_post`, `sg_pump`, `town/enamel_chips.webp`) |
| [Painted Metal 012](https://ambientcg.com/view?id=PaintedMetal012) | ambientCG (Lennart Demes) |  | CC0 1.0 | enamel surface ripple |
| [Cardboard 004](https://ambientcg.com/view?id=Cardboard004) | ambientCG (Lennart Demes) |  | CC0 1.0 | `sg_wormcard`, `sg_honour` |
| Paper 001, Paper 002, Surface Imperfections 003 and 007 (listed above) | ambientCG (Lennart Demes) |  | CC0 1.0 | the notes, rain runs and grime, `town/sign_grime.webp`, `places/paper_scan.webp` |

## The Kettle Lake tourist centre (round 10: `public/assets/models/tourist/`, `src/places/tourist/`, `src/game/blindbox/`)

Modelled in Blender 4.2 by script (`tools/blender/tourist/*.py`): the roadside Sasquatch statue, the annex (gift shop and cryptid museum), the exhibits, the souvenirs and the BUSHED BOBBLERS figures and boxes are original models. Their surfaces are Poly Haven photo scans (CC0), box-projected or baked into each model's own maps. The printed matter (the bilingual plaque, museum sign, exhibit labels, blind-box print, mug and syrup labels, postcards, the Kettle Lake Photograph) is typography set over the CC0 photos listed below. Nothing is drawn by hand.

### Photo-scanned textures (Poly Haven, CC0)

| Asset | Authors | Licence | Used for |
|---|---|---|---|
| [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) | Rob Tuytel | CC0 1.0 | carving, snowshoe frames |
| [Black Painted Planks](https://polyhaven.com/a/black_painted_planks) | Dimitrios Savva | CC0 1.0 | trim, signs |
| [Chipped Concrete](https://polyhaven.com/a/chipped_concrete) | Amal Kumar | CC0 1.0 | statue plinth cap and foot |
| [Clay Plaster](https://polyhaven.com/a/clay_plaster) | Amal Kumar | CC0 1.0 | plaster casts |
| [Denim Fabric](https://polyhaven.com/a/denim_fabric) | Rob Tuytel | CC0 1.0 | bobblehead jeans |
| [Fabric Leather 01](https://polyhaven.com/a/fabric_leather_01) | Rob Tuytel | CC0 1.0 | trapline relics, snowshoe lacing |
| [Faux Fur Geometric](https://polyhaven.com/a/faux_fur_geometric) | colormass, Rico Cilliers | CC0 1.0 | jackalope, Sasquatch figure |
| [Gravel](https://polyhaven.com/a/gravel) | Dimitrios Savva | CC0 1.0 | plinth footing |
| [Green Metal Rust](https://polyhaven.com/a/green_metal_rust) | Rob Tuytel | CC0 1.0 | museum cases, bronze plaque base |
| [Grey Plaster](https://polyhaven.com/a/grey_plaster) | Rob Tuytel | CC0 1.0 | museum walls |
| [Knitted Fleece](https://polyhaven.com/a/knitted_fleece) | colormass, Rico Cilliers | CC0 1.0 | toques, scarves, plush hat |
| [Metal Plate](https://polyhaven.com/a/metal_plate) | Rob Tuytel | CC0 1.0 | case fittings, trap |
| [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Amal Kumar | CC0 1.0 | gift-shop walls |
| [Peeling Painted Wall](https://polyhaven.com/a/peeling_painted_wall) | Dimitrios Savva | CC0 1.0 | statue weathered paint |
| [Rusty Corrugated Iron](https://polyhaven.com/a/rusty_corrugated_iron) | Charlotte Baglioni | CC0 1.0 | annex roof |
| [Rusty Metal 02](https://polyhaven.com/a/rusty_metal_02) | Rob Tuytel | CC0 1.0 | trap, tobacco tin |
| [Stacked Stone Wall](https://polyhaven.com/a/stacked_stone_wall) | Dimitrios Savva | CC0 1.0 | statue plinth fieldstone |
| [Stained Pine](https://polyhaven.com/a/stained_pine) | Dario Barresi, Jenelle van Heerden | CC0 1.0 | shelves, frames |
| [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) | Dimitrios Savva, Rico Cilliers | CC0 1.0 | museum sign board, siding |
| [White Planks Clean](https://polyhaven.com/a/white_planks_clean) | Rob Tuytel | CC0 1.0 | wainscot |
| [Wood Cabinet Worn Long](https://polyhaven.com/a/wood_cabinet_worn_long) | Dimitrios Savva, Rico Cilliers | CC0 1.0 | display cabinets |
| [Wood Floor Worn](https://polyhaven.com/a/wood_floor_worn) | Dimitrios Savva | CC0 1.0 | annex floor |
| [Wood Planks](https://polyhaven.com/a/wood_planks) | Amal Kumar | CC0 1.0 | porch, steps |
| [Wool Boucle](https://polyhaven.com/a/wool_boucle) | colormass, Rico Cilliers | CC0 1.0 | felt, case linings |
| [Worn Corrugated Iron](https://polyhaven.com/a/worn_corrugated_iron) | Jenelle van Heerden, Dimitrios Savva | CC0 1.0 | roof edges |

### Photographs (Poly Haven HDRIs, CC0, tonemapped crops)

| Asset | Authors | Licence | Used for |
|---|---|---|---|
| [Misty Pines](https://polyhaven.com/a/misty_pines) | Greg Zaal | CC0 1.0 | the Kettle Lake Photograph (museum exhibit) |
| [Lakeside](https://polyhaven.com/a/lakeside) | Greg Zaal | CC0 1.0 | postcard |
| [Autumn Forest 01](https://polyhaven.com/a/autumn_forest_01) | Andreas Mischok | CC0 1.0 | postcard |
| [Frozen Lake](https://polyhaven.com/a/frozen_lake) | Alexander Scholten | CC0 1.0 | postcard |
| [Lakeside Dawn](https://polyhaven.com/a/lakeside_dawn) | Greg Zaal, Jarod Guest | CC0 1.0 | postcard |

Lettering: Liberation Serif and Liberation Sans (SIL Open Font License 1.1), rendered into the textures.

### Round 2: the museum filled, the gift shop stocked, the statue resculpted (`museum2.glb`, `shop2.glb`, `footage.jpg`)

Modelled in Blender 4.2 by script (`tools/blender/tourist/museum2.py`, `shop2.py`, `statue.py`, `footage.py`, `footage_post.py`; 2D sources by `print2d_m2.py`). The Sasquatch skeleton, the moulded pedestals, the wall map board, the diorama cabinet, the trapper's wall, the VHS deck and television, the T-shirt and hoodie rack, the patch and sticker pegboard, the plush Bigfoot and its barrel, the maple-candy jar, the photo-op board, the coin-op viewer, the donation box and the footprint photo spot are original models. The statue's face, hands, feet and fur clumps were resculpted. The graffiti on its plinth is lettering.

Further Poly Haven photo scans (CC0), in addition to those above:

| Asset | Authors | Licence | Used for |
|---|---|---|---|
| [Bark Willow](https://polyhaven.com/a/bark_willow) | Dario Barresi, Dimitrios Savva | CC0 1.0 | diorama log, the tree in the sighting footage |
| [Forest Ground 01](https://polyhaven.com/a/forrest_ground_01) | Rob Tuytel | CC0 1.0 | diorama ground |
| [Rock Face](https://polyhaven.com/a/rock_face) | Greg Zaal, Dario Barresi | CC0 1.0 | diorama rocks |
| [Misty Pines](https://polyhaven.com/a/misty_pines) (HDRI) | Greg Zaal | CC0 1.0 | diorama backdrop, the sighting footage's forest |

Faux Fur Geometric (the plush Bigfoot, the Big Foot Billy bust, the jackalope), Denim Fabric and Wool Boucle (garments, felt), Stained Pine and Wood Cabinet Worn Long (cabinets, rack, hangers, shields), Weathered Brown Planks, Chipped Concrete, Rusty Metal 02, Metal Plate, Clay Plaster, Painted Plaster Wall, Green Metal Rust and Fabric Leather 01 are the same scans credited in the table above.

Paper: ambientCG [Paper001](https://ambientcg.com/view?id=Paper001), [Paper002](https://ambientcg.com/view?id=Paper002) and [Cardboard004](https://ambientcg.com/view?id=Cardboard004) (CC0 1.0) under the sighting notes, labels, VHS sleeves and shop cards.

Public-domain pictures (already in `src/places/tools/print/posters_sources.json`, the posters' downloads, reused here):

| Picture | Author, date | Source | Used for |
|---|---|---|---|
| Le Parc national des Laurentides: The fisherman's paradise (map spread, p. n13) | Quebec Department of Mines and Fisheries, 1939 | [Internet Archive](https://archive.org/details/leparcnationalde00queb/page/n13/mode/1up) | the museum's pinned wall map |
| Moose and wolves, a narrow escape | Currier & Ives, 1850-1900 | [LoC 90708646](https://www.loc.gov/pictures/item/90708646/) | T-shirt, patch |
| American brook trout | Currier & Ives, c1872 | [LoC 90708498](https://www.loc.gov/pictures/item/90708498/) | T-shirt, patch |
| Great loon or diver | E. S. M. Haines | [LoC 2022654632](https://www.loc.gov/pictures/item/2022654632/) | T-shirt, patch |
| The national parks preserve wild life | Frank S. Nicholson, WPA Federal Art Project, 1936-39 | [LoC 98518597](https://www.loc.gov/pictures/item/98518597/) | hoodie, patch |
| Wild life: the national parks preserve all life | Frank S. Nicholson, 1936-40 | [LoC 92522682](https://www.loc.gov/pictures/item/92522682/) | patch, sticker |
| Fire wrecks a forest | WPA Federal Art Project, 1936-39 | [LoC 98508191](https://www.loc.gov/pictures/item/98508191/) | patch, sticker |
| Protect your parks | Stanley Thomas Clough, 1938 | [LoC 98517128](https://www.loc.gov/pictures/item/98517128/) | patch, sticker |
| Zoo, Washington, D.C.: black bear | Harris & Ewing, 1916 | [LoC 2016867185](https://www.loc.gov/pictures/item/2016867185/) | patch, sticker |
| Two baby moose | Detroit Publishing Co., 1900-27 | [LoC 99614612](https://www.loc.gov/pictures/item/99614612/) | patch, sticker |
| Tadousac Landing and mouth of the Saguenay River | Detroit Photographic Co., c1901 | [LoC 2008679511](https://www.loc.gov/pictures/item/2008679511/) | patch, sticker |
| Moraine Lake, Alberta | Detroit Photographic Co., c1903 | [LoC 2008679648](https://www.loc.gov/pictures/item/2008679648/) | patch, sticker |

The framed prints and clippings on the museum walls are the game's poster atlas (`src/places/posters`, credited in its own section).

Models of other people reused, with changes (CC BY 4.0):

* The diorama's juvenile hodag is the game's `creatures/cryptids/hodag.glb`, built on "Animated Baurusuchus" by Anees Animates (https://sketchfab.com/3d-models/animated-baurusuchus-df9dfe0920d54faf99f94e88b33d7a8d, CC BY 4.0). Here it is posed with the head raised and turned and the jaw open, and scaled to about four tenths.
* The gift shop's mounted moose head is cut from the game's `creatures/moose/bull.glb`, built on "Moose Animated Cel Shading 3D Model" by WildMesh 3D (https://sketchfab.com/3d-models/moose-animated-cel-shading-3d-model-33ce37106a24493ba4a6a6e2a9433bb6, CC BY 4.0). Here it is bisected at the neck, scaled and set on an oak shield.
* The walker in the VHS sighting footage is the game's `creatures/cryptids/baked/bigfoot.glb`, built on "chimpanzee Monkey 3d model free" by iRahulRajput (https://sketchfab.com/3d-models/chimpanzee-monkey-3d-model-free-24b5305fd671484d90d0f0c7f051ea17, CC BY 4.0). Here it is rendered side-on in an eight-frame stride.
* The photo-op board is a render of this section's own statue.

Lettering (SIL Open Font License 1.1): Caveat, Caveat Brush, Oswald, Barlow Condensed, Alfa Slab One, Limelight and Courier Prime (Google Fonts), plus DejaVu Sans and Serif (Bitstream Vera licence). It is rendered into the textures and the text meshes.

### Round 11: the faceted toys, the GG-style blind box, the lettering (`bobble.glb`, `bigfoot_statue.glb`, `annex.glb`) <!-- r11-toys -->

Modelled in Blender 4.2 by script. The nine BUSHED BOBBLERS (`tools/blender/toys/bobblers/bobble.py`), the giant Sasquatch
statue (`tools/blender/toys/statue/sasquatch.py`) and (until round 12, which set the title in Lilita One and removed it) a 3D
pixel-block "BUSHED BOBBLERS" title are original models, built with the faceted toy pipeline (`tools/blender/toys/lib`: a faceted low mesh, its maps baked from
subdivided highs, hand-set brush painting) and lettering tools copied from Gacha Garage, the owner's own game (round 12: `tools/fonts/pxgeo.py` and
`realtext.py` now set real OFL type, see Fonts). The museum room is gone: its relics hang on the walls, sit
in two wall cases and on and behind the new info counter (`tools/blender/tourist/annex.py`). The sculpted props were
decimated to faceted low poly (`tools/blender/tourist/facet_pass.py`); the skeleton, the diorama and the pedestals were dropped.

Every letter printed in this round (the blind box, the display card, the statue plaque and its donation box, viewer and
photo spot, the exhibit labels, the shelf labels, the museum sign, the shirts, patches and stickers, the graffiti) was
first set in pixel faces; round 12 re-set all of it in the game's real OFL faces (see Fonts): Lilita One on the box,
card and name plates, Source Serif 4 on the plaque, Overpass on the signs and the photo spot, Inter, Oswald, Caveat,
Courier Prime and Alfa Slab One elsewhere. <!-- r12-fonts -->

Photographs on the blind box and the display card (`tools/blender/toys/bobblers/photos`):

| Photo | Author | Source | Licence |
|---|---|---|---|
| Algonquin Provincial Park, Ontario: a lake under autumn hills | W. Bayer | [Flickr 23946186058](https://www.flickr.com/photos/76319087@N08/23946186058) | CC0 1.0 |
| Algonquin Provincial Park, Ontario: canoes on the shore | W. Bayer | [Flickr 23946188588](https://www.flickr.com/photos/76319087@N08/23946188588) | CC0 1.0 |

Round 12 UPDATE 1 (`tools/blender/toys/bobblers/packaging.py`): the blind box and the display card are reprinted as a
small-batch kraft box: the two photos pulled as flat-ink screen prints, an oatmeal label glued on, rubber stamps and
Pruneau's price sticker, lettered in the pixel faces of the snack displays (Jacquard 24, Jacquard 12, Jacquarda
Bastarda 9, Jersey 25 / 15 / 10, Micro 5: Sarah Cadigan-Fried, SIL OFL 1.1) with the packaging print kit
(`src/places/packaging/tools/handmade.py`, `pxtype.py`). The figures on it are the toys' own renders. <!-- r12-snacks -->

The barcode on the box is a valid UPC-A of a made-up maker number. "Pruneau Novelty Co." is a made-up maker.

### Round 12: FEARSOME CRITTERS, BUSHED BOBBLERS series 2 (`critters.glb`, `src/game/blindbox/critters.ts`) <!-- r12-toys2 -->

Ten faceted vinyl figures of the game's cryptids (the Hodag, the Squonk, the Agropelter, the Teakettler, the Snow Wasset,
the Hoop Snake, the Axehandle Hound, the Sidehill Gouger, Nessie of Lac des Brumes and the glow-in-the-dark Hidebehind),
modelled and hand-painted in code for this game (`tools/blender/toys/critters/critter.py`, the copied Gacha Garage toy
library in `tools/blender/toys/lib`), with their blind box, foil bag, display stand and header card
(`packaging2.py`, `assemble2.py`) and the collector's album page (`album_sheet.py`, `src/game/blindbox/album.ts`). The
creatures come from North American logging-camp folklore (William T. Cox, *Fearsome Creatures of the Lumberwoods*,
1910, public domain); the designs are our own. Round 12 UPDATE 2: the two-legged ones (and series 1) are built as
toy-brick figures (flat-fronted torso, block hips and legs, C-grip hands), no studs or logos.

Round 12 UPDATE 1 (`packaging2.py`): the box, the stand's apron and the header card are printed the way series 1's are
(the packaging print kit, `src/places/packaging/tools/handmade.py`, `pxtype.py`): kraft board, oatmeal labels, muted
inks, rubber stamps, Pruneau's price sticker, every word in the snack displays' pixel faces (Jacquard 24, Jacquard 12,
Jacquarda Bastarda 9, Jersey 25 / 15 / 10, Micro 5: Sarah Cadigan-Fried, SIL OFL 1.1, credited above).

Plates printed in one ink on the box's left side and the stand's apron (fetched from archive.org into the print kit's
cache; turned and cropped in `packaging2.py`):

| Plate | Artist | Source | Licence |
|---|---|---|---|
| The Hodag (page n33) | Coert Du Bois (ill.), in William T. Cox, *Fearsome Creatures of the Lumberwoods*, 1910 | [archive.org fearsomecreatur00coxgoog](https://archive.org/details/fearsomecreatur00coxgoog) | Public domain (published 1910, US; archive.org NOT_IN_COPYRIGHT) |
| The Squonk (page n35) | Coert Du Bois, same book | same | Public domain |
| The Agropelter (page n39) | Coert Du Bois, same book | same | Public domain |
| The Snow Wasset (page n43) | Coert Du Bois, same book | same | Public domain |

Earlier faces, still used on the toys' plinths (pad-printed names) and kept in `tools/blender/toys/critters/fonts` with
`title.py` (the round-12 3D title, no longer printed):

| Typeface | Designer | Source | Licence |
|---|---|---|---|
| Ultra (`tools/blender/toys/critters/fonts/Ultra-Regular.ttf`) | Astigmatic (Brian J. Bonislawsky) | [Google Fonts](https://github.com/google/fonts/tree/main/apache/ultra) | Apache 2.0 (`fonts/LICENSE-ultra.txt`) |
| Alfa Slab One | JM Solé | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/alfaslabone) | SIL OFL 1.1 (`fonts/OFL-alfaslabone.txt`) |
| Barlow Condensed (the plinth names) | Jeremy Tribby | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/barlowcondensed) | SIL OFL 1.1 (`fonts/OFL-barlowcondensed.txt`) |
| Barlow | Jeremy Tribby | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/barlow) | SIL OFL 1.1 (`fonts/OFL-barlow.txt`) |

Photographs (`tools/blender/toys/critters/photos`; Doe Lake is on the box front and the header card, pulled as a
flat-ink screen print):

| Photo | Author | Source | Licence |
|---|---|---|---|
| Algonquin Provincial Park, Ontario: the spruce shore of Lake Jake (`algonquin_jake_shore.jpg`) | W. Bayer | [Flickr 37089306064](https://www.flickr.com/photos/76319087@N08/37089306064) | CC0 1.0 |
| Algonquin Provincial Park, Ontario: Lake Jake at dusk (`algonquin_jake_dusk.jpg`) | W. Bayer | [Flickr 23946188898](https://www.flickr.com/photos/76319087@N08/23946188898) | CC0 1.0 |
| Algonquin, Ontario: clouds over Doe Lake (`algonquin_doe_clouds.jpg`) | W. Bayer | [Flickr 37775817622](https://www.flickr.com/photos/76319087@N08/37775817622) | CC0 1.0 |
| Algonquin Provincial Park, Ontario: lily pads on Lake Jake (`algonquin_jake_lilies.jpg`) | W. Bayer | [Flickr 23946186718](https://www.flickr.com/photos/76319087@N08/23946186718) | CC0 1.0 |

The barcode is a valid UPC-A of a made-up maker number; "Pruneau Novelty Co." is a made-up maker.

## Night scares (round 13: `public/assets/sfx/nights/`, `src/game/nights/`) <!-- r13-arc -->

The night director's sounds (`nt_*` in `src/game/nights/sfx.ts`) are cut from the recordings below (sliced at their
onsets, mono, peak-normalised, Ogg Vorbis). All are CC0 1.0 by Joseph Sardin, from bigsoundbank.com. The radio hiss,
the low swells, the stinger, the nails on the logs, the generator's sputter and the silence (a duck of the ambience
bus) are synthesised at runtime with Web Audio.

| Source | Author | Licence | Files (`public/assets/sfx/nights/`) |
|---|---|---|---|
| [Door](https://bigsoundbank.com/door-s0015.html) (`bsb_0015`) | Joseph Sardin | CC0 1.0 | `knock_door_1..5`, `knock_triple` |
| [Man Footsteps on the Wooden Floor](https://bigsoundbank.com/man-footsteps-on-the-wooden-floor-s0165.html) (`bsb_0165`) | Joseph Sardin | CC0 1.0 | `step_wood_1..6` |
| [Glass Burst](https://bigsoundbank.com/glass-burst-s0148.html) (`bsb_0148`) | Joseph Sardin | CC0 1.0 | `glass_break_1` |
| [Broken glass](https://bigsoundbank.com/broken-glass-s0771.html) (`bsb_0771`) | Joseph Sardin | CC0 1.0 | `glass_break_2` |
| [Toc-toc on car window](https://bigsoundbank.com/toc-toc-on-car-window-s0618.html) (`bsb_0618`) | Joseph Sardin | CC0 1.0 | `window_tap_1..3` |
| [Heart Beat](https://bigsoundbank.com/heart-beat-s0218.html) (`bsb_0218`) | Joseph Sardin | CC0 1.0 | `heartbeat` |
| [Crackling Radio #1](https://bigsoundbank.com/crackling-radio-1-s0312.html) (`bsb_0312`), [#2](https://bigsoundbank.com/crackling-radio-2-s0313.html) (`bsb_0313`) | Joseph Sardin | CC0 1.0 | `radio_crackle_1..2` |
| [Radio Interference #1](https://bigsoundbank.com/radio-interference-1-s0310.html) (`bsb_0310`) | Joseph Sardin | CC0 1.0 | `radio_noise` |
| [Door squeaks and rubs #1](https://bigsoundbank.com/door-squeaks-and-rubs-1-s1159.html) (`bsb_1159`) | Joseph Sardin | CC0 1.0 | `door_rattle` |
| [Grunts](https://bigsoundbank.com/grunts-s0486.html) (`bsb_0486`) | Joseph Sardin | CC0 1.0 | `creature_grunt_1..3` |
| [Man Breathing](https://bigsoundbank.com/man-breathing-s2195.html) (`bsb_2195`) | Joseph Sardin | CC0 1.0 | `breath_near_1..3` |
| [Long creaking door](https://bigsoundbank.com/long-creaking-door-s0306.html) (`bsb_0306`) | Joseph Sardin | CC0 1.0 | `door_creak_long` |
| [Broken twigs #1](https://bigsoundbank.com/broken-twigs-1-s1299.html) (`bsb_1299`) | Joseph Sardin | CC0 1.0 | `twig_snap_1..4` |
