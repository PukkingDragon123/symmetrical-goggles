package dev.lowpix.winterworks.ocean;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.BaseCoralWallFanBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.KelpBlock;
import net.minecraft.world.level.block.SeaPickleBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;

/**
 * The outside of a reworked ocean monument (docs/OCEAN_UPDATE.md section 7.9, round 2), so it reads as an ancient ruin
 * from far off: one wing collapsed (its outer corner fallen in, the wing room open to the sea, rubble round it), four
 * broken towers at the corners (banded prismarine brick, glowing windows, jagged tops) and two of the roof's four spires
 * snapped, coral crusting the roofs and ledges in patches of one colour (coral blocks, fans and plants, sea pickles),
 * kelp streaming up from the entrance arches and ledges, sea-lantern windows glowing along the outer walls, and coral
 * fans on them. The sunken outer courtyard round it is MonumentCourtyard (a piece of its own).
 * <p>
 * Run over each chunk of a monument right after vanilla and MonumentRework (mixin.ocean.MonumentBuildingMixin), in the
 * building's own frame, clipped to the chunk; every choice comes from the building's position and the block's, so the
 * chunks agree. Block entities (the chests) are never touched.
 */
public final class MonumentExterior {
    /** The building in its own frame: 58 x 23 x 58, the entrance side at z 0, the wings at z 0..20. */
    static final int SIZE = 58, TOP = 22;
    private static final BlockState LANTERN = Blocks.SEA_LANTERN.defaultBlockState();
    private static final BlockState BRICKS = Blocks.PRISMARINE_BRICKS.defaultBlockState();
    private static final BlockState DARK = Blocks.DARK_PRISMARINE.defaultBlockState();
    private static final BlockState GRAY = Blocks.PRISMARINE.defaultBlockState();
    /** Coral kinds: block, plant, fan, wall fan. */
    private static final Block[][] CORAL = {
            {Blocks.TUBE_CORAL_BLOCK, Blocks.TUBE_CORAL, Blocks.TUBE_CORAL_FAN, Blocks.TUBE_CORAL_WALL_FAN},
            {Blocks.BRAIN_CORAL_BLOCK, Blocks.BRAIN_CORAL, Blocks.BRAIN_CORAL_FAN, Blocks.BRAIN_CORAL_WALL_FAN},
            {Blocks.BUBBLE_CORAL_BLOCK, Blocks.BUBBLE_CORAL, Blocks.BUBBLE_CORAL_FAN, Blocks.BUBBLE_CORAL_WALL_FAN},
            {Blocks.FIRE_CORAL_BLOCK, Blocks.FIRE_CORAL, Blocks.FIRE_CORAL_FAN, Blocks.FIRE_CORAL_WALL_FAN},
            {Blocks.HORN_CORAL_BLOCK, Blocks.HORN_CORAL, Blocks.HORN_CORAL_FAN, Blocks.HORN_CORAL_WALL_FAN}};

    private MonumentExterior() {}

    /** The building's seed (its position). */
    static long seed(StructurePiece building) {
        BoundingBox bb = building.getBoundingBox();
        return OceanGen.hash(0x0E7E1A, bb.minX(), bb.minY(), bb.minZ(), 7);
    }

    /** Which wing has fallen in: the left (x 0..24) or the right (x 33..57). */
    public static boolean leftWingCollapsed(StructurePiece building) {
        return (seed(building) & 1) == 0;
    }

    /** The towers at the building's four corners (local x, z of their 3 x 3 footprints' first corner) and their heights. */
    public static final int[][] TOWERS = {{1, 1}, {SIZE - 4, 1}, {1, SIZE - 4}, {SIZE - 4, SIZE - 4}};

    static int towerHeight(StructurePiece building, int i) {
        boolean fallenWing = i < 2 && (i == 0) == leftWingCollapsed(building);
        return fallenWing ? 5 + (int) (OceanGen.rnd(seed(building), i, 0, 0, 31) * 3) : 14 + (int) (OceanGen.rnd(seed(building), i, 0, 0, 32) * 6);
    }

