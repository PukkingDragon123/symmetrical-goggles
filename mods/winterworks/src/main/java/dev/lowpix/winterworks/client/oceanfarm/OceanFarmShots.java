package dev.lowpix.winterworks.client.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.oceanfarm.HermitCrab;
import dev.lowpix.winterworks.oceanfarm.OysterClusterBlock;
import dev.lowpix.winterworks.oceanfarm.PearlSprinklerBlock;
import dev.lowpix.winterworks.oceanfarm.SeaGlassBlock;
import dev.lowpix.winterworks.oceanfarm.ShellBlock;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.SeaPickleBlock;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/**
 * Dev-only screenshots of the pearls, sea glass and hermit crabs: with -Dwinterworks.oceanfarmshots=true (in
 * JAVA_TOOL_OPTIONS for ./gradlew runClient under xvfb-run, with -Dwinterworks.ocean=true) the client makes a flat
 * world, builds the scenes and saves screenshots/winterworks_oceanfarm_*.png, then quits: an oyster reef, an oyster bed
 * over hoppers, a sprinkler-watered field misting, a greenhouse in the snow, tamed crabs carrying items to a chest, a
 * beach with sea glass, and the new icons in the hotbar. With -Dwinterworks.oceanfarmshots2=true instead (the round-4
 * shots, docs/screenshots/ocean_more_v2_*.png): hermit crabs close up in their four shells, crabs wearing blocks beside
 * a naked one and the shell decorations, a Heart Crab glowing under water at night, and pearl oysters stacked 1-4
 * glowing under water.
 */
final class OceanFarmShots {
    private static final boolean V2 = Boolean.getBoolean("winterworks.oceanfarmshots2");
    private static final boolean ENABLED = Boolean.getBoolean("winterworks.oceanfarmshots") || V2;
    private static final int Y = -60;   // standing height in the flat world
    private static final List<Step> PLAN = new ArrayList<>();
    private static boolean created;
    private static int ticks, step;

    private record Step(int tick, Runnable job) {}

    private OceanFarmShots() {}

