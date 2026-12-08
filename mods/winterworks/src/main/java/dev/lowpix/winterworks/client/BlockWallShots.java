package dev.lowpix.winterworks.client;

import dev.lowpix.winterworks.Winterworks;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SignBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only showcase of every Winterworks block (round 5's 16 x 16 block textures and 3D block models): with
 * -Dwinterworks.blockwallshots=true (in JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run) the client makes a
 * flat world at noon, sets every Winterworks block that has an item out on a stone floor in rows (full cubes first, then
 * the shaped blocks), saves screenshots/winterworks_blockwall_<page>.png of each page from above and in front, and
 * quits.
 */
final class BlockWallShots {
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.blockwallshots");
    private static final int Y = -60, COLS = 10, ROWS = 5, PER = COLS * ROWS, GAP = 2;
    private static final List<Step> PLAN = new ArrayList<>();
    private static boolean created;
    private static int ticks, step;

    private record Step(int tick, Runnable job) {}

    private BlockWallShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(BlockWallShots::tick);
        at(40, () -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule randomTickSpeed 0", "gamerule doTileDrops false", "time set 6000", "weather clear", "gamemode spectator"}) {
                cmd(c);
            }
            Minecraft mc = Minecraft.getInstance();
            mc.getWindow().setWindowed(1280, 720);
            mc.options.renderDistance().set(6);
            mc.options.hideGui = true;
            mc.options.pauseOnLostFocus = false;
        });
        at(45, () -> server(BlockWallShots::build));
        int pages = (blocks().size() + PER - 1) / PER;
        int t = 260;
        for (int p = 0; p < pages; p++) {
            double x0 = p * (COLS * GAP + 6), cx = x0 + (COLS - 1) * GAP / 2.0, cz = (ROWS - 1) * GAP / 2.0;
            final int page = p;
            Runnable aim = () -> look(cx, Y + 8.5, cz - 9.5, cx, Y + 0.2, cz + 0.6);
            at(t, aim);
            at(t + 40, aim);
            at(t + 80, () -> grab("page" + (page + 1)));
            t += 90;
        }
        at(t + 10, () -> Minecraft.getInstance().stop());
    }

    /** Every Winterworks block with an item (signs come in through their standing form), full cubes first. */
    private static List<Block> blocks() {
        List<Block> out = new ArrayList<>();
        for (Block b : BuiltInRegistries.BLOCK) {
            var id = BuiltInRegistries.BLOCK.getKey(b);
            if (!id.getNamespace().equals(Winterworks.MOD_ID) || b.asItem() == net.minecraft.world.item.Items.AIR
                    || b instanceof net.minecraft.world.level.block.WallSignBlock
                    || b instanceof net.minecraft.world.level.block.WallHangingSignBlock) {
                continue;
            }
            out.add(b);
        }
        out.sort(Comparator.comparingInt((Block b) -> full(b) ? 0 : 1).thenComparing(b -> BuiltInRegistries.BLOCK.getKey(b).getPath()));
        return out;
    }

    private static boolean full(Block b) {
        try {
            return b.defaultBlockState().isCollisionShapeFullBlock(net.minecraft.world.level.EmptyBlockGetter.INSTANCE, BlockPos.ZERO)
                    && !(b instanceof SignBlock);
        } catch (RuntimeException e) {
            return false;
        }
    }

    private static void build(ServerLevel level) {
        List<Block> all = blocks();
        for (int i = 0; i < all.size(); i++) {
            int page = i / PER, k = i % PER;
            int x = page * (COLS * GAP + 6) + (k % COLS) * GAP, z = (k / COLS) * GAP;
            for (int dx = -1; dx <= 1; dx++) {
                for (int dz = -1; dz <= 1; dz++) {
                    level.setBlock(new BlockPos(x + dx, Y - 1, z + dz), Blocks.SMOOTH_STONE.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
            BlockState s = all.get(i).defaultBlockState();
            try {
                level.setBlock(new BlockPos(x, Y, z), s, Block.UPDATE_CLIENTS);
            } catch (RuntimeException e) {
                Winterworks.LOG.warn("blockwallshots: {} {}", all.get(i), e.toString());
            }
        }
        Winterworks.LOG.info("blockwallshots: {} blocks", all.size());
    }

    private static void look(double x, double y, double z, double tx, double ty, double tz) {
        double dx = tx - x, dy = ty - y, dz = tz - z;
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        Minecraft mc = Minecraft.getInstance();
        mc.setCameraEntity(mc.player);
        mc.options.setCameraType(CameraType.FIRST_PERSON);
        server(level -> {
            ServerPlayer p = level.getServer().getPlayerList().getPlayers().get(0);
            p.connection.teleport(x, y - p.getEyeHeight(), z, yaw, pitch);
        });
    }

    private static void at(int tick, Runnable r) {
        PLAN.add(new Step(tick, r));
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

    private static void grab(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "winterworks_blockwall_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("blockwallshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_blockwallshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_blockwallshots_" + System.currentTimeMillis(), settings,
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
        while (step < PLAN.size() && ticks >= PLAN.get(step).tick()) {
            PLAN.get(step).job().run();
            step++;
        }
    }
}
