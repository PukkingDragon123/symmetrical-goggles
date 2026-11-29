package dev.lowpix.winterworks.boss;

import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWParticles;
import dev.lowpix.winterworks.registry.WWSounds;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Icicles that come down from a ceiling a moment after a warning (docs/COLD_UPDATE.md 6-7, ROUND_2.md 5): the Frost
 * Mauler's icicle rain, the den chest's trap and broken Ancient Ice all use it. Each drop is telegraphed: meltwater
 * drips and frost sifts from the spot on the ceiling, the ground under it cracks and a frost ring marks it, the ice
 * creaks; then an icicle hanging there breaks off (with everything below it), or a new one shears off the ceiling.
 * A drop may spare one entity (and what it owns): a tamed Mauler's rain never hits its owner.
 *
 * <p>Server only; nothing is saved (a drop lasts about a second). Each level keeps a short list, ticked once a tick.
 */
public final class IcicleFalls {
    /** How far up a ceiling is looked for, and how high an open-air icicle forms (only when asked). */
    public static final int MAX_UP = 16, OPEN_AIR = 12;
    private static final Map<ServerLevel, List<Drop>> PENDING = new WeakHashMap<>();

    private IcicleFalls() {}

    public static void init() {
        ServerTickEvents.END_WORLD_TICK.register(IcicleFalls::tick);
    }

    /** One icicle on its way: warning until `left` reaches `fallTicks`, then it falls and lands at `left` = 0. */
    private static final class Drop {
        final BlockPos from;
        final boolean existing;
        final double x, z, groundY;
        final BlockState ground;
        final int fallTicks, source;
        @Nullable
        final UUID spare;
        int left;

        Drop(BlockPos from, boolean existing, double x, double z, double groundY, BlockState ground, int fallTicks, int left,
             int source, @Nullable UUID spare) {
            this.from = from;
            this.existing = existing;
            this.x = x;
            this.z = z;
            this.groundY = groundY;
            this.ground = ground;
            this.fallTicks = fallTicks;
            this.left = left;
            this.source = source;
            this.spare = spare;
        }
    }

    /**
     * An icicle over `at` that lands about `landIn` ticks from now (at least its fall time). It drops from an icicle
     * already hanging over the spot, else shears off the ceiling there, else (with `openAir`) forms out of the cold
     * {@link #OPEN_AIR} blocks up. `source` tags it (an entity id, for {@link #count}/{@link #cancel}); `spare` is
     * never hit. Returns false when there is nothing to fall from or nothing to land on.
     */
    public static boolean schedule(ServerLevel sl, Vec3 at, int landIn, boolean openAir, int source, @Nullable UUID spare) {
        BlockPos.MutableBlockPos q = BlockPos.containing(at.x, at.y + 0.5, at.z).mutable();
        int down = 0;
        while (down < 8 && !sl.isOutsideBuildHeight(q) && sl.getBlockState(q).getCollisionShape(sl, q).isEmpty()) {
            q.move(Direction.DOWN);
            down++;
        }
        BlockState ground = sl.getBlockState(q);
        if (ground.getCollisionShape(sl, q).isEmpty()) {
            return false;   // nothing to land on
        }
        double groundY = q.getY() + ground.getCollisionShape(sl, q).max(Direction.Axis.Y);
        BlockPos.MutableBlockPos u = q.above().mutable();
        BlockPos from = null;
        boolean existing = false;
        double x = at.x, z = at.z;
        for (int up = 0; up < MAX_UP && !sl.isOutsideBuildHeight(u); up++, u.move(Direction.UP)) {
            BlockState s = sl.getBlockState(u);
            if (s.is(WWBlocks.ICICLE)) {
                BlockPos top = u.immutable();
                while (sl.getBlockState(top.above()).is(WWBlocks.ICICLE)) {
                    top = top.above();
                }
                from = top;
                existing = true;
                x = u.getX() + 0.5;
                z = u.getZ() + 0.5;
                break;
            }
            if (!s.getCollisionShape(sl, u).isEmpty()) {
                if (up >= 2) {
                    from = u.below().immutable();
                }
                break;
            }
            if (openAir && up == OPEN_AIR) {
                from = u.immutable();   // open air: it forms out of the cold
                break;
            }
        }
        if (from == null) {
            return false;
        }
        double fall = Math.max(0.5, (existing ? u.getY() : from.getY()) - groundY);
        int fallTicks = (int) Math.ceil(Math.sqrt(2 * fall / FallingIcicleEntity.GRAVITY));
        PENDING.computeIfAbsent(sl, k -> new ArrayList<>()).add(new Drop(from, existing, x, z, groundY, ground, fallTicks,
                Math.max(landIn, fallTicks + 1), source, spare));
        return true;
    }

