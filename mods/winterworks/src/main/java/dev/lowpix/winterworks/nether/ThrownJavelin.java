package dev.lowpix.winterworks.nether;

import dev.lowpix.winterworks.curse.Curses;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import it.unimi.dsi.fastutil.ints.IntOpenHashSet;
import java.util.List;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A thrown Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"). It flies fast and flat (a fifth of an arrow's
 * gravity) on a soul-fire trail and sticks where it lands; anyone may see it, only its thrower may pick it up (or
 * recall it). What it spends ({@link #spend}: the Soul Heat of a full-charge throw) decides what a hit does: 1 sets it
 * and its targets alight with soul fire, 2 also pierces through to a second target, 3 also detonates a soul-fire burst
 * where it stops (Javelin#burst, no block damage). Skewer pierces more and pins the last target in place
 * (Javelin#pin, the javelin stays stuck in it until the pin ends); Tether III flies it home by itself after a hit.
 *
 * <p>Modes: FLYING (also lying stuck in a block), PINNED (in a target), RECALL (flying back along its soul-fire chain to
 * the thrower, through everything, hitting each mob in its path once: Javelin#recall). A plunge javelin (thrown
 * straight down while falling) falls hard.
 */
public class ThrownJavelin extends AbstractArrow {
    public static final byte FLYING = 0, PINNED = 1, RECALL = 2;
    /** Blocks per tick the recall starts at and reaches (Tether adds to both); the chain reaches 64 blocks. */
    public static final double RECALL_START = 0.9, RECALL_MAX = 1.8, RECALL_TETHER = 0.5, RECALL_RANGE = 64;
    public static final float BASE_DAMAGE = 8.5f, CHAIN_DAMAGE = 4f, CHAIN_TETHER_DAMAGE = 2f;

    private static final EntityDataAccessor<ItemStack> DATA_ITEM = SynchedEntityData.defineId(ThrownJavelin.class, EntityDataSerializers.ITEM_STACK);
    private static final EntityDataAccessor<Byte> DATA_MODE = SynchedEntityData.defineId(ThrownJavelin.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Byte> DATA_SPEND = SynchedEntityData.defineId(ThrownJavelin.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Boolean> DATA_STUCK = SynchedEntityData.defineId(ThrownJavelin.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Integer> DATA_PIN = SynchedEntityData.defineId(ThrownJavelin.class, EntityDataSerializers.INT);

    private float power = 1f;
    private boolean plunge, dealtDamage, burst;
    private int piercesLeft, pinTicks, autoRecall = -1, recallTicks;
    private Vec3 pinOffset = Vec3.ZERO;
    private float pinYaw, pinPitch;
    private final IntOpenHashSet hit = new IntOpenHashSet();
    private final IntOpenHashSet chainHit = new IntOpenHashSet();
    /** Client: the pinned target's id the offset was taken for. */
    private int clientPin = -1;

    public ThrownJavelin(EntityType<? extends ThrownJavelin> type, Level level) {
        super(type, level);
    }

    public ThrownJavelin(Level level, LivingEntity owner, ItemStack stack) {
        super(WWEntities.THROWN_JAVELIN, owner, level, stack, null);
        entityData.set(DATA_ITEM, stack.copy());
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(DATA_ITEM, ItemStack.EMPTY);
        builder.define(DATA_MODE, FLYING);
        builder.define(DATA_SPEND, (byte) 0);
        builder.define(DATA_STUCK, false);
        builder.define(DATA_PIN, -1);
    }

    // ------------------------------------------------------------------------------------------------ setup

    /** A throw: how charged (0.5-1), the Soul Heat it spends (0-3), whether it is a plunge. Server side. */
    public void arm(float power, int spend, boolean plunge) {
        this.power = power;
        this.plunge = plunge;
        entityData.set(DATA_SPEND, (byte) spend);
        piercesLeft = Javelin.level(level(), Javelin.SKEWER, syncedStack()) + (spend >= 2 ? 1 : 0);
        if (spend >= 1) {
            setRemainingFireTicks(0);   // soul fire is drawn by the renderer, not vanilla's flames
        }
    }

    /** The javelin's item (what is picked up): its enchantments, wear and Soul Heat. */
    public ItemStack stack() {
        return getPickupItemStackOrigin();
    }

    /** The item as the client sees it (for the glow, the foil and the enchantments). */
    public ItemStack syncedStack() {
        return entityData.get(DATA_ITEM);
    }

    public byte mode() {
        return entityData.get(DATA_MODE);
    }

    public int spend() {
        return entityData.get(DATA_SPEND);
    }

    /** Stuck in a block (synced: the vault aims at it). */
    public boolean stuck() {
        return entityData.get(DATA_STUCK);
    }

    public boolean plunge() {
        return plunge;
    }

    public boolean recalling() {
        return mode() == RECALL;
    }

    /** Thrown by `e` (only the thrower picks it up, recalls it or vaults to it). */
    public boolean isThrownBy(Entity e) {
        return ownedBy(e);
    }

    public int pinnedId() {
        return entityData.get(DATA_PIN);
    }

    private void setMode(byte m) {
        entityData.set(DATA_MODE, m);
    }

    /** The item changed (Soul Heat): keep the client's copy in step. */
    void itemChanged() {
        entityData.set(DATA_ITEM, stack().copy());
    }

    @Override
    protected ItemStack getDefaultPickupItem() {
        return new ItemStack(WWItems.WITHERED_JAVELIN);
    }

    @Override
    public ItemStack getWeaponItem() {
        return getPickupItemStackOrigin();
    }

    @Override
    protected SoundEvent getDefaultHitGroundSoundEvent() {
        return WWSounds.JAVELIN_STICK;
    }

    @Override
    protected double getDefaultGravity() {
        return plunge ? 0.1 : 0.012;   // fast and flat; a plunge drives straight down
    }

    @Override
    protected float getWaterInertia() {
        return 0.97f;
    }

    @Override
    public boolean shouldRender(double x, double y, double z) {
        return true;
    }

    // ------------------------------------------------------------------------------------------------ tick

    @Override
    public void tick() {
        if (inGroundTime > 4) {
            dealtDamage = true;
        }
        byte mode = mode();
        if (mode == RECALL) {
            tickRecall();
            return;
        }
        if (mode == PINNED) {
            tickPinned();
            return;
        }
        super.tick();
        if (level().isClientSide) {
            trail();
            return;
        }
        boolean stuckNow = inGround;
        if (stuckNow != stuck()) {
            entityData.set(DATA_STUCK, stuckNow);
        }
        if (autoRecall > 0 && --autoRecall == 0) {
            startRecall();
        }
    }

    /** The soul-fire trail (client): flames and a wisp of smoke along the last tick's flight; more when it burns. */
    private void trail() {
        if (inGround || isRemoved()) {
            return;
        }
        Vec3 v = getDeltaMovement();
        if (v.lengthSqr() < 0.04) {
            return;
        }
        int burning = spend();
        int n = 2 + burning;
        for (int i = 0; i < n; i++) {
            double t = i / (double) n;
            double x = getX() - v.x * t, y = getY() - v.y * t, z = getZ() - v.z * t;
            level().addParticle(ParticleTypes.SOUL_FIRE_FLAME, x, y, z, v.x * -0.02, 0.01, v.z * -0.02);
        }
        if (tickCount % 2 == 0) {
            level().addParticle(ParticleTypes.SMOKE, getX() - v.x * 0.5, getY() - v.y * 0.5, getZ() - v.z * 0.5, 0, 0.01, 0);
        }
        if (burning > 0 && tickCount % 2 == 1) {
            level().addParticle(ParticleTypes.SOUL, getX(), getY(), getZ(), 0, 0.02, 0);
        }
    }

    // ------------------------------------------------------------------------------------------------ hits

    @Nullable
    @Override
    protected EntityHitResult findHitEntity(Vec3 from, Vec3 to) {
        return dealtDamage ? null : super.findHitEntity(from, to);
    }

    /** Pierces still to go: while there are, AbstractArrow looks for the next target along the same tick's flight. */
    @Override
    public byte getPierceLevel() {
        return (byte) piercesLeft;
    }

    @Override
    protected boolean canHitEntity(Entity e) {
        return super.canHitEntity(e) && !hit.contains(e.getId()) && e != getOwner();
    }

    @Override
    protected void onHitEntity(EntityHitResult result) {
        Entity target = result.getEntity();
        Entity owner = getOwner();
        hit.add(target.getId());
        int spend = spend();
        float damage = BASE_DAMAGE * (0.6f + 0.4f * power);
        DamageSource source = damageSources().trident(this, owner == null ? this : owner);
        if (level() instanceof ServerLevel sl) {
            damage = EnchantmentHelper.modifyDamage(sl, getWeaponItem(), target, source, damage);
        }
        boolean hurt = target.hurt(source, damage);
        if (hurt && target instanceof LivingEntity le) {
            if (level() instanceof ServerLevel sl) {
                EnchantmentHelper.doPostAttackEffectsWithItemSource(sl, le, source, getWeaponItem());
            }
            doKnockback(le, source);
            doPostHurtEffects(le);
            if (spend >= 1) {
                Curses.soulIgnite(le, Javelin.IGNITE_TICKS);
            }
            if (spend == 0 && owner instanceof Player p && !level().isClientSide) {
                Javelin.addHeat(stack(), level(), p);   // a hit builds Soul Heat; a spending throw doesn't
                itemChanged();
            }
        }
        playSound(WWSounds.JAVELIN_HIT, 1f, spend > 0 ? 0.85f : 1f);
        if (piercesLeft > 0) {
            piercesLeft--;   // through, and on
            setDeltaMovement(getDeltaMovement().scale(0.85));
            if (level() instanceof ServerLevel sl) {
                sl.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, target.getX(), target.getY(0.5), target.getZ(), 8, 0.2, 0.3, 0.2, 0.04);
            }
            return;
        }
        dealtDamage = true;
        int skewer = Javelin.level(level(), Javelin.SKEWER, syncedStack());
        if (!level().isClientSide && skewer > 0 && target instanceof LivingEntity le && le.isAlive()) {
            pinInto(le, Javelin.pinTicks(skewer));
        } else {
            setDeltaMovement(getDeltaMovement().multiply(-0.01, -0.1, -0.01));
        }
        if (spend >= 3) {
            detonate(position());
        }
        if (!level().isClientSide && mode() != PINNED && Javelin.level(level(), Javelin.TETHER, syncedStack()) >= 3) {
            autoRecall = 6;
        }
    }

    @Override
    protected void onHitBlock(BlockHitResult result) {
        super.onHitBlock(result);
        dealtDamage = true;
        if (spend() >= 3) {
            detonate(result.getLocation());
        }
        if (!level().isClientSide && level() instanceof ServerLevel sl) {
            sl.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, result.getLocation().x, result.getLocation().y, result.getLocation().z,
                    6 + 4 * spend(), 0.15, 0.1, 0.15, 0.03);
        }
    }

    private void detonate(Vec3 at) {
        if (burst || level().isClientSide) {
            return;
        }
        burst = true;
        Javelin.burst((ServerLevel) level(), at, this, getOwner(), Javelin.level(level(), Javelin.PYRE, syncedStack()));
    }

    @Override
    protected boolean tryPickup(Player player) {
        if (mode() == RECALL) {
            return false;   // it comes home by itself
        }
        return super.tryPickup(player) || isNoPhysics() && ownedBy(player) && player.getInventory().add(getPickupItem());
    }

    @Override
    public void playerTouch(Player player) {
        if (mode() == FLYING && (ownedBy(player) || getOwner() == null)) {
            super.playerTouch(player);
        }
    }

    @Override
    protected void tickDespawn() {
        if (pickup != Pickup.ALLOWED) {
            super.tickDespawn();   // a creative throw goes after a minute; a real javelin waits for its thrower
        }
    }

    // ------------------------------------------------------------------------------------------------ pinned

    private void pinInto(LivingEntity target, int ticks) {
        setMode(PINNED);
        entityData.set(DATA_PIN, target.getId());
        pinTicks = ticks;
        Vec3 off = position().subtract(target.position());
        double half = target.getBbWidth() * 0.45;
        pinOffset = new Vec3(Math.max(-half, Math.min(half, off.x)), Math.max(0.2, Math.min(target.getBbHeight() * 0.8, off.y)),
                Math.max(-half, Math.min(half, off.z)));
        pinYaw = getYRot();
        pinPitch = getXRot();
        setDeltaMovement(Vec3.ZERO);
        Javelin.pin(target, ticks);
        playSound(WWSounds.JAVELIN_STICK, 1f, 0.7f);
    }

    private void tickPinned() {
        baseTick();
        Entity target = level().getEntity(pinnedId());
        if (level().isClientSide) {
            if (target != null) {
                if (clientPin != pinnedId()) {
                    clientPin = pinnedId();
                    pinOffset = position().subtract(target.position());
                }
                setPos(target.position().add(pinOffset));
            }
            return;
        }
        if (target == null || !target.isAlive() || --pinTicks <= 0) {
            release();
            return;
        }
        setPos(target.position().add(pinOffset));
        setYRot(pinYaw);
        setXRot(pinPitch);
    }

    /** The pin ends: the javelin drops out of its target. */
    private void release() {
        setMode(FLYING);
        entityData.set(DATA_PIN, -1);
        setDeltaMovement(0, -0.1, 0);
        dealtDamage = true;
        if (Javelin.level(level(), Javelin.TETHER, syncedStack()) >= 3) {
            autoRecall = 4;
        }
    }

    // ------------------------------------------------------------------------------------------------ recall

    /** Fly home along the soul-fire chain (sneak-use with an empty hand, or Tether III after a hit). Server side. */
    public void startRecall() {
        if (mode() == RECALL || level().isClientSide) {
            return;
        }
        if (mode() == PINNED) {
            entityData.set(DATA_PIN, -1);
        }
        setMode(RECALL);
        setNoPhysics(true);
        inGround = false;
        dealtDamage = true;
        autoRecall = -1;
        recallTicks = 0;
        chainHit.clear();
        entityData.set(DATA_STUCK, false);
        playSound(WWSounds.JAVELIN_RECALL, 1f, 1f);
        if (getOwner() instanceof ServerPlayer p) {
            Javelin.setPose(p, JavelinPose.RECALL, getId());
        }
    }

    private void tickRecall() {
        baseTick();
        recallTicks++;
        Entity owner = getOwner();
        if (owner == null || !owner.isAlive() || owner.level() != level() || owner.isSpectator() || distanceTo(owner) > RECALL_RANGE * 1.5) {
            if (!level().isClientSide) {
                if (pickup == Pickup.ALLOWED) {
                    spawnAtLocation(getPickupItem(), 0.1f);
                }
                discard();
            }
            return;
        }
        int tether = Javelin.level(level(), Javelin.TETHER, syncedStack());
        double start = RECALL_START + RECALL_TETHER * tether, max = RECALL_MAX + RECALL_TETHER * tether;
        double speed = Math.min(max, start + 0.08 * recallTicks);
        Vec3 hand = owner.getEyePosition().add(0, -0.45, 0);
        Vec3 to = hand.subtract(position());
        double dist = to.length();
        Vec3 move = dist <= speed ? to : to.scale(speed / dist);
        Vec3 from = position();
        setDeltaMovement(move);
        // point back along the chain, the blade toward the thrower
        double h = move.horizontalDistance();
        setYRot((float) (net.minecraft.util.Mth.atan2(move.x, move.z) * (180f / Math.PI)));
        setXRot((float) (net.minecraft.util.Mth.atan2(move.y, h) * (180f / Math.PI)));
        setPos(from.add(move));
        if (level().isClientSide) {
            if (tickCount % 2 == 0) {
                level().addParticle(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY(), getZ(), 0, 0.02, 0);
            }
            return;
        }
        chainHits((ServerLevel) level(), owner, from, position(), tether);
        if (dist <= speed + 0.5) {
            Javelin.catchJavelin(this, owner);
        }
    }

    /** Every mob the javelin passes through on its way home takes the chain's blow once, and catches soul fire. */
    private void chainHits(ServerLevel level, Entity owner, Vec3 from, Vec3 to, int tether) {
        AABB sweep = new AABB(from, to).inflate(0.6);
        List<LivingEntity> in = level.getEntitiesOfClass(LivingEntity.class, sweep, e -> e != owner && e.isAlive() && !e.isSpectator()
                && !chainHit.contains(e.getId()) && !(owner instanceof Player p && (e.isAlliedTo(p) || Javelin.ownPet(p, e))));
        for (LivingEntity e : in) {
            if (e.getBoundingBox().inflate(0.4).clip(from, to).isEmpty() && !e.getBoundingBox().inflate(0.4).contains(to)) {
                continue;
            }
            chainHit.add(e.getId());
            DamageSource source = damageSources().trident(this, owner);
            if (e.hurt(source, CHAIN_DAMAGE + CHAIN_TETHER_DAMAGE * tether)) {
                Curses.soulIgnite(e, 40 + 20 * tether);
                level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, e.getX(), e.getY(0.5), e.getZ(), 10, 0.25, 0.35, 0.25, 0.05);
                level.playSound(null, e.getX(), e.getY(), e.getZ(), WWSounds.JAVELIN_HIT, SoundSource.PLAYERS, 0.8f, 1.3f);
            }
        }
    }

    public int recallTicks() {
        return recallTicks;
    }

    // ------------------------------------------------------------------------------------------------ save

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("DealtDamage", dealtDamage);
        tag.putFloat("Power", power);
        tag.putBoolean("Plunge", plunge);
        tag.putByte("Spend", (byte) spend());
        tag.putInt("Pierces", piercesLeft);
        tag.putBoolean("Recall", mode() == RECALL);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        dealtDamage = tag.getBoolean("DealtDamage");
        power = tag.contains("Power") ? tag.getFloat("Power") : 1f;
        plunge = tag.getBoolean("Plunge");
        entityData.set(DATA_SPEND, tag.getByte("Spend"));
        piercesLeft = tag.getInt("Pierces");
        entityData.set(DATA_ITEM, stack().copy());
        if (tag.getBoolean("Recall")) {
            setMode(RECALL);
            setNoPhysics(true);
        }
    }
}
