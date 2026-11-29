package dev.lowpix.winterworks.client.endmob;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endboss.Monolith;
import dev.lowpix.winterworks.endboss.MonolithHand;
import dev.lowpix.winterworks.endmob.MonolithBrute;
import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Dev-only screenshots of the Monolith Brute, the Monolith Bulwark and the Monolith's serpents (docs/END_UPDATE.md
 * sections 11 and 18): with -Dwinterworks.bruteshots=true (in JAVA_TOOL_OPTIONS for ./gradlew runClient under
 * xvfb-run) the client makes a fresh world, goes to the End, raises a Monolith Tower and saves
 * screenshots/winterworks_brute_*.png in the End's normal light: the whole tower with its great serpent, a cobra
 * striking at a villager at its foot, a cobra spitting venom, then on the arena the Brute from four sides, close on
 * its gauntlets and its shield, in its guard and punching, and the player holding the Bulwark and blocking with it.
 * Then it quits.
 */
final class BruteShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.bruteshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<String> PENDING = new ArrayList<>();
    private static final List<Integer> PENDING_FRAME = new ArrayList<>();
    private static boolean created, stopWhenDone;
    private static int ticks, step;
    private static volatile int frames, settleUntil;
    private static volatile Vec3 tower = new Vec3(64.5, 64, 64.5), mono = new Vec3(64.5, 129, 64.5);

    private BruteShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(BruteShots::tick);
        ServerTickEvents.END_SERVER_TICK.register(BruteShots::serverTick);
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
            look(srv, tower.add(36, 58, 30), tower.add(0, 66, 0));
        }));
        at(t += 160, () -> server(srv -> {
            ServerLevel end = end(srv);
            Monolith m = monolith(end);
            if (m != null) {
                mono = m.position();
            }
            Winterworks.LOG.info("bruteshots: tower at {}, monolith {}", tower, m == null ? "missing" : m.position());
            BlockPos c = BlockPos.containing(mono);   // the cover pillars come down so the camera sees the floor
            for (int x = -11; x <= 11; x++) {
                for (int z = -11; z <= 11; z++) {
                    if (x * x + z * z < 11 * 11 && (Math.abs(x) > 3 || Math.abs(z) > 3)) {
                        for (int y = 0; y < 8; y++) {
                            end.setBlockAndUpdate(c.offset(x, y, z), Blocks.AIR.defaultBlockState());
                        }
                    }
                }
            }
            clear(end);
            if (m != null) {
                m.wakeFor(villager(end, mono.add(9.5, 0, 7.5)));
                m.holdActions(100000);
            }
            look(srv, mono.add(23, 9, 20), mono.add(0, 10.5, 0));
        }));
        at(t += 80, () -> shot("monolith_serpent"));
        // ---- a cobra strikes at a villager at its foot (the south-east cobra; camera off to the side)
        at(t += 2, () -> server(srv -> look(srv, mono.add(14, 10, 12), mono.add(2.8, 8.5, 1.8))));
        at(t += 5, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(3.9, 0, 1.4));
            if (m != null) {
                m.wakeFor(v);
                m.holdActions(100000);
                m.startCobraStrike(end, 0, v);
            }
        }));
        at(t += 10, () -> shot("cobra_warn"));
        at(t += Monolith.STRIKE_WARN + Monolith.STRIKE_LUNGE - 10, () -> shot("cobra_strike"));
        // ---- a cobra spits venom at a villager out on the arena
        at(t += 40, () -> server(srv -> look(srv, mono.add(16, 9, -5), mono.add(6, 10, 3.5))));
        at(t += 5, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            Villager v = villager(end, mono.add(10.5, 0, 5.5));
            if (m != null) {
                m.wakeFor(v);
                m.holdActions(100000);
                m.startVenomSpit(end, 0, v);
            }
        }));
        at(t += Monolith.SPIT_WARN + 8, () -> shot("cobra_venom_spit"));
        // ---- the Brute on the arena: from four sides, its gauntlets and its shield close up, idle, its guard, a punch
        at(t += 40, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            Monolith m = monolith(end);
            if (m != null) {
                m.holdActions(100000);
            }
            brute(end, mono.add(7.5, 0, -6.5), 225f);
        }));
        String[] sides = {"front", "left", "back", "right"};
        for (int i = 0; i < 4; i++) {
            float around = 225f + 90f * i;
            String side = sides[i];
            at(t += 6, () -> server(srv -> {
                MonolithBrute b = theBrute(end(srv));
                if (b != null) {
                    Vec3 f = Vec3.directionFromRotation(0, around);
                    look(srv, b.position().add(f.scale(8.5)).add(0, 3.2, 0), b.position().add(0, 2.6, 0));
                }
            }));
            at(t += 24, () -> shot("side_" + side));
        }
        at(t += 2, () -> server(srv -> {   // the right gauntlet, close
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                Vec3 f = Vec3.directionFromRotation(0, b.getYRot()), right = new Vec3(-f.z, 0, f.x);
                Vec3 hand = b.position().add(right.scale(1.3)).add(0, 1.2, 0);
                look(srv, hand.add(f.scale(3.0)).add(right.scale(1.6)).add(0, 0.8, 0), hand);
            }
        }));
        at(t += 24, () -> shot("hands"));
        at(t += 2, () -> server(srv -> {   // its shield, close
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                Vec3 f = Vec3.directionFromRotation(0, b.getYRot()), left = new Vec3(f.z, 0, -f.x);
                Vec3 shield = b.position().add(left.scale(1.9)).add(0, 1.9, 0);
                look(srv, shield.add(left.scale(4.2)).add(f.scale(1.2)).add(0, 0.6, 0), shield);
            }
        }));
        at(t += 24, () -> shot("shield"));
        at(t += 2, () -> server(srv -> {
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                Vec3 f = Vec3.directionFromRotation(0, b.getYRot());
                look(srv, b.position().add(f.scale(7.5)).add(new Vec3(-f.z, 0, f.x).scale(2.8)).add(0, 3.0, 0), b.position().add(0, 2.5, 0));
            }
        }));
        at(t += 24, () -> shot("idle"));
        at(t += 2, () -> server(srv -> {
            MonolithBrute b = theBrute(end(srv));
            if (b != null) {
                b.holdGuard(400);
            }
        }));
        at(t += 30, () -> shot("guard"));
        at(t += 2, () -> server(srv -> {
            ServerLevel end = end(srv);
            MonolithBrute b = theBrute(end);
            if (b != null) {
                b.holdActions(1000);
                Vec3 f = Vec3.directionFromRotation(0, b.getYRot());
                Villager v = villager(end, b.position().add(f.scale(3.6)).add(new Vec3(-f.z, 0, f.x).scale(0.6)));
                b.setTarget(v);
                b.startPunch();
            }
        }));
        at(t += MonolithBrute.PUNCH_HIT - 1, () -> shot("punch"));
        // ---- the Bulwark: held, then raised
        at(t += 30, () -> server(srv -> {
            ServerLevel end = end(srv);
            clear(end);
            ServerPlayer p = player(srv);
            p.setGameMode(GameType.CREATIVE);
            p.getInventory().clearContent();
            p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(EndItems.MONOLITH_BULWARK));
            Vec3 at = mono.add(-6.5, 0, 7.5);
            p.teleportTo(end, at.x, at.y, at.z, -150f, 10f);
        }));
        at(t += 10, () -> {
            Minecraft.getInstance().options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            var lp = Minecraft.getInstance().player;
            lp.setYRot(-150f);
            lp.setXRot(10f);
            lp.setYHeadRot(-150f);
        });
        at(t += 20, () -> shot("bulwark_held"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 14, () -> shot("bulwark_blocking"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(false));
        at(t += 10, () -> stopWhenDone = true);
    }

    private static MonolithBrute brute(ServerLevel end, Vec3 at, float yaw) {
        MonolithBrute b = EndEntities.MONOLITH_BRUTE.create(end);
        b.moveTo(at.x, at.y, at.z, yaw, 0f);
        b.setYHeadRot(yaw);
        b.yBodyRot = yaw;
        b.setNoAi(true);
        b.setPersistenceRequired();
        b.holdActions(100000);
        end.addFreshEntity(b);
        return b;
    }

    @Nullable
    private static MonolithBrute theBrute(ServerLevel end) {
        List<MonolithBrute> bs = end.getEntitiesOfClass(MonolithBrute.class, new AABB(mono, mono).inflate(30), MonolithBrute::isAlive);
        return bs.isEmpty() ? null : bs.get(0);
    }

    private static void clear(ServerLevel end) {
        end.getEntities(EntityType.VILLAGER, v -> true).forEach(v -> v.discard());
        end.getEntitiesOfClass(MonolithHand.class, new AABB(mono, mono).inflate(30)).forEach(h -> h.discard());
        end.getEntitiesOfClass(Obolisk.class, new AABB(mono, mono).inflate(30)).forEach(o -> o.discard());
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
        return end.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, new BlockPos(x, 0, z)).getY();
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
            Screenshot.grab(mc.gameDirectory, "winterworks_brute_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
            Winterworks.LOG.info("bruteshots: {}", name);
        }
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_bruteshots", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_bruteshots_" + System.currentTimeMillis(), settings,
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
