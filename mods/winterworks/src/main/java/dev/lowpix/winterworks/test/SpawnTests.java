package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.end.EndWorldgen;
import dev.lowpix.winterworks.oceanfarm.HermitCrab;
import dev.lowpix.winterworks.oceanmob.OceanMobFeature;
import dev.lowpix.winterworks.ocean.OceanWorldgen;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.soulbull.SoulBullFeature;
import dev.lowpix.winterworks.whale.WhaleSpawns;
import dev.lowpix.winterworks.world.WWWorldgen;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.biome.MobSpawnSettings;
import net.minecraft.world.level.biome.MultiNoiseBiomeSourceParameterLists;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Natural spawning of every Winterworks mob that spawns on its own: each one's spawn entry is in its biomes (in its own
 * mob category, at its weight), the biomes it needs are in the world, and at a typical good spot each passes every
 * check vanilla's NaturalSpawner makes (placement type, spawn rules, room, and the mob's own checkSpawnRules and
 * obstruction check), the way a natural spawn would. Monsters are checked in a closed (dark) stone box once its light
 * has settled.
 */
public class SpawnTests implements FabricGameTest {
    private static final String BATCH = "winterworks_spawns";
    private static final String SEA = "winterworks:whale_sea";

    // ------------------------------------------------------------------------------------------ spawn entries

    private record Entry(EntityType<?> type, MobCategory category, int weight, List<ResourceKey<Biome>> biomes) {}

    private static List<Entry> entries() {
        List<ResourceKey<Biome>> deepOceans = List.of(Biomes.DEEP_OCEAN, Biomes.DEEP_COLD_OCEAN, Biomes.DEEP_LUKEWARM_OCEAN, Biomes.DEEP_FROZEN_OCEAN);
        List<ResourceKey<Biome>> whaleWaters = new ArrayList<>(deepOceans);
        whaleWaters.addAll(List.of(OceanWorldgen.ABYSSAL_TRENCH, OceanWorldgen.VOLCANIC_DEPTHS));
        return List.of(
                new Entry(WWEntities.ICEBREAKER, MobCategory.CREATURE, 5, List.of(Biomes.FROZEN_RIVER, Biomes.SNOWY_PLAINS, Biomes.ICE_SPIKES,
                        Biomes.SNOWY_BEACH, Biomes.FROZEN_OCEAN, Biomes.DEEP_FROZEN_OCEAN, Biomes.SNOWY_TAIGA)),
                new Entry(WWEntities.FROST_ZOMBIE, MobCategory.MONSTER, 80, List.of(WWWorldgen.ICE_CAVES)),
                new Entry(WWEntities.ZOMBIE_POLAR_BEAR, MobCategory.MONSTER, 12, List.of(WWWorldgen.ICE_CAVES)),
                new Entry(WWEntities.MOSQUITO, MobCategory.MONSTER, 25, List.of(WWWorldgen.DEAD_CAVES)),
                new Entry(WWEntities.SOUL_BULL, MobCategory.MONSTER, SoulBullFeature.SPAWN_WEIGHT, List.of(Biomes.SOUL_SAND_VALLEY)),
                new Entry(OceanFarmEntities.HERMIT_CRAB, MobCategory.CREATURE, 8, List.of(Biomes.BEACH)),
                new Entry(OceanFarmEntities.HERMIT_CRAB, MobCategory.CREATURE, 4, List.of(Biomes.WARM_OCEAN, Biomes.LUKEWARM_OCEAN)),
                new Entry(OceanEntities.ANGLERFISH, MobCategory.UNDERGROUND_WATER_CREATURE, OceanMobFeature.ANGLER_DEEP_WEIGHT, deepOceans),
                new Entry(OceanEntities.ANGLERFISH, MobCategory.UNDERGROUND_WATER_CREATURE, 10, List.of(OceanWorldgen.ABYSSAL_TRENCH)),
                new Entry(OceanEntities.ANGLERFISH, MobCategory.UNDERGROUND_WATER_CREATURE, 8, List.of(OceanWorldgen.VOLCANIC_DEPTHS)),
                new Entry(OceanEntities.ANGLERFISH, MobCategory.UNDERGROUND_WATER_CREATURE, 2, List.of(Biomes.OCEAN, Biomes.COLD_OCEAN,
                        Biomes.LUKEWARM_OCEAN, Biomes.WARM_OCEAN, Biomes.FROZEN_OCEAN)),
                new Entry(OceanEntities.LIONFISH, MobCategory.WATER_AMBIENT, OceanMobFeature.LIONFISH_WARM_WEIGHT, List.of(Biomes.WARM_OCEAN)),
                new Entry(OceanEntities.LIONFISH, MobCategory.WATER_AMBIENT, OceanMobFeature.LIONFISH_LUKEWARM_WEIGHT,
                        List.of(Biomes.LUKEWARM_OCEAN, Biomes.DEEP_LUKEWARM_OCEAN)),
                new Entry(OceanEntities.WHALE, MobCategory.WATER_CREATURE, WhaleSpawns.WEIGHT, whaleWaters),
                new Entry(EndEntities.ENDERFLY, MobCategory.MONSTER, 8, List.of(EndWorldgen.CHORUS_MEADOWS)),
                new Entry(EndEntities.ENDERFLY, MobCategory.MONSTER, 2, List.of(EndWorldgen.DEAD_END)),
                new Entry(EndEntities.OBOLISK, MobCategory.MONSTER, 2, List.of(EndWorldgen.DEAD_END)),
                new Entry(EndEntities.MONOLITH_BRUTE, MobCategory.MONSTER, 1, List.of(EndWorldgen.DEAD_END)));
    }

