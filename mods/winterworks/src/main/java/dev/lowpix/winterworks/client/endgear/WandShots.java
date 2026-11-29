package dev.lowpix.winterworks.client.endgear;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import dev.lowpix.winterworks.registry.EndItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Husk;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only screenshots of the Monolith Wand, v3 (docs/END_UPDATE.md section 17): with -Dwinterworks.wandshots=true (e.g.
 * in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world at dusk, lays a little
 * arena of end stone and obsidian with husks standing at the far end, and takes the wand: idle in first and third
 * person, the charge (several frames, in slow motion), the charge from the front, the release and the targeting ring,
 * the meteorite falling, the impact and the crater, then a petrifying shot. It saves screenshots/wand_v3_*.png and quits.
 * -Dwinterworks.wandshots.only=idle,charge,... picks parts of the plan. Each step waits its ticks and a few rendered
 * frames, so a slow software-GL client keeps up.
 */
final class WandShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.wandshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static int lastAt, ticks, frames, step, ticksAtStep, framesAtStep;
    private static boolean created;

    private WandShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(WandShots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        Minecraft mc = Minecraft.getInstance();
        int t = 40;
        at(t, () -> {
            mc.options.renderDistance().set(6);
            mc.options.simulationDistance().set(5);
            mc.options.bobView().set(false);
            mc.options.fov().set(75);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule sendCommandFeedback false", "gamerule mobGriefing true", "time set 13200", "weather clear", "difficulty easy",
                    // the arena: end stone with an obsidian path, purpur pillars, an obsidian back wall with crying obsidian
                    "fill -12 -61 -4 12 -61 34 minecraft:end_stone", "fill -2 -61 -4 2 -61 34 minecraft:polished_blackstone",
                    "fill -1 -61 -4 1 -61 34 minecraft:obsidian",
                    "fill -12 -60 34 12 -55 34 minecraft:obsidian", "fill -6 -58 34 6 -58 34 minecraft:crying_obsidian",
                    "fill -9 -60 8 -9 -56 8 minecraft:purpur_pillar", "fill 9 -60 8 9 -56 8 minecraft:purpur_pillar",
                    "fill -9 -60 24 -9 -56 24 minecraft:purpur_pillar", "fill 9 -60 24 9 -56 24 minecraft:purpur_pillar",
                    "setblock -9 -55 8 minecraft:end_rod", "setblock 9 -55 8 minecraft:end_rod",
                    "setblock -9 -55 24 minecraft:end_rod", "setblock 9 -55 24 minecraft:end_rod",
                    "tp @s 0.5 -60 0.5 0 6"}) {
                cmd(c);
            }
        });
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            p.getInventory().setItem(0, new ItemStack(EndItems.MONOLITH_WAND));
            for (double[] at : new double[][]{{-1.5, 19.5}, {2.5, 20.5}, {0.5, 22.5}}) {
                Husk h = EntityType.HUSK.create(level);
                h.moveTo(at[0], -60, at[1], 180f, 0f);
                h.setNoAi(true);
                h.setYHeadRot(180f);
                h.setPersistenceRequired();
                level.addFreshEntity(h);
            }
        }));
        at(t += 5, () -> select(0));
        // idle in hand: first person, then third person from the front
        at(t += 40, () -> look(0f, 12f));
        at(t += 20, () -> shot("idle_first_person"));
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_FRONT);
            mc.options.fov().set(45);
            look(-160f, 14f, -40f);
        });
        at(t += 25, () -> shot("idle_third_person"));
        // the charge, in slow motion (the game at a quarter speed)
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            mc.options.fov().set(75);
            look(0f, 8f);
            cmd("tick rate 5");
        });
        at(t += 6, () -> {
            mc.options.keyShift.setDown(true);
            mc.options.keyUse.setDown(true);
        });
        at(t += 2, () -> mc.options.keyShift.setDown(false));
        for (int[] s : new int[][]{{10, 1}, {16, 2}, {16, 3}, {18, 4}, {8, 5}}) {   // charge ticks 10, 26, 42, 60, 68
            int d = s[0], n = s[1];
            at(t += d, () -> shot("charge_" + n));
        }
        // the full charge from the front (third person), then back
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_FRONT);
            mc.options.fov().set(50);
            look(-165f, 10f, -30f);
        });
        at(t += 10, () -> shot("charge_third_person"));
        at(t += 2, () -> {
            camera(CameraType.THIRD_PERSON_BACK);
            mc.options.fov().set(70);
            look(8f, -2f);
        });
        at(t += 10, () -> shot("charge_behind"));
        // the release: the ring of runes, the meteorite falling, the impact
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            mc.options.fov().set(85);
            look(0f, 4f);
        });
        at(t += 6, () -> mc.options.keyUse.setDown(false));
        at(t += 2, () -> shot("release"));
        at(t += 4, () -> shot("ring"));
        at(t += 7, () -> shot("meteor_1"));
        at(t += 5, () -> shot("meteor_2"));
        at(t += 4, () -> shot("meteor_3"));
        at(t += 3, () -> shot("impact_1"));
        at(t += 2, () -> shot("impact_2"));
        at(t += 3, () -> shot("impact_3"));
        at(t += 2, () -> cmd("tick rate 20"));
        at(t += 30, () -> shot("crater"));
        // the ring and the meteor seen from the side (third person, from behind and above)
        at(t += 2, () -> {
            server((level, p) -> p.getCooldowns().removeCooldown(EndItems.MONOLITH_WAND));
            camera(CameraType.THIRD_PERSON_BACK);
            mc.options.fov().set(80);
            look(-25f, 2f);
            cmd("tick rate 5");
        });
        at(t += 6, () -> {
            mc.options.keyShift.setDown(true);
            mc.options.keyUse.setDown(true);
        });
        at(t += 2, () -> mc.options.keyShift.setDown(false));
        at(t += 66, () -> mc.options.keyUse.setDown(false));
        at(t += 6, () -> shot("ring_side"));
        at(t += 12, () -> shot("meteor_side_1"));
        at(t += 6, () -> shot("meteor_side_2"));
        at(t += 6, () -> shot("impact_side"));
        at(t += 2, () -> cmd("tick rate 20"));
        // a petrifying shot: the serpents lunge, the eye flares
        at(t += 30, () -> {
            camera(CameraType.FIRST_PERSON);
            mc.options.fov().set(75);
            server((level, p) -> {
                p.getCooldowns().removeCooldown(EndItems.MONOLITH_WAND);
                Husk h = EntityType.HUSK.create(level);
                h.moveTo(4.5, -60, 10.5, 180f, 0f);
                h.setNoAi(true);
                level.addFreshEntity(h);
            });
            look(-21f, 9f);
            cmd("tick rate 5");
        });
        at(t += 8, () -> server((level, p) -> {
            var target = MonolithWandItem.target(p);
            if (target != null) {
                p.swing(InteractionHand.MAIN_HAND, true);
                MonolithWandItem.fire(level, p, InteractionHand.MAIN_HAND, target);
            }
        }));
        at(t += 2, () -> shot("petrify"));
        at(t += 2, () -> cmd("tick rate 20"));
        at(t += 10, () -> shot("hotbar"));
        at(t += 5, () -> mc.stop());
    }

    /** Schedules a step at tick `tick` of the plan. */
    private static void at(int tick, Runnable r) {
        AT.add(tick - lastAt);
        lastAt = tick;
        PLAN.add(r);
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void camera(CameraType type) {
        Minecraft.getInstance().options.setCameraType(type);
    }

    private static void look(float yaw, float pitch) {
        look(yaw, pitch, 0f);
    }

    private static void look(float yaw, float pitch, float body) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.setYRot(yaw);
        p.setXRot(pitch);
        p.setYHeadRot(yaw);
        p.yHeadRotO = yaw;
        p.setYBodyRot(yaw + body);
        p.yBodyRotO = yaw + body;
        p.yRotO = yaw;
        p.xRotO = pitch;
    }

    private static void select(int slot) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.getInventory().selected = slot;
        p.connection.send(new ServerboundSetCarriedItemPacket(slot));
    }

    private static void server(BiConsumer<ServerLevel, ServerPlayer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> {
                ServerPlayer p = srv.getPlayerList().getPlayers().get(0);
                job.accept(p.serverLevel(), p);
            });
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "wand_v3_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("wandshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            try {
                mc.getWindow().setWindowed(1280, 720);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("wandshots: can't resize the window", e);
            }
            LevelSettings settings = new LevelSettings("winterworks_wandshots", GameType.CREATIVE, false, Difficulty.EASY,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_wandshots_" + System.currentTimeMillis(), settings,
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
        if (step < PLAN.size() && ticks - ticksAtStep >= AT.get(step) && frames - framesAtStep >= 3) {
            PLAN.get(step++).run();
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
    }
}
