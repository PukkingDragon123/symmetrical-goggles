package dev.lowpix.winterworks.oceanmob;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.ocean.ModelPoints;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.OceanSounds;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.SmoothSwimmingLookControl;
import net.minecraft.world.entity.ai.control.SmoothSwimmingMoveControl;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.PanicGoal;
import net.minecraft.world.entity.ai.goal.RandomSwimmingGoal;
import net.minecraft.world.entity.ai.goal.TryFindWaterGoal;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.entity.ai.navigation.WaterBoundPathNavigation;
import net.minecraft.world.entity.animal.Bucketable;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LightBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The anglerfish (docs/OCEAN_UPDATE.md section 3): one entity, two variants (synced).
 * <ul>
 * <li><b>Males</b> (common, below y 20): small anglerfish in the female's style (0.4 blocks; their own model, drawn at {@link #MALE_SCALE}),
 * harmless, bucketable; they swim in small groups (each follows the nearest male of the group with a lower id) and seek
 * out females: one that finds a female with a free latch (her {@code latch_l}, {@code latch_r}, {@code latch_belly}
 * locators) swims to it and latches on with its jaws, riding her (its {@code bite} locator on her latch, facing into her
 * skin, the {@code latched} clip) until she dies.</li>
 * <li><b>Females</b> (rare, below y -10): 3 x 2 blocks, 80 health. They hang in the dark with the lure flaring, lunge at a
 * swimming player and grab them in the jaws (the player rides her, head held in the jaws at {@link #HOLD}, the mouth
 * locator brought forward to the fangs, for {@link #HOLD_TICKS}, taking
 * {@link #HOLD_DAMAGE} a second; hitting her frees you), and swallow small mobs whole.</li>
 * </ul>
 * Locators and pivots are read from the models' exports at runtime (ocean.ModelPoints), so they follow the art.
 * A female's lure really lights the water: a waterlogged vanilla light block kept in the water at the {@link #LURE} locator while a
 * player is near, moved when the lure is more than a block from it, and always put back to water (on moving, death, removal,
 * unload; a light left in a chunk that unloaded first is cleared when the fish loads again, from its saved position).
 */
public class Anglerfish extends WaterAnimal implements Bucketable {
    /** The male's own model (lowpix anglerfish_male, built at about 3x) is drawn at this scale. */
    public static final float MALE_SCALE = 0.3f;
    public static final EntityDimensions FEMALE_SIZE = EntityDimensions.scalable(3.0f, 2.0f).withEyeHeight(1.1f);
    public static final EntityDimensions MALE_SIZE = EntityDimensions.scalable(0.4f, 0.35f).withEyeHeight(0.2f);
    /** The female's locators in model pixels (lowpix: y up, +z forward, feet at y 0), read from the export. */
    public static final Vec3 MOUTH = ModelPoints.get("anglerfish", "mouth", new Vec3(0, 10.6, 8)),
            LURE = ModelPoints.get("anglerfish", "lure", new Vec3(0, 28.4, 17));
    /** Where latched males hang on her: `latch_l`, `latch_r`, `latch_belly` (slots 0, 1, 2). */
    public static final Vec3[] LATCHES = {ModelPoints.get("anglerfish", "latch_l", new Vec3(9.5, 12, -6)),
            ModelPoints.get("anglerfish", "latch_r", new Vec3(-9.5, 12, -6)), ModelPoints.get("anglerfish", "latch_belly", new Vec3(0, 2.5, -7))};
    /** The male's `bite` locator (its jaw's tip, in its own model's pixels): what goes on her latch. */
    public static final Vec3 MALE_BITE = ModelPoints.get("anglerfish_male", "bite", new Vec3(0, 3.7, 12));
    /**
     * Where a held player's eyes are: the mouth locator's height, brought forward between the fangs (a player is far taller
     * than her gape, so the head is held in the jaws and the body hangs out under the chin; from inside, the player looks
     * out between her teeth at the lure).
     */
    public static final Vec3 HOLD = MOUTH.add(0, 0, 7);   // (0, 10.6, 15) with the round 3 model
    /** The body pitches about this height (model pixels): the `body` bone's pivot, the female's and the male's. */
    public static final double PIVOT_Y = ModelPoints.get("anglerfish", "body", new Vec3(0, 12, 0)).y,
            MALE_PIVOT_Y = ModelPoints.get("anglerfish_male", "body", new Vec3(0, 5.5, 0)).y;
    /** Females live below this, males below {@link #MALE_DEPTH}. */
    public static final int FEMALE_DEPTH = -10, MALE_DEPTH = 20;
    public static final int HOLD_TICKS = 60;
    public static final float HOLD_DAMAGE = 4f;
    public static final float FEMALE_HEALTH = 80f, MALE_HEALTH = 3f;
    /** The light level of a female's lure light (males have no lure), and how near a player must be for it to be there. */
    public static final int FEMALE_LIGHT = 15;
    public static final double LIGHT_PLAYER_RANGE = 48;

    public static final byte EV_LUNGE = 100, EV_BITE = 101, EV_FLASH = 102, EV_SWALLOW = 103;
    /** Males: how far they look for a female, and how near the jaw must come to her latch to latch on. */
    public static final double SEEK_RANGE = 24, LATCH_REACH = 0.9, SCHOOL_RANGE = 12;

    private static final EntityDataAccessor<Boolean> FEMALE = SynchedEntityData.defineId(Anglerfish.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> FROM_BUCKET = SynchedEntityData.defineId(Anglerfish.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Boolean> HUNTING = SynchedEntityData.defineId(Anglerfish.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Integer> HELD = SynchedEntityData.defineId(Anglerfish.class, EntityDataSerializers.INT);
    /** A male's latch on the female it rides (0..2, see {@link #LATCHES}), or -1. */
    private static final EntityDataAccessor<Byte> LATCH = SynchedEntityData.defineId(Anglerfish.class, EntityDataSerializers.BYTE);

    // client: one-shot clips (the loops are driven by the renderer from how fast it swims)
    public final AnimationState lungeState = new AnimationState();
    public final AnimationState biteState = new AnimationState();
    public final AnimationState flashState = new AnimationState();
    /** Client: 0 hanging still .. 1 swimming, eased (blends the idle and swim loops). */
    public float swimBlend, swimBlendO;

    @Nullable
    private BlockPos lightPos;
    private int heldTicks, huntCooldown, seekCooldown;
    /** GameTests: let the hunt happen in a tiny test pool, in any light, without the usual waits. */
    public static boolean eager;

    public Anglerfish(EntityType<? extends WaterAnimal> type, Level level) {
        super(type, level);
        this.moveControl = new SmoothSwimmingMoveControl(this, 85, 10, 0.02f, 0.1f, true);
        this.lookControl = new SmoothSwimmingLookControl(this, 10);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, MALE_HEALTH).add(Attributes.MOVEMENT_SPEED, 1.0)
                .add(Attributes.ATTACK_DAMAGE, HOLD_DAMAGE).add(Attributes.FOLLOW_RANGE, 24.0);
    }

    // ------------------------------------------------------------------------------------------------ variant

    public boolean isFemale() {
        return entityData.get(FEMALE);
    }

    /** Sets the variant: size, health and speed follow (the female is slow, heavy and dangerous). */
    public void setFemale(boolean female) {
        getAttribute(Attributes.MAX_HEALTH).setBaseValue(female ? FEMALE_HEALTH : MALE_HEALTH);
        getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(female ? 0.6 : 1.0);
        applyVariant(female);
        setHealth(getMaxHealth());
    }

    private void applyVariant(boolean female) {
        entityData.set(FEMALE, female);
        xpReward = female ? 20 : 1;
        refreshDimensions();
    }

    /** Model scale (female 1, male {@link #MALE_SCALE}). */
    public float modelScale() {
        return isFemale() ? 1f : MALE_SCALE;
    }

    @Override
    public EntityDimensions getDefaultDimensions(Pose pose) {
        return isFemale() ? FEMALE_SIZE : MALE_SIZE;
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (FEMALE.equals(key)) {
            refreshDimensions();
        }
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
        super.defineSynchedData(b);
        b.define(FEMALE, false);
        b.define(FROM_BUCKET, false);
        b.define(HUNTING, false);
        b.define(HELD, -1);
        b.define(LATCH, (byte) -1);
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType reason,
                                        @Nullable SpawnGroupData data) {
        boolean natural = reason == MobSpawnType.NATURAL || reason == MobSpawnType.CHUNK_GENERATION;
        // a natural group may be led by one female (the first of it, 1 in 5, deep down); the rest are males
        boolean grouped = data instanceof Group;
        boolean groupHasFemale = data instanceof Group g && g.female;
        boolean female = reason != MobSpawnType.BUCKET && !grouped && blockPosition().getY() < FEMALE_DEPTH
                && level.getRandom().nextFloat() < (natural ? 0.2f : 0.5f);
        setFemale(female);
        SpawnGroupData out = super.finalizeSpawn(level, difficulty, reason, data);
        return natural ? new Group(female || groupHasFemale) : out;
    }

    /** A natural spawn group: small groups of males, now and then with one female among them (never two). */
    public record Group(boolean female) implements SpawnGroupData {}

    /** Natural spawns: in water below y 20 (the female's depth is decided in finalizeSpawn). */
    public static boolean checkSpawnRules(EntityType<Anglerfish> type, LevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource r) {
        return pos.getY() < MALE_DEPTH && level.getFluidState(pos).is(FluidTags.WATER) && level.getFluidState(pos.above()).is(FluidTags.WATER);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putString("Variant", isFemale() ? "female" : "male");
        tag.putBoolean("FromBucket", fromBucket());
        if (latch() >= 0) {
            tag.putByte("Latch", (byte) latch());
        }
        if (lightPos != null) {
            tag.put("LureLight", NbtUtils.writeBlockPos(lightPos));
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        boolean female = "female".equals(tag.getString("Variant"));
        if (!tag.contains("attributes")) {   // e.g. /summon with {Variant:"female"}: a fresh one of that variant
            setFemale(female);
        } else {
            applyVariant(female);
        }
        setFromBucket(tag.getBoolean("FromBucket"));
        entityData.set(LATCH, tag.contains("Latch") ? tag.getByte("Latch") : (byte) -1);   // vanilla puts it back on her as she loads
        // a light left behind when this fish's chunk unloaded before the light's: cleared on the first tick here
        lightPos = NbtUtils.readBlockPos(tag, "LureLight").orElse(null);
    }

    // ------------------------------------------------------------------------------------------------ bucket (males)

    @Override
    public boolean fromBucket() {
        return entityData.get(FROM_BUCKET);
    }

    @Override
    public void setFromBucket(boolean b) {
        entityData.set(FROM_BUCKET, b);
    }

    @Override
    public void saveToBucketTag(ItemStack stack) {
        Bucketable.saveDefaultDataToBucketTag(this, stack);
    }

    @Override
    public void loadFromBucketTag(CompoundTag tag) {
        Bucketable.loadDefaultDataFromBucketTag(this, tag);
    }

    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(OceanItems.ANGLERFISH_BUCKET);
    }

    @Override
    public SoundEvent getPickupSound() {
        return SoundEvents.BUCKET_FILL_FISH;
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (!isFemale()) {
            return Bucketable.bucketMobPickup(player, hand, this).orElse(super.mobInteract(player, hand));
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public boolean requiresCustomPersistence() {
        return super.requiresCustomPersistence() || fromBucket();
    }

    /** A male and a female never shove each other apart (he has to reach her skin, deep inside her big hitbox). */
    @Override
    public void push(Entity other) {
        if (other instanceof Anglerfish o && o.isFemale() != isFemale()) {
            return;
        }
        super.push(other);
    }

    @Override
    public boolean removeWhenFarAway(double dist) {
        return !fromBucket() && !hasCustomName() && heldPlayer() == null;
    }

    /** A female that despawns takes the males latched on her with her. */
    @Override
    public void checkDespawn() {
        super.checkDespawn();
        if (isRemoved() && isFemale()) {
            for (Entity e : List.copyOf(getPassengers())) {
                if (e instanceof Anglerfish m && !m.isFemale() && !m.requiresCustomPersistenceOwn()) {
                    m.discard();
                }
            }
        }
    }

    private boolean requiresCustomPersistenceOwn() {
        return fromBucket() || hasCustomName() || isPersistenceRequired();
    }

    @Override
    public int getMaxSpawnClusterSize() {
        return 4;
    }

    // ------------------------------------------------------------------------------------------------ loot, sounds

    @Override
    public ResourceKey<LootTable> getDefaultLootTable() {
        return isFemale() ? OceanMobFeature.ANGLERFISH_FEMALE_LOOT : getType().getDefaultLootTable();
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return isInWater() ? OceanSounds.ANGLERFISH_AMBIENT : null;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return OceanSounds.ANGLERFISH_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return OceanSounds.ANGLERFISH_DEATH;
    }

    @Override
    protected SoundEvent getSwimSound() {
        return SoundEvents.FISH_SWIM;
    }

    @Override
    public float getVoicePitch() {
        return isFemale() ? 0.85f + random.nextFloat() * 0.1f : 1.5f + random.nextFloat() * 0.2f;
    }

    @Override
    protected float getSoundVolume() {
        return isFemale() ? 1.4f : 0.5f;
    }

    @Override
    public int getAmbientSoundInterval() {
        return isFemale() ? 200 : 300;
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double d) {
        double r = isFemale() ? 160 : 64;   // the lure is seen from far away in dark water
        return d < r * r;
    }

    // ------------------------------------------------------------------------------------------------ state

    public boolean isHunting() {
        return entityData.get(HUNTING);
    }

    void setHunting(boolean b) {
        entityData.set(HUNTING, b);
    }

    /** The id of the player held in the jaws, or -1. */
    public int heldId() {
        return entityData.get(HELD);
    }

    public boolean isHolding() {
        return heldId() >= 0;
    }

    @Nullable
    public Player heldPlayer() {
        return heldId() >= 0 && level().getEntity(heldId()) instanceof Player p ? p : null;
    }

    public int huntCooldown() {
        return huntCooldown;
    }

    // ------------------------------------------------------------------------------------------------ locators

    /** A point given in model pixels (lowpix coordinates), in the world: scaled, pitched with the body, turned with it. */
    public Vec3 modelPoint(Vec3 px, float partial) {
        Vec3 base = new Vec3(Mth.lerp(partial, xo, getX()), Mth.lerp(partial, yo, getY()), Mth.lerp(partial, zo, getZ()));
        return base.add(offset(px, modelScale(), isFemale() ? PIVOT_Y : MALE_PIVOT_Y, Mth.lerp(partial, xRotO, getXRot()),
                Mth.rotLerp(partial, yBodyRotO, yBodyRot)));
    }

    /** Where model point `px` is from the entity's position, for a model at `scale` pitched (degrees, + nose down) about `pivotY`. */
    public static Vec3 offset(Vec3 px, double scale, double pivotY, float pitchDeg, float yawDeg) {
        double s = scale / 16.0;
        double y = px.y * s, z = px.z * s, pivot = pivotY * s;
        float pitch = pitchDeg * Mth.DEG_TO_RAD;
        double py = pivot + (y - pivot) * Mth.cos(pitch) - z * Mth.sin(pitch);
        double pz = (y - pivot) * Mth.sin(pitch) + z * Mth.cos(pitch);
        float yaw = yawDeg * Mth.DEG_TO_RAD;
        double fx = -Mth.sin(yaw), fz = Mth.cos(yaw);
        double rx = -fz, rz = fx;   // the model's +x side
        return new Vec3(fx * pz + rx * px.x * s, py, fz * pz + rz * px.x * s);
    }

    public Vec3 lurePos() {
        return modelPoint(LURE, 1f);
    }

    public Vec3 mouthPos() {
        return modelPoint(MOUTH, 1f);
    }

    /** Where a held player's eyes are, in the world. */
    public Vec3 holdPos() {
        return modelPoint(HOLD, 1f);
    }

    // ------------------------------------------------------------------------------------------------ latched males

    /** A male's latch slot on the female it rides (0..2), or -1. */
    public int latch() {
        return entityData.get(LATCH);
    }

    /** A male hanging on a female by its jaws. */
    public boolean isLatched() {
        return !isFemale() && latch() >= 0 && getVehicle() instanceof Anglerfish f && f.isFemale();
    }

    /** The males latched on this female. */
    public List<Anglerfish> latchedMales() {
        List<Anglerfish> out = new java.util.ArrayList<>();
        for (Entity e : getPassengers()) {
            if (e instanceof Anglerfish m && !m.isFemale() && m.latch() >= 0) {
                out.add(m);
            }
        }
        return out;
    }

    /** A free latch on this female nearest `from` (world), or -1 when all three are taken (or she isn't a female). */
    public int freeLatch(Vec3 from) {
        if (!isFemale() || !isAlive()) {
            return -1;
        }
        boolean[] taken = new boolean[LATCHES.length];
        for (Anglerfish m : latchedMales()) {
            if (m.latch() < taken.length) {
                taken[m.latch()] = true;
            }
        }
        int best = -1;
        double bestD = Double.MAX_VALUE;
        for (int i = 0; i < LATCHES.length; i++) {
            double d = taken[i] ? Double.MAX_VALUE : modelPoint(LATCHES[i], 1f).distanceToSqr(from);
            if (!taken[i] && d < bestD) {
                best = i;
                bestD = d;
            }
        }
        return best;
    }

    /** The world point of latch `slot` on this female. */
    public Vec3 latchPos(int slot) {
        return modelPoint(LATCHES[Mth.clamp(slot, 0, LATCHES.length - 1)], 1f);
    }

    /** Where this male's jaw tip (`bite`) is, in the world. */
    public Vec3 bitePos() {
        return modelPoint(MALE_BITE, 1f);
    }

    /** This male latches onto `female` at `slot` (it rides her). Returns whether it did. */
    public boolean latchOn(Anglerfish female, int slot) {
        if (level().isClientSide || isFemale() || !female.isFemale() || !female.isAlive() || slot < 0 || slot >= LATCHES.length) {
            return false;
        }
        for (Anglerfish m : female.latchedMales()) {
            if (m.latch() == slot) {
                return false;
            }
        }
        entityData.set(LATCH, (byte) slot);
        if (!startRiding(female, true)) {
            entityData.set(LATCH, (byte) -1);
            return false;
        }
        female.positionRider(this);   // on her at once, not only from her next tick
        getNavigation().stop();
        level().broadcastEntityEvent(this, EV_BITE);
        playSound(OceanSounds.ANGLERFISH_BITE, 0.5f, 1.6f + random.nextFloat() * 0.2f);
        return true;
    }

    /**
     * How a latched male hangs on: facing into her skin (toward her body's axis) and a little forward, so its body
     * trails back in her wake, with its `bite` on the latch. Returns {yaw, pitch} in degrees.
     */
    private float[] latchFacing(Anglerfish male) {
        Vec3 l = LATCHES[Mth.clamp(male.latch(), 0, LATCHES.length - 1)];
        // on a flank: level, nose into her side and a little forward (the `latched` clip lets its tail droop); under her
        // belly: nose up into it, the body hanging below
        Vec3 dir = Math.abs(l.x) > 1.0 ? new Vec3(-Math.signum(l.x), -0.3, 0.85).normalize() : new Vec3(0, 1, 0.3).normalize();
        Vec3 w = offset(l.add(dir), 1f, PIVOT_Y, getXRot(), yBodyRot).subtract(offset(l, 1f, PIVOT_Y, getXRot(), yBodyRot));
        float yaw = (float) (Mth.atan2(w.z, w.x) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(w.y, Math.sqrt(w.x * w.x + w.z * w.z)) * Mth.RAD_TO_DEG);
        return new float[]{yaw, Mth.clamp(pitch, -89f, 89f)};
    }

    /** Latched males hang on by their jaws at their latch; a held player is placed by the attachment point. */
    @Override
    protected void positionRider(Entity passenger, Entity.MoveFunction move) {
        if (!(passenger instanceof Anglerfish m) || m.isFemale() || m.latch() < 0 || !isFemale()) {
            super.positionRider(passenger, move);
            return;
        }
        float[] face = latchFacing(m);
        m.setYRot(face[0]);
        m.yBodyRot = face[0];
        m.yHeadRot = face[0];
        m.setXRot(face[1]);
        Vec3 at = latchPos(m.latch()).subtract(offset(MALE_BITE, MALE_SCALE, MALE_PIVOT_Y, face[1], face[0]));
        move.accept(m, at.x, at.y, at.z);
    }

    /** A held player rides with their eyes at {@link #HOLD}. */
    @Override
    protected Vec3 getPassengerAttachmentPoint(Entity passenger, EntityDimensions dims, float scale) {
        return holdPos().subtract(position()).subtract(0, passenger.getEyeHeight(), 0).add(passenger.getVehicleAttachmentPoint(this));
    }

    @Override
    public Vec3 getDismountLocationForPassenger(LivingEntity passenger) {
        if (passenger instanceof Anglerfish) {
            return passenger.position();   // a latched male just lets go
        }
        Vec3 m = mouthPos();
        Vec3 f = Vec3.directionFromRotation(0, yBodyRot);
        return m.add(f.scale(isFemale() ? 1.6 : 0.3)).add(0, -0.4, 0);
    }

    /** The held player is never in control. */
    @Override
    public LivingEntity getControllingPassenger() {
        return null;
    }

    // ------------------------------------------------------------------------------------------------ AI

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new TryFindWaterGoal(this));
        goalSelector.addGoal(1, new HuntGoal());
        goalSelector.addGoal(2, new PanicGoal(this, 1.3) {
            @Override
            public boolean canUse() {
                return !isFemale() && !isPassenger() && super.canUse();
            }
        });
        goalSelector.addGoal(3, new AvoidEntityGoal<>(this, Player.class, 6f, 1.4, 1.6, EntitySelector.NO_SPECTATORS::test) {
            @Override
            public boolean canUse() {
                return !isFemale() && !isPassenger() && super.canUse();
            }
        });
        goalSelector.addGoal(4, new SeekFemaleGoal());
        goalSelector.addGoal(5, new SchoolGoal());
        goalSelector.addGoal(6, new RandomSwimmingGoal(this, 1.0, 40) {
            @Override
            public boolean canUse() {
                return !isHolding() && !isPassenger() && (!isFemale() || random.nextInt(3) == 0) && super.canUse();
            }
        });
    }

    @Override
    protected PathNavigation createNavigation(Level level) {
        return new WaterBoundPathNavigation(this, level);
    }

    @Override
    public int getMaxHeadXRot() {
        return 1;
    }

    @Override
    public int getMaxHeadYRot() {
        return 1;
    }

    @Override
    public void travel(Vec3 input) {
        if (isEffectiveAi() && isInWater()) {
            moveRelative(getSpeed(), input);
            move(MoverType.SELF, getDeltaMovement());
            setDeltaMovement(getDeltaMovement().scale(isFemale() ? 0.86 : 0.9));
            if (getTarget() == null && !isHunting()) {
                setDeltaMovement(getDeltaMovement().add(0.0, -0.004, 0.0));
            }
        } else {
            super.travel(input);
        }
    }

    @Override
    public void aiStep() {
        if (!isInWater() && onGround() && verticalCollision) {
            setDeltaMovement(getDeltaMovement().add((random.nextFloat() * 2f - 1f) * 0.05f, isFemale() ? 0.25f : 0.4f,
                    (random.nextFloat() * 2f - 1f) * 0.05f));
            setOnGround(false);
            hasImpulse = true;
            makeSound(OceanSounds.ANGLERFISH_FLOP);
        }
        super.aiStep();
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) {
            swimBlendO = swimBlend;
            double v = getDeltaMovement().length() + new Vec3(getX() - xo, getY() - yo, getZ() - zo).length();
            float want = isInWater() && !isPassenger() && v > (isFemale() ? 0.02 : 0.008) ? 1f : 0f;
            swimBlend += (want - swimBlend) * 0.08f;
            return;
        }
        if (huntCooldown > 0) {
            huntCooldown--;
        }
        if (seekCooldown > 0) {
            seekCooldown--;
        }
        if (!isFemale() && latch() >= 0 && !(getVehicle() instanceof Anglerfish)) {
            entityData.set(LATCH, (byte) -1);   // she died or it was pulled off: free again, and in no hurry
            seekCooldown = 600;
        }
        tickHold();
        if ((tickCount + getId()) % 2 == 0) {
            updateLight((ServerLevel) level());
        }
    }

    // ------------------------------------------------------------------------------------------------ grab and swallow

    /** Grabs `p` in the jaws: they ride the mouth for {@link #HOLD_TICKS}, bitten every second, until they hit back. */
    public void grab(Player p) {
        if (level().isClientSide || isHolding() || !p.isAlive()) {
            return;
        }
        if (p.isPassenger()) {
            p.stopRiding();
        }
        if (!p.startRiding(this, true)) {
            return;
        }
        positionRider(p);
        entityData.set(HELD, p.getId());
        heldTicks = HOLD_TICKS;
        setHunting(false);
        getNavigation().stop();
        level().broadcastEntityEvent(this, EV_BITE);
        playSound(OceanSounds.ANGLERFISH_BITE, 1.6f, 0.9f + random.nextFloat() * 0.15f);
        p.hurt(damageSources().mobAttack(this), HOLD_DAMAGE);
    }

    /** Keeps the held player for `ticks` more (screenshots, tests). */
    public void holdFor(int ticks) {
        if (isHolding()) {
            heldTicks = ticks;
        }
    }

    /** Lets go of the held player and spits them out forward; `struggled`: they fought free (a shorter wait to hunt again). */
    public void release(boolean struggled) {
        Player p = heldPlayer();
        entityData.set(HELD, -1);
        heldTicks = 0;
        huntCooldown = struggled ? 100 : 160;
        if (p != null) {
            if (p.getVehicle() == this) {
                p.stopRiding();
            }
            Vec3 f = Vec3.directionFromRotation(0, yBodyRot);
            p.setDeltaMovement(f.scale(0.7).add(0, 0.25, 0));
            p.hurtMarked = true;
        }
        setDeltaMovement(getDeltaMovement().add(Vec3.directionFromRotation(0, yBodyRot).scale(-0.3)));
    }

    private void tickHold() {
        if (!isHolding()) {
            return;
        }
        Player p = heldPlayer();
        if (p == null || !p.isAlive() || p.isSpectator() || p.getAbilities().invulnerable || !isAlive()) {
            release(false);
            return;
        }
        if (p.getVehicle() != this) {   // sneaking doesn't get you out: only hitting her does
            if (p.distanceToSqr(this) > 36 || !p.startRiding(this, true)) {
                release(false);
                return;
            }
        }
        getNavigation().stop();
        setDeltaMovement(getDeltaMovement().scale(0.6));
        heldTicks--;
        if (heldTicks > 0 && heldTicks % 20 == 0) {
            p.hurt(damageSources().mobAttack(this), HOLD_DAMAGE);
            playSound(OceanSounds.ANGLERFISH_BITE, 0.9f, 0.8f + random.nextFloat() * 0.2f);
        }
        if (heldTicks <= 0) {
            release(false);
        }
    }

    /** Swallows a small mob whole. */
    public void swallow(LivingEntity mob) {
        if (level().isClientSide || !mob.isAlive()) {
            return;
        }
        level().broadcastEntityEvent(this, EV_SWALLOW);
        playSound(OceanSounds.ANGLERFISH_BITE, 1.4f, 0.8f);
        if (level() instanceof ServerLevel sl) {
            Vec3 m = mouthPos();
            sl.sendParticles(ParticleTypes.BUBBLE, m.x, m.y, m.z, 12, 0.4, 0.3, 0.4, 0.05);
        }
        mob.discard();
        heal(4f);
        huntCooldown = 80;
    }

    /** Players she goes after: not spectators, not creative (by abilities, so it holds for any kind of player). */
    public static boolean isHuntable(Player p) {
        return !p.isSpectator() && !p.getAbilities().instabuild && !p.getAbilities().invulnerable;
    }

    /** In the water (by its state, or by the block it is in for one whose state isn't ticked). */
    static boolean inWater(Entity e) {
        return e.isInWater() || e.level().getFluidState(e.blockPosition()).is(FluidTags.WATER);
    }

    /** Small mobs a female swallows: fish, squid and the like (not players, not other anglerfish). */
    public static boolean isSwallowable(LivingEntity e) {
        return e.isAlive() && !(e instanceof Player) && !(e instanceof Anglerfish) && e.getBbWidth() <= 0.9f && e.getBbHeight() <= 0.95f
                && !(e instanceof net.minecraft.world.entity.OwnableEntity o && o.getOwnerUUID() != null);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        Player held = heldPlayer();
        boolean hit = super.hurt(source, amount);
        if (!level().isClientSide && held != null && source.getEntity() == held) {
            release(true);   // struggling: hitting her frees you
        }
        return hit;
    }

    @Override
    public void die(DamageSource source) {
        if (!level().isClientSide) {
            clearLight((ServerLevel) level());
            if (isHolding()) {
                release(false);
            }
            for (Anglerfish m : latchedMales()) {
                m.stopRiding();
            }
        }
        super.die(source);
    }

    @Override
    public void remove(RemovalReason reason) {
        if (level() instanceof ServerLevel sl) {
            clearLight(sl);
        }
        super.remove(reason);
    }

    @Override
    public void handleEntityEvent(byte id) {
        switch (id) {
            case EV_LUNGE -> lungeState.start(tickCount);
            case EV_BITE, EV_SWALLOW -> biteState.start(tickCount);
            case EV_FLASH -> flashState.start(tickCount);
            default -> super.handleEntityEvent(id);
        }
    }

    // ------------------------------------------------------------------------------------------------ the lure's light

    /** The light block at the lure, if this fish has one out. */
    @Nullable
    public BlockPos lightPos() {
        return lightPos;
    }

    public static boolean isLureLight(BlockState s) {
        return s.is(Blocks.LIGHT) && s.getValue(LightBlock.WATERLOGGED);
    }

    private static boolean isOpenWater(BlockState s) {
        return s.is(Blocks.WATER) && s.getFluidState().isSource();
    }

    private static boolean chunkLoaded(ServerLevel level, BlockPos pos) {
        return level.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4) != null;
    }

    private void updateLight(ServerLevel level) {
        boolean wanted = isFemale() && isAlive() && isInWater() && level.getNearestPlayer(getX(), getY(), getZ(), LIGHT_PLAYER_RANGE,
                EntitySelector.NO_SPECTATORS) != null;
        if (!wanted) {
            clearLight(level);
            return;
        }
        Vec3 lure = lurePos();
        if (lightPos != null && chunkLoaded(level, lightPos) && !isLureLight(level.getBlockState(lightPos))) {
            lightPos = null;   // someone replaced it
        }
        if (lightPos != null && lure.distanceToSqr(Vec3.atCenterOf(lightPos)) <= 1.0) {
            return;   // moved less than a block
        }
        BlockPos target = BlockPos.containing(lure);
        if (target.equals(lightPos)) {
            return;
        }
        if (!chunkLoaded(level, target) || !isOpenWater(level.getBlockState(target))) {
            if (lightPos != null && lure.distanceToSqr(Vec3.atCenterOf(lightPos)) > 4.0) {
                clearLight(level);
            }
            return;
        }
        clearLight(level);
        level.setBlock(target, Blocks.LIGHT.defaultBlockState().setValue(LightBlock.LEVEL, FEMALE_LIGHT)
                .setValue(LightBlock.WATERLOGGED, true), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        lightPos = target;
    }

    /**
     * Puts the lure's light block back to water. Only touches a chunk that is still in memory (never loads one, so it is safe
     * while chunks unload); if the light's chunk is already gone the position stays saved with the fish for next time.
     */
    public void clearLight(ServerLevel level) {
        if (lightPos == null) {
            return;
        }
        if (!chunkLoaded(level, lightPos)) {
            return;
        }
        try {
            if (isLureLight(level.getBlockState(lightPos))) {
                level.setBlock(lightPos, Blocks.WATER.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
            }
        } catch (RuntimeException e) {
            Winterworks.LOG.warn("anglerfish light at {} not cleared: {}", lightPos, e.toString());
        }
        lightPos = null;
    }

    // ------------------------------------------------------------------------------------------------ the males

    /** GameTests: males seek at once (no random wait). */
    public static boolean eagerMales;

    /**
     * A free male looks round now and then for a female with a free latch within {@link #SEEK_RANGE}, swims to the
     * latch (the path, then straight at it), and latches on when its jaw is there.
     */
    final class SeekFemaleGoal extends Goal {
        @Nullable
        private Anglerfish female;
        private int slot = -1, time;

        SeekFemaleGoal() {
            setFlags(java.util.EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (isFemale() || isPassenger() || !isInWater() || seekCooldown > 0 || (!eagerMales && random.nextInt(20) != 0)) {
                return false;
            }
            female = null;
            double best = Double.MAX_VALUE;
            for (Anglerfish f : level().getEntitiesOfClass(Anglerfish.class, getBoundingBox().inflate(SEEK_RANGE, SEEK_RANGE * 0.5, SEEK_RANGE),
                    f -> f.isFemale() && f.isAlive() && f.isInWater())) {
                double d = f.distanceToSqr(Anglerfish.this);
                if (d < best && f.freeLatch(position()) >= 0) {
                    best = d;
                    female = f;
                }
            }
            if (female == null) {
                seekCooldown = 40 + random.nextInt(60);   // nothing near: look again in a few seconds
                return false;
            }
            slot = female.freeLatch(position());
            return slot >= 0;
        }

        @Override
        public boolean canContinueToUse() {
            return female != null && female.isAlive() && !isPassenger() && time < 600 && distanceToSqr(female) < SEEK_RANGE * SEEK_RANGE * 2;
        }

        @Override
        public void start() {
            time = 0;
        }

        @Override
        public void stop() {
            female = null;
            slot = -1;
            getNavigation().stop();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            if (female == null) {
                return;
            }
            time++;
            if (time % 20 == 0) {   // someone else took that latch: take the next free one
                int s = female.freeLatch(position());
                if (s < 0) {
                    female = null;
                    seekCooldown = 100;
                    return;
                }
                slot = s;
            }
            Vec3 target = female.latchPos(slot);
            Vec3 jaw = bitePos();
            getLookControl().setLookAt(target.x, target.y, target.z, 10f, 10f);
            if (jaw.distanceTo(target) < LATCH_REACH || position().distanceTo(target) < LATCH_REACH * 0.8) {
                latchOn(female, slot);
                female = null;
                return;
            }
            Vec3 aim = target.add(position().subtract(jaw));   // where its body must be for the jaw to touch the latch
            Vec3 to = aim.subtract(position());
            if (to.length() < 3.0) {   // the last blocks straight at it (the path ends short of a point inside her)
                getNavigation().stop();
                Vec3 v = to.normalize().scale(Math.min(0.14, to.length() * 0.5));
                setDeltaMovement(getDeltaMovement().scale(0.5).add(v));
                float yaw = (float) (Mth.atan2(to.z, to.x) * Mth.RAD_TO_DEG) - 90f;
                setYRot(Mth.approachDegrees(getYRot(), yaw, 20f));
                yBodyRot = getYRot();
                yHeadRot = getYRot();
            } else if (time % 10 == 1 || getNavigation().isDone()) {
                getNavigation().moveTo(aim.x, aim.y, aim.z, 1.3);
            }
        }
    }

    /**
     * Males swim in small groups: a free male keeps near the nearest free male of lower id within {@link #SCHOOL_RANGE}
     * (so every group follows its lowest id, which just roams), a few blocks behind.
     */
    final class SchoolGoal extends Goal {
        @Nullable
        private Anglerfish leader;
        private int time;

        SchoolGoal() {
            setFlags(java.util.EnumSet.of(Flag.MOVE));
        }

        @Nullable
        private Anglerfish findLeader() {
            Anglerfish best = null;
            double bestD = Double.MAX_VALUE;
            for (Anglerfish m : level().getEntitiesOfClass(Anglerfish.class, getBoundingBox().inflate(SCHOOL_RANGE, SCHOOL_RANGE * 0.5, SCHOOL_RANGE),
                    m -> m != Anglerfish.this && !m.isFemale() && !m.isPassenger() && m.isAlive() && m.getId() < getId())) {
                double d = m.distanceToSqr(Anglerfish.this);
                if (d < bestD) {
                    bestD = d;
                    best = m;
                }
            }
            return best;
        }

        @Override
        public boolean canUse() {
            if (isFemale() || isPassenger() || !isInWater() || (tickCount + getId()) % 20 != 0) {
                return false;
            }
            leader = findLeader();
            return leader != null && distanceToSqr(leader) > 3.0 * 3.0;
        }

        @Override
        public boolean canContinueToUse() {
            return leader != null && leader.isAlive() && !leader.isPassenger() && !isPassenger() && time < 200
                    && distanceToSqr(leader) > 2.0 * 2.0 && distanceToSqr(leader) < SCHOOL_RANGE * SCHOOL_RANGE * 2;
        }

        @Override
        public void start() {
            time = 0;
        }

        @Override
        public void stop() {
            leader = null;
            getNavigation().stop();
        }

        @Override
        public void tick() {
            time++;
            if (leader != null && time % 10 == 1) {
                getNavigation().moveTo(leader, 1.15);
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ the hunt

    /**
     * A female's hunt: pick a swimming player (or a small mob) in sight, hang still and flare the lure while it comes near
     * (drifting closer), then lunge; the jaws grab a player or swallow a small mob. A miss waits a moment, then she lures again.
     */
    final class HuntGoal extends Goal {
        private static final int STALK = 0, LUNGE = 1;
        @Nullable
        private LivingEntity prey;
        private int phase, timer, misses;
        private Vec3 lungeDir = Vec3.ZERO;

        HuntGoal() {
            setFlags(java.util.EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (!isFemale() || isHolding() || huntCooldown > 0 || !isInWater()) {
                return false;
            }
            if (!eager && random.nextInt(10) != 0) {
                return false;
            }
            prey = findPrey();
            return prey != null;
        }

        @Override
        public boolean canContinueToUse() {
            return prey != null && prey.isAlive() && !isHolding() && isInWater() && distanceToSqr(prey) < 26 * 26
                    && !(prey instanceof Player p && !isHuntable(p));
        }

        @Nullable
        private LivingEntity findPrey() {
            AABB box = getBoundingBox().inflate(20, 12, 20);
            Player best = null;
            double bestD = Double.MAX_VALUE;
            for (Player p : level().getEntitiesOfClass(Player.class, box, p -> p.isAlive() && isHuntable(p) && inWater(p)
                    && !p.isPassenger() && hasLineOfSight(p))) {
                double d = distanceToSqr(p);
                if (d < bestD) {
                    best = p;
                    bestD = d;
                }
            }
            if (best != null) {
                return best;
            }
            List<LivingEntity> small = level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(10, 6, 10),
                    e -> isSwallowable(e) && inWater(e) && hasLineOfSight(e));
            if (!small.isEmpty() && (eager || random.nextInt(4) == 0)) {
                return small.get(random.nextInt(small.size()));
            }
            return null;
        }

        @Override
        public void start() {
            phase = STALK;
            timer = 0;
            misses = 0;
            setHunting(true);
            level().broadcastEntityEvent(Anglerfish.this, EV_FLASH);
        }

        @Override
        public void stop() {
            setHunting(false);
            prey = null;
            getNavigation().stop();
            if (huntCooldown <= 0 && !isHolding()) {
                huntCooldown = 60;
            }
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            if (prey == null) {
                return;
            }
            timer++;
            Vec3 aim = prey.position().add(0, prey.getBbHeight() * 0.45, 0);
            getLookControl().setLookAt(aim.x, aim.y, aim.z, 6f, 6f);
            double dist = mouthPos().distanceTo(aim);
            if (phase == STALK) {
                // hang in the dark, flaring the lure; drift closer, then lunge
                if (dist > 5.0) {
                    getNavigation().moveTo(prey, 0.7);
                } else {
                    getNavigation().stop();
                }
                turnTowards(aim, 4f);
                if (timer % 30 == 0) {
                    level().broadcastEntityEvent(Anglerfish.this, EV_FLASH);
                }
                if ((dist < 6.5 && timer > (eager ? 10 : 30)) || (timer > 200 && dist < 9)) {
                    phase = LUNGE;
                    timer = 0;
                    lungeDir = aim.subtract(mouthPos()).normalize();
                    getNavigation().stop();
                    level().broadcastEntityEvent(Anglerfish.this, EV_LUNGE);
                    playSound(OceanSounds.ANGLERFISH_LUNGE, 1.8f, 0.9f + random.nextFloat() * 0.2f);
                } else if (timer > 400) {
                    prey = null;   // gave up
                }
                return;
            }
            // LUNGE (the clip is 0.6 s): a burst along the line to the prey, steering a little
            turnTowards(aim, 12f);
            lungeDir = lungeDir.scale(0.8).add(aim.subtract(mouthPos()).normalize().scale(0.2)).normalize();
            double speed = timer < 4 ? 0.25 + timer * 0.12 : 0.6;
            setDeltaMovement(lungeDir.scale(speed));
            double reach = 1.1 + prey.getBbWidth() * 0.5;
            if (dist < reach || getBoundingBox().inflate(0.2).intersects(prey.getBoundingBox()) && dist < reach + 1.0) {
                if (prey instanceof Player p) {
                    grab(p);
                } else {
                    swallow(prey);
                }
                prey = null;
                return;
            }
            if (timer >= 12) {   // missed
                setDeltaMovement(getDeltaMovement().scale(0.3));
                phase = STALK;
                timer = 0;
                huntCooldown = 0;
                if (++misses >= 3) {
                    prey = null;
                    huntCooldown = 100;
                }
            }
        }

        private void turnTowards(Vec3 at, float maxDeg) {
            double dx = at.x - getX(), dz = at.z - getZ(), dy = at.y - (getY() + getBbHeight() * 0.5);
            float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
            float pitch = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
            setYRot(Mth.approachDegrees(getYRot(), yaw, maxDeg));
            yBodyRot = getYRot();
            yHeadRot = getYRot();
            setXRot(Mth.approachDegrees(getXRot(), Mth.clamp(pitch, -45f, 45f), maxDeg * 0.5f));
        }
    }
}
