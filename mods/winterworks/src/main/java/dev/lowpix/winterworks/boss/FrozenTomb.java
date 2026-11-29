package dev.lowpix.winterworks.boss;

import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWEntities;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.SkullBlock;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Builds a frozen den, the Frost Mauler's tomb (docs/COLD_UPDATE.md sections 5 and 7, ROUND_2.md 5). Laid out along a
 * random compass direction `u` (with `p` across it), all of it within {@link #REACH} blocks of `centre`:
 * <ul>
 * <li>the <b>boss chamber</b> (centred {@link #BOSS_OFFSET} blocks behind `centre`, about 29 x 32 and 10-11 high): a
 *     flattened dome coated in packed ice, blue ice and snow, icicles under its roof, ice spikes on its floor, two
 *     standing pillars of old stone and two collapsed ones (a stump and its drums lying in the snow), and in its heart
 *     the huge block of ancient ice with spikes radiating out of it, a dormant Frost Mauler frozen inside. Against the
 *     far wall stands the <b>den chest</b> ({@link DenChest}: its ceiling is a trap), bones heaped round it;</li>
 * <li>the <b>ice cavern antechamber</b> in front (about 18 x 24, 7-8 high), joined to the chamber by a wide arch:
 *     spikes, blue ice, a thicket of icicles, and the tunnel out to the caves;</li>
 * <li>a tall <b>grotto</b> off the antechamber with a <b>frozen waterfall</b> pouring down its back wall into a frozen
 *     pool, and a low <b>bone niche</b> off the chamber's other side;</li>
 * <li><b>bones</b> everywhere: bone blocks heaped and fallen, skulls.</li>
 * </ul>
 * The floor is more than three times the old single chamber's.
 *
 * <p>Works both during world generation (a structure piece's postProcess passes a {@link WorldGenRegion}; writes stay
 * inside the chunks it may touch, so call it from the chunk holding `centre`) and in a live {@link ServerLevel}.
 * `centre` is on the floor (the lowest air layer).
 */
public final class FrozenTomb {
    /** The boss chamber's nominal radius across `u` (it wobbles by a block or so). */
    public static final int RADIUS = 16;
    /** Nothing is built further than this from `centre` (in x or z): a chunk's middle plus its neighbours. */
    public static final int REACH = 23;
    /** The boss chamber's centre (and the Mauler) is this far behind `centre`, along -u. */
    public static final int BOSS_OFFSET = 6;

    private FrozenTomb() {}

    /** Carve the den around `centre`, raise the ancient-ice block with spikes and freeze a dormant Frost Mauler inside. */
    public static void build(WorldGenLevel level, BlockPos centre, RandomSource random) {
        new Builder(level, centre, random).run();
    }

    /** The den's floor area (cells inside it at floor level) for this random seed, without building anything. */
    public static int floorArea(RandomSource random) {
        Builder b = new Builder(null, BlockPos.ZERO, random);
        int n = 0;
        for (int dx = -REACH; dx <= REACH; dx++) {
            for (int dz = -REACH; dz <= REACH; dz++) {
                if (b.interior(dx, 0, dz)) {
                    n++;
                }
            }
        }
        return n;
    }

    /** A dome-shaped room in (u, p) coordinates: centre, radii along u and p, height, and its own wobble. */
    private record Room(double cu, double cp, double ru, double rp, double h, double[] ph) {
        boolean inside(double U, double P, int dy) {
            if (dy < 0) {
                return false;
            }
            double du = U - cu, dp = P - cp;
            double ang = Math.atan2(dp, du);
            double wob = 1 + 0.07 * Math.sin(3 * ang + ph[0]) + 0.05 * Math.sin(5 * ang + ph[1]) + 0.035 * Math.sin(2 * ang + dy * 0.5 + ph[2]);
            double hh = h * (1 + 0.1 * Math.sin(du * 0.35 + ph[3]) * Math.cos(dp * 0.3 + ph[4]));
            return (du * du) / (ru * ru * wob * wob) + (dp * dp) / (rp * rp * wob * wob) + (double) (dy * dy) / (hh * hh) < 1.0;
        }
    }

    private static final class Builder {
        private static final BlockState AIR = Blocks.AIR.defaultBlockState();
        private static final BlockState PACKED = Blocks.PACKED_ICE.defaultBlockState();
        private static final BlockState BLUE = Blocks.BLUE_ICE.defaultBlockState();
        private static final BlockState ICE = Blocks.ICE.defaultBlockState();
        private static final BlockState SNOW = Blocks.SNOW_BLOCK.defaultBlockState();
        private static final BlockState ANCIENT = WWBlocks.ANCIENT_ICE.defaultBlockState();

        final WorldGenLevel level;
        final BlockPos c;
        final RandomSource rnd;
        final int pad = 3, hMax;
        final int ux, uz, px, pz, side;
        final Room boss, ante, grotto, niche;
        final List<Room> rooms = new ArrayList<>();
        final boolean[][][] inside;
        final int sx, sy, sz, ext;
        final Set<BlockPos> ancient = new HashSet<>();
        final Set<Long> keepClear = new HashSet<>();
        final ChunkPos region;
        final int bx, bz;   // the boss chamber's centre (offset from c)

        Builder(WorldGenLevel level, BlockPos centre, RandomSource random) {
            this.level = level;
            this.c = centre;
            this.rnd = random;
            Direction d = Direction.Plane.HORIZONTAL.getRandomDirection(random);
            ux = d.getStepX();
            uz = d.getStepZ();
            px = -uz;
            pz = ux;
            side = random.nextBoolean() ? 1 : -1;
            boss = room(-BOSS_OFFSET, 0, 14.5, RADIUS, 10 + random.nextInt(2));
            ante = room(12, 0, 9, 12, 7 + random.nextInt(2));
            grotto = room(8, side * 14.5, 6, 7, 9);
            niche = room(-12, -side * 15.5, 5.5, 6, 6);
            rooms.add(boss);
            rooms.add(ante);
            rooms.add(grotto);
            rooms.add(niche);
            hMax = 13;
            bx = -BOSS_OFFSET * ux;
            bz = -BOSS_OFFSET * uz;
            ext = REACH;
            sx = sz = 2 * ext + 1;
            sy = hMax + 2 * pad + 1;
            inside = new boolean[sx][sy][sz];
            region = level instanceof WorldGenRegion wgr ? wgr.getCenter() : null;
        }

        Room room(double cu, double cp, double ru, double rp, double h) {
            double[] ph = new double[5];
            for (int i = 0; i < ph.length; i++) {
                ph[i] = rnd.nextDouble() * Math.PI * 2;
            }
            return new Room(cu, cp, ru, rp, h, ph);
        }

        // ------------------------------------------------------------------- world access (kept inside what we may touch)

        boolean canWrite(BlockPos p) {
            if (level.isOutsideBuildHeight(p)) {
                return false;
            }
            if (Math.abs(p.getX() - c.getX()) > REACH || Math.abs(p.getZ() - c.getZ()) > REACH) {
                return false;
            }
            if (region != null) {
                return Math.abs((p.getX() >> 4) - region.x) <= 1 && Math.abs((p.getZ() >> 4) - region.z) <= 1;
            }
            return level.hasChunkAt(p);
        }

        BlockState get(BlockPos p) {
            return canWrite(p) ? level.getBlockState(p) : Blocks.STONE.defaultBlockState();
        }

        void set(BlockPos p, BlockState s) {
            if (canWrite(p)) {
                level.setBlock(p, s, Block.UPDATE_CLIENTS);
            }
        }

        BlockPos at(int dx, int dy, int dz) {
            return c.offset(dx, dy, dz);
        }

        /** (U, P) of a block offset. */
        double U(int dx, int dz) {
            return dx * ux + dz * uz;
        }

        double P(int dx, int dz) {
            return dx * px + dz * pz;
        }

        /** Block offset (dx, dz) of a point (U, P), rounded. */
        int dxOf(double U, double P) {
            return (int) Math.round(U * ux + P * px);
        }

        int dzOf(double U, double P) {
            return (int) Math.round(U * uz + P * pz);
        }

        boolean in(int dx, int dy, int dz) {
            int ix = dx + ext, iy = dy + pad, iz = dz + ext;
            return ix >= 0 && iy >= 0 && iz >= 0 && ix < sx && iy < sy && iz < sz && inside[ix][iy][iz];
        }

        BlockState pick(BlockState a, int wa, BlockState b, int wb, BlockState cc, int wc) {
            int t = rnd.nextInt(wa + wb + wc);
            return t < wa ? a : t < wa + wb ? b : cc;
        }

        BlockState floorBlock() {
            return pick(SNOW, 5, PACKED, 3, BLUE, 1);
        }

        BlockState wallBlock() {
            return pick(PACKED, 6, BLUE, 2, SNOW, 2);
        }

        BlockState ceilingBlock() {
            return pick(PACKED, 6, BLUE, 3, SNOW, 1);
        }

        // ------------------------------------------------------------------- shape

        /** The rooms, plus a wide low arch from the chamber into the antechamber. */
        boolean interior(int dx, int dy, int dz) {
            double U = U(dx, dz), P = P(dx, dz);
            for (Room r : rooms) {
                if (r.inside(U, P, dy)) {
                    return true;
                }
            }
            // the arch: from the chamber's front wall through to the antechamber, rounded at the top
            if (dy >= 0 && U > 0 && U < 8 && Math.abs(P) < 4.5 && dy < 7 - Math.abs(P) * 0.6) {
                return true;
            }
            // the grotto's mouth and the niche's: short low passages
            if (dy >= 0 && dy < 5 && Math.abs(U - 9) < 2.6 && P * side > 6 && P * side < 11) {
                return true;
            }
            return dy >= 0 && dy < 4 && Math.abs(U + 10) < 2.2 && -P * side > 8 && -P * side < 13;
        }

        void run() {
            for (int dx = -ext; dx <= ext; dx++) {
                for (int dy = -pad; dy <= hMax + pad; dy++) {
                    for (int dz = -ext; dz <= ext; dz++) {
                        inside[dx + ext][dy + pad][dz + ext] = interior(dx, dy, dz);
                    }
                }
            }
            carve();
            coat();
            tunnel();
            floorSnow();
            iceSpikes();
            pillars();
            waterfall();
            ancientBlock();
            hollow();
            denChest();
            bones();
            icicles();
            mauler();
        }

        /** Everything inside goes (stone, ore, water, lava, caves' clutter). */
        void carve() {
            for (int dx = -ext; dx <= ext; dx++) {
                for (int dy = 0; dy <= hMax + pad; dy++) {
                    for (int dz = -ext; dz <= ext; dz++) {
                        if (in(dx, dy, dz)) {
                            set(at(dx, dy, dz), AIR);
                        }
                    }
                }
            }
        }

        /** Walls, floor and roof get a skin of ice and snow; fluids leaking in are frozen; the floor is made solid. */
        void coat() {
            for (int dx = -ext + 1; dx < ext; dx++) {
                for (int dy = -pad + 1; dy < hMax + pad; dy++) {
                    for (int dz = -ext + 1; dz < ext; dz++) {
                        if (in(dx, dy, dz)) {
                            continue;
                        }
                        boolean near = false;
                        for (int ox = -1; ox <= 1 && !near; ox++) {
                            for (int oy = -1; oy <= 1 && !near; oy++) {
                                for (int oz = -1; oz <= 1 && !near; oz++) {
                                    near = in(dx + ox, dy + oy, dz + oz);
                                }
                            }
                        }
                        BlockPos p = at(dx, dy, dz);
                        BlockState s = get(p);
                        if (near) {
                            if (dy < 0) {
                                set(p, floorBlock());   // the floor is always there
                            } else if (!s.isAir()) {
                                set(p, dy > 5 ? ceilingBlock() : wallBlock());
                            }
                        } else if (!s.getFluidState().isEmpty()) {
                            set(p, PACKED);   // seal water and lava out
                        } else if (dy < 0 && in(dx, 0, dz) && s.isAir()) {
                            set(p, PACKED);   // no holes under the floor
                        }
                    }
                }
            }
            for (int dx = -ext; dx <= ext; dx++) {   // a second floor layer over caves below
                for (int dz = -ext; dz <= ext; dz++) {
                    if (in(dx, 0, dz) && get(at(dx, -2, dz)).isAir()) {
                        set(at(dx, -2, dz), PACKED);
                    }
                }
            }
        }

        /** A tunnel out of the antechamber's far side (away from the grotto), as far as the first cave. */
        void tunnel() {
            double a = (rnd.nextDouble() - 0.5) * 0.9;   // roughly across u, on the side away from the grotto
            double du = Math.sin(a), dp = -side * Math.cos(a);
            int found = 0;
            for (double t = ante.rp() - 2; t <= ante.rp() + 7 && found < 2; t += 0.5) {
                boolean hitAir = false;
                for (int w = -1; w <= 1; w++) {
                    for (int y = 0; y <= 2; y++) {
                        if (Math.abs(w) == 1 && y == 2) {
                            continue;   // rounded corners
                        }
                        double U = ante.cu() + du * t - dp * w, P = ante.cp() + dp * t + du * w;
                        int dx = dxOf(U, P), dz = dzOf(U, P);
                        keepClear.add(BlockPos.asLong(dx, 0, dz));
                        if (in(dx, y, dz)) {
                            continue;
                        }
                        BlockPos p = at(dx, y, dz);
                        BlockState s = get(p);
                        if (s.isAir()) {
                            if (t > ante.rp() && y == 1 && w == 0) {
                                hitAir = true;
                            }
                        } else if (s.getFluidState().isEmpty()) {
                            set(p, AIR);
                        }
                    }
                }
                if (hitAir) {
                    found++;
                }
            }
        }

        /** Drifts of snow on the floor (not in the middle of the chamber, where the tomb ice stands). */
        void floorSnow() {
            for (int dx = -ext; dx <= ext; dx++) {
                for (int dz = -ext; dz <= ext; dz++) {
                    int ox = dx - bx, oz = dz - bz;
                    if (!in(dx, 0, dz) || ox * ox + oz * oz < 30 || rnd.nextFloat() > 0.35f) {
                        continue;
                    }
                    BlockPos p = at(dx, 0, dz);
                    if (get(p).isAir() && get(p.below()).isFaceSturdy(level, p.below(), Direction.UP)) {
                        set(p, Blocks.SNOW.defaultBlockState().setValue(SnowLayerBlock.LAYERS, 1 + rnd.nextInt(3)));
                    }
                }
            }
        }

        /** Spikes of packed and blue ice rising from the floor near each room's walls, and a few hanging from its roof. */
        void iceSpikes() {
            for (Room r : rooms) {
                double area = r.ru() * r.rp();
                int n = (int) (area / 18) + rnd.nextInt(3);
                if (r == ante) {
                    n += 4;   // the ice cavern: a thicket of spikes
                }
                for (int i = 0; i < n; i++) {
                    double a = rnd.nextDouble() * Math.PI * 2, k = 0.55 + rnd.nextDouble() * 0.3;
                    double U = r.cu() + Math.cos(a) * r.ru() * k, P = r.cp() + Math.sin(a) * r.rp() * k;
                    if (r == boss && Math.cos(a) > 0.6) {
                        continue;   // keep the arch into the antechamber open
                    }
                    int sxx = dxOf(U, P), szz = dzOf(U, P);
                    if (keepClear.contains(BlockPos.asLong(sxx, 0, szz))) {
                        continue;
                    }
                    cone(sxx, 0, szz, 3 + rnd.nextInt(r == ante ? 3 : 4), 1.1 + rnd.nextDouble() * 0.6, 1);
                }
                int m = 1 + (int) (area / 40) + rnd.nextInt(3);
                for (int i = 0; i < m; i++) {
                    double a = rnd.nextDouble() * Math.PI * 2, k = 0.25 + rnd.nextDouble() * 0.45;
                    int sxx = dxOf(r.cu() + Math.cos(a) * r.ru() * k, r.cp() + Math.sin(a) * r.rp() * k);
                    int szz = dzOf(r.cu() + Math.cos(a) * r.ru() * k, r.cp() + Math.sin(a) * r.rp() * k);
                    int top = hMax;
                    while (top > 2 && !in(sxx, top, szz)) {
                        top--;
                    }
                    cone(sxx, top, szz, 2 + rnd.nextInt(3), 0.9 + rnd.nextDouble() * 0.5, -1);
                }
            }
        }

        /** A cone of ice from (bx, by, bz), `height` blocks up (dir 1) or down (dir -1). Only fills the den. */
        void cone(int cx, int by, int cz, int height, double base, int dir) {
            for (int k = 0; k < height; k++) {
                double rad = base * (1.0 - (double) k / height) + 0.2;
                int y = by + k * dir;
                int ir = (int) Math.ceil(rad);
                for (int ox = -ir; ox <= ir; ox++) {
                    for (int oz = -ir; oz <= ir; oz++) {
                        if (ox * ox + oz * oz <= rad * rad && in(cx + ox, y, cz + oz)) {
                            set(at(cx + ox, y, cz + oz), ox == 0 && oz == 0 ? BLUE : (rnd.nextInt(4) == 0 ? BLUE : PACKED));
                        }
                    }
                }
            }
        }

        /**
         * Four old stone pillars round the chamber, on the diagonals (clear of the arch, the chest and the tomb ice): two
         * still hold up the roof, crusted with ice; two have fallen, leaving a broken stump and their drums lying in the
         * snow.
         */
        void pillars() {
            int fallen = rnd.nextInt(4);
            for (int i = 0; i < 4; i++) {
                double a = Math.PI / 4 + i * Math.PI / 2 + (rnd.nextDouble() - 0.5) * 0.25;
                double U = boss.cu() + Math.cos(a) * boss.ru() * 0.68, P = boss.cp() + Math.sin(a) * boss.rp() * 0.68;
                int cx = dxOf(U, P), cz = dzOf(U, P);
                boolean down = i == fallen || i == (fallen + 2) % 4;
                int top = hMax;
                while (top > 2 && !in(cx, top, cz)) {
                    top--;
                }
                int height = down ? 2 + rnd.nextInt(2) : top + 1;
                for (int y = -1; y < height; y++) {
                    for (int ox = -1; ox <= 1; ox++) {
                        for (int oz = -1; oz <= 1; oz++) {
                            boolean corner = ox != 0 && oz != 0;
                            if (corner && y > 0 && y < height - 1) {
                                continue;   // a round-ish shaft; square base and capital
                            }
                            if (!in(cx + ox, Math.max(y, 0), cz + oz) && y >= 0) {
                                continue;
                            }
                            set(at(cx + ox, y, cz + oz), stone(y, height, down));
                        }
                    }
                }
                if (!down) {
                    for (int y = 1; y < height - 1; y++) {   // ice crusting up one side
                        if (rnd.nextInt(3) > 0) {
                            int ox = rnd.nextInt(3) - 1, oz = ox == 0 ? (rnd.nextBoolean() ? 2 : -2) : 0;
                            if (ox != 0) {
                                ox *= 2;
                            }
                            if (in(cx + ox, y, cz + oz)) {
                                set(at(cx + ox, y, cz + oz), rnd.nextInt(3) == 0 ? BLUE : PACKED);
                            }
                        }
                    }
                    continue;
                }
                // the fallen drums: a line of stone lying on the floor, pointing away from the stump
                double fa = a + (rnd.nextDouble() - 0.5) * 1.2;
                int len = 4 + rnd.nextInt(3);
                for (int k = 2; k < 2 + len; k++) {
                    double fU = U + Math.cos(fa) * k, fP = P + Math.sin(fa) * k;
                    int fx = dxOf(fU, fP), fz = dzOf(fU, fP);
                    if (!in(fx, 0, fz) || keepClear.contains(BlockPos.asLong(fx, 0, fz)) || nearBoss(fx, fz, 7)) {
                        break;
                    }
                    set(at(fx, 0, fz), k % 3 == 0 ? Blocks.CRACKED_STONE_BRICKS.defaultBlockState() : Blocks.STONE_BRICKS.defaultBlockState());
                    if (k % 2 == 0 && in(fx, 1, fz)) {
                        set(at(fx, 1, fz), Blocks.SNOW.defaultBlockState().setValue(SnowLayerBlock.LAYERS, 1 + rnd.nextInt(2)));
                    }
                }
            }
        }

        BlockState stone(int y, int height, boolean broken) {
            if (y <= 0 || (!broken && y == height - 1)) {
                return Blocks.CHISELED_STONE_BRICKS.defaultBlockState();
            }
            if (broken && y == height - 1) {
                return Blocks.CRACKED_STONE_BRICKS.defaultBlockState();
            }
            int t = rnd.nextInt(6);
            return t == 0 ? Blocks.CRACKED_STONE_BRICKS.defaultBlockState() : t == 1 ? PACKED : Blocks.STONE_BRICKS.defaultBlockState();
        }

        boolean nearBoss(int dx, int dz, int r) {
            int ox = dx - bx, oz = dz - bz;
            return ox * ox + oz * oz < r * r;
        }

        /**
         * The frozen waterfall: on the grotto's back wall a sheet of ice pours from the roof to the floor, bulging at the
         * bottom, and spreads into a frozen pool; icicles fringe its lip.
         */
        void waterfall() {
            double wallP = grotto.cp() + side * grotto.rp();
            for (int w = -2; w <= 2; w++) {
                double U = grotto.cu() + w;
                // step out from the grotto's middle to its back wall
                double P = grotto.cp();
                int cx = dxOf(U, P), cz = dzOf(U, P);
                for (double t = 0; t < grotto.rp() + 3; t += 0.5) {
                    int nx = dxOf(U, grotto.cp() + side * t), nz = dzOf(U, grotto.cp() + side * t);
                    if (!in(nx, 1, nz)) {
                        break;
                    }
                    cx = nx;
                    cz = nz;
                }
                int top = hMax;
                while (top > 0 && !in(cx, top, cz)) {
                    top--;
                }
                for (int y = 0; y <= top; y++) {
                    BlockState s = (w + y) % 4 == 0 ? PACKED : (Math.abs(w) == 2 && y % 3 == 0) ? BLUE : ICE;
                    set(at(cx, y, cz), s);
                    if (y < 3 && Math.abs(w) < 2) {   // the bulge at the foot
                        int ix = dxOf(U, P(cx, cz) - side), iz = dzOf(U, P(cx, cz) - side);
                        if (in(ix, y, iz) && y < 2 - Math.abs(w) / 2 + 1) {
                            set(at(ix, y, iz), y == 0 ? PACKED : ICE);
                        }
                    }
                }
                if (in(cx, top, cz)) {
                    int ix = dxOf(U, P(cx, cz) - side), iz = dzOf(U, P(cx, cz) - side);
                    hang(ix, top, iz, 1 + rnd.nextInt(3));
                }
            }
            // the frozen pool: the floor in front of the falls is clear ice
            for (int du = -4; du <= 4; du++) {
                for (int dp = -1; dp <= 5; dp++) {
                    if (du * du / 16.0 + (dp - 2) * (dp - 2) / 9.0 > 1.0) {
                        continue;
                    }
                    double U = grotto.cu() + du, P = wallP - side * (dp + 2);
                    int fx = dxOf(U, P), fz = dzOf(U, P);
                    if (in(fx, 0, fz)) {
                        set(at(fx, -1, fz), ICE);
                        if (get(at(fx, 0, fz)).is(Blocks.SNOW)) {
                            set(at(fx, 0, fz), AIR);
                        }
                    }
                }
            }
        }

        /** An icicle `len` blocks long hanging down from (dx, top, dz), if there's a roof and room. */
        void hang(int dx, int top, int dz, int len) {
            BlockState tip = WWBlocks.ICICLE.defaultBlockState().setValue(IcicleBlock.TIP, true);
            BlockState base = WWBlocks.ICICLE.defaultBlockState().setValue(IcicleBlock.TIP, false);
            BlockPos roof = at(dx, top + 1, dz);
            BlockState rs = get(roof);
            if (rs.isAir() || !rs.isFaceSturdy(level, roof, Direction.DOWN)) {
                return;
            }
            int free = 0;
            while (free < len && top - free > 2 && get(at(dx, top - free, dz)).isAir()) {
                free++;
            }
            for (int k = 0; k < free; k++) {
                set(at(dx, top - k, dz), k == free - 1 ? tip : base);
            }
        }

        void placeAncient(int dx, int dy, int dz) {
            if (in(dx, dy, dz) || (dy < 0 && dy >= -1)) {
                BlockPos p = at(dx, dy, dz);
                if (canWrite(p)) {
                    set(p, ANCIENT);
                    ancient.add(p);
                }
            }
        }

        /** The huge irregular block of ancient ice in the chamber's middle, with spikes radiating out of it. */
        void ancientBlock() {
            double a = 3.6, b = 3.8, cy = 2.4;   // centred low: a broad base on the floor, ~6-7 tall
            double[] ph = boss.ph();
            for (int dx = -6; dx <= 6; dx++) {
                for (int dy = 0; dy <= 7; dy++) {
                    for (int dz = -6; dz <= 6; dz++) {
                        double wob = 0.12 * Math.sin(dx * 1.3 + ph[4]) + 0.1 * Math.cos(dz * 1.1 + dy * 0.7 + ph[0]);
                        double v = (dx * dx) / (a * a) + ((dy - cy) * (dy - cy)) / (b * b) + (dz * dz) / (a * a);
                        if (v < 1.0 + wob + (rnd.nextDouble() - 0.5) * 0.25) {
                            placeAncient(bx + dx, dy, bz + dz);
                        }
                    }
                }
            }
            for (int i = 0; i < 5; i++) {   // knobbly crystal lumps on its surface
                double t = rnd.nextDouble() * Math.PI * 2, e = rnd.nextDouble() * 0.9;
                int lx = (int) Math.round(Math.cos(t) * Math.cos(e) * a), lz = (int) Math.round(Math.sin(t) * Math.cos(e) * a);
                int ly = (int) Math.round(cy + Math.sin(e) * b);
                for (int ox = 0; ox <= 1; ox++) {
                    for (int oy = 0; oy <= 1; oy++) {
                        for (int oz = 0; oz <= 1; oz++) {
                            placeAncient(bx + lx + ox, ly + oy, bz + lz + oz);
                        }
                    }
                }
            }
            int n = 9 + rnd.nextInt(4);
            for (int i = 0; i < n; i++) {
                double yaw = i * Math.PI * 2 / n + (rnd.nextDouble() - 0.5) * 0.5;
                double pitch = i % 4 == 0 ? -0.12 : 0.15 + rnd.nextDouble() * 0.85;
                double len = 5.5 + rnd.nextDouble() * 3.5;
                double vx = Math.cos(yaw) * Math.cos(pitch), vy = Math.sin(pitch), vz = Math.sin(yaw) * Math.cos(pitch);
                for (double t = 2.0; t <= len; t += 0.35) {
                    double qx0 = bx + 0.5 + vx * t, qy0 = 3.0 + vy * t, qz0 = bz + 0.5 + vz * t;
                    double rad = Mth.lerp((t - 2.0) / (len - 2.0), 1.25, 0.2);
                    int ir = (int) Math.ceil(rad);
                    for (int ox = -ir; ox <= ir; ox++) {
                        for (int oy = -ir; oy <= ir; oy++) {
                            for (int oz = -ir; oz <= ir; oz++) {
                                int ix = (int) Math.floor(qx0) + ox, iy = (int) Math.floor(qy0) + oy, iz = (int) Math.floor(qz0) + oz;
                                double qx = ix + 0.5 - qx0, qy = iy + 0.5 - qy0, qz = iz + 0.5 - qz0;
                                if (qx * qx + qy * qy + qz * qz > rad * rad || !in(ix, iy, iz)) {
                                    continue;
                                }
                                BlockPos p = at(ix, iy, iz);
                                if (ancient.contains(p)) {
                                    continue;
                                }
                                if (t <= 5.0) {
                                    placeAncient(ix, iy, iz);   // the spike's root is part of the tomb
                                } else {
                                    set(p, rnd.nextInt(3) == 0 ? BLUE : PACKED);
                                }
                            }
                        }
                    }
                }
            }
        }

        /** Just enough room inside for the Mauler's body (it is frozen in, not crushed). */
        void hollow() {
            for (int dx = -1; dx <= 1; dx++) {
                for (int dy = 1; dy <= 4; dy++) {
                    for (int dz = -1; dz <= 1; dz++) {
                        BlockPos p = at(bx + dx, dy, bz + dz);
                        set(p, AIR);
                        ancient.remove(p);
                    }
                }
            }
        }

        /** The den chest against the chamber's far wall, facing the tomb, bones heaped beside it; its loot is a den's. */
        void denChest() {
            double U = boss.cu() - boss.ru() + 3.5, P = boss.cp() + (rnd.nextDouble() - 0.5) * 3;
            int cx = dxOf(U, P), cz = dzOf(U, P);
            for (int k = 0; k < 4 && !in(cx, 2, cz); k++) {   // step in until there's headroom
                U += 1;
                cx = dxOf(U, P);
                cz = dzOf(U, P);
            }
            for (int ox = -1; ox <= 1; ox++) {   // a clear nook round it, with packed ice underfoot
                for (int oz = -1; oz <= 1; oz++) {
                    for (int y = 0; y <= 2; y++) {
                        if (in(cx + ox, y, cz + oz)) {
                            set(at(cx + ox, y, cz + oz), AIR);
                        }
                    }
                    set(at(cx + ox, -1, cz + oz), PACKED);
                    keepClear.add(BlockPos.asLong(cx + ox, 0, cz + oz));
                }
            }
            Direction facing = Direction.fromDelta(ux, 0, uz);
            BlockPos p = at(cx, 0, cz);
            if (!canWrite(p) || facing == null) {
                return;
            }
            set(p, Blocks.CHEST.defaultBlockState().setValue(ChestBlock.FACING, facing));
            RandomizableContainer.setBlockEntityLootTable(level, rnd, p, DenChest.LOOT);
            for (int s = -1; s <= 1; s += 2) {   // bones heaped on either side, a skull on one heap
                int hx = dxOf(U, P + 2 * s), hz = dzOf(U, P + 2 * s);
                if (in(hx, 0, hz)) {
                    set(at(hx, 0, hz), bone());
                    if (s > 0 && in(hx, 1, hz)) {
                        set(at(hx, 1, hz), Blocks.SKELETON_SKULL.defaultBlockState().setValue(SkullBlock.ROTATION, rnd.nextInt(16)));
                    }
                }
            }
        }

        BlockState bone() {
            return Blocks.BONE_BLOCK.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.values()[rnd.nextInt(3)]);
        }

        /** Bones in every room: heaps of bone blocks, fallen long bones, skulls. */
        void bones() {
            for (Room r : rooms) {
                int n = 2 + (int) (r.ru() * r.rp() / 30);
                for (int i = 0; i < n; i++) {
                    double a = rnd.nextDouble() * Math.PI * 2, k = 0.3 + rnd.nextDouble() * 0.55;
                    double U = r.cu() + Math.cos(a) * r.ru() * k, P = r.cp() + Math.sin(a) * r.rp() * k;
                    int hx = dxOf(U, P), hz = dzOf(U, P);
                    if (!in(hx, 1, hz) || keepClear.contains(BlockPos.asLong(hx, 0, hz)) || (r == boss && nearBoss(hx, hz, 8))) {
                        continue;
                    }
                    BlockPos p = at(hx, 0, hz);
                    if (!get(p.below()).isFaceSturdy(level, p.below(), Direction.UP)) {
                        continue;
                    }
                    switch (rnd.nextInt(3)) {
                        case 0 -> {   // a heap
                            set(p, bone());
                            int ox = rnd.nextInt(3) - 1, oz = ox == 0 ? rnd.nextInt(3) - 1 : 0;
                            if (in(hx + ox, 0, hz + oz)) {
                                set(at(hx + ox, 0, hz + oz), bone());
                            }
                            if (rnd.nextBoolean() && in(hx, 1, hz)) {
                                set(at(hx, 1, hz), bone());
                            }
                        }
                        case 1 -> {   // a long bone lying in the snow
                            Direction.Axis ax = rnd.nextBoolean() ? Direction.Axis.X : Direction.Axis.Z;
                            BlockState lying = Blocks.BONE_BLOCK.defaultBlockState().setValue(RotatedPillarBlock.AXIS, ax);
                            for (int k2 = 0; k2 < 2 + rnd.nextInt(2); k2++) {
                                int fx = hx + (ax == Direction.Axis.X ? k2 : 0), fz = hz + (ax == Direction.Axis.Z ? k2 : 0);
                                if (in(fx, 0, fz) && !keepClear.contains(BlockPos.asLong(fx, 0, fz))) {
                                    set(at(fx, 0, fz), lying);
                                }
                            }
                        }
                        default -> set(p, Blocks.SKELETON_SKULL.defaultBlockState().setValue(SkullBlock.ROTATION, rnd.nextInt(16)));
                    }
                }
            }
        }

        /** Icicles hang from the roofs in ones, twos and threes (thickest in the ice cavern). */
        void icicles() {
            for (int dx = -ext; dx <= ext; dx++) {
                for (int dz = -ext; dz <= ext; dz++) {
                    boolean cavern = ante.inside(U(dx, dz), P(dx, dz), 0);
                    if (rnd.nextFloat() > (cavern ? 0.26f : 0.15f) || keepClear.contains(BlockPos.asLong(dx, 0, dz))) {
                        continue;
                    }
                    int top = hMax + 1;
                    while (top >= 0 && !in(dx, top, dz)) {
                        top--;
                    }
                    if (top < 4) {
                        continue;
                    }
                    hang(dx, top, dz, 1 + rnd.nextInt(3));
                }
            }
        }

        /** The Frost Mauler, frozen mid-roar in the heart of the ice. */
        void mauler() {
            ServerLevel sl = level.getLevel();
            BlockPos b = at(bx, 0, bz);
            FrostMaulerEntity m = WWEntities.FROST_MAULER.create(sl);
            if (m == null || !canWrite(b)) {
                return;
            }
            float yaw = rnd.nextFloat() * 360f;
            m.moveTo(b.getX() + 0.5, b.getY() + 1.15, b.getZ() + 0.5, yaw, 0f);
            m.setYHeadRot(yaw);
            m.setYBodyRot(yaw);
            BlockPos mp = m.blockPosition();
            int n = 0;
            for (BlockPos p : ancient) {
                if (Math.abs(p.getX() - mp.getX()) <= FrostMaulerEntity.TOMB_RADIUS && Math.abs(p.getY() - mp.getY()) <= FrostMaulerEntity.TOMB_RADIUS
                        && Math.abs(p.getZ() - mp.getZ()) <= FrostMaulerEntity.TOMB_RADIUS) {
                    n++;
                }
            }
            m.makeDormant(n);
            level.addFreshEntity(m);
        }
    }
}
