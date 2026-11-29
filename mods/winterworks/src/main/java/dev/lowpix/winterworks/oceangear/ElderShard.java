package dev.lowpix.winterworks.oceangear;

import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanSounds;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A spinning prismarine shard from the Elder Guardian's Prismarine Volley (docs/OCEAN_UPDATE.md section 6), drawn as
 * vanilla's prismarine shard item (client.oceangear.ElderShardRenderer). It flies straight, water or not; a creature it
 * hits takes {@link #HIT_DAMAGE}. A shard that hits a block <b>sticks</b> in it, glints and hums for {@link #FUSE} ticks,
 * then <b>bursts</b>: {@link #BURST_DAMAGE} (magic: armour doesn't help) to everything within {@link #BURST_RADIUS}.
 * Hit a stuck shard to break it first. Guardians are never hurt.
 */
public class ElderShard extends Projectile {
    private static final EntityDataAccessor<Boolean> STUCK = SynchedEntityData.defineId(ElderShard.class, EntityDataSerializers.BOOLEAN);
    public static final int LIFE = 80, FUSE = 24;
    public static final float HIT_DAMAGE = 6f, BURST_DAMAGE = 5f;
    public static final double BURST_RADIUS = 2.5;
    private static final ItemStack LOOK = new ItemStack(Items.PRISMARINE_SHARD);
    private int life, fuse;

    public ElderShard(EntityType<? extends ElderShard> type, Level level) {
        super(type, level);
    }

    public ElderShard(Level level, LivingEntity owner, Vec3 at, Vec3 motion) {
        this(OceanEntities.ELDER_SHARD, level);
        setOwner(owner);
        setPos(at.x, at.y - getBbHeight() * 0.5, at.z);
        setDeltaMovement(motion);
        float yaw = (float) (Mth.atan2(motion.x, motion.z) * Mth.RAD_TO_DEG), pitch = (float) (Mth.atan2(motion.y, motion.horizontalDistance()) * Mth.RAD_TO_DEG);
        setYRot(yaw);
        setXRot(pitch);
        yRotO = yaw;
        xRotO = pitch;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        builder.define(STUCK, false);
    }

    public boolean stuck() {
        return entityData.get(STUCK);
    }

    /** Ticks it has been stuck (server). */
    public int fuse() {
        return fuse;
    }

    @Override
    protected double getDefaultGravity() {
        return 0;
    }

    @Override
    public boolean isPickable() {
        return true;
    }

    @Override
    public float getPickRadius() {
        return 0.3f;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (isInvulnerableTo(source)) {
            return false;
        }
        if (!level().isClientSide) {
            shatter();
        }
        return true;
    }

    @Override
    protected boolean canHitEntity(Entity e) {
        return e instanceof LivingEntity l && super.canHitEntity(e) && ElderBoss.burnable(l);
    }

    @Override
    public void tick() {
        super.tick();
        if (stuck()) {
            if (level().isClientSide) {
                if (tickCount % 3 == 0) {   // the glint before it bursts
                    level().addParticle(ParticleTypes.END_ROD, getX() + (random.nextDouble() - 0.5) * 0.3, getY() + 0.15,
                            getZ() + (random.nextDouble() - 0.5) * 0.3, 0, 0.01, 0);
                }
            } else if (++fuse >= FUSE) {
                burst();
            } else if (fuse == FUSE - 10) {
                level().playSound(null, getX(), getY(), getZ(), OceanSounds.ELDER_SHARD_FUSE, SoundSource.HOSTILE, 1.2f, 1.4f);
            }
            return;
        }
        life++;
        if (!level().isClientSide && life > LIFE) {
            shatter();
            return;
        }
        HitResult hit = ProjectileUtil.getHitResultOnMoveVector(this, this::canHitEntity);
        if (hit.getType() != HitResult.Type.MISS) {
            hitTargetOrDeflectSelf(hit);
            if (isRemoved() || stuck()) {
                return;
            }
        }
        Vec3 p = position().add(getDeltaMovement());
        setPos(p.x, p.y, p.z);
        if (level().isClientSide && tickCount % 2 == 0) {
            level().addParticle(isInWater() ? ParticleTypes.BUBBLE : ParticleTypes.CRIT, getX(), getY() + 0.15, getZ(), 0, 0, 0);
        }
    }

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (!level().isClientSide && hit.getEntity() instanceof LivingEntity victim) {
            victim.hurt(damageSources().mobProjectile(this, getOwner() instanceof LivingEntity o ? o : null), HIT_DAMAGE);
            shatter();
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult hit) {
        super.onHitBlock(hit);
        if (!level().isClientSide) {   // it sticks, just short of the face it hit
            Vec3 v = getDeltaMovement();
            Vec3 at = hit.getLocation().subtract(v.lengthSqr() > 1.0E-6 ? v.normalize().scale(0.12) : Vec3.ZERO);
            setPos(at.x, at.y - getBbHeight() * 0.5, at.z);
            setDeltaMovement(Vec3.ZERO);
            entityData.set(STUCK, true);
            fuse = 0;
            level().playSound(null, getX(), getY(), getZ(), OceanSounds.ELDER_SHARD_STICK, SoundSource.HOSTILE, 1.2f, 1f);
        }
    }

    /** The burst: a ring of shards for everything close by. */
    public void burst() {
        if (isRemoved()) {
            return;
        }
        Vec3 c = position().add(0, getBbHeight() * 0.5, 0);
        LivingEntity owner = getOwner() instanceof LivingEntity o ? o : null;
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(BURST_RADIUS), ElderBoss::burnable)) {
            Vec3 at = e.getBoundingBox().getCenter();
            if (at.distanceToSqr(c) > BURST_RADIUS * BURST_RADIUS || e == owner) {
                continue;
            }
            if (e.hurt(damageSources().indirectMagic(this, owner), BURST_DAMAGE)) {
                Vec3 away = at.subtract(c);
                away = away.lengthSqr() < 1.0E-4 ? new Vec3(0, 1, 0) : away.normalize();
                e.setDeltaMovement(e.getDeltaMovement().add(away.scale(0.6)).add(0, 0.15, 0));
                e.hurtMarked = true;
            }
        }
        if (level() instanceof ServerLevel sl) {
            sl.sendParticles(new ItemParticleOption(ParticleTypes.ITEM, LOOK), c.x, c.y, c.z, 24, 0.3, 0.3, 0.3, 0.25);
            sl.sendParticles(ParticleTypes.BUBBLE_POP, c.x, c.y, c.z, 14, 0.8, 0.8, 0.8, 0.05);
            sl.sendParticles(ParticleTypes.END_ROD, c.x, c.y, c.z, 6, 0.2, 0.2, 0.2, 0.12);
            sl.playSound(null, c.x, c.y, c.z, OceanSounds.ELDER_SHARD_BURST, SoundSource.HOSTILE, 1.6f, 1f);
        }
        discard();
    }

    /** Breaks harmlessly (it hit something, it was hit, or it flew too far). */
    public void shatter() {
        if (isRemoved()) {
            return;
        }
        if (level() instanceof ServerLevel sl) {
            sl.sendParticles(new ItemParticleOption(ParticleTypes.ITEM, LOOK), getX(), getY() + 0.15, getZ(), 8, 0.1, 0.1, 0.1, 0.1);
            sl.playSound(null, getX(), getY(), getZ(), net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_BREAK, SoundSource.HOSTILE, 0.8f, 1.5f);
        }
        discard();
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Life", life);
        tag.putInt("Fuse", fuse);
        tag.putBoolean("Stuck", stuck());
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        life = tag.getInt("Life");
        fuse = tag.getInt("Fuse");
        entityData.set(STUCK, tag.getBoolean("Stuck"));
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double d) {
        return d < 64 * 64;
    }
}