    static void init() {
        if (!ENABLED) {
            return;
        }
        ClientTickEvents.END_CLIENT_TICK.register(OceanFarmShots::tick);
        int t = 40;
        at(t, () -> {
            for (String c : new String[]{"gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false",
                    "gamerule randomTickSpeed 0", "time set 5000", "weather clear", "gamemode creative"}) {
                cmd(c);
            }
            Minecraft mc = Minecraft.getInstance();
            mc.getWindow().setWindowed(1280, 720);
            mc.options.renderDistance().set(6);
            mc.options.hideGui = true;
            mc.options.pauseOnLostFocus = false;
        });
        if (V2) {
            planV2(t);
            return;
        }
        at(t + 5, () -> server(OceanFarmShots::build));
        t += 220;   // let every scene's chunks load and mesh (they all lie within a few chunks of spawn)
        t = shot(t, "reef", new double[]{-25.5, Y + 2.2, -30.5}, new double[]{-25.5, Y + 0.2, -25.0}, 400);
        t = shot(t, "bed", new double[]{1.5, Y + 3.2, -33.5}, new double[]{4.5, Y + 0.6, -28.0}, 0);
        at(t + 40, () -> server(level -> {   // a redstone pulse's mist, started directly (no redstone in the picture)
            BlockPos s = new BlockPos(34, Y + 2, -26);
            level.setBlock(s, level.getBlockState(s).setValue(PearlSprinklerBlock.MIST, 1), Block.UPDATE_CLIENTS);
            level.scheduleTick(s, OceanFarmBlocks.PEARL_SPRINKLER, 1);
        }));
        t = shot(t + 6, "sprinkler", new double[]{34.5, Y + 3.6, -33.0}, new double[]{34.5, Y + 0.6, -26.5}, 0);
        t = shot(t, "greenhouse", new double[]{-21.5, Y + 6.5, 15.0}, new double[]{-25.5, Y + 0.5, 24.0}, 0);
        t = shot(t, "crabs", new double[]{5.0, Y + 1.5, 19.5}, new double[]{5.0, Y + 0.1, 24.5}, 0);
        t = shot(t, "beach", new double[]{34.0, Y + 1.3, 19.5}, new double[]{35.0, Y - 0.3, 25.0}, 0);
        // the new icons in the hotbar, over the beach
        at(t, () -> {
            hotbar(OceanFarmItems.PEARL, OceanFarmItems.PEARL_COMPASS, OceanFarmItems.PEARL_NECKLACE, OceanFarmItems.SHELL_FRAGMENTS,
                    OceanFarmItems.SHELL_GRIT, OceanFarmBlocks.SEA_GLASS.get("green").asItem(), OceanFarmBlocks.SEA_GLASS.get("aqua").asItem(),
                    OceanFarmBlocks.SEA_GLASS.get("amber").asItem(), OceanFarmBlocks.SEA_GLASS.get("white").asItem());
            Minecraft.getInstance().options.hideGui = false;
            Minecraft.getInstance().options.guiScale().set(4);
            Minecraft.getInstance().resizeDisplay();
            look(35.0, Y + 1.9, 17.0, 35.0, Y - 0.4, 26.0);
        });
        at(t + 40, () -> grab("icons_items"));
        at(t + 45, () -> hotbar(OceanFarmBlocks.OYSTER_CLUSTER.asItem(), OceanFarmBlocks.PEARL_SPRINKLER.asItem(),
                OceanFarmBlocks.CRAB_BURROW.asItem(), OceanFarmBlocks.POLISHED_NACRE.asItem(), OceanFarmBlocks.NACRE_BRICKS.asItem(),
                OceanFarmBlocks.ENRICHED_FARMLAND.asItem(), OceanFarmBlocks.GREENHOUSE_GLASS.asItem(),
                OceanFarmBlocks.FROSTED_SEA_GLASS.get("aqua").asItem(), OceanFarmItems.HERMIT_CRAB_SPAWN_EGG));
        at(t + 85, () -> grab("icons_blocks"));
        at(t + 95, () -> Minecraft.getInstance().stop());
    }

    /** The round-4 shots: crabs close up, crabs in blocks, the Heart Crab, the glowing oysters. */
    private static void planV2(int t) {
        at(t + 5, () -> server(OceanFarmShots::buildV2));
        // a spectator's camera can sit low for close-ups, and the Heart Crab gives a spectator no Conduit Power (whose
        // underwater night vision would light up the night shots)
        at(t + 6, () -> cmd("gamemode spectator"));
        t += 220;
        t = shot(t, "v2_crabs", new double[]{3.9, Y + 0.95, 0.55}, new double[]{3.9, Y + 0.25, 2.85}, 0);
        t = shot(t, "v2_crab_blocks", new double[]{23.6, Y + 1.15, 0.2}, new double[]{23.6, Y + 0.3, 3.3}, 0);
        at(t, () -> cmd("time set 18000"));
        t = shot(t + 10, "v2_heart_crab", new double[]{44.5, Y + 0.95, 0.9}, new double[]{44.5, Y + 0.25, 3.3}, 400);
        t = shot(t, "v2_oysters_glow", new double[]{64.0, Y + 1.25, 0.3}, new double[]{64.0, Y + 0.05, 3.0}, 400);
        at(t, () -> cmd("time set 6000"));
        t = shot(t + 10, "v2_oysters_day", new double[]{64.0, Y + 0.95, 0.9}, new double[]{64.0, Y + 0.05, 3.0}, 400);
        at(t + 10, () -> Minecraft.getInstance().stop());
    }

    private static HermitCrab crabAt(ServerLevel level, double x, double z, float yaw) {
        HermitCrab c = OceanFarmEntities.HERMIT_CRAB.create(level);
        c.moveTo(x, Y, z + Z0, yaw, 0);
        c.setYHeadRot(yaw);
        c.setYBodyRot(yaw);
        c.setNoAi(true);
        c.insomnia = true;
        c.setPersistenceRequired();
        return c;
    }

