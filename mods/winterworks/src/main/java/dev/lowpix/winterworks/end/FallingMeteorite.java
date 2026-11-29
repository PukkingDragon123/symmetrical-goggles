package dev.lowpix.winterworks.end;

import dev.lowpix.winterworks.registry.EndEntities;
import java.util.List;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundAddEntityPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

/**
 * A falling meteorite (docs/END_UPDATE.md section 16): a flaming rock that streaks down through the End sky in a straight
 * line, speeding up, and crashes where it first meets a block (MeteorImpact: a flash, a shockwave and a fresh crater, or
 * only the flash in a safe zone). After the crash it lingers, invisible, for {@link #SMOULDER} ticks as the smoking
 * crater's source of smoke, then goes. Its {@code seed} picks the crater's shape and whether it has a core. Made by
 * {@link #launch} (MeteorShower, {@code /winterworks meteor}). Drawn by client.end.FallingMeteoriteRenderer; its trail,
 * whistle, flash and smoke are client.end.MeteorClient's.
 *
 * <p>A meteor summoned by the Monolith Wand ({@link #summon}, docs/END_UPDATE.md section 17) is the {@link #WAND} kind: it
 * comes down steeply in front of its caster onto the block they aimed at, trails violet as well as fire, and lands with
 * MeteorImpact.wandImpact (a smaller blast that spares its caster, a scorched crater only where mobGriefing allows).
 */
public class FallingMeteorite extends Entity {
    /** Blocks a tick as it enters the sky, and its top speed (it speeds up 1.5% a tick). */
    public static final double SPEED = 2.0, MAX_SPEED = 3.2;
    /** Ticks before a meteor that never met anything burns out. */
    public static final int MAX_FLIGHT = 400;
    /** Ticks the crater smokes after the crash. */
    public static final int SMOULDER = 600;
    public static final byte FLYING = 0, CRASHED = 1, BURST = 2;
    /** Kinds: a meteor from the sky (MeteorShower), or one summoned by the Monolith Wand. */
    public static final byte SKY = 0, WAND = 1;
    /** Ticks a wand meteor's little crater smokes. */
    public static final int WAND_SMOULDER = 160;
    /** How high over its target a wand meteor starts (less under a roof). */
    public static final double WAND_HEIGHT = 52.0;

