package dev.lowpix.winterworks.client.boss;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.boss.DenChest;
import dev.lowpix.winterworks.boss.FrostMaulerEntity;
import dev.lowpix.winterworks.boss.FrozenTomb;
import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWEntities;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Dev-only screenshots of the round 2 Cold Zone work (ROUND_2.md 5): with -Dwinterworks.maulershots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world and saves
 * screenshots/winterworks_mauler_v2_*.png: the remodelled Frost Mauler close up, the new den from inside, the den chest's
 * trap going off, the Mauler mid-fight, and a tamed Mauler following its owner. Then it quits.
 */
final class MaulerShots {
    private static final boolean ENABLED = !System.getProperty("winterworks.maulershots", "false").equals("false");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    /** The den: built in a block of stone under the flat world's grass. */
    private static final BlockPos DEN = new BlockPos(84, -56, 24);
    private static boolean created;
    private static int ticks, step;
    @Nullable
    private static volatile BlockPos boss, chest;
    @Nullable
    private static volatile Vec3 u;
    @Nullable
    private static volatile FrostMaulerEntity fighter, pet;

    private MaulerShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(MaulerShots::tick);
        int t = 40;
        at(t, () -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "time set 5000", "weather clear", "difficulty normal", "gamemode spectator"}) {
                cmd(c);
            }
            Minecraft.getInstance().options.renderDistance().set(8);
            Minecraft.getInstance().options.hideGui = true;
            Minecraft.getInstance().getWindow().setWindowed(1280, 720);
        });
        t = closeUp(t + 10);
        t = den(t);
        t = fight(t);
        t = tamed(t);
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** The remodel on a snowfield in daylight, from the front three-quarters and the side. */
    private static int closeUp(int t) {
        at(t, () -> {
            cmd("tp @s 12 -50 10 0 40");
            cmd("fill -4 -61 -4 30 -61 30 minecraft:snow_block");
            cmd("fill 2 -60 22 8 -60 26 minecraft:packed_ice");
            cmd("fill 18 -60 20 22 -59 22 minecraft:snow_block");
            cmd("summon winterworks:frost_mauler 12.5 -60 14.5 {NoAI:1b,Rotation:[20f,0f],PersistenceRequired:1b}");
        });
        at(t += 60, () -> look(new Vec3(10.0, -57.9, 19.6), new Vec3(12.7, -58.8, 15.0)));
        at(t += 40, () -> shot("close"));
        at(t += 2, () -> look(new Vec3(7.6, -58.3, 12.6), new Vec3(12.5, -58.6, 14.0)));
        at(t += 30, () -> shot("close_side"));
        at(t += 2, () -> look(new Vec3(11.2, -58.4, 18.6), new Vec3(12.6, -58.3, 15.9)));
        at(t += 30, () -> shot("close_face"));
        at(t += 2, () -> cmd("time set 18000"));
        at(t += 30, () -> shot("close_night"));
        at(t += 2, () -> cmd("time set 5000"));
        at(t += 2, () -> cmd("kill @e[type=winterworks:frost_mauler]"));
        return t;
    }

    /** The den: built, then seen from the antechamber and inside the chamber; then its chest's trap goes off. */
    private static int den(int t) {
        at(t += 2, () -> cmd("tp @s 84 -40 24 0 60"));
        at(t += 40, () -> server(level -> {
            for (BlockPos p : BlockPos.betweenClosed(DEN.offset(-23, -4, -23), DEN.offset(23, 19, 23))) {
                level.setBlock(p, Blocks.STONE.defaultBlockState(), 2);
            }
            FrozenTomb.build(level, DEN, RandomSource.create(7));
            List<FrostMaulerEntity> ms = level.getEntitiesOfClass(FrostMaulerEntity.class, new AABB(DEN).inflate(24));
            if (!ms.isEmpty()) {
                boss = ms.get(0).blockPosition().below();
                Vec3 d = Vec3.atCenterOf(DEN).subtract(Vec3.atCenterOf(boss)).multiply(1, 0, 1);
                u = d.lengthSqr() > 0 ? d.normalize() : new Vec3(1, 0, 0);
            }
            for (BlockPos p : BlockPos.betweenClosed(DEN.offset(-23, -1, -23), DEN.offset(23, 3, 23))) {
                if (level.getBlockEntity(p) instanceof ChestBlockEntity) {
                    chest = p.immutable();
                }
            }
            Winterworks.LOG.info("maulershots: den built, boss at {}, chest at {}", boss, chest);
        }));
        at(t += 10, () -> cmd("effect give @s minecraft:night_vision infinite 0 true"));
        // from the ice cavern, through the arch, to the tomb
        at(t += 5, () -> {
            if (u != null && boss != null) {
                Vec3 cam = Vec3.atBottomCenterOf(DEN).add(u.scale(15)).add(0, 3.2, 0);
                look(cam, Vec3.atBottomCenterOf(boss).add(0, 2.5, 0));
            }
        });
        at(t += 100, () -> shot("den"));
        at(t += 2, () -> {
            if (u != null && boss != null) {
                Vec3 side = new Vec3(-u.z, 0, u.x);
                Vec3 cam = Vec3.atBottomCenterOf(boss).add(side.scale(10)).add(u.scale(4)).add(0, 4.5, 0);
                look(cam, Vec3.atBottomCenterOf(boss).add(u.scale(-4)).add(0, 2, 0));
            }
        });
        at(t += 60, () -> shot("den_chamber"));
        at(t += 2, () -> {
            if (u != null && boss != null) {
                Vec3 side = new Vec3(-u.z, 0, u.x);
                Vec3 cam = Vec3.atBottomCenterOf(DEN).add(u.scale(12)).add(side.scale(-6)).add(0, 2.6, 0);
                look(cam, Vec3.atBottomCenterOf(DEN).add(u.scale(9)).add(side.scale(14)).add(0, 3, 0));
            }
        });
        at(t += 60, () -> shot("den_waterfall"));
        // the chest's trap: the camera by the chest, looking at it and the roof over it
        at(t += 2, () -> {
            if (chest != null && u != null) {
                Vec3 cam = Vec3.atBottomCenterOf(chest).add(u.scale(5.5)).add(new Vec3(-u.z, 0, u.x).scale(1.5)).add(0, 1.8, 0);
                look(cam, Vec3.atBottomCenterOf(chest).add(0, 2.2, 0));
            }
        });
        at(t += 40, () -> shot("trap_chest"));
        at(t += 2, () -> server(level -> {
            if (chest != null) {
                DenChest.spring(level, chest, null);
            }
        }));
        for (int k : new int[]{12, 24, 36}) {
            int kk = k;
            at(t + k, () -> shot("trap_cracking_" + kk));
        }
        t += 40;
        for (int i = 0; i < 14; i++) {   // the drip warning, then the icicles come down
            at(t += 3, () -> shot("trap_falling_" + ticks));
        }
        return t;
    }

    /** Mid-fight: the tomb ice gone, the Mauler awake in its chamber, set on an iron golem. */
    private static int fight(int t) {
        at(t += 2, () -> server(level -> {
            if (boss == null) {
                return;
            }
            for (BlockPos p : BlockPos.betweenClosed(boss.offset(-8, -1, -8), boss.offset(8, 9, 8))) {
                if (level.getBlockState(p).is(WWBlocks.ANCIENT_ICE)) {
                    level.setBlock(p, Blocks.AIR.defaultBlockState(), 2);
                }
            }
            List<FrostMaulerEntity> ms = level.getEntitiesOfClass(FrostMaulerEntity.class, new AABB(boss).inflate(6));
            if (!ms.isEmpty()) {
                fighter = ms.get(0);
                fighter.startWaking();
            }
        }));
        at(t += 70, () -> server(level -> {
            if (boss == null || u == null || fighter == null) {
                return;
            }
            Vec3 at = Vec3.atBottomCenterOf(boss).add(u.scale(6));
            IronGolem g = EntityType.IRON_GOLEM.create(level);
            if (g != null) {
                g.moveTo(at.x, boss.getY() + 1, at.z, 0f, 0f);
                g.setPersistenceRequired();
                level.addFreshEntity(g);
                fighter.setTarget(g);
            }
        }));
        at(t += 2, () -> {
            if (u != null && boss != null) {
                Vec3 side = new Vec3(-u.z, 0, u.x);
                Vec3 cam = Vec3.atBottomCenterOf(boss).add(u.scale(3)).add(side.scale(6.5)).add(0, 2.6, 0);
                look(cam, Vec3.atBottomCenterOf(boss).add(u.scale(3)).add(0, 1.6, 0));
            }
        });
        for (int i = 0; i < 30; i++) {
            at(t += 4, () -> shot("fight_" + ticks));
        }
        at(t += 2, () -> cmd("kill @e[type=winterworks:frost_mauler]"));
        at(t += 1, () -> cmd("kill @e[type=minecraft:iron_golem]"));
        at(t += 1, () -> cmd("effect clear @s"));
        return t;
    }

    /** A tamed Mauler trotting after its owner across the snowfield (third person, from in front of the owner). */
    private static int tamed(int t) {
        at(t += 2, () -> {
            cmd("gamemode creative");
            cmd("tp @s 12.5 -60 4.5 180 10");
        });
        at(t += 30, () -> server(level -> {
            ServerPlayer p = level.players().isEmpty() ? null : level.players().get(0);
            FrostMaulerEntity m = WWEntities.FROST_MAULER.create(level);
            if (p == null || m == null) {
                return;
            }
            m.moveTo(12.5, -60, 16.5, 180f, 0f);
            m.setPersistenceRequired();
            level.addFreshEntity(m);
            m.tame(p);
            pet = m;
        }));
        at(t += 5, () -> {
            Minecraft.getInstance().options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            Minecraft.getInstance().options.hideGui = true;
        });
        // the owner walks slowly north; the Mauler follows
        for (int i = 0; i < 70; i++) {
            double z = 4.5 - i * 0.32;
            at(t += 2, () -> cmd(String.format(Locale.ROOT, "tp @s 12.5 -60 %.2f 180 12", z)));
            if (i >= 10 && i % 5 == 0) {
                at(t + 1, () -> shot("tamed_" + ticks));
            }
        }
        at(t += 2, () -> Minecraft.getInstance().options.setCameraType(CameraType.FIRST_PERSON));
        return t;
    }

    /** Puts the (spectator) camera at `cam`, looking at `target`. */
    private static void look(Vec3 cam, Vec3 target) {
        Vec3 d = target.subtract(cam);
        float yaw = (float) Math.toDegrees(Math.atan2(-d.x, d.z));
        float pitch = (float) Math.toDegrees(-Math.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)));
        cmd(String.format(Locale.ROOT, "tp @s %.2f %.2f %.2f %.1f %.1f", cam.x, cam.y - 1.62, cam.z, yaw, pitch));
    }

    private static void at(int tick, Runnable r) {
        AT.add(tick);
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void server(Consumer<ServerLevel> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv.overworld()));
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_mauler_v2_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("maulershots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_maulershots", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_maulershots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(11L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        while (step < PLAN.size() && ticks >= AT.get(step)) {
            PLAN.get(step++).run();
        }
    }
}