    private static void buildV2(ServerLevel level) {
        Z0 = 0;
        // crabs close up on the sand: a moon shell, a whelk, a green turban, a nautilus
        fill(level, -3, Y - 1, -3, 10, Y - 1, 7, Blocks.SAND.defaultBlockState());
        int[] shells = {HermitCrab.MOON, HermitCrab.CONCH, HermitCrab.TURBAN, HermitCrab.NAUTILUS};
        for (int i = 0; i < 4; i++) {
            HermitCrab c = crabAt(level, 2.0 + i * 1.3, 2.7 + (i % 2) * 0.3, 165f + i * 12f);
            c.setShell(shells[i]);
            level.addFreshEntity(c);
        }
        set(level, 7, Y, 5, Blocks.DEAD_BUSH.defaultBlockState());
        set(level, 0, Y, 5, OceanFarmBlocks.SEA_GLASS.get("aqua").defaultBlockState().setValue(SeaGlassBlock.PEBBLES, 2));
        // crabs wearing blocks, a naked one, and the shells it lost as decorations
        fill(level, 17, Y - 1, -3, 30, Y - 1, 7, Blocks.SAND.defaultBlockState());
        Item[] worn = {Items.LANTERN, Items.DECORATED_POT, Items.FLOWER_POT};
        for (int i = 0; i < worn.length; i++) {
            HermitCrab c = crabAt(level, 21.3 + i * 1.6, 2.8 + (i % 2) * 0.3, 170f + i * 10f);
            c.setShell(HermitCrab.NONE);
            c.wear(HermitCrab.BLOCK, new ItemStack(worn[i]));
            level.addFreshEntity(c);
        }
        HermitCrab bare = crabAt(level, 26.1, 2.2, 200f);
        bare.setShell(HermitCrab.NONE);
        level.addFreshEntity(bare);
        set(level, 20, Y, 4, OceanFarmBlocks.MOON_SHELL.defaultBlockState().setValue(ShellBlock.FACING, Direction.NORTH));
        set(level, 25, Y, 4, OceanFarmBlocks.CONCH_SHELL.defaultBlockState().setValue(ShellBlock.FACING, Direction.NORTH));
        set(level, 27, Y, 4, OceanFarmBlocks.TURBAN_SHELL.defaultBlockState().setValue(ShellBlock.FACING, Direction.WEST));
        // the Heart Crab under water at night, and pearl oysters stacked 1-4, glowing
        for (int x0 : new int[]{40, 60}) {
            fill(level, x0 - 3, Y - 1, -3, x0 + 12, Y - 1, 9, Blocks.SAND.defaultBlockState());
            fill(level, x0 - 3, Y, -3, x0 + 12, Y + 3, 9, Blocks.GLASS.defaultBlockState());
            fill(level, x0 - 2, Y, -2, x0 + 11, Y + 3, 8, Blocks.WATER.defaultBlockState());
        }
        HermitCrab heart = crabAt(level, 44.5, 3.2, 180f);
        heart.setShell(HermitCrab.NONE);
        heart.wear(HermitCrab.HEART, new ItemStack(Items.HEART_OF_THE_SEA));
        level.addFreshEntity(heart);
        HermitCrab mate = crabAt(level, 46.3, 4.6, 215f);
        mate.setShell(HermitCrab.TURBAN);
        level.addFreshEntity(mate);
        for (int[] q : new int[][]{{41, 5}, {43, 6}, {47, 6}, {48, 3}, {41, 2}}) {
            set(level, q[0], Y, q[1], Blocks.SEAGRASS.defaultBlockState());
        }
        set(level, 46, Y, 6, Blocks.TUBE_CORAL.defaultBlockState());
        set(level, 42, Y, 4, oysterN(2, 1));
        for (int n = 1; n <= 4; n++) {   // front row: 1-4 oysters with ripe pearls; behind them every stage
            set(level, 61 + n, Y, 2, oysterN(n, 3));
            set(level, 61 + n, Y, 4, oysterN(5 - n, n - 1));
        }
        set(level, 61, Y, 3, Blocks.SEAGRASS.defaultBlockState());
        set(level, 67, Y, 3, Blocks.SEAGRASS.defaultBlockState());
        set(level, 60, Y, 5, Blocks.BRAIN_CORAL.defaultBlockState());
    }