    public static void apply(StructurePiece building, WorldGenLevel level, BoundingBox clip) {
        MonumentRework.P w = new MonumentRework.P(building, level, clip);
        long seed = seed(building);
        // the part of the building in this chunk (local), so nothing scans more than it must
        int x0 = SIZE, x1 = -1, z0 = SIZE, z1 = -1;
        for (int x = 0; x < SIZE; x++) {
            for (int z = 0; z < SIZE; z++) {
                if (clip.isInside(w.at(x, 0, z))) {
                    x0 = Math.min(x0, x);
                    x1 = Math.max(x1, x);
                    z0 = Math.min(z0, z);
                    z1 = Math.max(z1, z);
                }
            }
        }
        if (x1 < 0) {
            return;
        }
        collapse(building, w, seed, x0, x1, z0, z1);
        towers(building, w, seed);
        brokenSpires(w, seed);
        int[][] top = new int[x1 - x0 + 1][z1 - z0 + 1];
        for (int x = x0; x <= x1; x++) {
            for (int z = z0; z <= z1; z++) {
                top[x - x0][z - z0] = topOf(w, x, z);
            }
        }
        OceanGen.Noises n = OceanGen.noises(level.getSeed());
        for (int x = x0; x <= x1; x++) {
            for (int z = z0; z <= z1; z++) {
                int t = top[x - x0][z - z0];
                if (t < 0) {
                    continue;
                }
                BlockPos wp = w.at(x, t, z);
                surface(w, seed, n, x, t, z, wp);
                walls(w, seed, n, x, z, t, top, x0, z0);
            }
        }
    }

    /** The highest solid local y of a column (-1 if it is all water). */
    private static int topOf(MonumentRework.P w, int x, int z) {
        for (int y = TOP; y >= 0; y--) {
            BlockState s = w.get(x, y, z);
            if (!MonumentRework.open(s) && s.getFluidState().isEmpty() || s.is(Blocks.SEA_LANTERN)) {
                return y;
            }
        }
        return -1;
    }

    private static boolean prismarine(BlockState s) {
        return s.is(Blocks.PRISMARINE) || s.is(Blocks.PRISMARINE_BRICKS) || s.is(Blocks.DARK_PRISMARINE);
    }

    // ============================================================================================ the fallen wing

    /** The outer front corner of one wing has fallen in: blocks above a jagged slope gone, rubble on the floor. */
    private static void collapse(StructurePiece building, MonumentRework.P w, long seed, int x0, int x1, int z0, int z1) {
        boolean left = leftWingCollapsed(building);
        int cx = left ? 0 : SIZE - 1;
        for (int x = Math.max(x0, left ? 0 : 33); x <= Math.min(x1, left ? 24 : SIZE - 1); x++) {
            for (int z = z0; z <= Math.min(z1, 22); z++) {
                double d = Math.sqrt((x - cx) * (x - cx) + z * z);
                if (d > 19) {
                    continue;
                }
                double cut = 0.5 + Math.max(0, d - 6) * 0.6 + (OceanGen.rnd(seed, x, 0, z, 11) - 0.5) * 3.0;
                for (int y = Math.max(1, (int) Math.ceil(cut)); y <= TOP; y++) {
                    BlockState s = w.get(x, y, z);
                    if (prismarine(s) || s.is(Blocks.SEA_LANTERN) || s.is(Blocks.WET_SPONGE)) {
                        w.clear(x, y, z);
                    }
                }
                // rubble where it came down: on the floor of the broken part and round its foot
                if (d < 15 && OceanGen.rnd(seed, x, 1, z, 12) < 0.3) {
                    for (int y = 1; y <= 8; y++) {
                        BlockState s = w.get(x, y, z), below = w.get(x, y - 1, z);
                        if (MonumentRework.open(s) && !MonumentRework.open(below)) {
                            w.set(x, y, z, rubble(seed, x, y, z, w.wet(x, y, z)));
                            if (OceanGen.rnd(seed, x, y, z, 13) < 0.25 && MonumentRework.open(w.get(x, y + 1, z))) {
                                w.set(x, y + 1, z, rubble(seed, x, y + 1, z, w.wet(x, y + 1, z)));
                            }
                            break;
                        }
                    }
                }
            }
        }
    }

    /** A fallen block: prismarine, its bricks, dark prismarine, or a broken slab or stair, all waterlogged where they can be. */
    static BlockState rubble(long seed, int x, int y, int z, boolean wet) {
        float r = OceanGen.rnd(seed, x, y, z, 14);
        Direction facing = Direction.Plane.HORIZONTAL.getRandomDirection(net.minecraft.util.RandomSource.create(OceanGen.hash(seed, x, y, z, 15)));
        if (r < 0.25f) {
            return Blocks.PRISMARINE_BRICK_SLAB.defaultBlockState().setValue(SlabBlock.WATERLOGGED, wet);
        }
        if (r < 0.45f) {
            return Blocks.PRISMARINE_STAIRS.defaultBlockState().setValue(StairBlock.FACING, facing).setValue(StairBlock.WATERLOGGED, wet);
        }
        if (r < 0.6f) {
            return Blocks.DARK_PRISMARINE_SLAB.defaultBlockState().setValue(SlabBlock.WATERLOGGED, wet);
        }
        return r < 0.8f ? GRAY : r < 0.92f ? BRICKS : DARK;
    }

