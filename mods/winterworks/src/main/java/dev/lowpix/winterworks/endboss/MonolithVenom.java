package dev.lowpix.winterworks.endboss;

import dev.lowpix.winterworks.registry.EndParticles;
import dev.lowpix.winterworks.registry.EndSounds;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ThrowableProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/**
 * A glob of the Monolith's cobra venom (docs/END_UPDATE.md section 11, the Venom Spit): it arcs under gravity and
 * splashes where it lands. Whoever it hits, and anyone within a block and a half of the splash, takes 3 damage,
 * Poison II for 5 s and Slowness II for 2 s. Drawn by client.endboss.MonolithVenomRenderer (a glowing green-violet
 * glob trailing drops).
 */
public class MonolithVenom extends ThrowableProjectile {
    public static final float DAMAGE = 3f;
    public static final int POISON_TICKS = 100, SLOW_TICKS = 40;
    public static final double SPLASH = 1.5;
    private static final DustParticleOptions DRIP = new DustParticleOptions(new Vector3f(0.55f, 0.95f, 0.3f), 1.2f);

    public MonolithVenom(EntityType<? extends ThrowableProjectile> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {}

    @Override
    protected double getDefaultGravity() {
        return 0.05;
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            Vec3 v = getDeltaMovement();
            level().addParticle(DRIP, getX() - v.x * 0.4, getY() + 0.15, getZ() - v.z * 0.4, 0, -0.05, 0);
            if (random.nextInt(2) == 0) {
                level().addParticle(EndParticles.MONOLITH_MOTE, getX(), getY() + 0.2, getZ(), 0, 0.02, 0);
            }
        }
        if (tickCount > 160) {
            discard();
        }
    }

    @Override
    protected boolean canHitEntity(Entity e) {
        return super.canHitEntity(e) && !(e instanceof Monolith) && !(e instanceof MonolithPart) && !(e instanceof MonolithHand);
    }

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (!level().isClientSide && hit.getEntity() instanceof LivingEntity le) {
            poison(le);
        }
    }

    @Override
    protected void onHit(HitResult hit) {
        super.onHit(hit);
        if (level() instanceof ServerLevel sl && !isRemoved()) {
            Vec3 at = hit.getLocation();
            for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(SPLASH),
                    e -> e.isAlive() && !(e instanceof Monolith) && e.position().distanceToSqr(at) < SPLASH * SPLASH * 2.25)) {
                if (!(hit instanceof EntityHitResult eh && eh.getEntity() == e)) {
                    poison(e);
                }
            }
            sl.sendParticles(DRIP, at.x, at.y + 0.2, at.z, 30, 0.7, 0.2, 0.7, 0.05);
            sl.sendParticles(ParticleTypes.ITEM_SLIME, at.x, at.y + 0.2, at.z, 12, 0.5, 0.2, 0.5, 0.1);
            sl.sendParticles(EndParticles.MONOLITH_MOTE, at.x, at.y + 0.3, at.z, 8, 0.6, 0.2, 0.6, 0.02);
            sl.playSound(null, at.x, at.y, at.z, EndSounds.VENOM_SPLASH, SoundSource.HOSTILE, 1.4f, 0.9f + random.nextFloat() * 0.2f);
            discard();
        }
    }

    private void poison(LivingEntity e) {
        Entity owner = getOwner();
        e.hurt(damageSources().mobProjectile(this, owner instanceof LivingEntity o ? o : null), DAMAGE);
        e.addEffect(new MobEffectInstance(MobEffects.POISON, POISON_TICKS, 1), owner);
        e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, SLOW_TICKS, 1), owner);
    }
}