    private static final EntityDataAccessor<Byte> STATE = SynchedEntityData.defineId(FallingMeteorite.class, EntityDataSerializers.BYTE);
    /** Where it hit (so every client flashes at the same spot). */
    private static final EntityDataAccessor<Vector3f> IMPACT = SynchedEntityData.defineId(FallingMeteorite.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Byte> KIND = SynchedEntityData.defineId(FallingMeteorite.class, EntityDataSerializers.BYTE);

    /** Client hooks (client.end.MeteorClient): every client tick, and once when it crashes. */
    public static Consumer<FallingMeteorite> clientTick = m -> {}, clientImpact = m -> {};

    private long seed;
    /** Who summoned it (a wand meteor), server side. */
    @Nullable private UUID owner;
    /** Ticks since the crash (server and client). */
    private int sinceImpact;
    /** Client: it was seen in flight (so a late-loaded smouldering one doesn't flash), and its crash was seen. */
    private boolean seenFlying, crashSeen;

    public FallingMeteorite(EntityType<?> type, Level level) {
        super(type, level);
        noPhysics = true;
        noCulling = true;
        seed = level.random.nextLong();
    }

    /**
     * Sends a meteor from `from` toward `target`, at {@link #SPEED}. `seed` picks its crater (and whether it has a
     * core, MeteorImpact.hasCore). Returns it, in the level.
     */
    public static FallingMeteorite launch(ServerLevel level, Vec3 from, Vec3 target, long seed) {
        FallingMeteorite m = create(level, from, target, seed);
        level.addFreshEntity(m);
        return m;
    }

    private static FallingMeteorite create(ServerLevel level, Vec3 from, Vec3 target, long seed) {
        FallingMeteorite m = new FallingMeteorite(EndEntities.FALLING_METEORITE, level);
        Vec3 dir = target.subtract(from);
        dir = dir.lengthSqr() < 1e-6 ? new Vec3(0, -1, 0) : dir.normalize();
        m.seed = seed;
        m.moveTo(from.x, from.y, from.z, (float) (Mth.atan2(dir.x, dir.z) * Mth.RAD_TO_DEG), (float) (Mth.atan2(dir.y, dir.horizontalDistance()) * Mth.RAD_TO_DEG));
        m.setDeltaMovement(dir.scale(SPEED));
        return m;
    }

    /**
     * The Monolith Wand's meteor: summoned by `owner` onto `target` (the point they aimed at), it starts high over it
     * and off to the far side, so the caster sees it streak down the whole way ({@link #wandStart}). Returns it, in the
     * level.
     */
    public static FallingMeteorite summon(ServerLevel level, @Nullable Entity owner, Vec3 target, long seed) {
        Vec3 from = wandStart(level, owner == null ? null : owner.position(), target, level.random);
        FallingMeteorite m = create(level, from, target, seed);
        m.entityData.set(KIND, WAND);
        m.owner = owner == null ? null : owner.getUUID();
        level.addFreshEntity(m);
        return m;
    }

    /**
     * Where a wand meteor aimed at `target` starts: {@link #WAND_HEIGHT} over it, 18 blocks further from the caster and
     * a little to one side (steep, coming in toward them), with a clear line down to the target; failing that straight
     * over it, under any roof.
     */
    public static Vec3 wandStart(ServerLevel level, @Nullable Vec3 caster, Vec3 target, RandomSource r) {
        Vec3 away = caster == null ? new Vec3(1, 0, 0) : new Vec3(target.x - caster.x, 0, target.z - caster.z);
        away = away.lengthSqr() < 1e-4 ? new Vec3(1, 0, 0) : away.normalize();
        Vec3 side = new Vec3(-away.z, 0, away.x).scale(r.nextBoolean() ? 1 : -1);
        Vec3 aimed = target.add(away.scale(18)).add(side.scale(6 + r.nextDouble() * 4)).add(0, WAND_HEIGHT, 0);
        Vec3 near = target.add(0, 0.6, 0);
        if (level.clip(new ClipContext(aimed, near, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, CollisionContext.empty()))
                .getType() == HitResult.Type.MISS) {
            return aimed;
        }
        BlockHitResult roof = level.clip(new ClipContext(near, near.add(0, WAND_HEIGHT, 0), ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, CollisionContext.empty()));
        return roof.getType() == HitResult.Type.MISS ? near.add(0, WAND_HEIGHT, 0) : roof.getLocation().subtract(0, 0.6, 0);
    }

    /** Ticks a meteor flying from `from` to `to` takes (it speeds up 1.5% a tick to MAX_SPEED). */
    public static int flightTicks(Vec3 from, Vec3 to) {
        double left = from.distanceTo(to), v = SPEED;
        int t = 0;
        while (left > 0 && t < MAX_FLIGHT) {
            left -= v;
            v = Math.min(MAX_SPEED, v * 1.015);
            t++;
        }
        return t;
    }

    /**
     * Where a meteor aimed at `target` starts: high over it (110-150 blocks up) and off to one side (30-50 blocks), on the
     * side that keeps it near `viewer` (if given) so they see it come down.
     */
    public static Vec3 skyStart(Vec3 target, Vec3 viewer, RandomSource r) {
        double a = r.nextDouble() * Math.PI * 2, d = 30 + r.nextDouble() * 20;
        Vec3 off = new Vec3(Math.cos(a) * d, 110 + r.nextDouble() * 40, Math.sin(a) * d);
        if (viewer != null && target.add(off).subtract(viewer).horizontalDistance() > 110) {
            off = new Vec3(-off.x, off.y, -off.z);
        }
        return target.add(off);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(STATE, FLYING);
        builder.define(IMPACT, new Vector3f());
        builder.define(KIND, SKY);
    }

    public byte kind() {
        return entityData.get(KIND);
    }

    /** Summoned by the Monolith Wand. */
    public boolean wand() {
        return kind() == WAND;
    }

    /** Its summoner, if a wand meteor whose summoner is in this level. */
    @Nullable
    public Entity owner() {
        return owner != null && level() instanceof ServerLevel sl ? sl.getEntity(owner) : null;
    }

    public byte state() {
        return entityData.get(STATE);
    }

    public boolean flying() {
        return state() == FLYING;
    }

    public long seed() {
        return seed;
    }

    public Vec3 impact() {
        Vector3f v = entityData.get(IMPACT);
        return new Vec3(v.x, v.y, v.z);
    }

    public int sinceImpact() {
        return sinceImpact;
    }

    @Override
    public void tick() {
        super.tick();
        if (flying()) {
            Vec3 from = position(), vel = getDeltaMovement();
            if (level() instanceof ServerLevel sl) {
                BlockHitResult hit = sl.clip(new ClipContext(from, from.add(vel), ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY,
                        CollisionContext.empty()));
                if (hit.getType() != HitResult.Type.MISS) {
                    crash(sl, hit.getLocation(), hit.getBlockPos());
                    return;
                }
                if (tickCount > MAX_FLIGHT || getY() < sl.getMinBuildHeight() - 32) {
                    discard();
                    return;
                }
            } else {
                seenFlying = true;
            }
            setPos(from.add(vel));
            double sp = vel.length();
            if (sp > 1e-6 && sp < MAX_SPEED) {
                setDeltaMovement(vel.scale(Math.min(MAX_SPEED, sp * 1.015) / sp));
            }
        } else {
            sinceImpact++;
            if (!level().isClientSide && sinceImpact > (wand() ? WAND_SMOULDER : SMOULDER)) {
                discard();
            }
        }
        if (level().isClientSide) {
            clientTick.accept(this);
        }
    }

    /** Crashes at `at`, having hit the block `hit`: the flash, shockwave and crater (MeteorImpact), then it smoulders. */
    public void crash(ServerLevel level, Vec3 at, BlockPos hit) {
        boolean safe = !wand() && MeteorImpact.safe(level, hit);
        setPos(at);
        setDeltaMovement(Vec3.ZERO);
        entityData.set(IMPACT, new Vector3f((float) at.x, (float) at.y, (float) at.z));
        entityData.set(STATE, safe ? BURST : CRASHED);
        sinceImpact = 0;
        if (wand()) {
            MeteorImpact.wandImpact(level, at, hit, owner(), this);
        } else {
            MeteorImpact.impact(level, at, hit, seed, safe, this);
        }
    }

    /** Client: the crash arrives with its impact point (both values are set before this runs). */
    @Override
    public void onSyncedDataUpdated(List<SynchedEntityData.DataValue<?>> values) {
        super.onSyncedDataUpdated(values);
        if (level().isClientSide && !flying() && !crashSeen) {
            crashSeen = true;
            sinceImpact = 0;
            Vec3 at = impact();
            setPos(at.x, at.y, at.z);
            setOldPosAndRot();
            setDeltaMovement(Vec3.ZERO);
            if (seenFlying) {
                clientImpact.accept(this);
            }
        }
    }

    @Override
    public void recreateFromPacket(ClientboundAddEntityPacket packet) {
        super.recreateFromPacket(packet);
        setDeltaMovement(packet.getXa(), packet.getYa(), packet.getZa());
    }

    /** In flight the client flies it itself (straight and smooth); only big corrections from the server are taken. */
    @Override
    public void lerpTo(double x, double y, double z, float yRot, float xRot, int steps) {
        if (!flying() || distanceToSqr(x, y, z) > 16.0) {
            super.lerpTo(x, y, z, yRot, xRot, steps);
        }
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double d) {
        return d < 384.0 * 384.0;
    }

    @Override
    public boolean isPickable() {
        return false;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        return false;
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
        seed = tag.getLong("seed");
        entityData.set(STATE, tag.getByte("state"));
        sinceImpact = tag.getInt("since_impact");
        entityData.set(IMPACT, new Vector3f(tag.getFloat("impact_x"), tag.getFloat("impact_y"), tag.getFloat("impact_z")));
        entityData.set(KIND, tag.getByte("kind"));
        owner = tag.hasUUID("owner") ? tag.getUUID("owner") : null;
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
        tag.putLong("seed", seed);
        tag.putByte("state", state());
        tag.putInt("since_impact", sinceImpact);
        Vec3 at = impact();
        tag.putFloat("impact_x", (float) at.x);
        tag.putFloat("impact_y", (float) at.y);
        tag.putFloat("impact_z", (float) at.z);
        tag.putByte("kind", kind());
        if (owner != null) {
            tag.putUUID("owner", owner);
        }
    }
}
