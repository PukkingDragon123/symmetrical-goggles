package dev.lowpix.winterworks.client.endboss;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endboss.EclipseState;
import dev.lowpix.winterworks.endboss.Monolith;
import dev.lowpix.winterworks.endboss.MonolithHand;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.core.BlockPos;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Dev-only screenshots of the Monolith (docs/END_UPDATE.md section 11): with -Dwinterworks.monolithshots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a fresh world, goes to the End, raises a
 * Monolith Tower on the main island (/place structure) and saves screenshots/winterworks_monolith_*.png: the Monolith
 * on its tower, its hands erupting, slamming, sweeping, grabbing and the quake, a stare from its east eye, and the
 * player standing on its ledge (third person). Then it quits.
 */
final class MonolithShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.monolithshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<String> PENDING = new ArrayList<>();
    private static final List<Integer> PENDING_FRAME = new ArrayList<>();
    private static boolean created, stopWhenDone;
    private static int ticks, step;
    private static volatile int frames, settleUntil;
    /** The tower's foot (set when it is placed) and the Monolith's feet (found once it is there). */
    private static volatile Vec3 tower = new Vec3(64.5, 64, 64.5), mono = new Vec3(64.5, 129, 64.5);

    private MonolithShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(MonolithShots::tick);
        ServerTickEvents.END_SERVER_TICK.register(MonolithShots::serverTick);
        WorldRenderEvents.END.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(8);
            mc.options.hideGui = true;
            mc.getWindow().setWindowed(1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "difficulty normal", "gamemode spectator"}) {
                cmd(c);
            }
        });
        at(t += 10, () -> server(srv -> player(srv).teleportTo(end(srv), 64.5, 120, 64.5, 0f, 0f)));
        at(t += 120, () -> server(srv -> {
            ServerLevel end = end(srv);
            for (EnderDragon d : end.getDragons()) {
                d.discard();
            }
            int g = ground(end, 64, 64);
            tower = new Vec3(64.5, g, 64.5);
            srv.getCommands().performPrefixedCommand(srv.createCommandSourceStack().withLevel(end).withPosition(tower).withPermission(4),
                    "place structure winterworks:monolith_tower 64 " + g + " 64");
            // an eclipse lights the End (violet-gold), and the camera's night vision shows the obsidian's texels
            EclipseState.get(end).forceFull(end, 30000);
            player(srv).addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 1000000, 0, false, false));
            look(srv, tower.add(36, 58, 30), tower.add(0, 66, 0));
        }));
        at(t += 160, () -> server(srv -> {
            Monolith m = monolith(end(srv));
            if (m != null) {
                mono = m.position();
                m.holdActions(100000);
            }
            Winterworks.LOG.info("monolithshots: tower at {}, monolith {}", tower, m == null ? "missing" : m.position());
            look(srv, mono.add(34, -8, 30), mono.add(0, -14, 0));
        }));
        at(t += 60, () -> shot("tower"));
        at(t += 2, () -> server(srv -> look(srv, mono.add(13, 10, -13), mono.add(0, 6, 0))));
        at(t += 40, () -> shot("arena"));
        // the action shots: the cover pillars come down so the camera sees the floor
        at(t += 2, () -> server(srv -> {
            ServerLevel end = end(srv);
            BlockPos c = BlockPos.containing(mono);
            for (int x = -11; x <= 11; x++) {
                for (int z = -11; z <= 11; z++) {
                    if (x * x + z * z < 11 * 11 && (Math.abs(x) > 3 || Math.abs(z) > 3)) {
                        for (int y = 0; y < 8; y++) {
                            end.setBlockAndUpdate(c.offset(x, y, z), Blocks.AIR.defaultBlockState());
                        }
                    }
                }
            }
        }));
        // a slam bursting up beside a villager
        at(t += 10, () -> server(srv -> {
            ServerLevel end = end(srv);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(9.5, 0, -3.5));
            if (m != null) {
                m.wakeFor(v);
                m.holdActions(100000);
                m.startSlam(end, v);
            }
            look(srv, mono.add(13, 6.5, -15), mono.add(6, 2.5, -2));
        }));
        at(t += MonolithHand.TELEGRAPH - 4, () -> shot("cracks"));
        at(t += 9, () -> shot("erupt"));
        at(t += 4, () -> shot("erupt_late"));
        at(t += 10, () -> shot("slam_fall"));
        at(t += 6, () -> shot("slam_impact"));
        at(t += 40, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(7.5, 0, 4.5));
            if (m != null) {
                m.wakeFor(v);
                m.startGrab(end, v);
            }
            look(srv, mono.add(15, 4, 13), mono.add(7, 3.5, 4));
        }));
        at(t += MonolithHand.GRAB_TELEGRAPH - 6, () -> shot("grab_cracks"));
        at(t += 12, () -> shot("grab_rise"));
        at(t += 24, () -> shot("grab_hold"));
        at(t += 60, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(-7.5, 0, -5.5));
            if (m != null) {
                m.wakeFor(v);
                m.startSweep(end, v);
            }
            look(srv, mono.add(-9, 11, -15), mono.add(-2, 0, -2));
        }));
        at(t += MonolithHand.TELEGRAPH + MonolithHand.RISE + 10, () -> shot("sweep_fall"));
        at(t += 30, () -> shot("sweep"));
        at(t += 60, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            if (m != null) {
                m.startQuake(end);
            }
            look(srv, mono.add(15, 11, -15), mono.add(0, 3, 0));
        }));
        at(t += MonolithHand.TELEGRAPH + MonolithHand.RISE - 2, () -> shot("quake_rise"));
        at(t += MonolithHand.STRIKE_HIT + 8, () -> shot("quake_ring"));
        // a stare from its east eye at a villager to the east, the camera off to the side
        at(t += 60, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(9.5, 0, 1.5));
            if (m != null) {
                m.wakeFor(v);
                m.holdActions(100000);
                m.startStare(1, v);
            }
            look(srv, mono.add(8.5, 7.5, 12.5), mono.add(3.5, 8.5, 0));
        }));
        at(t += 45, () -> shot("stare_side"));
        at(t += 2, () -> server(srv -> {
            ServerLevel end = end(srv);
            Monolith m = monolith(end);
            List<Villager> vs = end.getEntitiesOfClass(Villager.class, new AABB(mono, mono).inflate(14));
            if (m != null && !vs.isEmpty()) {
                m.startStare(1, vs.get(0));   // again, from the start
            }
            look(srv, mono.add(8, 9.5, -6), mono.add(2.6, 11.3, 0));
        }));
        at(t += 40, () -> shot("stare_eye"));
        // the player standing on the eye stone's ledge (third person, looking back at the stone)
        at(t += 30, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            ServerPlayer p = player(srv);
            p.setGameMode(GameType.CREATIVE);
            p.getAbilities().flying = false;
            p.onUpdateAbilities();
            p.teleportTo(end, mono.x + 2.2, mono.y + 13.5, mono.z + 0.3, -75f, 12f);
        }));
        at(t += 10, () -> Minecraft.getInstance().options.setCameraType(CameraType.THIRD_PERSON_FRONT));
        at(t += 40, () -> shot("ledge"));
        at(t += 2, () -> server(srv -> player(srv).teleportTo(end(srv), mono.x + 2.2, mono.y + 2.0, mono.z - 0.6, -110f, 10f)));
        at(t += 40, () -> shot("ledge_low"));
        at(t += 5, () -> stopWhenDone = true);
    }

    private static void clear(ServerLevel end) {
        end.getEntities(EntityType.VILLAGER, v -> true).forEach(v -> v.discard());
        end.getEntitiesOfClass(MonolithHand.class, new AABB(mono, mono).inflate(30)).forEach(h -> h.discard());
    }

    private static Villager villager(ServerLevel end, Vec3 at) {
        Villager v = EntityType.VILLAGER.create(end);
        v.moveTo(at.x, at.y, at.z, 0f, 0f);
        v.setNoAi(true);
        v.setPersistenceRequired();
        end.addFreshEntity(v);
        return v;
    }

    private static ServerLevel end(MinecraftServer srv) {
        return srv.getLevel(Level.END);
    }

    private static ServerPlayer player(MinecraftServer srv) {
        return srv.getPlayerList().getPlayers().get(0);
    }

    private static int ground(ServerLevel end, int x, int z) {
        end.getChunk(x >> 4, z >> 4);
        return end.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, new net.minecraft.core.BlockPos(x, 0, z)).getY();
    }

    private static void look(MinecraftServer srv, Vec3 from, Vec3 at) {
        Vec3 d = at.subtract(from);
        float yaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)) * Mth.RAD_TO_DEG);
        settleUntil = frames + 3;
        player(srv).teleportTo(end(srv), from.x, from.y - 1.62, from.z, yaw, pitch);
    }

    @Nullable
    private static Monolith monolith(ServerLevel end) {
        List<Monolith> ms = end.getEntitiesOfClass(Monolith.class, new AABB(tower, tower).inflate(30, 100, 30), Monolith::isAlive);
        return ms.isEmpty() ? null : ms.get(0);
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void server(Consumer<MinecraftServer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv));
        }
    }

    private static void shot(String name) {
        PENDING.add(name);
        PENDING_FRAME.add(frames + 1);
    }

    private static void takeShots(Minecraft mc) {
        while (!PENDING.isEmpty() && frames >= PENDING_FRAME.get(0)) {
            String name = PENDING.remove(0);
            PENDING_FRAME.remove(0);
            Screenshot.grab(mc.gameDirectory, "winterworks_monolith_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
            Monolith m = mc.level == null ? null : mc.level.getEntitiesOfClass(Monolith.class, mc.player.getBoundingBox().inflate(40)).stream()
                    .findFirst().orElse(null);
            Winterworks.LOG.info("monolithshots: {}{}", name, m == null ? " (no monolith in view)" : " (awake " + m.isAwake() + ", stare eye "
                    + m.stareEye() + " at " + m.stareProgress() + ")");
        }
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_monolithshots", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_monolithshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(20261129L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.NORMAL).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player != null) {
            mc.gui.getChat().clearMessages(false);
            mc.getToasts().clear();
            takeShots(mc);
            if (stopWhenDone && PENDING.isEmpty()) {
                mc.stop();
            }
        }
    }

    private static void serverTick(MinecraftServer srv) {
        if (srv.getPlayerList().getPlayers().isEmpty() || step >= PLAN.size()) {
            return;
        }
        if (frames < settleUntil) {
            return;
        }
        ticks++;
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            Minecraft.getInstance().execute(PLAN.get(step++));
        }
    }
}