    // ============================================================================================ towers and spires

    /** Four broken towers at the corners: 3 x 3 brick shafts with dark bands, glowing windows and jagged, snapped tops. */
    private static void towers(StructurePiece building, MonumentRework.P w, long seed) {
        for (int i = 0; i < TOWERS.length; i++) {
            int tx = TOWERS[i][0], tz = TOWERS[i][1], h = towerHeight(building, i);
            for (int x = tx; x < tx + 3; x++) {
                for (int z = tz; z < tz + 3; z++) {
                    boolean mid = x == tx + 1 && z == tz + 1;
                    boolean faceMid = (x == tx + 1) != (z == tz + 1);
                    int col = h - (mid ? 0 : (int) (OceanGen.rnd(seed, x, i, z, 21) * 4));   // a ragged break
                    for (int y = 0; y <= col; y++) {
                        BlockState s = y % 5 == 4 ? DARK : BRICKS;
                        if (faceMid && (y == 7 || y == 12) && y < col) {
                            s = LANTERN;   // a window on each face
                        }
                        if (mid && y > 2) {
                            w.clear(x, y, z);   // hollow above its foot: a broken shaft open to the sea
                            continue;
                        }
                        w.set(x, y, z, s);
                    }
                }
            }
            // a few of its blocks lie at its foot
            for (int k = 0; k < 5; k++) {
                int x = tx - 2 + (int) (OceanGen.rnd(seed, i, k, 0, 22) * 7), z = tz - 2 + (int) (OceanGen.rnd(seed, i, k, 1, 22) * 7);
                if (x < 0 || z < 0 || x >= SIZE || z >= SIZE) {
                    continue;
                }
                int t = topOf(w, x, z);
                if (t >= 0 && t < TOP && MonumentRework.open(w.get(x, t + 1, z))) {
                    w.set(x, t + 1, z, rubble(seed, x, t + 1, z, w.wet(x, t + 1, z)));
                }
            }
        }
    }

    /** Two of the four spires on the roof (round the top lamps) are snapped off. */
    private static void brokenSpires(MonumentRework.P w, long seed) {
        int[][] spires = {{25, 25}, {32, 25}, {25, 32}, {32, 32}};
        int keep = (int) Math.floorMod(seed >>> 8, 4);
        for (int i = 0; i < 4; i++) {
            if (i == keep || i == (keep + 2) % 4) {
                continue;
            }
            int sx = spires[i][0], sz = spires[i][1], dx = sx < 28 ? 1 : -1, dz = sz < 28 ? 1 : -1;
            int from = 17 + (int) (OceanGen.rnd(seed, sx, 0, sz, 23) * 2);
            for (int x = Math.min(sx, sx + 2 * dx); x <= Math.max(sx, sx + 2 * dx); x++) {
                for (int z = Math.min(sz, sz + 2 * dz); z <= Math.max(sz, sz + 2 * dz); z++) {
                    for (int y = from; y <= 21; y++) {
                        BlockState s = w.get(x, y, z);
                        if (prismarine(s) || s.is(Blocks.SEA_LANTERN)) {
                            w.clear(x, y, z);
                        }
                    }
                }
            }
        }
    }

    // ============================================================================================ coral, kelp, windows

