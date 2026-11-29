package dev.lowpix.winterworks.client.endgear;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ServerboundSetCarriedItemPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the round 3 fixes (docs/ROUND_2.md section 8): with -Dwinterworks.round3shots=true (e.g. in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world and saves
 * screenshots/round3_fix_*.png, then quits: the weapons' hotbar icons; the high-resolution Obsidian Shield held, blocking
 * (and vanilla's shield blocking, for size), slamming with its shockwave and from the front; then out in the End the
 * Obolisk disguised as a rock, awake, rearing to slam and rising (only these with -Dwinterworks.round3shots.only=obolisk).
 * Each step waits its ticks and a few rendered frames, and a camera move waits until the player is there, so a slow
 * software-GL client keeps up.
 */
final class Round3Shots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.round3shots");
    /** "obolisk": only the Obolisk shots (-Dwinterworks.round3shots.only=obolisk). */
    private static final String ONLY = System.getProperty("winterworks.round3shots.only", "");
    private static final int X = 300, Y = 80, Z = 300;
    private static final int SHIELD_SLOT = 3;
    private static final List<Runnable> PLAN = new ArrayList<>();
    private static final List<Integer> AT = new ArrayList<>();
    private static final List<Integer> CAST = new ArrayList<>();
    private static int lastAt, ticks, frames, step, ticksAtStep, framesAtStep, waitStart = -1;
    private static boolean created;
    private static Vec3 viewTarget;

    private Round3Shots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(Round3Shots::tick);
        WorldRenderEvents.LAST.register(ctx -> frames++);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.renderDistance().set(6);
            mc.options.simulationDistance().set(5);
            mc.options.bobView().set(false);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule sendCommandFeedback false", "gamerule mobGriefing false", "time set 5000", "weather clear",
                    "fill -10 -61 -4 10 -61 16 minecraft:coarse_dirt", "fill -3 -61 -4 3 -61 16 minecraft:packed_mud",
                    "fill -10 -60 14 10 -57 14 minecraft:stone_bricks", "fill -10 -56 14 10 -56 14 minecraft:stone_brick_slab",
                    "setblock -6 -60 10 minecraft:hay_block", "setblock 6 -60 10 minecraft:hay_block",
                    "setblock -6 -59 10 minecraft:target", "setblock 6 -59 10 minecraft:target",
                    "tp @s 0.5 -60 0.5 0 8"}) {
                cmd(c);
            }
        });
        if (!ONLY.equals("obolisk")) {
            t = shield(t);
        }
        // the Obolisks, out in the End: build a platform, fly there, set out a rock and a risen one
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            Minecraft.getInstance().options.hideGui = true;
            Minecraft.getInstance().options.gamma().set(1.0);   // "Bright": the End is dark
        });
        at(t += 5, () -> end(level -> {
            arena(level);
            fly();
        }));
        at(t += 10, () -> look(X + 0.5, Y + 4, Z - 12, X, Y + 2, Z));
        at(t += 30, () -> end(Round3Shots::cast));
        at(t += 40, () -> look(X - 0.6, Y + 3.6, Z - 4.4, X - 3.5, Y + 0.9, Z + 0.5));
        at(t += 10, () -> shot("obolisk_disguised"));
        at(t += 2, () -> look(X + 2.9, Y + 1.5, Z - 3.4, X + 3.5, Y + 2.5, Z + 0.5));
        at(t += 10, () -> shot("obolisk_awake"));
        at(t += 2, () -> look(X + 0.5, Y + 2.8, Z - 8.5, X + 0.5, Y + 2.0, Z + 0.5));
        at(t += 10, () -> shot("obolisks"));
        at(t += 2, () -> look(X + 6.3, Y + 1.6, Z - 2.6, X + 3.5, Y + 2.4, Z + 0.5));
        at(t += 5, () -> end(level -> obolisks(level).forEach(o -> {
            if (!o.isDisguised()) {
                o.startSlam();
            }
        })));
        at(t += 9, () -> shot("obolisk_slam_rear"));
        at(t += 5, () -> shot("obolisk_slam"));
        at(t += 2, () -> look(X - 1.4, Y + 1.8, Z - 3.6, X - 3.5, Y + 2.2, Z + 0.5));
        at(t += 5, () -> end(level -> obolisks(level).forEach(o -> {
            if (o.isDisguised()) {
                o.wake(null);
            }
        })));
        at(t += 34, () -> shot("obolisk_rise"));
        at(t += 5, () -> Minecraft.getInstance().stop());
    }

    /** The hotbar icons and the Obsidian Shield in first and third person; returns the plan's tick after them. */
    private static int shield(int t) {
        at(t += 10, () -> server((level, p) -> {
            p.getInventory().clearContent();
            ItemStack[] bar = {new ItemStack(WWItems.FANG_DAGGER), new ItemStack(WWItems.WITHERED_JAVELIN), new ItemStack(EndItems.MONOLITH_WAND),
                    new ItemStack(EndItems.OBSIDIAN_SHIELD), new ItemStack(WWItems.SNOWBALL_LAUNCHER), new ItemStack(OceanItems.LIONFISH_DART, 16),
                    new ItemStack(Items.SHIELD), new ItemStack(Items.TRIDENT), new ItemStack(Items.BLAZE_ROD)};
            for (int i = 0; i < bar.length; i++) {
                p.getInventory().setItem(i, bar[i]);
            }
            ArmorStand dummy = EntityType.ARMOR_STAND.create(level);
            dummy.moveTo(-2.5, -60, 8.5, 160f, 0f);
            dummy.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.CARVED_PUMPKIN));
            level.addFreshEntity(dummy);
        }));
        at(t += 5, () -> select(SHIELD_SLOT));
        at(t += 30, () -> shot("hotbar_icons"));
        at(t += 2, () -> {
            camera(CameraType.FIRST_PERSON);
            look(0f, 8f);
        });
        // the Obsidian Shield: held, blocking, vanilla's shield blocking (the same size on screen), the slam
        at(t += 20, () -> shot("shield_first_person"));
        at(t += 2, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 12, () -> shot("shield_blocking"));
        at(t += 1, Round3Shots::release);
        at(t += 2, () -> select(6));
        at(t += 10, () -> Minecraft.getInstance().options.keyUse.setDown(true));
        at(t += 12, () -> shot("shield_blocking_vanilla"));
        at(t += 1, Round3Shots::release);
        at(t += 2, () -> select(SHIELD_SLOT));
        at(t += 10, () -> cmd("tick rate 5"));
        at(t += 2, () -> Minecraft.getInstance().options.keyShift.setDown(true));   // sneak + use: the shockwave and its slam
        at(t += 2, () -> KeyMapping.click(Minecraft.getInstance().options.keyUse.getDefaultKey()));
        at(t += 2, () -> shot("shield_slam"));
        at(t += 2, () -> {
            Minecraft.getInstance().options.keyShift.setDown(false);
            cmd("tick rate 20");
        });
        at(t += 30, () -> {
            camera(CameraType.THIRD_PERSON_FRONT);
            Minecraft.getInstance().options.fov().set(40);
            look(-160f, 16f, -48f);
            Minecraft.getInstance().options.keyUse.setDown(true);
        });
        at(t += 25, () -> shot("shield_third_person"));
        at(t += 2, () -> {
            release();
            Minecraft.getInstance().options.fov().set(70);
        });
        return t;
    }

    // -------------------------------------------------------------------------------------------- the End set

    /** A 21 x 17 platform of End stone with a few obsidian and crying-obsidian blocks, out over the void. */
    private static void arena(ServerLevel level) {
        for (int dx = -10; dx <= 10; dx++) {
            for (int dz = -13; dz <= 6; dz++) {
                for (int y = Y; y <= Y + 7; y++) {
                    level.setBlock(new BlockPos(X + dx, y, Z + dz), Blocks.AIR.defaultBlockState(), 2);
                }
                level.setBlock(new BlockPos(X + dx, Y - 1, Z + dz), Blocks.END_STONE.defaultBlockState(), 2);
                level.setBlock(new BlockPos(X + dx, Y, Z + dz), ((dx * 7 + dz * 3) & 15) == 0 ? Blocks.OBSIDIAN.defaultBlockState()
                        : Blocks.END_STONE.defaultBlockState(), 2);
            }
        }
        for (int[] p : new int[][]{{-8, 4}, {-7, 4}, {7, 3}, {8, 5}}) {
            level.setBlock(new BlockPos(X + p[0], Y + 1, Z + p[1]), Blocks.OBSIDIAN.defaultBlockState(), 2);
        }
        level.setBlock(new BlockPos(X + 8, Y + 2, Z + 5), Blocks.CRYING_OBSIDIAN.defaultBlockState(), 2);
        level.setBlock(new BlockPos(X - 8, Y + 2, Z + 4), Blocks.CRYING_OBSIDIAN.defaultBlockState(), 2);
    }

    private static void cast(ServerLevel level) {
        for (Integer id : CAST) {
            Entity e = level.getEntity(id);
            if (e != null) {
                e.discard();
            }
        }
        CAST.clear();
        hold(Obolisk.spawnDisguised(level, new BlockPos(X - 4, Y + 1, Z)));
        hold(Obolisk.spawnAwake(level, new BlockPos(X + 3, Y + 1, Z), null));
    }

    private static void hold(Obolisk o) {
        if (o == null) {
            return;
        }
        o.setNoAi(true);
        o.setSilent(true);
        o.setYRot(180f);
        o.setYHeadRot(180f);
        o.yBodyRot = 180f;
        CAST.add(o.getId());
    }

    private static List<Obolisk> obolisks(ServerLevel level) {
        List<Obolisk> out = new ArrayList<>();
        for (Integer id : CAST) {
            if (level.getEntity(id) instanceof Obolisk o) {
                out.add(o);
            }
        }
        return out;
    }

    // -------------------------------------------------------------------------------------------- plumbing

    private static void at(int tick, Runnable r) {
        AT.add(tick - lastAt);
        lastAt = tick;
        PLAN.add(r);
    }

    private static void release() {
        Minecraft.getInstance().options.keyUse.setDown(false);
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

    /** In the End: puts the eye at (ex, ey, ez) looking at (tx, ty, tz); the plan waits until the player is there. */
    private static void look(double ex, double ey, double ez, double tx, double ty, double tz) {
        double dx = tx - ex, dy = ty - ey, dz = tz - ez;
        float yaw = (float) (-Math.atan2(dx, dz) * Mth.RAD_TO_DEG);
        float pitch = (float) (-Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        viewTarget = new Vec3(ex, ey - 1.62, ez);
        cmd(String.format(Locale.ROOT, "execute in minecraft:the_end run tp @s %.2f %.2f %.2f %.1f %.1f", ex, ey - 1.62, ez, yaw, pitch));
    }

    private static void select(int slot) {
        LocalPlayer p = Minecraft.getInstance().player;
        p.getInventory().selected = slot;
        p.connection.send(new ServerboundSetCarriedItemPacket(slot));
    }

    private static void fly() {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.getPlayerList().getPlayers().forEach(p -> {
                p.getAbilities().flying = true;
                p.onUpdateAbilities();
            });
        }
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

    private static void end(Consumer<ServerLevel> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv.getLevel(Level.END)));
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "round3_fix_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("round3shots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            try {
                mc.getWindow().setWindowed(1280, 720);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("round3shots: can't resize the window", e);
            }
            LevelSettings settings = new LevelSettings("winterworks_round3shots", GameType.CREATIVE, false, Difficulty.EASY,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_round3shots_" + System.currentTimeMillis(), settings,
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
        if (viewTarget != null) {   // a camera move: wait until the player is there, then the next step's ticks and frames
            boolean there = mc.player.level().dimension() == Level.END && mc.player.position().distanceTo(viewTarget) < 0.3;
            if (waitStart < 0) {
                waitStart = ticks;
            }
            if (!there && ticks - waitStart < 600) {
                return;
            }
            viewTarget = null;
            waitStart = -1;
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
        if (ticks - ticksAtStep >= AT.get(step) && frames - framesAtStep >= 3) {
            PLAN.get(step++).run();
            framesAtStep = frames;
            ticksAtStep = ticks;
        }
    }
}
