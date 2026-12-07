package dev.lowpix.winterworks.client.eagle;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.eagle.EagleEntity;
import dev.lowpix.winterworks.eagle.EagleNestBlock;
import dev.lowpix.winterworks.eagle.Eagles;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.function.BiFunction;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the eagles (docs/feathers/EAGLES.md): with -Dwinterworks.eagleshots=all (e.g. in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world, saves
 * screenshots/winterworks_eagle_*.png and quits: a wild eagle soaring, one stooping on a rabbit, a tame one perched on
 * the Falconer's Glove (third person, then first person with the eagle items in the hotbar), a mother sitting on her
 * eggs in a treetop nest, a cliff nest's eggs, and chicks crying in their nest. A comma list instead of all
 * (soar,stoop,perch,nest,eggs,chick) runs only those scenes. Flying eagles are followed by a camera that moves with
 * them (a client-side armour stand set as the camera entity).
 */
final class EagleShots {
    private static final String MODE = System.getProperty("winterworks.eagleshots", "");
    private static final Set<String> SCENES = Set.copyOf(Arrays.asList(MODE.split(",")));
    private static final List<Step> PLAN = new ArrayList<>();
    private static final int Y = -60;   // standing height in the flat world
    private static boolean created;
    private static int ticks, step, waitStart = -1, stoopTicks;
    private static volatile int soarId = -1, stoopId = -1, perchId = -1, chickId = -1;
    /** While set, the camera follows entity `trackId`: (entity, its motion) -> camera offset from it. */
    private static volatile int trackId = -1;
    private static BiFunction<Entity, Vec3, Vec3> trackOffset;
    private static ArmorStand camera;
    /** The player's body yaw while held (playerView), else null. */
    private static Float bodyHold;

    private record Step(int tick, Runnable job, BooleanSupplier until, int timeout) {}

    private EagleShots() {}

    private static boolean on(String scene) {
        return SCENES.contains("all") || SCENES.contains(scene);
    }

    static void init() {
        if (MODE.isEmpty()) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(EagleShots::tick);
        int t = 40;
        at(t, () -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "time set 5000", "weather clear", "difficulty peaceful", "gamemode creative"}) {
                cmd(c);
            }
            Minecraft.getInstance().options.renderDistance().set(8);
            Minecraft.getInstance().options.hideGui = true;
        });
        t += 10;
        if (on("soar")) {
            t = soar(t);
        }
        if (on("stoop")) {
            t = stoop(t);
        }
        if (on("nest")) {
            t = nest(t);
        }
        if (on("eggs")) {
            t = eggs(t);
        }
        if (on("chick")) {
            t = chick(t);
        }
        if (on("perch")) {
            t = perch(t);
        }
        at(t + 10, () -> Minecraft.getInstance().stop());
    }

    // --------------------------------------------------------------------------------------- scenes

    /** A wild eagle takes off and circles over its home; the camera flies beside it, a little below. */
    private static int soar(int t) {
        int x0 = -80, z0 = 0;
        at(t, () -> server(level -> {
            clear(level, x0 - 20, z0 - 20, x0 + 20, z0 + 20);
            EagleEntity e = Eagles.EAGLE.create(level);
            e.moveTo(x0 + 0.5, Y, z0 + 0.5, 0f, 0f);
            e.finalizeSpawn(level, level.getCurrentDifficultyAt(e.blockPosition()), MobSpawnType.SPAWN_EGG, null);
            level.addFreshEntity(e);
            soarId = e.getId();
        }));
        at(t += 3, () -> tp(x0 - 6.5, Y, z0 + 24.5));
        at(t += 2, () -> track(soarId, (e, v) -> {
            Vec3 f = Vec3.directionFromRotation(0f, e.getYRot()), right = new Vec3(-f.z, 0, f.x);
            return right.scale(5.5).add(f.scale(2.0)).add(0, -2.2, 0);
        }));
        at(t += 140, () -> shot("soar"));
        at(t += 37, () -> shot("soar_2"));
        at(t += 1, () -> trackId = -1);
        return t + 5;
    }

    /** A wild eagle stoops on a rabbit (it never moves: no AI); the camera keeps beside the dive. */
    private static int stoop(int t) {
        int x0 = -40, z0 = 0;
        at(t, () -> server(level -> {
            clear(level, x0 - 20, z0 - 12, x0 + 20, z0 + 12);
            Rabbit rabbit = EntityType.RABBIT.create(level);
            rabbit.moveTo(x0 + 0.5, Y, z0 + 0.5, 90f, 0f);
            rabbit.setNoAi(true);
            level.addFreshEntity(rabbit);
            EagleEntity e = Eagles.EAGLE.create(level);
            e.moveTo(x0 + 14.5, Y + 9, z0 + 0.5, 90f, 0f);
            e.finalizeSpawn(level, level.getCurrentDifficultyAt(e.blockPosition()), MobSpawnType.SPAWN_EGG, null);
            level.addFreshEntity(e);
            e.startHunt(rabbit);
            stoopId = e.getId();
        }));
        at(t += 3, () -> tp(x0 - 6.5, Y, z0 + 20.5));
        at(t += 2, () -> track(stoopId, (e, v) -> {
            Vec3 h = new Vec3(v.x, 0, v.z);
            h = h.lengthSqr() < 1e-4 ? new Vec3(-1, 0, 0) : h.normalize();
            return new Vec3(-h.z, 0, h.x).scale(4.2).add(h.scale(0.8)).add(0, 0.6, 0);
        }));
        t += 2;
        when(t, () -> stoopTicks >= 4, 400, () -> shot("stoop"));
        at(t += 1, () -> trackId = -1);
        return t + 5;
    }

    /** A mother sits on her eggs in a nest on a treetop. */
    private static int nest(int t) {
        int x0 = 40, z0 = 0;
        BlockPos nest = new BlockPos(x0, Y + 6, z0);
        at(t, () -> server(level -> {
            clear(level, x0 - 8, z0 - 8, x0 + 8, z0 + 8);
            tree(level, x0, z0, 5);
            EagleEntity mother = placeNest(level, nest, 3, 0, true);
            mother.setYRot(200f);
            mother.yBodyRot = 200f;
            mother.setYHeadRot(200f);
        }));
        at(t += 3, () -> tp(x0 - 10.5, Y, z0 + 10.5));
        at(t += 2, () -> cam(x0 + 2.4, Y + 7.6, z0 + 2.6, x0 + 0.5, Y + 6.35, z0 + 0.5));
        at(t += 50, () -> shot("nest"));
        return t + 5;
    }

    /** Eggs in a cliff-top nest, cracked a stage, and two more laid on the rock beside it. */
    private static int eggs(int t) {
        int x0 = 40, z0 = 20;
        BlockPos nest = new BlockPos(x0, Y + 4, z0);
        at(t, () -> server(level -> {
            clear(level, x0 - 6, z0 - 6, x0 + 6, z0 + 6);
            for (BlockPos p : BlockPos.betweenClosed(x0 - 1, Y, z0 - 1, x0 + 1, Y + 3, z0 + 1)) {
                level.setBlock(p, (p.getY() == Y + 3 ? Blocks.STONE : Blocks.ANDESITE).defaultBlockState(), Block.UPDATE_CLIENTS);
            }
            placeNest(level, nest, 3, 1, false);
            level.setBlock(nest.offset(1, 0, -1), Eagles.EAGLE_EGG_BLOCK.defaultBlockState().setValue(
                    net.minecraft.world.level.block.state.properties.BlockStateProperties.EGGS, 2), Block.UPDATE_CLIENTS);
        }));
        at(t += 3, () -> tp(x0 - 8.5, Y, z0 + 10.5));
        at(t += 2, () -> cam(x0 + 0.5 - 1.1, Y + 6.1, z0 + 0.5 + 1.9, x0 + 0.6, Y + 4.1, z0 + 0.2));
        at(t += 40, () -> shot("eggs"));
        return t + 5;
    }

    /** Hungry chicks cry in their nest on the ground, the mother beside them. */
    private static int chick(int t) {
        int x0 = 70, z0 = 0;
        BlockPos nest = new BlockPos(x0, Y, z0);
        at(t, () -> server(level -> {
            clear(level, x0 - 8, z0 - 8, x0 + 8, z0 + 8);
            ServerPlayer p = player(level);
            level.setBlock(nest, Eagles.EAGLE_NEST.defaultBlockState(), Block.UPDATE_ALL);
            for (int i = 0; i < 2; i++) {
                EagleEntity c = Eagles.EAGLE.create(level);
                Vec3 at = EagleEntity.seat(nest).add(i == 0 ? -0.16 : 0.18, 0, i == 0 ? 0.1 : -0.12);
                c.moveTo(at.x, at.y, at.z, i == 0 ? 150f : 205f, 0f);
                c.hatchIn(nest, p.getUUID());   // raised by the player: they don't cry at them, only from hunger
                c.setHunger(EagleEntity.HUNGRY_AFTER + 200);
                level.addFreshEntity(c);
                if (i == 0) {
                    chickId = c.getId();
                }
            }
            EagleEntity mother = Eagles.EAGLE.create(level);
            mother.moveTo(x0 - 0.6, Y, z0 - 0.9, -30f, 0f);
            mother.setYHeadRot(-30f);
            mother.yBodyRot = -30f;
            mother.setNoAi(true);
            level.addFreshEntity(mother);
        }));
        at(t += 3, () -> tp(x0 - 12.5, Y, z0 + 12.5));
        at(t += 2, () -> cam(x0 + 1.75, Y + 1.25, z0 + 2.15, x0 + 0.4, Y + 0.45, z0 + 0.4));
        t += 30;
        when(t, () -> crying(chickId), 200, () -> shot("chick"));
        return t + 5;
    }

    /** A tame eagle flies to its owner's glove and perches; then the owner's own view, the eagle items in the hotbar. */
    private static int perch(int t) {
        int x0 = 0, z0 = 0;
        at(t, () -> server(level -> {
            clear(level, x0 - 12, z0 - 12, x0 + 12, z0 + 12);
            ServerPlayer p = player(level);
            p.getInventory().clearContent();
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Eagles.FALCONERS_GLOVE));
            ItemStack[] bar = {new ItemStack(Eagles.EAGLE_FEATHER, 12), new ItemStack(Eagles.EAGLE_EGG, 3),
                    new ItemStack(Eagles.EAGLE_NEST_ITEM), new ItemStack(Items.RABBIT, 8), new ItemStack(Items.CHICKEN, 5),
                    new ItemStack(Items.BRUSH), new ItemStack(Eagles.EAGLE_SPAWN_EGG)};
            for (int i = 0; i < bar.length; i++) {
                p.getInventory().setItem(i + 1, bar[i]);
            }
            p.getInventory().selected = 0;
            EagleEntity e = Eagles.EAGLE.create(level);
            e.moveTo(x0 + 4.5, Y, z0 + 5.5, 0f, 0f);
            e.finalizeSpawn(level, level.getCurrentDifficultyAt(e.blockPosition()), MobSpawnType.SPAWN_EGG, null);
            e.tame(p);
            level.addFreshEntity(e);
            perchId = e.getId();
        }));
        at(t += 2, () -> cmd(String.format(java.util.Locale.ROOT, "tp @s %.2f %d %.2f 0 0", x0 + 0.5, Y, z0 + 0.5)));
        t += 4;
        when(t, () -> perched(perchId, HumanoidArm.RIGHT), 400, () -> {});
        // the local player is only drawn when it is the camera: its own third-person views, the body held facing +Z
        // while the head (and so the camera) turns, to see the glove arm side-on
        at(t += 30, () -> playerView(CameraType.THIRD_PERSON_FRONT, 76f, 8f, 0f));
        at(t += 15, () -> shot("perch"));
        at(t += 2, () -> playerView(CameraType.THIRD_PERSON_BACK, -48f, 16f, 0f));
        at(t += 15, () -> shot("perch_back"));
        // checks, not for the docs: sneaking, walking, and the glove in the off hand (the left arm), in both views
        at(t += 2, () -> {
            playerView(CameraType.THIRD_PERSON_FRONT, 80f, 6f, 0f);
            Minecraft.getInstance().options.keyShift.setDown(true);
        });
        at(t += 15, () -> shot("check_sneak"));
        at(t += 1, () -> {
            Minecraft.getInstance().options.keyShift.setDown(false);
            playerView(CameraType.THIRD_PERSON_BACK, -40f, 14f, null);
            Minecraft.getInstance().options.keyUp.setDown(true);
        });
        at(t += 12, () -> shot("check_walk"));
        at(t += 1, () -> {
            Minecraft.getInstance().options.keyUp.setDown(false);
            server(level -> {
                ServerPlayer p = player(level);
                p.setItemInHand(InteractionHand.OFF_HAND, p.getMainHandItem().copy());
                p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            });
        });
        when(t += 2, () -> perched(perchId, HumanoidArm.LEFT), 100, () -> playerView(CameraType.THIRD_PERSON_FRONT, -62f, 10f, 0f));
        at(t += 15, () -> shot("check_left"));
        at(t += 2, () -> {   // (the hands are only drawn with the GUI on)
            playerView(CameraType.FIRST_PERSON, -60f, 4f, null);
            Minecraft.getInstance().options.hideGui = false;
        });
        at(t += 15, () -> shot("check_first_person_left"));
        at(t += 1, () -> server(level -> {
            ServerPlayer p = player(level);
            p.setItemInHand(InteractionHand.MAIN_HAND, p.getOffhandItem().copy());
            p.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);
        }));
        when(t += 2, () -> perched(perchId, HumanoidArm.RIGHT), 100, () -> {   // first person, the hotbar showing
            playerView(CameraType.FIRST_PERSON, -60f, 4f, null);
            Minecraft.getInstance().options.hideGui = false;
        });
        at(t += 30, () -> shot("glove_first_person"));
        at(t += 2, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.options.hideGui = true;
        });
        return t + 5;
    }

    // --------------------------------------------------------------------------------------- helpers

    /** A nest at `pos` with `eggs` eggs at crack stage `hatch`; with `mother`, a wild mother sitting on them. */
    private static EagleEntity placeNest(ServerLevel level, BlockPos pos, int eggs, int hatch, boolean mother) {
        level.setBlock(pos, Eagles.EAGLE_NEST.defaultBlockState().setValue(EagleNestBlock.EGGS, eggs).setValue(EagleNestBlock.HATCH, hatch),
                Block.UPDATE_ALL);
        if (level.getBlockEntity(pos) instanceof EagleNestBlock.NestBlockEntity be) {
            be.setWild(true);
        }
        if (!mother) {
            return null;
        }
        EagleEntity m = Eagles.EAGLE.create(level);
        Vec3 seat = EagleEntity.seat(pos);
        m.moveTo(seat.x, seat.y, seat.z, 0f, 0f);
        m.finalizeSpawn(level, level.getCurrentDifficultyAt(pos), MobSpawnType.STRUCTURE, null);
        m.setNest(pos);
        m.startBrooding(100000);
        level.addFreshEntity(m);
        return m;
    }

    /** An oak: a trunk `h` high under a round crown (persistent leaves), the crown's top one above the trunk. */
    private static void tree(ServerLevel level, int x, int z, int h) {
        BlockState leaves = Blocks.OAK_LEAVES.defaultBlockState().setValue(LeavesBlock.PERSISTENT, true);
        for (int y = 0; y < h; y++) {
            level.setBlock(new BlockPos(x, Y + y, z), Blocks.OAK_LOG.defaultBlockState(), Block.UPDATE_CLIENTS);
        }
        for (int dy = -2; dy <= 0; dy++) {
            int r = dy == 0 ? 1 : 2;
            for (int dx = -r; dx <= r; dx++) {
                for (int dz = -r; dz <= r; dz++) {
                    if (r == 2 && Math.abs(dx) == 2 && Math.abs(dz) == 2) {
                        continue;
                    }
                    BlockPos p = new BlockPos(x + dx, Y + h + dy, z + dz);
                    if (level.getBlockState(p).isAir()) {
                        level.setBlock(p, leaves, Block.UPDATE_CLIENTS);
                    }
                }
            }
        }
    }

    /** Puts the camera (a client-side armour stand) at `from`, looking at `to`. */
    private static void cam(double x, double y, double z, double tx, double ty, double tz) {
        ArmorStand c = camera();
        double dx = tx - x, dy = ty - y, dz = tz - z;
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        c.moveTo(x, y - c.getEyeHeight(), z, yaw, pitch);
        c.setYHeadRot(yaw);
        c.yHeadRotO = yaw;
        c.yBodyRot = yaw;
        Minecraft.getInstance().setCameraEntity(c);
    }

    private static ArmorStand camera() {
        Minecraft mc = Minecraft.getInstance();
        if (camera == null || camera.level() != mc.level) {
            camera = new ArmorStand(EntityType.ARMOR_STAND, mc.level);
            camera.setInvisible(true);
        }
        return camera;
    }

    private static void track(int id, BiFunction<Entity, Vec3, Vec3> offset) {
        trackOffset = offset;
        trackId = id;
    }

    /**
     * The camera keeps its offset from the tracked entity, and its previous position the same offset from the
     * entity's previous one, so both are drawn moving together at any partial tick.
     */
    private static void follow(Minecraft mc) {
        if (trackId < 0 || mc.level == null || !(mc.level.getEntity(trackId) instanceof EagleEntity e)) {
            stoopTicks = 0;
            return;
        }
        stoopTicks = e.mode() == EagleEntity.STOOP ? stoopTicks + 1 : 0;
        Vec3 now = e.position(), before = new Vec3(e.xo, e.yo, e.zo);
        Vec3 off = trackOffset.apply(e, now.subtract(before));
        Vec3 look = now.add(0, e.getBbHeight() * 0.5, 0);
        cam(now.x + off.x, now.y + off.y, now.z + off.z, look.x, look.y, look.z);
        ArmorStand c = camera();
        c.xo = before.x + off.x;
        c.yo = before.y + off.y - c.getEyeHeight();
        c.zo = before.z + off.z;
    }

    /**
     * The local player as the camera, in `type` view, looking along `yaw` (degrees) and `pitch` down; its body held
     * facing `body` (degrees) from now on, or left free (null).
     */
    private static void playerView(CameraType type, float yaw, float pitch, Float body) {
        Minecraft mc = Minecraft.getInstance();
        mc.setCameraEntity(mc.player);
        mc.options.setCameraType(type);
        mc.player.setYRot(yaw);
        mc.player.yRotO = yaw;
        mc.player.setYHeadRot(yaw);
        mc.player.yHeadRotO = yaw;
        mc.player.setXRot(pitch);
        mc.player.xRotO = pitch;
        bodyHold = body;
        holdBody(mc);
    }

    /** Keeps the player's body at bodyHold after its own tick (which turns it toward the head) has run. */
    private static void holdBody(Minecraft mc) {
        if (bodyHold != null && mc.player != null) {
            mc.player.yBodyRot = bodyHold;
            mc.player.yBodyRotO = bodyHold;
        }
    }

    private static boolean perched(int id, HumanoidArm arm) {
        Minecraft mc = Minecraft.getInstance();
        return mc.level != null && mc.level.getEntity(id) instanceof EagleEntity e && e.isPerched() && e.perchArm() == arm;
    }

    private static boolean crying(int id) {
        Minecraft mc = Minecraft.getInstance();
        return mc.level != null && mc.level.getEntity(id) instanceof EagleEntity e && e.isCrying();
    }

    private static void clear(ServerLevel level, int x1, int z1, int x2, int z2) {
        for (Entity e : level.getEntities(EntityType.SLIME, e -> true)) {   // the flat world's slimes
            e.discard();
        }
        for (BlockPos p : BlockPos.betweenClosed(x1, Y - 2, z1, x2, Y + 10, z2)) {
            BlockState want = p.getY() < Y - 1 ? Blocks.DIRT.defaultBlockState() : p.getY() == Y - 1 ? Blocks.GRASS_BLOCK.defaultBlockState()
                    : Blocks.AIR.defaultBlockState();
            if (!level.getBlockState(p).equals(want)) {
                level.setBlock(p, want, Block.UPDATE_CLIENTS);
            }
        }
    }

    private static ServerPlayer player(ServerLevel level) {
        return level.getServer().getPlayerList().getPlayers().get(0);
    }

    private static void at(int tick, Runnable r) {
        PLAN.add(new Step(tick, r, null, 0));
    }

    /** From `tick`, wait for `until` (at most `timeout` ticks), then run `job`. */
    private static void when(int tick, BooleanSupplier until, int timeout, Runnable job) {
        PLAN.add(new Step(tick, job, until, timeout));
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void tp(double x, double y, double z) {
        cmd(String.format(java.util.Locale.ROOT, "tp @s %.2f %.2f %.2f", x, y, z));
    }

    private static void server(Consumer<ServerLevel> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv.overworld()));
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_eagle_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("eagleshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_eagleshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_eagleshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(7L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        follow(mc);
        holdBody(mc);
        mc.gui.getChat().clearMessages(false);
        mc.getToasts().clear();
        while (step < PLAN.size() && ticks >= PLAN.get(step).tick()) {
            Step s = PLAN.get(step);
            if (s.until() != null) {
                if (waitStart < 0) {
                    waitStart = ticks;
                }
                boolean ok = s.until().getAsBoolean();
                if (!ok && ticks - waitStart < s.timeout()) {
                    shiftRest();
                    return;
                }
                if (!ok) {
                    Winterworks.LOG.warn("eagleshots: gave up waiting at step {}", step);
                }
                waitStart = -1;
            }
            s.job().run();
            step++;
        }
    }

    /** Pushes the remaining steps (this one included) back a tick while one waits for its moment. */
    private static void shiftRest() {
        for (int i = step; i < PLAN.size(); i++) {
            Step s = PLAN.get(i);
            PLAN.set(i, new Step(s.tick() + 1, s.job(), s.until(), s.timeout()));
        }
    }
}
