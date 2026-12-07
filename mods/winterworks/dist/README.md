# Winterworks: download and play

`winterworks-0.5.0.jar` in this folder is the whole mod: the winter base, the Cold Zone, the Amber Age,
Hexes & Havoc and The Living End, the 0.4 fixes, the 0.4.1 update, and 0.5.0: **Tides & Treasures** (the ocean update: deep oceans and trenches, vents, anglerfish, lionfish, hermit crabs, pearl oysters, sea glass, blue and sperm whales you can build on, the harder Elder Guardian, Turtle Shell diving gear) plus round 2 (the new Harvester, Frost Mauler and its den, the Monolith and Monolith Brute, the asteroid glider, rails and the Locomotive Engineer, the Withered Javelin, 3D weapons and elixirs).

**The next release comes without the ocean update.** Tides & Treasures has been removed from the mod's source, so the release after 0.5.0 has none of the ocean content above; everything else (round 2, End Power, the Soul Bull armour and the rest) stays. `winterworks-0.5.0.jar` is the old release and still contains it. In a world played with 0.5.0, the ocean mobs, blocks and items are dropped (blocks and items become air) when it is opened with the next release, and the biomes already generated keep their terrain. The ocean update can be restored from git history: commit `bf2b57c` is the last one with it.
It is a **Fabric** mod for **Minecraft Java 1.21.1**.

## Download it from GitHub

Open `mods/winterworks/dist/winterworks-0.5.0.jar` on GitHub and press **Download raw file** (the download arrow
at the top right of the file view).

## Play it with the CurseForge app

1. Open CurseForge, pick **Minecraft**, then **Create Custom Profile**.
2. Name it (say *Winterworks*), set **Game Version** to `1.21.1` and **Modloader** to **Fabric**. Use the newest
   Fabric loader offered; it needs `0.16.14` or newer. Press **Create**.
3. In the new profile press **Add More Content**, search for **Fabric API**, and install it. CurseForge picks the
   build for 1.21.1 (it needs `0.116` or newer).
4. Press the **⋮** (three dots) menu on the profile, then **Open Folder**. Open the `mods` folder inside it and
   drop `winterworks-0.5.0.jar` in. Fabric API's jar is already there.
5. Back in CurseForge, press **Play**. Under **Mods** on the title screen you should see *Winterworks*.

CurseForge brings its own Java 21, so you don't need to install Java.

## Without CurseForge

Install the Fabric loader for 1.21.1 from fabricmc.net, put this jar and Fabric API (1.21.1) in
`.minecraft/mods`, and start the *fabric-loader-1.21.1* profile in the Minecraft launcher. The jar also works on a
Fabric server: put it and Fabric API in the server's `mods` folder. Everyone who joins needs the jar too.

## Where to start

* Everything is in the **Winterworks** and **Winterworks: The Living End** creative tabs.
* Cold Zone: dig down under snowy biomes for the Ice Caves; frozen tombs hold the Frost Mauler.
* Amber Age: brush suspicious sand and gravel in any cave. Dead Caves lie under badlands, and Dig Sites are
  underground.
* Hexes & Havoc: Hex Fortresses are in the Nether, run by the Piglin Witch and her crew. Give her an Elixir of Greed
  before she will trade. The Withered Commander guards vanilla Nether fortresses on his Soul Bull.
  To try a fortress at once, use `/winterworks hexfortress` (cheats on).
* The Living End: fly out past the dragon's island (End Gateway) to find Chorus Meadows and the Dead End. Try
  `/winterworks eclipse start` and `/winterworks endstructure monolith_tower` (cheats on).
