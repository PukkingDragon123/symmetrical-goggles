package dev.lowpix.winterworks.boss;

import dev.lowpix.winterworks.Winterworks;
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
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The den chest (ROUND_2.md 5): the chest in a frozen den's boss chamber (loot table {@link #LOOT}, where Frost Crystals
 * turn up) is a trap. The first time a player opens it the ice overhead starts to crack: a groan and a rumble, then
 * cracks spread outward across the ceiling blocks for {@link #CRACK_TICKS} ticks (the vanilla breaking overlay, crack
 * sounds, ice grit sifting down), and then icicles break off and fall around the player, each telegraphed by dripping
 * meltwater like the Frost Mauler's icicle rain ({@link IcicleFalls}). The chest knows it was opened because opening it
 * rolls its loot (the loot table is gone): it springs only once.
 */
public final class DenChest {
    public static final ResourceKey<LootTable> LOOT = ResourceKey.create(Registries.LOOT_TABLE, Winterworks.id("chests/frozen_den"));
    /** The cracking lasts this long; the icicles land {@link #FALL_IN} ticks after it (their warning). */
    public static final int CRACK_TICKS = 40, FALL_IN = 34, ICICLES = 7;
    /** How far round the chest the ceiling cracks, and how high a ceiling is looked for. */
    public static final int CRACK_RADIUS = 6, CEILING_UP = 14;
    private static final Map<ServerLevel, List<Trap>> TRAPS = new WeakHashMap<>();

    private DenChest() {}

    static void init() {
        UseBlockCallback.EVENT.register((player, level, hand, hit) -> {
            if (level instanceof ServerLevel sl && !player.isSpectator() && opens(player)) {
                BlockPos pos = hit.getBlockPos();
                if (isDenChest(sl, pos)) {
                    spring(sl, pos, player);
                }
            }
            return InteractionResult.PASS;   // the chest opens as usual
        });
        ServerTickEvents.END_WORLD_TICK.register(DenChest::tick);
    }

    /** Sneaking with something in hand places it instead of opening the chest. */
    private static boolean opens(Player p) {
        return !p.isSecondaryUseActive() || p.getMainHandItem().isEmpty() && p.getOffhandItem().isEmpty();
    }

    /** A chest still holding a den's unrolled loot. */
    public static boolean isDenChest(ServerLevel level, BlockPos pos) {
        return level.getBlockEntity(pos) instanceof ChestBlockEntity c && LOOT.equals(c.getLootTable());
    }

    /** Whether the ice over the chest at `pos` is cracking (or its icicles are on their way) right now. */
    public static boolean springing(ServerLevel level, BlockPos pos) {
        List<Trap> l = TRAPS.get(level);
        return l != null && l.stream().anyMatch(t -> t.chest.equals(pos));
    }

    /** The ceiling over a chest at `pos` starts to crack; `who` (may be null) is who the icicles come down on. */
    public static void spring(ServerLevel sl, BlockPos pos, @Nullable Player who) {
        List<Trap> l = TRAPS.computeIfAbsent(sl, k -> new ArrayList<>());
        if (l.stream().anyMatch(t -> t.chest.equals(pos))) {
            return;
        }
        Trap trap = new Trap(pos.immutable(), who == null ? null : who.getUUID(), ceiling(sl, pos));
        l.add(trap);
        Vec3 c = Vec3.atCenterOf(pos);
        sl.playSound(null, pos, WWSounds.ANCIENT_ICE_CRACK, SoundSource.BLOCKS, 2.0f, 0.5f);
        sl.playSound(null, pos, WWSounds.TOMB_RUMBLE, SoundSource.BLOCKS, 1.4f, 1.2f);
        BossFeature.shake(sl, c, 16, 0.7f, CRACK_TICKS);
        if (who instanceof ServerPlayer sp) {
            sp.displayClientMessage(Component.translatable("message.winterworks.den.trap"), true);
        }
    }

    /** The ceiling blocks over the chest (the first solid block up each column), nearest first. */
    private static List<BlockPos> ceiling(ServerLevel sl, BlockPos chest) {
        List<BlockPos> out = new ArrayList<>();
        for (int dx = -CRACK_RADIUS; dx <= CRACK_RADIUS; dx++) {
            for (int dz = -CRACK_RADIUS; dz <= CRACK_RADIUS; dz++) {
                if (dx * dx + dz * dz > CRACK_RADIUS * CRACK_RADIUS) {
                    continue;
                }
                BlockPos.MutableBlockPos p = chest.offset(dx, 1, dz).mutable();
                for (int up = 1; up <= CEILING_UP; up++, p.move(0, 1, 0)) {
                    BlockState s = sl.getBlockState(p);
                    if (s.isAir() || s.is(WWBlocks.ICICLE) || s.getCollisionShape(sl, p).isEmpty()) {
                        continue;
                    }
                    if (up >= 3) {
                        out.add(p.immutable());
                    }
                    break;
                }
            }
        }
        out.sort((a, b) -> Double.compare(a.distToCenterSqr(chest.getX(), a.getY(), chest.getZ()),
                b.distToCenterSqr(chest.getX(), b.getY(), chest.getZ())));
        return out.size() > 128 ? new ArrayList<>(out.subList(0, 128)) : out;
    }

