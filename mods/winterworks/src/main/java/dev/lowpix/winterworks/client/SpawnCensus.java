package dev.lowpix.winterworks.client;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.end.EndWorldgen;
import dev.lowpix.winterworks.world.WWWorldgen;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.CompletableFuture;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;

/**
 * Dev-only spawn census: with -Dwinterworks.spawncensus=true the client makes a fresh normal world (creative), finds
 * each Winterworks mob's biome (/locate's search), stands there a while with natural spawning on and counts every mob
 * within 128 blocks, mod and vanilla alike, into spawn_census.txt in the run folder, and quits.
 * -Dwinterworks.spawncensus.wait=N sets the ticks spent at each site (default 400).
 */
final class SpawnCensus {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.spawncensus");
    private static final int WAIT = Integer.getInteger("winterworks.spawncensus.wait", 400);

    private interface Step {
        boolean tick(Minecraft mc);
    }

    private record Site(String name, ResourceKey<Level> dim, ResourceKey<Biome> biome, int yMode, BlockPos from) {}

    private static final List<Step> PLAN = new ArrayList<>();
    private static final StringBuilder OUT = new StringBuilder();
    private static boolean created;
    private static int step, waited;
    private static CompletableFuture<?> job;
    private static volatile BlockPos found;

    private SpawnCensus() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(SpawnCensus::tick);
        wait(60);
        add(mc -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "time set 1000", "gamerule doWeatherCycle false",
                    "weather clear", "gamerule sendCommandFeedback false", "difficulty normal"}) {
                cmd(c);
            }
            mc.options.renderDistance().set(6);
            mc.options.simulationDistance().set(8);
            mc.options.pauseOnLostFocus = false;
            return true;
        });
        // yMode: 0 the surface, 3 a cave (the biome's own y)
        BlockPos o = BlockPos.ZERO;
        for (Site s : List.of(
                new Site("snowy_plains", Level.OVERWORLD, Biomes.SNOWY_PLAINS, 0, o),
                new Site("frozen_river", Level.OVERWORLD, Biomes.FROZEN_RIVER, 0, o),
                new Site("ice_caves", Level.OVERWORLD, WWWorldgen.ICE_CAVES, 3, o),
                new Site("dead_caves", Level.OVERWORLD, WWWorldgen.DEAD_CAVES, 3, o),
                new Site("soul_sand_valley", Level.NETHER, Biomes.SOUL_SAND_VALLEY, 3, o),
                new Site("chorus_meadows", Level.END, EndWorldgen.CHORUS_MEADOWS, 0, new BlockPos(1200, 64, 0)),
                new Site("dead_end", Level.END, EndWorldgen.DEAD_END, 0, new BlockPos(1200, 64, 0)))) {
            visit(s);
        }
        add(mc -> {
            try {
                Files.writeString(mc.gameDirectory.toPath().resolve("spawn_census.txt"), OUT.toString(), StandardCharsets.UTF_8);
            } catch (IOException e) {
                Winterworks.LOG.error("spawncensus: could not write", e);
            }
            Winterworks.LOG.info("spawncensus:\n{}", OUT);
            return true;
        });
        add(mc -> {
            mc.stop();
            return true;
        });
    }

    /** Finds the site's biome, goes there, waits with spawning on, counts. */
    private static void visit(Site s) {
        server(srv -> {
            ServerLevel level = srv.getLevel(s.dim());
            found = null;
            var hit = level.findClosestBiome3d(h -> h.is(s.biome()), s.from(), 6400, 32, s.yMode() == 3 ? 8 : 64);
            if (hit == null) {
                OUT.append(String.format(Locale.ROOT, "%-17s not found within 6400 blocks%n", s.name()));
                return;
            }
            BlockPos p = hit.getFirst();
            level.getChunk(p);
            int y = s.yMode() == 3 ? p.getY() : level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, p.getX(), p.getZ()) + 1;
            found = new BlockPos(p.getX(), y, p.getZ());
        });
        add(mc -> {
            if (found != null) {
                String dim = s.dim().location().toString();
                cmd(String.format(Locale.ROOT, "execute in %s run tp @s %d %d %d", dim, found.getX(), found.getY(), found.getZ()));
                mc.player.getAbilities().flying = true;
            }
            return true;
        });
        wait(WAIT);
        server(srv -> {
            if (found == null) {
                return;
            }
            ServerLevel level = srv.getLevel(s.dim());
            Map<String, Integer> n = new TreeMap<>();
            for (Entity e : level.getEntities((Entity) null, new AABB(found).inflate(128), e -> e instanceof Mob)) {
                String id = BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString().replace("minecraft:", "");
                n.merge(id, 1, Integer::sum);
            }
            OUT.append(String.format(Locale.ROOT, "%-17s at %s (%d ticks): %s%n", s.name(), found.toShortString(), WAIT, n));
        });
    }

    // ------------------------------------------------------------------------------------------ plumbing

    private static void add(Step s) {
        PLAN.add(s);
    }

    private static void wait(int ticks) {
        add(mc -> ++waited >= ticks);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    /** Runs `work` on the server thread and waits for it. */
    private static void server(java.util.function.Consumer<net.minecraft.server.MinecraftServer> work) {
        add(mc -> {
            if (job == null) {
                var srv = mc.getSingleplayerServer();
                if (srv == null) {
                    return true;
                }
                job = srv.submit(() -> {
                    try {
                        work.accept(srv);
                    } catch (RuntimeException e) {
                        Winterworks.LOG.error("spawncensus: server job failed", e);
                    }
                });
                return false;
            }
            if (!job.isDone()) {
                return false;
            }
            job = null;
            return true;
        });
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_spawncensus", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_spawncensus", settings, new WorldOptions(20261129L, true, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.NORMAL).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        if (PLAN.get(step).tick(mc)) {
            step++;
            waited = 0;
        }
    }
}
