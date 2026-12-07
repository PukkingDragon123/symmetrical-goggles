package dev.lowpix.winterworks.client.nether;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.nether.WitheredCommander;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.soulbull.SoulBull;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.piglin.PiglinBrute;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the Withered Commander (v3: a vanilla skeleton model with a few extra cubes): with
 * -Dwinterworks.commandershots=true (in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a
 * flat world and saves screenshots/commander_v3_*.png at noon on a nether-brick floor: the Commander between a Piglin
 * Brute and a vanilla Wither Skeleton, from behind, riding a Soul Bull, a close-up of its face, and its lunge. Then it
 * quits.
 */
final class CommanderShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.commandershots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<String> PENDING = new ArrayList<>();
    private static final List<Integer> PENDING_FRAME = new ArrayList<>();
    /** The flat world's surface: stand at y = -60. */
    private static final double Y = -60;
    private static boolean created, stopWhenDone;
    private static int ticks, step;
    private static volatile int frames, settleUntil;
    private static WitheredCommander attacker;
    private static Mob target;

    private CommanderShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(CommanderShots::tick);
        ServerTickEvents.END_SERVER_TICK.register(CommanderShots::serverTick);
        WorldRenderEvents.END.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(5);
            mc.options.hideGui = true;
            mc.getWindow().setWindowed(1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "time set 6000", "difficulty normal", "gamemode spectator"}) {
                cmd(c);
            }
        });
        at(t += 20, () -> server(CommanderShots::stage));
        // 1. between a Piglin Brute and a vanilla Wither Skeleton (all facing the camera), then from behind
        at(t += 40, () -> server(srv -> look(srv, new Vec3(0.5, Y + 2.0, 5.6), new Vec3(0.5, Y + 1.5, 0.5))));
        at(t += 40, () -> shot("beside_wither_skeleton_and_brute"));
        at(t += 2, () -> server(srv -> look(srv, new Vec3(1.2, Y + 2.3, -4.0), new Vec3(0.5, Y + 1.6, 0.5))));
        at(t += 40, () -> shot("back"));
        // 2. riding its Soul Bull, three-quarters from the front
        at(t += 2, () -> server(srv -> look(srv, new Vec3(-13.4, Y + 3.0, 5.2), new Vec3(-10.5, Y + 2.3, 0.5))));
        at(t += 40, () -> shot("riding_soul_bull"));
        // 3. a close-up of the face
        at(t += 2, () -> server(srv -> look(srv, new Vec3(0.8, Y + 2.5, 2.3), new Vec3(0.5, Y + 2.25, 0.5))));
        at(t += 40, () -> shot("face"));
        // 4. attacking: the arms-up pose, then the lunge at its thrust, from the side
        at(t += 2, () -> server(srv -> look(srv, new Vec3(15.0, Y + 2.0, 2.2), new Vec3(10.5, Y + 1.6, 2.2))));
        at(t += 40, () -> server(CommanderShots::lunge));
        at(t += 9, () -> shot("attacking"));
        at(t += 10, () -> stopWhenDone = true);
    }

    private static void stage(MinecraftServer srv) {
        ServerLevel level = srv.overworld();
        for (int x = -18; x <= 16; x++) {
            for (int z = -6; z <= 10; z++) {
                level.setBlockAndUpdate(new BlockPos(x, (int) Y - 1, z), Blocks.NETHER_BRICKS.defaultBlockState());
            }
        }
        WitheredCommander c = WWEntities.WITHERED_COMMANDER.create(level);
        place(level, c, 0.5, 0.5);
        Mob w = EntityType.WITHER_SKELETON.create(level);
        w.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.STONE_SWORD));
        place(level, w, 2.9, 0.5);
        PiglinBrute brute = EntityType.PIGLIN_BRUTE.create(level);
        brute.setImmuneToZombification(true);
        brute.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.GOLDEN_AXE));
        place(level, brute, -1.9, 0.5);
        // the attacker and its mark (a wither skeleton: its spear spares those)
        WitheredCommander a = WWEntities.WITHERED_COMMANDER.create(level);
        place(level, a, 10.5, 0.5);
        a.setAggressive(true);
        attacker = a;
        Mob mark = EntityType.WITHER_SKELETON.create(level);
        place(level, mark, 10.5, 4.6);
        mark.setYRot(180f);
        mark.setYHeadRot(180f);
        mark.setYBodyRot(180f);
        target = mark;
        SoulBull bull = SoulBull.createPenBull(level, -10.5, Y, 0.5, 0f, false);
        bull.setNoAi(true);
        level.addFreshEntity(bull);
        WitheredCommander rider = WWEntities.WITHERED_COMMANDER.create(level);
        place(level, rider, -10.5, 0.5);
        rider.startRiding(bull, true);
        Winterworks.LOG.info("commandershots: staged; rider at {} on {}", rider.position(), bull.position());
    }

    private static void lunge(MinecraftServer srv) {
        if (attacker != null && target != null) {
            attacker.startLunge(target);
        }
    }

    private static void place(ServerLevel level, Mob m, double x, double z) {
        m.moveTo(x, Y, z, 0f, 0f);
        m.setYRot(0f);
        m.setYHeadRot(0f);
        m.setYBodyRot(0f);
        if (m instanceof WitheredCommander) {
            m.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(WWItems.WITHERED_JAVELIN));
        }
        m.setNoAi(true);
        m.setPersistenceRequired();
        level.addFreshEntity(m);
    }

    private static void look(MinecraftServer srv, Vec3 from, Vec3 at) {
        Vec3 d = at.subtract(from);
        float yaw = (float) (Mth.atan2(d.z, d.x) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)) * Mth.RAD_TO_DEG);
        settleUntil = frames + 3;
        srv.getPlayerList().getPlayers().get(0).teleportTo(srv.overworld(), from.x, from.y - 1.62, from.z, yaw, pitch);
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
            Screenshot.grab(mc.gameDirectory, "commander_v3_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
            Winterworks.LOG.info("commandershots: {}", name);
        }
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_commandershots", GameType.CREATIVE, false, Difficulty.NORMAL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_commandershots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(20261129L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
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
