package dev.lowpix.winterworks.client.parrot;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.parrot.ParrotBreed;
import dev.lowpix.winterworks.parrot.ParrotData;
import dev.lowpix.winterworks.parrot.ParrotFeatherItem;
import dev.lowpix.winterworks.parrot.ParrotItems;
import dev.lowpix.winterworks.parrot.ParrotPost;
import dev.lowpix.winterworks.parrot.WWParrot;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.BooleanSupplier;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Spider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.BundleContents;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.NoteBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Dev-only screenshots of the parrots (docs/feathers/PARROTS.md): with -Dwinterworks.parrotshots=all (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a flat world and saves
 * screenshots/winterworks_parrots_*.png: every breed lined up on a jungle log (variants), a parrot learning a note
 * block's note (notes_mimic, notes_song), a real delivery flight with a bundle in its feet (flight) and the feathers in
 * a chest beside vanilla's feather (feathers), and a parrot screaming at a spider (alarm). Then it quits. A comma list
 * (variants,notes,flight,alarm,feathers) runs only those. Does nothing in normal play.
 */
final class ParrotShots {
    private static final String MODE = System.getProperty("winterworks.parrotshots", "");
    private static final Set<String> SCENES = Set.copyOf(Arrays.asList(MODE.split(",")));
    private static final List<Step> PLAN = new ArrayList<>();
    private static final int Y = -60;   // standing height in the flat world
    private static boolean created;
    private static int ticks, step, waitStart = -1, firstNod = Integer.MIN_VALUE;
    private static volatile int parrotId = -1;
    /** While >= 0, the camera rides beside this entity. */
    private static int followId = -1;
    private static ArmorStand camera;

    private record Step(int tick, Runnable job, BooleanSupplier until, int timeout) {}

    private ParrotShots() {}

    private static boolean on(String scene) {
        return SCENES.contains("all") || SCENES.contains(scene);
    }

    static void init() {
        if (MODE.isEmpty()) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(ParrotShots::tick);
        int t = 40;
        at(t, () -> {
            Minecraft mc = Minecraft.getInstance();
            org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1280, 720);
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "time set 5000", "weather clear", "difficulty peaceful", "gamemode creative"}) {
                cmd(c);
            }
            mc.options.renderDistance().set(8);
            mc.options.hideGui = true;
            mc.options.guiScale().set(3);
            mc.resizeDisplay();
        });
        t += 20;
        if (on("variants")) {
            t = variants(t);
        }
        if (on("notes")) {
            t = notes(t);
        }
        if (on("flight")) {
            t = flight(t);
        }
        if (on("alarm")) {
            t = alarm(t);
        }
        if (on("feathers")) {
            t = feathers(t);
        }
        at(t + 10, () -> Minecraft.getInstance().stop());
    }

    // --------------------------------------------------------------------------------------- scenes

    /** The five vanilla colours, the four rare colours and the golden parrot on a jungle log, a baby at the end. */
    private static int variants(int t) {
        int z = 0;
        at(t, () -> tp(-20, Y, -6));
        at(t += 10, () -> server((level, player) -> {
            clear(level, -24, -8, 4, 6);
            for (int x = -22; x <= 2; x++) {
                level.setBlock(new BlockPos(x, Y, z), Blocks.JUNGLE_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.X),
                        Block.UPDATE_CLIENTS);
                for (int y = 0; y < 4; y++) {
                    level.setBlock(new BlockPos(x, Y + y, z + 2), Blocks.JUNGLE_LEAVES.defaultBlockState()
                            .setValue(net.minecraft.world.level.block.LeavesBlock.PERSISTENT, true), Block.UPDATE_CLIENTS);
                }
            }
            ParrotBreed[] order = {ParrotBreed.RED_BLUE, ParrotBreed.BLUE, ParrotBreed.GREEN, ParrotBreed.YELLOW_BLUE, ParrotBreed.GRAY,
                    ParrotBreed.ALBINO, ParrotBreed.LUTINO, ParrotBreed.HYACINTH, ParrotBreed.SCARLET, ParrotBreed.GOLDEN};
            for (int i = 0; i < order.length; i++) {
                spawn(level, -11.95 - i * 0.85, Y + 1, z + 0.5, 160f + (i % 2) * 30f, order[i], false, true);
            }
            spawn(level, -11.95 - order.length * 0.85 + 0.1, Y + 1, z + 0.5, 170f, ParrotBreed.LUTINO, true, true);
        }));
        at(t += 30, () -> {
            Minecraft.getInstance().options.fov().set(40);
            cam(-16.15, Y + 2.3, z - 9.2, -16.15, Y + 1.25, z + 0.5);
        });
        at(t += 40, () -> shot("variants"));
        at(t += 2, () -> cam(-13.65, Y + 1.75, z - 3.6, -13.65, Y + 1.2, z + 0.5));
        at(t += 20, () -> shot("variants_close_vanilla"));
        at(t += 2, () -> cam(-18.2, Y + 1.75, z - 3.6, -18.2, Y + 1.2, z + 0.5));
        at(t += 20, () -> shot("variants_close_rare"));
        at(t += 2, () -> Minecraft.getInstance().options.fov().set(70));
        return t + 5;
    }

    /** A parrot whose owner trusts the player learns the note block's note: it mimics it, then sings and nods. */
    private static int notes(int t) {
        BlockPos block = new BlockPos(30, Y, 30);
        at(t, () -> tp(31.5, Y, 27.5));
        at(t += 10, () -> server((level, player) -> {
            clear(level, 24, 24, 36, 36);
            level.setBlock(block.below(), Blocks.OAK_PLANKS.defaultBlockState(), Block.UPDATE_CLIENTS);   // wood under a note block: bass
            level.setBlock(block, Blocks.NOTE_BLOCK.defaultBlockState().setValue(NoteBlock.NOTE, 12)
                    .setValue(NoteBlock.INSTRUMENT, NoteBlockInstrument.BASS), Block.UPDATE_CLIENTS);
            Parrot p = spawn(level, block.getX() + 0.5, Y + 1, block.getZ() + 0.5, 200f, ParrotBreed.SCARLET, false, false);
            p.setTame(true, false);
            p.setOwnerUUID(UUID.nameUUIDFromBytes("parrotshots-owner".getBytes(java.nio.charset.StandardCharsets.UTF_8)));
            p.setOrderedToSit(true);
            p.setInSittingPose(true);
            WWParrot.data(p).trust(player.getUUID());
            parrotId = p.getId();
        }));
        at(t += 30, () -> cam(block.getX() + 1.6, Y + 2.0, block.getZ() - 1.3, block.getX() + 0.5, Y + 1.75, block.getZ() + 0.5));
        at(t += 2, () -> cmd("tick rate 3"));   // the notes live 6 ticks: slowed down, the camera can't miss them
        at(t += 4, () -> server((level, player) -> {
            BlockState s = level.getBlockState(block);
            s.attack(level, block, player);   // the player plays the note (a left click)
        }));
        // it bobs its head with each part of the song: the mimic (8 ticks after the note), then the confirming run
        when(t += 1, () -> nodded(parrotId, Integer.MIN_VALUE), 80, () -> {
            firstNod = nodStart(parrotId);
            shot("notes_mimic");
        });
        when(t += 1, () -> nodded(parrotId, firstNod), 80, () -> shot("notes_song"));
        at(t += 4, () -> cmd("tick rate 20"));
        return t + 10;
    }

    /** A real delivery: a parrot carrying a bundle flies 70 blocks to the player at cruising height (the camera rides along). */
    private static int flight(int t) {
        at(t, () -> tp(0.5, Y, 60.5));
        at(t += 10, () -> server((level, player) -> {
            clear(level, -4, 56, 80, 64);
            Parrot p = spawn(level, 70.5, Y, 60.5, 90f, ParrotBreed.RED_BLUE, false, false);
            p.tame(player);
            ItemStack bundle = new ItemStack(Items.BUNDLE);
            bundle.set(DataComponents.BUNDLE_CONTENTS, new BundleContents(List.of(new ItemStack(Items.DIAMOND, 3), new ItemStack(Items.BREAD, 5))));
            WWParrot.of(p).ww$setCarried(bundle);
            // off at once: a tamed parrot this far from its owner would otherwise teleport to them (FollowOwnerGoal)
            ParrotPost.depart(p, WWParrot.data(p), player);
            parrotId = p.getId();
        }));
        at(t += 5, () -> followId = parrotId);
        when(t += 10, () -> {
            Entity e = entity(parrotId);
            return e != null && !e.onGround() && e.getY() > Y + 3 && e.getX() < 52;
        }, 200, () -> shot("flight"));
        at(t += 2, () -> followId = -1);
        return t + 5;
    }

    /** A spider comes near a tamed parrot: it screams, a "!" over its head (slowed down to catch it). */
    private static int alarm(int t) {
        BlockPos post = new BlockPos(-30, Y, 10);
        at(t, () -> {
            tp(-27.5, Y, 6.5);
            cmd("difficulty easy");   // monsters vanish in peaceful
        });
        at(t += 10, () -> server((level, player) -> {
            clear(level, -36, 4, -24, 16);
            level.setBlock(post, Blocks.JUNGLE_LOG.defaultBlockState(), Block.UPDATE_CLIENTS);
            Parrot p = spawn(level, post.getX() + 0.5, Y + 1, post.getZ() + 0.5, 150f, ParrotBreed.HYACINTH, false, false);
            p.tame(player);
            p.setOrderedToSit(true);
            p.setInSittingPose(true);
            parrotId = p.getId();
        }));
        at(t += 30, () -> cam(post.getX() + 2.2, Y + 2.1, post.getZ() - 1.6, post.getX() + 0.2, Y + 1.6, post.getZ() + 0.9));
        at(t += 2, () -> cmd("tick rate 3"));
        at(t += 2, () -> server((level, player) -> {
            Spider spider = EntityType.SPIDER.create(level);
            spider.moveTo(post.getX() - 2.5, Y, post.getZ() + 2.5, 135f, 0f);
            spider.setNoAi(true);
            spider.setPersistenceRequired();
            level.addFreshEntity(spider);
        }));
        when(t += 1, () -> alarmed(parrotId), 120, () -> shot("alarm"));
        at(t += 2, () -> cmd("tick rate 20"));
        return t + 5;
    }

    /** The feathers in a chest: the nine colours, then the golden feather beside vanilla's feather and a bundle. */
    private static int feathers(int t) {
        BlockPos chest = new BlockPos(-30, Y, 40);
        at(t, () -> tp(-29.5, Y, 38.5));
        at(t += 10, () -> server((level, player) -> {
            clear(level, -34, 36, -26, 44);
            level.setBlock(chest, Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL);
            player.getInventory().clearContent();
            if (level.getBlockEntity(chest) instanceof ChestBlockEntity c) {
                c.clearContent();
                int slot = 0;
                for (ParrotBreed b : ParrotBreed.values()) {
                    if (b != ParrotBreed.GOLDEN) {
                        c.setItem(slot++, ParrotFeatherItem.of(b, 1));
                    }
                }
                c.setItem(9, new ItemStack(ParrotItems.GOLDEN_FEATHER));
                c.setItem(10, new ItemStack(Items.FEATHER));
                c.setItem(11, new ItemStack(Items.BUNDLE));
            }
        }));
        at(t += 10, () -> {
            Minecraft mc = Minecraft.getInstance();
            mc.setCameraEntity(mc.player);
            mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND, new BlockHitResult(Vec3.atCenterOf(chest), Direction.UP, chest, false));
        });
        at(t += 40, () -> shot("feathers"));
        at(t += 2, () -> Minecraft.getInstance().setScreen(null));
        return t + 5;
    }

    // --------------------------------------------------------------------------------------- helpers

    private static Parrot spawn(ServerLevel level, double x, double y, double z, float yaw, ParrotBreed breed, boolean baby, boolean still) {
        Parrot p = EntityType.PARROT.create(level);
        p.setVariant(breed.base);
        WWParrot.of(p).ww$setBreed(breed);
        p.moveTo(x, y, z, yaw, 0f);
        p.setYHeadRot(yaw);
        p.setYBodyRot(yaw);
        p.setPersistenceRequired();
        if (baby) {
            p.setAge(-24000);
        }
        p.setNoAi(still);
        level.addFreshEntity(p);
        return p;
    }

    /** It screamed a few ticks ago, its "!" fully up (read off the integrated server: dev harness only). */
    private static boolean alarmed(int id) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        return srv != null && srv.overworld().getEntity(id) instanceof Parrot p
                && WWParrot.data(p).alarmCooldown <= dev.lowpix.winterworks.parrot.ParrotLogic.ALARM_COOLDOWN - 6
                && WWParrot.data(p).alarmCooldown > dev.lowpix.winterworks.parrot.ParrotLogic.ALARM_COOLDOWN - 16;
    }

    /** It started a nod (other than the one at `before`) two ticks ago: the note it sang is in the air, full size. */
    private static boolean nodded(int id, int before) {
        int start = nodStart(id);
        Entity e = entity(id);
        return e != null && start != Integer.MIN_VALUE && start != before && e.tickCount - start >= 2;
    }

    private static int nodStart(int id) {
        return entity(id) instanceof Parrot p ? WWParrot.of(p).ww$nodStart() : Integer.MIN_VALUE;
    }

    private static Entity entity(int id) {
        Minecraft mc = Minecraft.getInstance();
        return mc.level == null ? null : mc.level.getEntity(id);
    }

    /** Puts the camera (a client-side armour stand) at `from`, looking at `to`. */
    private static void cam(double x, double y, double z, double tx, double ty, double tz) {
        Minecraft mc = Minecraft.getInstance();
        if (camera == null || camera.level() != mc.level) {
            camera = new ArmorStand(EntityType.ARMOR_STAND, mc.level);
            camera.setInvisible(true);
        }
        double dx = tx - x, dy = ty - y, dz = tz - z;
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        camera.moveTo(x, y - camera.getEyeHeight(), z, yaw, pitch);
        camera.setYHeadRot(yaw);
        camera.yHeadRotO = yaw;
        camera.yBodyRot = yaw;
        mc.setCameraEntity(camera);
    }

    /** Beside the flying parrot, a little behind and below it, looking at it and its bundle. */
    private static void follow() {
        Entity e = entity(followId);
        if (e == null) {
            return;
        }
        Vec3 at = e.position().add(0, 0.25, 0);
        Vec3 v = e.getDeltaMovement().multiply(1, 0, 1);
        Vec3 f = v.lengthSqr() > 1e-4 ? v.normalize() : new Vec3(-1, 0, 0);
        Vec3 side = new Vec3(-f.z, 0, f.x);
        Vec3 from = at.add(side.scale(2.2)).add(f.scale(0.6)).add(0, -0.35, 0);
        cam(from.x, from.y, from.z, at.x, at.y, at.z);
    }

    private static void clear(ServerLevel level, int x1, int z1, int x2, int z2) {
        for (Entity e : level.getEntities(EntityType.SLIME, e -> true)) {   // the flat world's slimes
            e.discard();
        }
        for (BlockPos p : BlockPos.betweenClosed(x1, Y - 2, z1, x2, Y + 8, z2)) {
            BlockState want = p.getY() < Y - 1 ? Blocks.DIRT.defaultBlockState() : p.getY() == Y - 1 ? Blocks.GRASS_BLOCK.defaultBlockState()
                    : Blocks.AIR.defaultBlockState();
            if (!level.getBlockState(p).equals(want)) {
                level.setBlock(p, want, Block.UPDATE_CLIENTS);
            }
        }
    }

    private static void at(int tick, Runnable r) {
        PLAN.add(new Step(tick, r, null, 0));
    }

    private static void when(int tick, BooleanSupplier until, int timeout, Runnable job) {
        PLAN.add(new Step(tick, job, until, timeout));
    }

    private static void cmd(String c) {
        Minecraft.getInstance().player.connection.sendCommand(c);
    }

    private static void tp(double x, double y, double z) {
        cmd(String.format(java.util.Locale.ROOT, "tp @s %.2f %.2f %.2f", x, y, z));
    }

    private static void server(BiConsumer<ServerLevel, ServerPlayer> job) {
        var srv = Minecraft.getInstance().getSingleplayerServer();
        if (srv != null) {
            srv.execute(() -> job.accept(srv.overworld(), srv.getPlayerList().getPlayers().get(0)));
        }
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_parrots_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("parrotshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_parrotshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_parrotshots_" + System.currentTimeMillis(), settings,
                    new WorldOptions(7L, false, false),
                    reg -> reg.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                    mc.screen);
            return;
        }
        if (mc.player == null || mc.level == null || step >= PLAN.size()) {
            return;
        }
        ticks++;
        for (Entity e : mc.level.entitiesForRendering()) {
            if (e instanceof Parrot p && p.isNoAi()) {
                p.setOnGround(true);   // a still parrot's onGround is never sent to the client: it would show the flying pose
            }
        }
        if (followId >= 0) {
            follow();
        }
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
                    Winterworks.LOG.warn("parrotshots: gave up waiting at step {}", step);
                }
                waitStart = -1;
            }
            s.job().run();
            step++;
        }
    }

    private static void shiftRest() {
        for (int i = step; i < PLAN.size(); i++) {
            Step s = PLAN.get(i);
            PLAN.set(i, new Step(s.tick() + 1, s.job(), s.until(), s.timeout()));
        }
    }
}