    /**
     * Up to `n` icicles from the ceiling around `centre`: the first right over it, the rest scattered `minR`..`maxR`
     * blocks out, landing `firstIn` ticks from now and `stagger` ticks apart. Only where there is a ceiling. Returns
     * how many are coming.
     */
    public static int around(ServerLevel sl, Vec3 centre, int n, double minR, double maxR, int firstIn, int stagger, int source,
                             @Nullable UUID spare) {
        RandomSource r = sl.random;
        int made = 0;
        for (int i = 0, tries = 0; made < n && tries < n * 3; tries++) {
            Vec3 at = centre;
            if (made > 0 || tries > 0) {
                double a = r.nextDouble() * Math.PI * 2, d = minR + r.nextDouble() * (maxR - minR);
                at = centre.add(Math.cos(a) * d, 0, Math.sin(a) * d);
            }
            if (schedule(sl, at, firstIn + i * stagger, false, source, spare)) {
                made++;
                i++;
            }
        }
        return made;
    }

    /** Icicles from `source` still warning or falling. */
    public static int count(ServerLevel sl, int source) {
        List<Drop> l = PENDING.get(sl);
        if (l == null) {
            return 0;
        }
        int n = 0;
        for (Drop d : l) {
            if (d.source == source) {
                n++;
            }
        }
        return n;
    }

    /** Every icicle anywhere in this level still warning or falling. */
    public static int count(ServerLevel sl) {
        List<Drop> l = PENDING.get(sl);
        return l == null ? 0 : l.size();
    }

    /** Calls off `source`'s icicles that have not dropped yet. */
    public static void cancel(ServerLevel sl, int source) {
        List<Drop> l = PENDING.get(sl);
        if (l != null) {
            l.removeIf(d -> d.source == source && d.left > d.fallTicks);
        }
    }

    private static void tick(ServerLevel sl) {
        List<Drop> l = PENDING.get(sl);
        if (l == null || l.isEmpty()) {
            return;
        }
        RandomSource random = sl.random;
        for (Iterator<Drop> it = l.iterator(); it.hasNext(); ) {
            Drop d = it.next();
            d.left--;
            double top = d.from.getY() + (d.existing ? 0.2 : 0.95);
            if (d.left > d.fallTicks - 2 && d.left % 2 == 0) {
                // the warning: meltwater dripping from the spot, frost sifting down, the ground under it cracking
                double h = top - d.groundY;
                sl.sendParticles(ParticleTypes.DRIPPING_DRIPSTONE_WATER, d.x + (random.nextDouble() - 0.5) * 0.2, top - 0.05,
                        d.z + (random.nextDouble() - 0.5) * 0.2, 1, 0, 0, 0, 0);
                sl.sendParticles(ParticleTypes.SNOWFLAKE, d.x + (random.nextDouble() - 0.5) * 0.3, top - random.nextDouble() * h * 0.6,
                        d.z + (random.nextDouble() - 0.5) * 0.3, 0, 0, -1, 0, 0.18);
                sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, d.ground), d.x, d.groundY + 0.05, d.z, 3, 0.25, 0.0, 0.25, 0.05);
                sl.sendParticles(WWParticles.ICE_SHARD, d.x, d.groundY + 0.1, d.z, 1, 0.2, 0.0, 0.2, 0.05);
            }
            if (d.left > 0 && d.left % 6 == 0) {
                sl.sendParticles(WWParticles.FROST_BURST, d.x, d.groundY + 0.08, d.z, 0, 1.4, 0, 0, 1.0);   // a frost ring marks the spot
            }
            if (d.left == 12) {
                sl.playSound(null, d.from, WWSounds.ICE_CRACK, SoundSource.BLOCKS, 0.8f, 1.3f + random.nextFloat() * 0.3f);
            }
            if (d.left == d.fallTicks) {
                if (d.existing) {
                    if (sl.getBlockState(d.from).is(WWBlocks.ICICLE)) {
                        IcicleBlock.breakOff(sl, d.from, d.spare);
                    }
                } else if (sl.getBlockState(d.from).isAir()) {
                    FallingIcicleEntity.spawn(sl, d.x, d.from.getY(), d.z, true).spare(d.spare);
                    sl.playSound(null, d.from, WWSounds.ICICLE_FALL, SoundSource.BLOCKS, 1.0f, 0.9f + random.nextFloat() * 0.3f);
                }
            }
            if (d.left <= 0) {
                it.remove();
            }
        }
    }
}
