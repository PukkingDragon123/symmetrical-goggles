package dev.lowpix.winterworks.fletching;

import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A fletched or golden arrow in flight (docs/feathers/FLETCHING.md "In flight"). Its pickup stack says what it is
 * ({@link ArrowSpec}): the head and fletching set its speed (in {@link #shoot}), damage, drop and drag; a parrot
 * fletching curves it, a golden one homes in on hostiles ahead, an eagle one flies flat and far; a gunpowder head
 * explodes on impact. Potions work as on vanilla tipped arrows. The spec, trail colour, curve and potion colour are
 * synced so the client predicts the same flight and draws the trail.
 */
public class FletchedArrow extends AbstractArrow {
    private static final EntityDataAccessor<Byte> SPEC = SynchedEntityData.defineId(FletchedArrow.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Integer> TRAIL = SynchedEntityData.defineId(FletchedArrow.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Byte> CURVE = SynchedEntityData.defineId(FletchedArrow.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Integer> POTION_COLOR = SynchedEntityData.defineId(FletchedArrow.class, EntityDataSerializers.INT);
    private static final byte EVENT_POTION_PUFF = 0;
    /** The gunpowder head's blast (a creeper is 3, TNT 4). */
    public static final float BLAST_POWER = 1.5f;

    private int flightTicks;
    private int homingTarget = -1;
    private boolean exploded;

    public FletchedArrow(EntityType<? extends FletchedArrow> type, Level level) {
        super(type, level);
    }

    public FletchedArrow(Level level, LivingEntity shooter, ItemStack pickup, @Nullable ItemStack weapon) {
        super(FletchingRegistry.FLETCHED_ARROW, shooter, level, pickup, weapon);
        applySpec();
        entityData.set(CURVE, (byte) curveFor(shooter));
    }

    public FletchedArrow(Level level, double x, double y, double z, ItemStack pickup, @Nullable ItemStack weapon) {
        super(FletchingRegistry.FLETCHED_ARROW, x, y, z, level, pickup, weapon);
        applySpec();
        entityData.set(CURVE, (byte) (level.random.nextBoolean() ? 1 : -1));
    }

    /**
     * Which way a parrot-fletched arrow bends: the way the archer was turning as they let go; held still, toward their
     * main hand. +1 bends right (yaw grows), -1 left.
     */
    static int curveFor(LivingEntity shooter) {
        float turn = Mth.wrapDegrees(shooter.getYHeadRot() - shooter.yHeadRotO);
        if (Math.abs(turn) >= 0.75f) {
            return turn > 0 ? 1 : -1;
        }
        return shooter.getMainArm() == HumanoidArm.RIGHT ? 1 : -1;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(SPEC, (byte) 0);
        builder.define(TRAIL, Fletching.FEATHER.defaultTrail);
        builder.define(CURVE, (byte) 0);
        builder.define(POTION_COLOR, -1);
    }

    // ------------------------------------------------------------------------------------------------ the spec

    private void applySpec() {
        ArrowSpec spec = ArrowSpec.of(getPickupItemStackOrigin());
        if (spec == null) {
            spec = ArrowSpec.PLAIN;
        }
        entityData.set(SPEC, (byte) (spec.head().ordinal() | spec.fletching().ordinal() << 3));
        entityData.set(TRAIL, spec.trail());
        PotionContents potion = potion();
        entityData.set(POTION_COLOR, potion.equals(PotionContents.EMPTY) ? -1 : potion.getColor());
        setBaseDamage(spec.baseDamage());
    }

    @Override
    protected void setPickupItemStack(ItemStack stack) {
        super.setPickupItemStack(stack);
        applySpec();
    }

    public Head head() {
        return Head.byId(entityData.get(SPEC) & 7);
    }

    public Fletching fletching() {
        return Fletching.byId(entityData.get(SPEC) >> 3 & 7);
    }

    public ArrowSpec spec() {
        return new ArrowSpec(head(), fletching(), trailColor());
    }

    public int trailColor() {
        return entityData.get(TRAIL);
    }

    /** +1 bends right, -1 left, 0 straight (only parrot fletchings bend). */
    public int curve() {
        return fletching() == Fletching.PARROT ? entityData.get(CURVE) : 0;
    }

    public void setCurve(int curve) {
        entityData.set(CURVE, (byte) Mth.clamp(curve, -1, 1));
    }

    public int potionColor() {
        return entityData.get(POTION_COLOR);
    }

    public int flightTicks() {
        return flightTicks;
    }

    public boolean inGround() {
        return inGround;
    }

    private PotionContents potion() {
        return getPickupItemStackOrigin().getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY);
    }

    @Override
    protected ItemStack getDefaultPickupItem() {
        return new ItemStack(FletchingItems.FLETCHED_ARROW);
    }

    // ------------------------------------------------------------------------------------------------ flight

    /** Every launch (bow, crossbow, dispenser) goes through here: the spec scales the speed; good fletchings fly truer. */
    @Override
    public void shoot(double x, double y, double z, float velocity, float inaccuracy) {
        ArrowSpec spec = spec();
        float spread = switch (spec.fletching()) {
            case EAGLE -> 0.3f;
            case GOLDEN -> 0.6f;
            default -> 1f;
        };
        super.shoot(x, y, z, velocity * spec.speed(), inaccuracy * spread);
    }

    @Override
    protected double getDefaultGravity() {
        ArrowSpec spec = spec();
        if (spec.fletching() == Fletching.EAGLE && flightTicks > Fletching.EAGLE_FLAT_TICKS) {
            return 0.05 * spec.head().gravity;   // the bullet is spent: it drops like any arrow
        }
        return spec.gravity();
    }

    @Override
    public void tick() {
        boolean flying = !inGround && !isNoPhysics();
        if (flying) {
            steer();
        }
        super.tick();
        if (isRemoved()) {
            return;
        }
        if (!inGround) {
            flightTicks++;
            float drag = fletching().drag;
            if (drag != 0.99f && !isInWater()) {
                setDeltaMovement(getDeltaMovement().scale(drag / 0.99f));   // vanilla takes 1 % a tick; eagles keep more
            }
        }
        if (level().isClientSide) {
            trail();
        } else if (inGround && inGroundTime >= 600 && !potion().equals(PotionContents.EMPTY)) {
            level().broadcastEntityEvent(this, EVENT_POTION_PUFF);   // the potion dries off, as on vanilla arrows
            ItemStack dry = getPickupItemStackOrigin().copy();
            dry.remove(DataComponents.POTION_CONTENTS);
            setPickupItemStack(dry);
        }
    }

    /** Bend a parrot arrow, home a golden one (before the move, on both sides; homing is decided by the server). */
    private void steer() {
        Vec3 v = getDeltaMovement();
        int curve = curve();
        if (curve != 0 && flightTicks < Fletching.CURVE_TICKS) {
            float d = curve * Fletching.CURVE_DEGREES * Mth.DEG_TO_RAD;
            float cos = Mth.cos(d), sin = Mth.sin(d);
            setDeltaMovement(new Vec3(v.x * cos - v.z * sin, v.y, v.x * sin + v.z * cos));
        }
        if (fletching() == Fletching.GOLDEN && !level().isClientSide) {
            home();
        }
    }

    private void home() {
        Vec3 v = getDeltaMovement();
        double speed = v.length();
        if (flightTicks < 2 || speed < 0.4) {
            return;
        }
        Vec3 dir = v.scale(1 / speed);
        Entity target = homingTarget >= 0 ? level().getEntity(homingTarget) : null;
        if (target == null || !target.isAlive() || flightTicks % 4 == 0) {
            LivingEntity found = findTarget(dir);
            homingTarget = found == null ? -1 : found.getId();
            target = found;
        }
        if (target == null) {
            return;
        }
        Vec3 to = target.getBoundingBox().getCenter().subtract(position());
        double dist = to.length();
        if (dist < 0.5) {
            return;
        }
        to = to.scale(1 / dist);
        double angle = Math.acos(Mth.clamp(dir.dot(to), -1, 1));
        if (angle > Fletching.HOMING_CONE * 1.6 * Mth.DEG_TO_RAD) {
            homingTarget = -1;   // flown past it
            return;
        }
        double max = Fletching.HOMING_TURN * Mth.DEG_TO_RAD;
        Vec3 turned = angle <= max ? to : dir.add(to.subtract(dir).scale(max / angle)).normalize();
        setDeltaMovement(turned.scale(speed));
        hasImpulse = true;   // the clients get the new heading
    }

    /** The hostile nearest the line of flight, inside the cone ahead. */
    @Nullable
    LivingEntity findTarget(Vec3 dir) {
        double range = Fletching.HOMING_RANGE;
        AABB box = getBoundingBox().expandTowards(dir.scale(range)).inflate(range * 0.4);
        Entity owner = getOwner();
        double cosCone = Math.cos(Fletching.HOMING_CONE * Mth.DEG_TO_RAD);
        LivingEntity best = null;
        double bestScore = Double.MAX_VALUE;
        List<LivingEntity> near = level().getEntitiesOfClass(LivingEntity.class, box,
                e -> e instanceof Enemy && e.isAlive() && e != owner && !e.isInvisible());
        for (LivingEntity e : near) {
            Vec3 to = e.getBoundingBox().getCenter().subtract(position());
            double dist = to.length();
            if (dist > range || dist < 1e-3) {
                continue;
            }
            double cos = dir.dot(to) / dist;
            if (cos < cosCone) {
                continue;
            }
            double score = dist * (2 - cos);   // near and straight ahead first
            if (score < bestScore && hasClearPath(e)) {
                best = e;
                bestScore = score;
            }
        }
        return best;
    }

    private boolean hasClearPath(Entity e) {
        Vec3 from = position(), to = e.getBoundingBox().getCenter();
        return level().clip(new net.minecraft.world.level.ClipContext(from, to, net.minecraft.world.level.ClipContext.Block.COLLIDER,
                net.minecraft.world.level.ClipContext.Fluid.NONE, this)).getType() == net.minecraft.world.phys.HitResult.Type.MISS;
    }

    // ------------------------------------------------------------------------------------------------ trails (client)

    private void trail() {
        int color = potionColor();
        if (color != -1) {
            if (!inGround || inGroundTime % 5 == 0) {
                for (int k = 0; k < (inGround ? 1 : 2); k++) {
                    level().addParticle(ColorParticleOption.create(ParticleTypes.ENTITY_EFFECT, color), getRandomX(0.5), getRandomY(),
                            getRandomZ(0.5), 0, 0, 0);
                }
            }
        }
        if (inGround) {
            return;
        }
        Vec3 v = getDeltaMovement();
        double speed = v.length();
        Fletching f = fletching();
        switch (f) {
            case PARROT -> {
                int c = trailColor();
                for (int k = 0; k < 3; k++) {
                    double t = random.nextDouble();
                    int shade = k == 2 ? lighten(c) : c;
                    level().addParticle(ColorParticleOption.create(FletchingRegistry.PLUME, 0xFF000000 | shade),
                            getX() - v.x * t + (random.nextDouble() - 0.5) * 0.12, getY() - v.y * t + 0.05 + (random.nextDouble() - 0.5) * 0.12,
                            getZ() - v.z * t + (random.nextDouble() - 0.5) * 0.12, 0, 0, 0);
                }
            }
            case GOLDEN -> {
                for (int k = 0; k < 3; k++) {
                    double t = random.nextDouble();
                    level().addParticle(FletchingRegistry.GOLD_SPARK, getX() - v.x * t + (random.nextDouble() - 0.5) * 0.2,
                            getY() - v.y * t + (random.nextDouble() - 0.5) * 0.2, getZ() - v.z * t + (random.nextDouble() - 0.5) * 0.2,
                            (random.nextDouble() - 0.5) * 0.02, 0.01, (random.nextDouble() - 0.5) * 0.02);
                }
            }
            case EAGLE -> {
                if (speed > 1.5) {
                    for (int k = 0; k < 2; k++) {
                        double t = k * 0.5 + random.nextDouble() * 0.5;
                        level().addParticle(FletchingRegistry.AIR_STREAK, getX() - v.x * t, getY() - v.y * t, getZ() - v.z * t,
                                v.x * 0.05, v.y * 0.05, v.z * 0.05);
                    }
                }
            }
            default -> {
            }
        }
        if (head() == Head.GUNPOWDER) {   // a lit fuse
            Vec3 tip = position().add(v.normalize().scale(0.4));
            level().addParticle(ParticleTypes.SMOKE, tip.x, tip.y + 0.05, tip.z, 0, 0.01, 0);
            if (tickCount % 2 == 0) {
                level().addParticle(ParticleTypes.SMALL_FLAME, tip.x, tip.y + 0.05, tip.z, 0, 0.005, 0);
            }
        }
    }

    private static int lighten(int c) {
        int r = c >> 16 & 255, g = c >> 8 & 255, b = c & 255;
        return (r + (255 - r) / 2) << 16 | (g + (255 - g) / 2) << 8 | (b + (255 - b) / 2);
    }

    @Override
    public void handleEntityEvent(byte id) {
        if (id == EVENT_POTION_PUFF) {
            int c = potionColor();
            if (c != -1) {
                for (int j = 0; j < 20; j++) {
                    level().addParticle(ColorParticleOption.create(ParticleTypes.ENTITY_EFFECT, c), getRandomX(0.5), getRandomY(),
                            getRandomZ(0.5), 0, 0, 0);
                }
            }
        } else {
            super.handleEntityEvent(id);
        }
    }

    // ------------------------------------------------------------------------------------------------ impact

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (head() == Head.GUNPOWDER) {
            explode(hit.getLocation());
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult hit) {
        super.onHitBlock(hit);
        if (head() == Head.GUNPOWDER) {
            explode(hit.getLocation());
        }
    }

    /**
     * The gunpowder head goes off: a small blast (power {@link #BLAST_POWER}) that hurts everything near. It breaks
     * blocks only when a player fired it and the mobGriefing gamerule is on; arrows from dispensers and mobs never do.
     */
    private void explode(Vec3 at) {
        if (exploded || !(level() instanceof ServerLevel server)) {
            return;
        }
        exploded = true;
        Level.ExplosionInteraction interaction = getOwner() instanceof Player ? Level.ExplosionInteraction.MOB : Level.ExplosionInteraction.NONE;
        server.explode(this, at.x, at.y, at.z, BLAST_POWER, interaction);
        discard();
    }

    @Override
    protected void doPostHurtEffects(LivingEntity target) {
        super.doPostHurtEffects(target);
        Entity source = getEffectSource();
        PotionContents potion = potion();
        if (potion.potion().isPresent()) {
            for (MobEffectInstance e : ((Holder<Potion>) potion.potion().get()).value().getEffects()) {
                target.addEffect(new MobEffectInstance(e.getEffect(), Math.max(e.mapDuration(d -> d / 8), 1), e.getAmplifier(),
                        e.isAmbient(), e.isVisible()), source);
            }
        }
        for (MobEffectInstance e : potion.customEffects()) {
            target.addEffect(e, source);
        }
    }

    // ------------------------------------------------------------------------------------------------ save

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putByte("Curve", entityData.get(CURVE));
        tag.putInt("FlightTicks", flightTicks);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        entityData.set(CURVE, tag.getByte("Curve"));
        flightTicks = tag.getInt("FlightTicks");
    }
}