    private static BlockState oysterN(int n, int pearl) {
        return oyster(pearl).setValue(OysterClusterBlock.OYSTERS, n);
    }

    /** A shot from `eye` looking at `target`, `wet` ticks of underwater sight (0: in the air). */
    private static int shot(int t, String name, double[] eye, double[] target, int wet) {
        Runnable aim = () -> {
            look(eye[0], eye[1], eye[2], target[0], target[1], target[2]);
            if (wet > 0) {
                setVision(wet);
            }
        };
        at(t, aim);
        at(t + 30, aim);
        at(t + 60, () -> grab(name));
        return t + 70;
    }

    // ------------------------------------------------------------------------------------------ the scenes

    private static void build(ServerLevel level) {
        RandomSource r = RandomSource.create(13);
        Z0 = -30;
        reef(level, -30, r);
        bed(level, 0);
        field(level, 30);
        Z0 = 20;
        greenhouse(level, -30);
        crabs(level, 0, r);
        beach(level, 30, r);
    }

    /** The z of the scene row being built: every scene is laid out from z = 0 and shifted by this. */
    private static int Z0;

    private static void set(ServerLevel level, int x, int y, int z, BlockState s) {
        level.setBlock(new BlockPos(x, y, z + Z0), s, Block.UPDATE_CLIENTS);
    }

    private static void fill(ServerLevel level, int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) {
        for (BlockPos p : BlockPos.betweenClosed(x0, y0, z0 + Z0, x1, y1, z1 + Z0)) {
            level.setBlock(p, s, Block.UPDATE_CLIENTS);
        }
    }

    private static BlockState oyster(int pearl) {
        return OceanFarmBlocks.OYSTER_CLUSTER.defaultBlockState().setValue(OysterClusterBlock.PEARL, pearl).setValue(OysterClusterBlock.WATERLOGGED, true);
    }

    /** A sandy reef pool: oysters at every stage among coral, seagrass and sea pickles, tropical fish. */
    private static void reef(ServerLevel level, int x0, RandomSource r) {
        int floor = Y - 1;   // a raised tank (the flat world is only four blocks deep)
        fill(level, x0 - 2, floor, -2, x0 + 12, floor, 12, Blocks.SAND.defaultBlockState());
        fill(level, x0 - 2, Y, -2, x0 + 12, Y + 4, 12, Blocks.GLASS.defaultBlockState());
        fill(level, x0 - 1, Y, -1, x0 + 11, Y + 4, 11, Blocks.WATER.defaultBlockState());
        Block[] corals = {Blocks.TUBE_CORAL, Blocks.BRAIN_CORAL, Blocks.BUBBLE_CORAL, Blocks.FIRE_CORAL, Blocks.HORN_CORAL};
        Block[] blocks = {Blocks.TUBE_CORAL_BLOCK, Blocks.BRAIN_CORAL_BLOCK, Blocks.HORN_CORAL_BLOCK};
        for (int x = x0 - 1; x <= x0 + 11; x++) {
            for (int z = -1; z <= 11; z++) {
                int y = floor + 1;
                double d = Math.hypot(x - x0 - 4.5, z - 2.5);
                int k = r.nextInt(100);
                if (d < 3.2 && k < 70) {
                    set(level, x, y, z, oyster(r.nextInt(10) < 3 ? 3 : r.nextInt(3)));
                } else if (z > 6 && k < 30) {
                    set(level, x, y, z, blocks[r.nextInt(blocks.length)].defaultBlockState());
                    if (r.nextBoolean()) {
                        set(level, x, y + 1, z, corals[r.nextInt(corals.length)].defaultBlockState());
                    }
                } else if (k < 40) {
                    set(level, x, y, z, Blocks.SEAGRASS.defaultBlockState());
                } else if (k < 46) {
                    set(level, x, y, z, corals[r.nextInt(corals.length)].defaultBlockState());
                } else if (k < 50 && d < 6) {
                    set(level, x, y, z, oyster(r.nextInt(4)));
                }
            }
        }
        for (int i = 0; i < 3; i++) {
            set(level, x0 + 1 + i * 3, floor + 1, 9, Blocks.SEA_PICKLE.defaultBlockState().setValue(SeaPickleBlock.PICKLES, 2 + i % 3));
        }
        for (int i = 0; i < 5; i++) {
            TropicalFish f = EntityType.TROPICAL_FISH.create(level);
            f.moveTo(x0 + 3 + i * 1.3, floor + 3 + (i % 2), 5 + (i % 3) + Z0, r.nextFloat() * 360, 0);
            f.setVariant(TropicalFish.Pattern.values()[i % TropicalFish.Pattern.values().length]);
            f.setNoAi(true);
            level.addFreshEntity(f);
        }
    }