    private static Biome biome(GameTestHelper h, ResourceKey<Biome> key) {
        return h.getLevel().registryAccess().registryOrThrow(Registries.BIOME).getOrThrow(key);
    }

    private static int weightOf(Biome b, MobCategory c, EntityType<?> type) {
        return b.getMobSettings().getMobs(c).unwrap().stream().filter(d -> d.type == type).mapToInt(d -> d.getWeight().asInt()).sum();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH)
    public void spawnEntriesAreInTheirBiomes(GameTestHelper h) {
        for (Entry e : entries()) {
            String name = BuiltInRegistries.ENTITY_TYPE.getKey(e.type()).toString();
            h.assertTrue(e.type().getCategory() == e.category(), name + " is a " + e.type().getCategory() + ", listed as " + e.category());
            for (ResourceKey<Biome> key : e.biomes()) {
                int w = weightOf(biome(h, key), e.category(), e.type());
                h.assertTrue(w == e.weight(), name + " should spawn in " + key.location() + " at weight " + e.weight() + ", has " + w);
            }
        }
        // the biomes they live in are in the world (the cave and deep-ocean biomes come in through the biome builder)
        var params = h.getLevel().registryAccess().registryOrThrow(Registries.MULTI_NOISE_BIOME_SOURCE_PARAMETER_LIST)
                .getHolderOrThrow(MultiNoiseBiomeSourceParameterLists.OVERWORLD).value().parameters();
        for (ResourceKey<Biome> b : List.of(WWWorldgen.ICE_CAVES, WWWorldgen.DEAD_CAVES, OceanWorldgen.VOLCANIC_DEPTHS, OceanWorldgen.ABYSSAL_TRENCH,
                Biomes.WARM_OCEAN, Biomes.LUKEWARM_OCEAN, Biomes.DEEP_OCEAN, Biomes.BEACH, Biomes.FROZEN_RIVER, Biomes.SNOWY_PLAINS)) {
            h.assertTrue(params.values().stream().anyMatch(p -> p.getSecond().is(b)), b.location() + " should generate in the overworld");
        }
        // fair shares beside vanilla: anglerfish count with the glow squid (deep-dark water), not in the water-creature
        // cap where they crowded out squid, dolphins and whales; lionfish at about the pufferfish's weight; whales rare
        for (ResourceKey<Biome> key : List.of(Biomes.DEEP_OCEAN, Biomes.DEEP_COLD_OCEAN, OceanWorldgen.ABYSSAL_TRENCH, OceanWorldgen.VOLCANIC_DEPTHS)) {
            Biome b = biome(h, key);
            h.assertTrue(weightOf(b, MobCategory.WATER_CREATURE, OceanEntities.ANGLERFISH) == 0, "no anglerfish in " + key.location() + "'s water creatures");
            h.assertTrue(weightOf(b, MobCategory.UNDERGROUND_WATER_CREATURE, EntityType.GLOW_SQUID) > 0, "the glow squid keeps its place in " + key.location());
            h.assertTrue(weightOf(b, MobCategory.WATER_CREATURE, EntityType.SQUID) > 0, "squid still spawn in " + key.location());
        }
        Biome warm = biome(h, Biomes.WARM_OCEAN);
        h.assertTrue(weightOf(warm, MobCategory.WATER_AMBIENT, OceanEntities.LIONFISH) <= weightOf(warm, MobCategory.WATER_AMBIENT, EntityType.PUFFERFISH),
                "lionfish no commoner than pufferfish");
        h.assertTrue(WhaleSpawns.WEIGHT <= weightOf(biome(h, Biomes.DEEP_OCEAN), MobCategory.WATER_CREATURE, EntityType.SQUID) && WhaleSpawns.RARITY >= 4,
                "whales stay rare");
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ the spawn checks

    /** What stops a natural spawn of `type` at `pos` (null: nothing), checked as NaturalSpawner checks it. */
    private static String problem(ServerLevel level, EntityType<?> type, BlockPos pos) {
        String name = BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath();
        if (!SpawnPlacements.isSpawnPositionOk(type, level, pos)) {
            return name + ": its placement type refuses " + pos + " (" + level.getBlockState(pos) + " over " + level.getBlockState(pos.below()) + ")";
        }
        boolean rules = false;
        RandomSource dice = RandomSource.create(20261129L);   // one stream: the first rolls of nearby seeds are alike
        for (int roll = 0; roll < 96 && !rules; roll++) {   // some rules roll dice (the whale's rarity, a monster's light test)
            rules = SpawnPlacements.checkSpawnRules(type, level, MobSpawnType.NATURAL, pos, dice);
        }
        if (!rules) {
            return name + ": its spawn rules refuse " + pos + " (light " + level.getMaxLocalRawBrightness(pos) + ")";
        }
        if (!level.noCollision(type.getSpawnAABB(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5))) {
            return name + ": no room at " + pos;
        }
        Entity e = type.create(level);
        if (!(e instanceof Mob mob)) {
            return name + ": not a mob";
        }
        mob.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0f, 0f);
        boolean own = mob.checkSpawnRules(level, MobSpawnType.NATURAL), room = mob.checkSpawnObstruction(level);
        float walk = mob instanceof PathfinderMob pm ? pm.getWalkTargetValue(mob.blockPosition(), level) : 0f;
        mob.discard();
        if (!own) {
            return name + ": the mob's own checkSpawnRules refuses (walk target value " + walk + ")";
        }
        return room ? null : name + ": the mob's spawn obstruction check refuses";
    }

