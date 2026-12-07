package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.end.EndWorldgen;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.soulbull.SoulBullFeature;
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

    // ------------------------------------------------------------------------------------------ spawn entries

    private record Entry(EntityType<?> type, MobCategory category, int weight, List<ResourceKey<Biome>> biomes) {}

    private static List<Entry> entries() {
        return List.of(
                new Entry(WWEntities.ICEBREAKER, MobCategory.CREATURE, 5, List.of(Biomes.FROZEN_RIVER, Biomes.SNOWY_PLAINS, Biomes.ICE_SPIKES,
                        Biomes.SNOWY_BEACH, Biomes.FROZEN_OCEAN, Biomes.DEEP_FROZEN_OCEAN, Biomes.SNOWY_TAIGA)),
                new Entry(WWEntities.FROST_ZOMBIE, MobCategory.MONSTER, 80, List.of(WWWorldgen.ICE_CAVES)),
                new Entry(WWEntities.ZOMBIE_POLAR_BEAR, MobCategory.MONSTER, 12, List.of(WWWorldgen.ICE_CAVES)),
                new Entry(WWEntities.MOSQUITO, MobCategory.MONSTER, 25, List.of(WWWorldgen.DEAD_CAVES)),
                new Entry(WWEntities.SOUL_BULL, MobCategory.MONSTER, SoulBullFeature.SPAWN_WEIGHT, List.of(Biomes.SOUL_SAND_VALLEY)),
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
        // the biomes they live in are in the world (the cave biomes come in through the biome builder)
        var params = h.getLevel().registryAccess().registryOrThrow(Registries.MULTI_NOISE_BIOME_SOURCE_PARAMETER_LIST)
                .getHolderOrThrow(MultiNoiseBiomeSourceParameterLists.OVERWORLD).value().parameters();
        for (ResourceKey<Biome> b : List.of(WWWorldgen.ICE_CAVES, WWWorldgen.DEAD_CAVES, Biomes.FROZEN_RIVER, Biomes.SNOWY_PLAINS)) {
            h.assertTrue(params.values().stream().anyMatch(p -> p.getSecond().is(b)), b.location() + " should generate in the overworld");
        }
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
        for (int roll = 0; roll < 96 && !rules; roll++) {   // some rules roll dice (a monster's light test)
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

    /** Clears a box built by darkBox. */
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
        // the biome is filled a cell (4 blocks) beyond the box each way: Level.getBiome fuzzes the cell it reads by up to
        // one cell, so with the box alone a spot near its edge could read the unfilled cell next to it (it depended on
        // where the test server put the test)
        BlockPos lo = new BlockPos(corner.getX() - 4, Math.max(level.getMinBuildHeight(), corner.getY() - 4), corner.getZ() - 4);
        BlockPos hi = corner.offset(10, 10, 10);
        List<int[]> chunks = new ArrayList<>();
        for (int cx = lo.getX() >> 4; cx <= hi.getX() >> 4; cx++) {
            for (int cz = lo.getZ() >> 4; cz <= hi.getZ() >> 4; cz++) {
                level.setChunkForced(cx, cz, true);   // fillbiome does nothing while a chunk in its box is still loading
                level.getChunk(cx, cz);
                chunks.add(new int[]{cx, cz});
            }
        }
        darkBox(level, corner, Blocks.STONE.defaultBlockState());
        BlockPos spot = corner.offset(3, 1, 3);
        h.assertTrue(problem(level, WWEntities.ZOMBIE_POLAR_BEAR, spot) != null, "not outside the Ice Caves");
        level.getServer().getCommands().performPrefixedCommand(level.getServer().createCommandSourceStack().withSuppressedOutput().withLevel(level),
                String.format(java.util.Locale.ROOT, "fillbiome %d %d %d %d %d %d winterworks:ice_caves", lo.getX(), lo.getY(), lo.getZ(),
                        hi.getX(), hi.getY(), hi.getZ()));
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
}