    private static final class Trap {
        final BlockPos chest;
        @Nullable
        final UUID who;
        final List<BlockPos> ceiling;
        final int[] stage;
        int t;

        Trap(BlockPos chest, @Nullable UUID who, List<BlockPos> ceiling) {
            this.chest = chest;
            this.who = who;
            this.ceiling = ceiling;
            this.stage = new int[ceiling.size()];
            java.util.Arrays.fill(stage, -1);
        }

        /** A breaker id for block i's crack overlay, out of the way of real entity ids. */
        int crackId(int i) {
            return -(50_000_000 + (int) Math.floorMod(chest.asLong(), 1_000_000L) * 128 + i);
        }
    }

    private static void tick(ServerLevel sl) {
        List<Trap> l = TRAPS.get(sl);
        if (l == null || l.isEmpty()) {
            return;
        }
        RandomSource r = sl.random;
        for (Iterator<Trap> it = l.iterator(); it.hasNext(); ) {
            Trap trap = it.next();
            trap.t++;
            // the cracks spread outward from over the chest: each block starts later the further out it is
            for (int i = 0; i < trap.ceiling.size(); i++) {
                BlockPos p = trap.ceiling.get(i);
                double d = Math.sqrt(p.distToCenterSqr(trap.chest.getX() + 0.5, p.getY() + 0.5, trap.chest.getZ() + 0.5));
                int st = Math.min(9, (trap.t - (int) (d * 3)) * 10 / 22);
                if (st >= 0 && st != trap.stage[i] && trap.t < CRACK_TICKS) {
                    trap.stage[i] = st;
                    sl.destroyBlockProgress(trap.crackId(i), p, st);
                }
            }
            if (trap.t % 3 == 0 && !trap.ceiling.isEmpty() && trap.t < CRACK_TICKS) {
                BlockPos p = trap.ceiling.get(r.nextInt(Math.min(trap.ceiling.size(), 4 + trap.t * 2)));
                BlockState s = sl.getBlockState(p);
                sl.playSound(null, p, trap.t % 6 == 0 ? WWSounds.ANCIENT_ICE_CRACK : WWSounds.ICE_CRACK, SoundSource.BLOCKS, 1.2f,
                        0.7f + r.nextFloat() * 0.5f);
                sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, s), p.getX() + 0.5, p.getY() - 0.05, p.getZ() + 0.5, 6,
                        0.35, 0.0, 0.35, 0.0);
                sl.sendParticles(WWParticles.ICE_SHARD, p.getX() + 0.5, p.getY() - 0.1, p.getZ() + 0.5, 3, 0.3, 0.0, 0.3, 0.02);
                sl.sendParticles(ParticleTypes.SNOWFLAKE, p.getX() + 0.5, p.getY() - 0.1, p.getZ() + 0.5, 4, 0.4, 0.0, 0.4, 0.01);
            }
            if (trap.t == CRACK_TICKS) {
                for (int i = 0; i < trap.ceiling.size(); i++) {
                    if (trap.stage[i] >= 0) {
                        sl.destroyBlockProgress(trap.crackId(i), trap.ceiling.get(i), -1);
                    }
                }
                Player p = trap.who == null ? null : sl.getPlayerByUUID(trap.who);
                Vec3 at = p != null && p.isAlive() && p.distanceToSqr(Vec3.atCenterOf(trap.chest)) < 16 * 16 ? p.position()
                        : Vec3.atBottomCenterOf(trap.chest.above());
                sl.playSound(null, at.x, at.y, at.z, WWSounds.ANCIENT_ICE_BURST, SoundSource.BLOCKS, 1.6f, 0.7f);
                BossFeature.shake(sl, at, 16, 1.4f, 14);
                IcicleFalls.around(sl, at, ICICLES, 1.2, 4.5, FALL_IN, 3, -1, null);
                IcicleFalls.around(sl, Vec3.atBottomCenterOf(trap.chest.above()), 2, 1.5, 3.0, FALL_IN + 4, 4, -1, null);
                it.remove();
            }
        }
    }
}
