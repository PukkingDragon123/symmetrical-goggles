package dev.lowpix.winterworks.mixin.oceangear;

import dev.lowpix.winterworks.oceangear.ElderBoss;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Guardians and the Elder Guardian boss's Guardian Link (oceangear.ElderBoss, docs/OCEAN_UPDATE.md section 6): which
 * elder a guardian is linked to (synced, so its beam's charge looks right on the client), a linked guardian's faster
 * charge, its tether, and the boss's handles on vanilla's laser target and moving flag.
 */
@Mixin(Guardian.class)
public abstract class GuardianMixin extends Monster implements ElderBoss.Linked {
    @Unique
    private static final EntityDataAccessor<Integer> WW_LINK = SynchedEntityData.defineId(Guardian.class, EntityDataSerializers.INT);

    protected GuardianMixin(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Shadow
    abstract void setActiveAttackTarget(int id);

    @Shadow
    abstract void setMoving(boolean moving);

    @Inject(method = "defineSynchedData", at = @At("TAIL"))
    private void ww$defineLink(SynchedEntityData.Builder builder, CallbackInfo ci) {
        builder.define(WW_LINK, 0);
    }

    /** A linked guardian charges its beam in ElderBoss.LINK_ATTACK_TICKS (vanilla: 80). */
    @Inject(method = "getAttackDuration", at = @At("HEAD"), cancellable = true)
    private void ww$linkedCharge(CallbackInfoReturnable<Integer> cir) {
        if (entityData.get(WW_LINK) != 0) {
            cir.setReturnValue(ElderBoss.LINK_ATTACK_TICKS);
        }
    }

    @Inject(method = "aiStep", at = @At("TAIL"))
    private void ww$linkTick(CallbackInfo ci) {
        ElderBoss.linkTick((Guardian) (Object) this);
    }

    @Override
    public int ww$link() {
        return entityData.get(WW_LINK);
    }

    @Override
    public void ww$setLink(int elderId) {
        entityData.set(WW_LINK, elderId);
    }

    @Override
    public void ww$beamAt(int entityId) {
        setActiveAttackTarget(entityId);
    }

    @Override
    public void ww$setMoving(boolean moving) {
        setMoving(moving);
    }
}
