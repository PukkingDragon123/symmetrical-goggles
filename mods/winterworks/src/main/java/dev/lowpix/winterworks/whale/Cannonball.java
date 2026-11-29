package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanSounds;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A cannonball (docs/OCEAN_UPDATE.md section 9): arcs from the muzzle and bursts where it lands (explosion power 2,
 * obeying mobGriefing; a whale's deck is never in the level, so it is never broken). One fired from a whale's deck
 * passes through that whale.
 */
public class Cannonball extends ThrowableProjectile {
    public static final double SPEED = 1.9;
    /** The barrel's pivot height and length (blocks) in the cannon model. */
    static final double PIVOT_UP = 9.5 / 16, BARREL = 12.5 / 16;
    private int fromWhale = -1;

    public Cannonball(EntityType<? extends ThrowableProjectile> type, Level level) {
        super(type, level);
    }

    /** Fires from a cannon standing at `base` (its feet), aimed at (yaw, pitch up). */
    public static Cannonball fire(ServerLevel sl, Vec3 base, float yaw, float pitch, @Nullable Entity shooter, @Nullable Whale whale, Vec3 inherit) {
        float yr = yaw * Mth.DEG_TO_RAD, pr = pitch * Mth.DEG_TO_RAD;
        Vec3 dir = new Vec3(-Mth.sin(yr) * Mth.cos(pr), Mth.sin(pr), Mth.cos(yr) * Mth.cos(pr));
        Vec3 muzzle = base.add(0, PIVOT_UP, 0).add(dir.scale(BARREL + 0.25));
        Cannonball b = new Cannonball(OceanEntities.CANNONBALL, sl);
        b.setPos(muzzle.x, muzzle.y - 0.2, muzzle.z);
        b.setOwner(shooter);
        b.setDeltaMovement(dir.scale(SPEED).add(inherit));
        b.fromWhale = whale == null ? -1 : whale.getId();
        sl.addFreshEntity(b);
        sl.playSound(null, muzzle.x, muzzle.y, muzzle.z, OceanSounds.CANNON_FIRE, SoundSource.BLOCKS, 4f, 0.9f + sl.random.nextFloat() * 0.2f);
        sl.sendParticles(ParticleTypes.LARGE_SMOKE, muzzle.x, muzzle.y, muzzle.z, 14, 0.25, 0.25, 0.25, 0.06);
        sl.sendParticles(ParticleTypes.FLAME, muzzle.x, muzzle.y, muzzle.z, 8, 0.15, 0.15, 0.15, 0.08);
        sl.sendParticles(ParticleTypes.POOF, muzzle.x + dir.x, muzzle.y + dir.y, muzzle.z + dir.z, 10, 0.3, 0.3, 0.3, 0.05);
        return b;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {}

    @Override
    protected double getDefaultGravity() {
        return 0.04;
    }

    @Override
    protected boolean canHitEntity(Entity e) {
        if (fromWhale >= 0 && (e.getId() == fromWhale)) {
            return false;   // its own whale (and its parts, which share the whale's id)
        }
        return super.canHitEntity(e);
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            level().addParticle(ParticleTypes.SMOKE, getX(), getY() + 0.2, getZ(), 0, 0.01, 0);
        } else if (tickCount > 300) {
            discard();
        }
    }

    @Override
    protected void onHit(HitResult hit) {
        super.onHit(hit);
        if (!level().isClientSide) {
            level().explode(this, getX(), getY(), getZ(), 2f, Level.ExplosionInteraction.MOB);
            level().playSound(null, getX(), getY(), getZ(), OceanSounds.CANNONBALL_BURST, SoundSource.BLOCKS, 3f, 1f);
            discard();
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag t) {
        super.addAdditionalSaveData(t);
        t.putInt("FromWhale", fromWhale);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag t) {
        super.readAdditionalSaveData(t);
        fromWhale = t.contains("FromWhale") ? t.getInt("FromWhale") : -1;
    }
}