    private static void assertSpawns(GameTestHelper h, EntityType<?> type, BlockPos abs) {
        String p = problem(h.getLevel(), type, abs);
        h.assertTrue(p == null, p);
    }

    private static void assertRefused(GameTestHelper h, EntityType<?> type, BlockPos abs, String why) {
        h.assertTrue(problem(h.getLevel(), type, abs) != null, BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath() + " should not spawn " + why);
    }

    /** A closed stone box (blocks 0..6 each way from `corner`, inside 1..5) with a floor of `floor`: dark inside. */
    private static void darkBox(ServerLevel level, BlockPos corner, BlockState floor) {
        for (int x = 0; x <= 6; x++) {
            for (int y = 0; y <= 6; y++) {
                for (int z = 0; z <= 6; z++) {
                    boolean shell = x == 0 || x == 6 || y == 0 || y == 6 || z == 0 || z == 6;
                    BlockState s = !shell ? Blocks.AIR.defaultBlockState() : y == 0 ? floor : Blocks.STONE.defaultBlockState();
                    level.setBlock(corner.offset(x, y, z), s, Block.UPDATE_ALL);
                }
            }
        }
    }

    /** Still water inside glass walls over a floor of `floor`, from `corner` (the floor) up `height` blocks of water. */
    private static void waterBox(ServerLevel level, BlockPos corner, int size, int height, BlockState floor) {
        for (int x = 0; x < size; x++) {
            for (int z = 0; z < size; z++) {
                level.setBlock(corner.offset(x, 0, z), floor, Block.UPDATE_ALL);
                for (int y = 1; y <= height + 1; y++) {
                    boolean wall = x == 0 || z == 0 || x == size - 1 || z == size - 1;
                    BlockState s = wall ? Blocks.GLASS.defaultBlockState() : y > height ? Blocks.AIR.defaultBlockState() : Blocks.WATER.defaultBlockState();
                    level.setBlock(corner.offset(x, y, z), s, Block.UPDATE_ALL);
                }
            }
        }
    }