    /** The oyster bed: ripe oysters on a strip of sand under water behind glass, hoppers under the sand feeding a chest. */
    private static void bed(ServerLevel level, int x0) {
        int hop = Y, sand = Y + 1;
        for (int x = x0 - 1; x <= x0 + 9; x++) {
            for (int z = 1; z <= 3; z++) {
                set(level, x, hop - 1, z, Blocks.SMOOTH_STONE.defaultBlockState());
            }
        }
        for (int x = x0; x <= x0 + 8; x++) {
            set(level, x, hop, 2, Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.EAST));
            set(level, x, sand, 2, Blocks.SAND.defaultBlockState());
            set(level, x, sand + 1, 2, oyster(x % 3 == 0 ? 3 : 2 + x % 2));
            set(level, x, sand + 2, 2, Blocks.WATER.defaultBlockState());
            for (int z : new int[]{1, 3}) {   // open in front: the hoppers under the bed show
                if (z == 3) {
                    set(level, x, hop, z, Blocks.SMOOTH_STONE.defaultBlockState());
                }
                set(level, x, sand, z, z == 1 ? Blocks.GLASS.defaultBlockState() : Blocks.SMOOTH_STONE.defaultBlockState());
                set(level, x, sand + 1, z, Blocks.GLASS.defaultBlockState());
                set(level, x, sand + 2, z, Blocks.GLASS.defaultBlockState());
            }
        }
        for (int y = sand; y <= sand + 2; y++) {
            set(level, x0 - 1, y, 2, Blocks.GLASS.defaultBlockState());
            set(level, x0 + 9, y, 2, Blocks.GLASS.defaultBlockState());
        }
        set(level, x0 + 9, hop, 2, Blocks.CHEST.defaultBlockState());
        if (level.getBlockEntity(new BlockPos(x0 + 9, hop, 2 + Z0)) instanceof Container c) {
            c.setItem(0, new ItemStack(OceanFarmItems.PEARL, 23));
        }
    }

    /** A field watered by a sprinkler on a fence post, in mist (the redstone block is set just before the shot). */
    private static void field(ServerLevel level, int x0) {
        int f = Y - 1;
        for (int x = x0; x <= x0 + 8; x++) {
            for (int z = 0; z <= 8; z++) {
                set(level, x, f, z, Blocks.FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 7));
                Block crop = z < 3 ? Blocks.WHEAT : z < 6 ? Blocks.CARROTS : Blocks.BEETROOTS;
                int max = ((CropBlock) crop).getMaxAge();
                set(level, x, f + 1, z, ((CropBlock) crop).getStateForAge(Math.min(max, (x + z) % (max + 1))));
            }
        }
        set(level, x0 + 4, f, 4, Blocks.STONE.defaultBlockState());
        set(level, x0 + 4, f + 1, 4, Blocks.OAK_FENCE.defaultBlockState());
        set(level, x0 + 4, f + 2, 4, Blocks.OAK_FENCE.defaultBlockState());
        set(level, x0 + 4, f + 3, 4, OceanFarmBlocks.PEARL_SPRINKLER.defaultBlockState());
        set(level, x0 + 4, f + 1, 3, Blocks.AIR.defaultBlockState());
    }

    /** A greenhouse of greenhouse glass in snow: crops thriving inside, snow and bare dirt outside. */
    private static void greenhouse(ServerLevel level, int x0) {
        int f = Y - 1;
        fill(level, x0 - 3, Y, -3, x0 + 11, Y, 11, Blocks.SNOW.defaultBlockState().setValue(SnowLayerBlock.LAYERS, 2));
        for (int x = x0; x <= x0 + 8; x++) {
            for (int z = 0; z <= 8; z++) {
                boolean wall = x == x0 || x == x0 + 8 || z == 0 || z == 8;
                for (int y = Y; y <= Y + 3; y++) {
                    set(level, x, y, z, wall ? (y == Y ? Blocks.STRIPPED_BIRCH_LOG.defaultBlockState()
                            : OceanFarmBlocks.GREENHOUSE_GLASS.defaultBlockState()) : Blocks.AIR.defaultBlockState());
                }
                set(level, x, Y + 4, z, OceanFarmBlocks.GREENHOUSE_GLASS.defaultBlockState());
                if (!wall) {
                    set(level, x, f, z, (x + z) % 2 == 0 ? OceanFarmBlocks.ENRICHED_FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 7)
                            : Blocks.FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 7));
                    Block crop = x < x0 + 4 ? Blocks.WHEAT : Blocks.POTATOES;
                    set(level, x, Y, z, ((CropBlock) crop).getStateForAge(Math.min(7, 4 + (x + z) % 4)));
                }
            }
        }
        for (int y = Y; y <= Y + 2; y++) {
            set(level, x0 + 4, y, 0, Blocks.AIR.defaultBlockState());
        }
        set(level, x0 + 4, Y, 0, Blocks.OAK_DOOR.defaultBlockState());
        set(level, x0 + 4, Y + 1, 0, Blocks.OAK_DOOR.defaultBlockState().setValue(net.minecraft.world.level.block.DoorBlock.HALF,
                net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER));
        set(level, x0 + 4, Y + 3, 4, OceanFarmBlocks.PEARL_SPRINKLER.defaultBlockState().setValue(PearlSprinklerBlock.HANGING, true));
    }

    /** Tamed hermit crabs carrying seeds and crops from a harvested patch to a chest by their burrows. */
    private static void crabs(ServerLevel level, int x0, RandomSource r) {
        fill(level, x0 - 4, Y - 1, -4, x0 + 12, Y - 1, 12, Blocks.SAND.defaultBlockState());
        set(level, x0 + 3, Y, 6, OceanFarmBlocks.CRAB_BURROW.defaultBlockState().setValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING,
                Direction.NORTH));
        set(level, x0 + 7, Y, 7, OceanFarmBlocks.CRAB_BURROW.defaultBlockState());
        set(level, x0 + 5, Y, 8, Blocks.CHEST.defaultBlockState());
        set(level, x0 + 9, Y, 3, OceanFarmBlocks.SEA_GLASS.get("green").defaultBlockState().setValue(SeaGlassBlock.PEBBLES, 2));
        set(level, x0 + 1, Y, 2, OceanFarmBlocks.SEA_GLASS.get("aqua").defaultBlockState());
        Item[] carry = {Items.WHEAT, Items.CARROT, Items.WHEAT_SEEDS, Items.KELP};
        double[][] at = {{x0 + 4.5, 4.2, 200}, {x0 + 6.2, 5.0, 150}, {x0 + 2.8, 3.0, 170}, {x0 + 7.6, 2.4, 230}};
        for (int i = 0; i < at.length; i++) {
            HermitCrab c = OceanFarmEntities.HERMIT_CRAB.create(level);
            c.moveTo(at[i][0], Y, at[i][1] + Z0, (float) at[i][2], 0);
            c.setYHeadRot((float) at[i][2]);
            c.setYBodyRot((float) at[i][2]);
            c.setShell(i % 3);
            c.setCarried(new ItemStack(carry[i]));
            c.setNoAi(true);
            c.setPersistenceRequired();
            level.addFreshEntity(c);
        }
        for (int i = 0; i < 4; i++) {   // the gleanings still lying about
            var it = new net.minecraft.world.entity.item.ItemEntity(level, x0 + 1.5 + i * 2.2, Y + 0.1, 0.5 + (i % 2) + Z0, new ItemStack(carry[i % 3]));
            it.setDeltaMovement(0, 0, 0);
            it.setNeverPickUp();
            level.addFreshEntity(it);
        }
    }

    /** A beach running into the sea: sand with sea glass pebbles washed up, a hermit crab or two. */
    private static void beach(ServerLevel level, int x0, RandomSource r) {
        for (int x = x0 - 6; x <= x0 + 14; x++) {
            for (int z = -6; z <= 18; z++) {
                int h = z < 8 ? Y - 1 : z < 11 ? Y - 2 : Y - 3;
                fill(level, x, Y - 3, z, x, h, z, Blocks.SAND.defaultBlockState());
                if (h < Y - 1) {
                    fill(level, x, h + 1, z, x, Y - 1, z, Blocks.WATER.defaultBlockState());
                }
            }
        }
        String[] colours = {"green", "green", "white", "aqua", "amber", "green", "white", "aqua"};
        for (int i = 0; i < 14; i++) {
            int x = x0 - 4 + r.nextInt(17), z = r.nextInt(8);
            set(level, x, Y, z, OceanFarmBlocks.SEA_GLASS.get(colours[i % colours.length]).defaultBlockState()
                    .setValue(SeaGlassBlock.PEBBLES, 1 + r.nextInt(3)));
        }
        for (int i = 0; i < 2; i++) {
            HermitCrab c = OceanFarmEntities.HERMIT_CRAB.create(level);
            c.moveTo(x0 + 3.5 + i * 3, Y, 4.5 + i + Z0, 160 + i * 60, 0);
            c.setShell(i == 0 ? HermitCrab.CONCH : HermitCrab.NAUTILUS);
            c.setNoAi(true);
            c.setPersistenceRequired();
            level.addFreshEntity(c);
        }
    }

    // ------------------------------------------------------------------------------------------ camera and plumbing

    private static void hotbar(Item... items) {
        server(level -> {
            ServerPlayer p = level.getServer().getPlayerList().getPlayers().get(0);
            for (int i = 0; i < 9; i++) {
                p.getInventory().setItem(i, i < items.length ? new ItemStack(items[i]) : ItemStack.EMPTY);
            }
            p.getInventory().selected = 0;
        });
    }

    private static void setVision(int ticksUnder) {
        try {
            java.lang.reflect.Field f = net.minecraft.client.player.LocalPlayer.class.getDeclaredField("waterVisionTime");
            f.setAccessible(true);
            f.setInt(Minecraft.getInstance().player, ticksUnder);
        } catch (ReflectiveOperationException e) {
            Winterworks.LOG.warn("oceanfarmshots: can't set underwater sight: {}", e.toString());
        }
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
            p.getAbilities().flying = true;
            p.onUpdateAbilities();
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
        Screenshot.grab(mc.gameDirectory, "winterworks_oceanfarm_" + name + ".png", mc.getMainRenderTarget(), msg -> {});
        Winterworks.LOG.info("oceanfarmshots: {}", name);
    }

    private static void tick(Minecraft mc) {
        if (!created && mc.level == null && mc.screen != null && mc.getOverlay() == null) {
            mc.options.onboardAccessibility = false;
            mc.getTutorial().setStep(net.minecraft.client.tutorial.TutorialSteps.NONE);
            created = true;
            LevelSettings settings = new LevelSettings("winterworks_oceanfarmshots", GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel("winterworks_oceanfarmshots_" + System.currentTimeMillis(), settings,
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
