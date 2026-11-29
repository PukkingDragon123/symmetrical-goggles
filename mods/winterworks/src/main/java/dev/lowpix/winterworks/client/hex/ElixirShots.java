package dev.lowpix.winterworks.client.hex;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.decoration.ItemFrame;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only screenshots of the elixirs (client.hex.ElixirFlaskRenderer): with -Dwinterworks.elixirshots=true (e.g. in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world with a nether-brick wall, puts
 * the elixirs in the hotbar (their 32 x 32 icons), holds the Soul Elixir in first person, drinks it (in slow motion, so
 * the tipped flask is caught), shows it in third person, then all four in item frames and on the ground. It saves
 * screenshots/elixirs_v3_*.png and quits.
 */
final class ElixirShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.elixirshots");
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static int lastAt, ticks, frames, step, ticksAtStep, framesAtStep;
    private static boolean created;
    private static final Item[] ELIXIRS = {WWItems.SOUL_ELIXIR, WWItems.ELIXIR_OF_GREED, WWItems.CURSED_ELIXIR, WWItems.ELIXIR_BOTTLE};

    private ElixirShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(ElixirShots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(5);
            mc.options.simulationDistance().set(5);
            mc.options.bobView().set(false);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule sendCommandFeedback false", "time set 6000", "weather clear",
                    "fill -8 -61 -4 8 -61 16 minecraft:polished_blackstone_bricks",
                    "fill -8 -60 14 8 -56 14 minecraft:nether_bricks", "fill -8 -55 14 8 -55 14 minecraft:nether_brick_slab",
                    "setblock -6 -60 13 minecraft:soul_lantern", "setblock 6 -60 13 minecraft:soul_lantern",
                    "tp @s 0.5 -60 0.5 0 10"}) {
                cmd(c);
            }
        });
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            for (int i = 0; i < ELIXIRS.length; i++) {
                p.getInventory().setItem(i, new ItemStack(ELIXIRS[i], i == 3 ? 5 : 12 - 4 * i));
            }
            p.getInventory().setItem(5, new ItemStack(WWItems.ELIXIR_JAR));
        }));
        at(t += 5, () -> select(0));
        at(t += 30, () -> shot("hotbar_and_first_person"));
        // the drink, a quarter speed: the flask tips up to the mouth, then drains
        at(t += 2, () -> cmd("tick rate 5"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 5, () -> shot("drinking"));
        at(t += 1, () -> Minecraft.getInstance().options.keyUse.setDown(false));
        at(t += 2, () -> cmd("tick rate 20"));
        // third person from the front, zoomed in, the right hand toward us
        at(t += 10, () -> {
            camera(CameraType.THIRD_PERSON_FRONT);
            Minecraft.getInstance().options.fov().set(40);
            look(-160f, 16f, -48f);
        });
        at(t += 25, () -> shot("third_person"));
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.fov().set(70);
            Minecraft.getInstance().options.hideGui = true;
            server((level, p) -> {
                for (int i = 0; i < ELIXIRS.length; i++) {
                    ItemFrame frame = new ItemFrame(level, new BlockPos(-3 + 2 * i, -58, 13), Direction.NORTH);
                    frame.setItem(new ItemStack(ELIXIRS[i]));
                    level.addFreshEntity(frame);
                    ItemEntity drop = new ItemEntity(level, -2.2 + 1.5 * i, -59.9, 6.5, new ItemStack(ELIXIRS[i]));
                    drop.setPickUpDelay(32767);
                    drop.setDeltaMovement(0, 0, 0);
                    level.addFreshEntity(drop);
                }
                p.teleportTo(level, 0.5, -60, 2.0, 0f, 14f);
            });
        });
        at(t += 40, () -> shot("frames_and_ground"));
        at(t += 2, () -> cmd("tp @s 0.5 -59.2 4.6 0 42"));
        at(t += 20, () -> shot("ground_close"));
        at(t += 2, () -> cmd("tp @s 0.5 -58.4 11.2 0 0"));
        at(t += 20, () -> shot("frames_close"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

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

    /** Turns the camera (and head) to yaw / pitch, the body `body` degrees off. */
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
        Screenshot.grab(mc.gameDirectory, "elixirs_v3_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("elixirshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            try {
                mc.getWindow().setWindowed(1280, 720);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("elixirshots: can't resize the window", e);
            }
            LevelSettings settings = new LevelSettings("winterworks_elixirshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_elixirshots_" + System.currentTimeMillis(), settings,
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
        if (ticks - ticksAtStep >= AT.get(step) && frames - framesAtStep >= 3) {
            PLAN.get(step++).run();
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
    }
}
