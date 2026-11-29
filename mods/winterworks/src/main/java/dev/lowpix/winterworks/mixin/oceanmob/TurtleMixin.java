package dev.lowpix.winterworks.mixin.oceanmob;

import dev.lowpix.winterworks.oceanmob.SeaTurtle;
import dev.lowpix.winterworks.oceanmob.TurtleGoals;
import dev.lowpix.winterworks.oceanmob.TurtleHiding;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Turtle;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Turtles overhauled (docs/OCEAN_UPDATE.md section 4): basking on beaches, surfacing for air, and (round 2) hiding in
 * their shells (oceanmob.TurtleHiding), with synced flags. They keep vanilla's look: on the client the hidden and
 * peeking flags ease a tuck value that vanilla's model reads (mixin.oceanmob.client.TurtleModelMixin).
 */
@Mixin(Turtle.class)
public abstract class TurtleMixin extends Animal implements SeaTurtle {
    @Unique
    private static final EntityDataAccessor<Byte> WW_TURTLE_FLAGS = SynchedEntityData.defineId(Turtle.class, EntityDataSerializers.BYTE);
    @Unique
    private static final int BASKING = 1, SURFACING = 2, HIDDEN = 4, PEEKING = 8;
    @Unique
    private final TurtleHiding.State ww$hiding = new TurtleHiding.State();
    /** Client: the tuck (0 out .. 1 in) now and a tick ago. */
    @Unique
    private float ww$tuck, ww$tuckO;

    protected TurtleMixin(EntityType<? extends Animal> type, Level level) {
        super(type, level);
    }

    @Inject(method = "defineSynchedData", at = @At("TAIL"))
    private void ww$defineFlags(SynchedEntityData.Builder builder, CallbackInfo ci) {
        builder.define(WW_TURTLE_FLAGS, (byte) 0);
    }

    @Inject(method = "registerGoals", at = @At("TAIL"))
    private void ww$goals(CallbackInfo ci) {
        Turtle self = (Turtle) (Object) this;
        goalSelector.addGoal(-1, new TurtleHiding.HideGoal(self));   // above vanilla's panic (0)
        goalSelector.addGoal(2, new TurtleGoals.Bask(self));
        goalSelector.addGoal(6, new TurtleGoals.Surface(self));
    }

    @Inject(method = "aiStep", at = @At("HEAD"))
    private void ww$hidingTick(CallbackInfo ci) {
        if (!level().isClientSide) {
            TurtleHiding.tick((Turtle) (Object) this);
            return;
        }
        // client: pull in fast (5 ticks); peeking, half out; then all the way out
        ww$tuckO = ww$tuck;
        float want = ww$isHidden() ? 1f : ww$isPeeking() ? 0.45f : 0f;
        ww$tuck = want > ww$tuck ? Math.min(want, ww$tuck + 0.2f) : Math.max(want, ww$tuck - 0.1f);
    }

    /** Hidden: a hit does a fifth of its damage. Any real hit makes it hide (or stay hidden longer). */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        Turtle self = (Turtle) (Object) this;
        float left = level().isClientSide ? amount : TurtleHiding.damage(self, source, amount);
        boolean hit = super.hurt(source, left);
        if (hit && !level().isClientSide && isAlive() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && !self.isLayingEgg()) {
            TurtleHiding.hide(self, TurtleHiding.hideTime(self));
        }
        return hit;
    }

    /** A closed shell sits heavy: hidden, a blow barely shoves it. */
    @Override
    public void knockback(double strength, double x, double z) {
        super.knockback(ww$isHidden() ? strength * TurtleHiding.KNOCKBACK_TAKEN : strength, x, z);
    }

    @Unique
    private boolean ww$flag(int bit) {
        return (entityData.get(WW_TURTLE_FLAGS) & bit) != 0;
    }

    @Unique
    private void ww$setFlag(int bit, boolean on) {
        byte b = entityData.get(WW_TURTLE_FLAGS);
        entityData.set(WW_TURTLE_FLAGS, (byte) (on ? b | bit : b & ~bit));
    }

    @Override
    public boolean ww$isBasking() {
        return ww$flag(BASKING);
    }

    @Override
    public void ww$setBasking(boolean basking) {
        ww$setFlag(BASKING, basking);
    }

    @Override
    public boolean ww$isSurfacing() {
        return ww$flag(SURFACING);
    }

    @Override
    public void ww$setSurfacing(boolean surfacing) {
        ww$setFlag(SURFACING, surfacing);
    }

    @Override
    public boolean ww$isHidden() {
        return ww$flag(HIDDEN);
    }

    @Override
    public boolean ww$isPeeking() {
        return ww$flag(PEEKING);
    }

    @Override
    public void ww$setHidden(boolean hidden, boolean peeking) {
        byte b = entityData.get(WW_TURTLE_FLAGS);
        b = (byte) (hidden ? b | HIDDEN : b & ~HIDDEN);
        b = (byte) (peeking ? b | PEEKING : b & ~PEEKING);
        entityData.set(WW_TURTLE_FLAGS, b);
        if (hidden) {
            ww$setBasking(false);
            ww$setSurfacing(false);
        }
    }

    @Override
    public TurtleHiding.State ww$hiding() {
        return ww$hiding;
    }

    @Override
    public float ww$tuck(float partial) {
        return ww$tuckO + (ww$tuck - ww$tuckO) * partial;
    }
}