    /** Clears a box built by waterBox or darkBox (water first, in one go, so nothing flows). */
    private static void clear(ServerLevel level, BlockPos corner, int size, int height) {
        for (int x = 0; x < size; x++) {
            for (int z = 0; z < size; z++) {
                for (int y = 0; y <= height; y++) {
                    level.setBlock(corner.offset(x, y, z), Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
        }
    }

    // ---- the cold

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 40)
    public void icebreakersSpawnOnSnowAndIce(GameTestHelper h) {
        // snowy plains: a snow layer on grass; a frozen lake: ice
        h.setBlock(new BlockPos(3, 0, 2), Blocks.GRASS_BLOCK);
        h.setBlock(new BlockPos(3, 1, 2), Blocks.SNOW);
        h.setBlock(new BlockPos(3, 0, 6), Blocks.ICE);
        h.succeedWhen(() -> {
            assertSpawns(h, WWEntities.ICEBREAKER, h.absolutePos(new BlockPos(3, 1, 2)));
            assertSpawns(h, WWEntities.ICEBREAKER, h.absolutePos(new BlockPos(3, 1, 6)));
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void frostZombiesSpawnInTheDark(GameTestHelper h) {
        darkBox(h.getLevel(), h.absolutePos(BlockPos.ZERO), Blocks.PACKED_ICE.defaultBlockState());
        h.succeedWhen(() -> assertSpawns(h, WWEntities.FROST_ZOMBIE, h.absolutePos(new BlockPos(3, 1, 3))));
    }

    /** Zombie polar bears only spawn in the Ice Caves: a dark box far off, its biome made Ice Caves. */
    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 140)
    public void zombieBearsSpawnInTheIceCaves(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos corner = h.absolutePos(BlockPos.ZERO).offset(-4100, 0, 4300);
        List<int[]> chunks = new ArrayList<>();
        for (int cx = corner.getX() >> 4; cx <= (corner.getX() + 6) >> 4; cx++) {
            for (int cz = corner.getZ() >> 4; cz <= (corner.getZ() + 6) >> 4; cz++) {
                level.setChunkForced(cx, cz, true);   // fillbiome does nothing while a chunk in its box is still loading
                level.getChunk(cx, cz);
                chunks.add(new int[]{cx, cz});
            }
        }
        darkBox(level, corner, Blocks.STONE.defaultBlockState());
        BlockPos spot = corner.offset(3, 1, 3);
        h.assertTrue(problem(level, WWEntities.ZOMBIE_POLAR_BEAR, spot) != null, "not outside the Ice Caves");
        level.getServer().getCommands().performPrefixedCommand(level.getServer().createCommandSourceStack().withSuppressedOutput().withLevel(level),
                String.format("fillbiome %d %d %d %d %d %d winterworks:ice_caves", corner.getX(), corner.getY(), corner.getZ(), corner.getX() + 6,
                        corner.getY() + 6, corner.getZ() + 6));
        h.succeedWhen(() -> {
            h.assertTrue(level.getBiome(spot).is(WWWorldgen.ICE_CAVES), "the box is in the Ice Caves");
            assertSpawns(h, WWEntities.ZOMBIE_POLAR_BEAR, spot);
            clear(level, corner, 7, 6);
            chunks.forEach(c -> level.setChunkForced(c[0], c[1], false));
        });
    }

    // ---- the Dead Caves, the Nether

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void mosquitoesSpawnInTheDark(GameTestHelper h) {
        darkBox(h.getLevel(), h.absolutePos(BlockPos.ZERO), Blocks.STONE.defaultBlockState());
        h.succeedWhen(() -> assertSpawns(h, WWEntities.MOSQUITO, h.absolutePos(new BlockPos(3, 1, 3))));
    }

    /** Soul Bulls on soul sand in the dark (the Nether is dark: their walk target value once failed every spawn there). */
    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void soulBullsSpawnOnSoulSandInTheDark(GameTestHelper h) {
        darkBox(h.getLevel(), h.absolutePos(BlockPos.ZERO), Blocks.SOUL_SAND.defaultBlockState());
        h.succeedWhen(() -> {
            h.assertTrue(h.getLevel().getMaxLocalRawBrightness(h.absolutePos(new BlockPos(3, 1, 3))) == 0, "dark in the box");
            assertSpawns(h, WWEntities.SOUL_BULL, h.absolutePos(new BlockPos(3, 1, 3)));
        });
    }

    // ---- the End

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void endMobsSpawnInTheDark(GameTestHelper h) {
        darkBox(h.getLevel(), h.absolutePos(BlockPos.ZERO), Blocks.END_STONE.defaultBlockState());
        h.succeedWhen(() -> {
            BlockPos spot = h.absolutePos(new BlockPos(3, 1, 3));
            for (EntityType<?> t : List.of(EndEntities.ENDERFLY, EndEntities.OBOLISK, EndEntities.MONOLITH_BRUTE)) {
                assertSpawns(h, t, spot);
            }
        });
    }

    // ---- the sea

    /** Hermit crabs: on beach sand by the sea, and on the sandy floor of the shallows. */
    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 40)
    public void hermitCrabsSpawnOnBeachesAndInTheShallows(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        int sea = level.getSeaLevel();
        h.assertTrue(HermitCrab.SHALLOWS_DEPTH >= 12, "the shallows reach down to the warm reefs' floor");
        // a beach: sand at sea level + 1, open sky over it
        BlockPos beach = new BlockPos(h.absolutePos(new BlockPos(2, 0, 2)).getX(), sea + 2, h.absolutePos(new BlockPos(2, 0, 2)).getZ());
        level.setBlock(beach.below(), Blocks.SAND.defaultBlockState(), Block.UPDATE_ALL);
        for (int y = beach.getY(); y < h.absolutePos(BlockPos.ZERO).getY() + 4; y++) {
            level.setBlock(beach.atY(y), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
        }
        // the shallows: water over sand, inside glass
        BlockPos pool = new BlockPos(h.absolutePos(new BlockPos(4, 0, 4)).getX(), sea + 1, h.absolutePos(new BlockPos(4, 0, 4)).getZ());
        waterBox(level, pool, 3, 2, Blocks.SAND.defaultBlockState());
        BlockPos wet = pool.offset(1, 1, 1);
        h.succeedWhen(() -> {
            assertSpawns(h, OceanFarmEntities.HERMIT_CRAB, beach);
            assertSpawns(h, OceanFarmEntities.HERMIT_CRAB, wet);
            clear(level, pool, 3, 3);
        });
    }

    /** Lionfish in the shallow warm water (above y 40), never in the deep. */
    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 40)
    public void lionfishSpawnInShallowWater(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos base = h.absolutePos(BlockPos.ZERO);
        BlockPos reef = new BlockPos(base.getX(), 44, base.getZ()), deep = base;
        waterBox(level, reef, 5, 4, Blocks.SAND.defaultBlockState());
        waterBox(level, deep, 5, 4, Blocks.SAND.defaultBlockState());
        h.succeedWhen(() -> {
            assertSpawns(h, OceanEntities.LIONFISH, reef.offset(2, 2, 2));
            assertRefused(h, OceanEntities.LIONFISH, deep.offset(2, 2, 2), "deep down (y " + (deep.getY() + 2) + ")");
            clear(level, reef, 5, 5);
            clear(level, deep, 5, 5);
        });
    }

    /** Anglerfish deep down (below y 20), never in the shallows. */
    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 40)
    public void anglerfishSpawnInTheDeep(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos deep = h.absolutePos(BlockPos.ZERO), shallow = new BlockPos(deep.getX(), 50, deep.getZ());
        waterBox(level, deep, 5, 4, Blocks.GRAVEL.defaultBlockState());
        waterBox(level, shallow, 5, 4, Blocks.GRAVEL.defaultBlockState());
        h.succeedWhen(() -> {
            assertSpawns(h, OceanEntities.ANGLERFISH, deep.offset(2, 2, 2));
            assertRefused(h, OceanEntities.ANGLERFISH, shallow.offset(2, 2, 2), "in the shallows (y " + (shallow.getY() + 2) + ")");
            clear(level, deep, 5, 5);
            clear(level, shallow, 5, 5);
        });
    }

    /** A whale in deep open water (it needs 15 blocks of water over it and no other whale near). */
    @GameTest(template = SEA, batch = BATCH + "_whale", timeoutTicks = 40)
    public void whalesSpawnInDeepWater(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos corner = h.absolutePos(new BlockPos(10, 0, 10));
        waterBox(level, corner, 17, 18, Blocks.SAND.defaultBlockState());
        // whales other tests left in the world would (rightly) keep a new pod away: this spot has none near
        BlockPos spot = corner.offset(8, 1, 8);
        level.getEntitiesOfClass(dev.lowpix.winterworks.whale.Whale.class,
                new net.minecraft.world.phys.AABB(spot).inflate(WhaleSpawns.POD_SPACING + 16, 112, WhaleSpawns.POD_SPACING + 16), w -> true)
                .forEach(w -> w.discard());
        h.succeedWhen(() -> {
            h.assertTrue(WhaleSpawns.deepEnough(level, spot), "deep enough");
            h.assertTrue(WhaleSpawns.podAllowed(level, spot), "no other whale near");
            assertSpawns(h, OceanEntities.WHALE, spot);
            assertRefused(h, OceanEntities.WHALE, corner.offset(8, 10, 8), "near the surface");
            clear(level, corner, 17, 19);
        });
    }
}