    /** Coral patches crust the tops, each patch one kind; kelp rises from the arches and ledges; pickles glow in the coral. */
    private static void surface(MonumentRework.P w, long seed, OceanGen.Noises n, int x, int t, int z, BlockPos wp) {
        BlockState s = w.get(x, t, z);
        if (t >= TOP || !MonumentRework.open(w.get(x, t + 1, z)) || !w.wet(x, t + 1, z)) {
            return;
        }
        double patch = n.at(5, wp.getX(), wp.getZ(), 0.09) + 0.35 * n.at(6, wp.getX(), wp.getZ(), 0.3);
        int kind = Math.floorMod((int) Math.floor((n.at(7, wp.getX(), wp.getZ(), 0.035) + 1.0) * 3.0), CORAL.length);
        float r = OceanGen.rnd(seed, x, t, z, 31);
        boolean entrance = x >= 22 && x <= 35 && z <= 21;
        if (prismarine(s) && patch > 0.15) {
            w.set(x, t, z, CORAL[kind][0].defaultBlockState());
            if (r < 0.45f) {
                w.set(x, t + 1, z, CORAL[kind][r < 0.22f ? 1 : 2].defaultBlockState());
            } else if (r < 0.53f) {
                w.set(x, t + 1, z, Blocks.SEA_PICKLE.defaultBlockState().setValue(SeaPickleBlock.PICKLES, 1 + (int) (r * 100) % 4));
            }
            return;
        }
        float kelp = entrance ? 0.3f : 0.045f;
        if (r < kelp && s.isFaceSturdy(w.level, wp, Direction.UP) && !s.is(Blocks.MAGMA_BLOCK)) {
            int h = 3 + (int) (OceanGen.rnd(seed, x, t, z, 32) * (entrance ? 12 : 8));
            int seaTop = MonumentRework.seaLevel(w.level) - 2 - wp.getY();
            h = Math.min(h, seaTop);
            for (int k = 1; k <= h; k++) {
                if (!MonumentRework.open(w.get(x, t + k, z)) && t + k <= TOP) {
                    break;
                }
                BlockState kb = k == h ? Blocks.KELP.defaultBlockState().setValue(KelpBlock.AGE, 20 + (int) (r * 100) % 5)
                        : Blocks.KELP_PLANT.defaultBlockState();
                setAbove(w, x, t + k, z, kb);
            }
        }
    }

    /** Above the building's own height (kelp reaching up) writes straight to the world, still clipped to the chunk. */
    private static void setAbove(MonumentRework.P w, int x, int y, int z, BlockState s) {
        if (y <= TOP) {
            w.set(x, y, z, s);
            return;
        }
        BlockPos q = w.at(x, y, z);
        if (w.clip.isInside(q) && MonumentRework.open(w.level.getBlockState(q))) {
            w.level.setBlock(q, s, OceanGen.FLAGS);
        }
    }

    /** Outer faces of the walls: sea-lantern windows in rows, and coral fans growing out of them here and there. */
    private static void walls(MonumentRework.P w, long seed, OceanGen.Noises n, int x, int z, int t, int[][] top, int x0, int z0) {
        for (int y = 1; y < t; y++) {
            BlockState s = w.get(x, y, z);
            if (!prismarine(s)) {
                continue;
            }
            for (Direction d : Direction.Plane.HORIZONTAL) {
                int nx = x + d.getStepX(), nz = z + d.getStepZ();
                if (!MonumentRework.open(w.get(nx, y, nz)) || !w.wet(nx, y, nz) || !outside(w, nx, y, nz, top, x0, z0)) {
                    continue;
                }
                int along = d.getAxis() == Direction.Axis.X ? z : x;
                if (y >= 2 && Math.floorMod(y, 4) == 2 && Math.floorMod(along, 4) == 1) {
                    w.set(x, y, z, LANTERN);   // a window
                    break;
                }
                float r = OceanGen.rnd(seed, x * 4 + d.get2DDataValue(), y, z, 41);
                if (r < 0.035f) {
                    BlockPos wp = w.at(x, y, z);
                    int kind = Math.floorMod((int) Math.floor((n.at(7, wp.getX(), wp.getZ(), 0.035) + 1.0) * 3.0), CORAL.length);
                    Direction out = worldDirection(w, d);
                    w.set(nx, y, nz, CORAL[kind][3].defaultBlockState().setValue(BaseCoralWallFanBlock.FACING, out)
                            .setValue(BlockStateProperties.WATERLOGGED, true));
                    break;
                }
            }
        }
    }

    /** Is the water at (x, y, z) open sea, outside the building (above its column's top, or beyond its walls)? */
    private static boolean outside(MonumentRework.P w, int x, int y, int z, int[][] top, int x0, int z0) {
        if (x < 0 || z < 0 || x >= SIZE || z >= SIZE) {
            return true;
        }
        int i = x - x0, k = z - z0;
        int t = i >= 0 && k >= 0 && i < top.length && k < top[0].length ? top[i][k] : topOf(w, x, z);
        return y > t;
    }

    /** A direction in the building's frame, in the world (as P maps x and z). */
    static Direction worldDirection(MonumentRework.P w, Direction local) {
        BlockPos a = w.at(0, 0, 0), b = w.at(local.getStepX(), 0, local.getStepZ());
        return Direction.fromDelta(b.getX() - a.getX(), 0, b.getZ() - a.getZ());
    }
}
