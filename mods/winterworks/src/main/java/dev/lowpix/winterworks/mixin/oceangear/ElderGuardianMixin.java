package dev.lowpix.winterworks.mixin.oceangear;

import dev.lowpix.winterworks.oceangear.ElderBoss;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MoveTowardsRestrictionGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Every Elder Guardian is the boss (oceangear.ElderBoss): 400 health and armour, vanilla's laser goal swapped for the
 * boss's own attacks and hovering, the synced attack / aim / phase / effects / air column for the client, its linked
 * guardians' ward on hurt, and saving. It keeps vanilla's look, death and renderer; vanilla's charging laser is the
 * stare's telegraph, so its length follows the phase.
 */
@Mixin(ElderGuardian.class)
public abstract class ElderGuardianMixin extends Guardian implements ElderBoss.Holder {
    @Unique
    private static final EntityDataAccessor<Integer> WW_ATTACK = SynchedEntityData.defineId(ElderGuardian.class, EntityDataSerializers.INT);
    @Unique
    private static final EntityDataAccessor<Vector3f> WW_AIM = SynchedEntityData.defineId(ElderGuardian.class, EntityDataSerializers.VECTOR3);
    @Unique
    private static final EntityDataAccessor<Byte> WW_PHASE = SynchedEntityData.defineId(ElderGuardian.class, EntityDataSerializers.BYTE);
    @Unique
    private static final EntityDataAccessor<Byte> WW_FX = SynchedEntityData.defineId(ElderGuardian.class, EntityDataSerializers.BYTE);
    @Unique
    private static final EntityDataAccessor<Vector3f> WW_COLUMN = SynchedEntityData.defineId(ElderGuardian.class, EntityDataSerializers.VECTOR3);
    @Unique
    private final ElderBoss.State ww$boss = new ElderBoss.State();

    protected ElderGuardianMixin(EntityType<? extends Guardian> type, Level level) {
        super(type, level);
    }

    @Inject(method = "createAttributes", at = @At("RETURN"))
    private static void ww$bossAttributes(CallbackInfoReturnable<AttributeSupplier.Builder> cir) {
        cir.getReturnValue().add(Attributes.MAX_HEALTH, ElderBoss.MAX_HEALTH).add(Attributes.FOLLOW_RANGE, ElderBoss.LEASH)
                .add(Attributes.ARMOR, ElderBoss.ARMOR).add(Attributes.ARMOR_TOUGHNESS, ElderBoss.ARMOR_TOUGHNESS)
                .add(Attributes.KNOCKBACK_RESISTANCE, ElderBoss.KNOCKBACK_RESISTANCE);
    }

    /** Vanilla's laser goal and target selector out; the boss's hover goal in (its attacks run from aiStep). */
    @Inject(method = "<init>", at = @At("RETURN"))
    private void ww$bossGoals(EntityType<? extends ElderGuardian> type, Level level, CallbackInfo ci) {
        goalSelector.removeAllGoals(g -> true);
        targetSelector.removeAllGoals(g -> true);
        xpReward = 80;
        ElderGuardian self = (ElderGuardian) (Object) this;
        goalSelector.addGoal(1, new ElderBoss.HoverGoal(self));
        goalSelector.addGoal(5, new MoveTowardsRestrictionGoal(this, 1.0));
        if (randomStrollGoal == null) {
            randomStrollGoal = new RandomStrollGoal(this, 1.0, 400);
        }
        goalSelector.addGoal(7, randomStrollGoal);
        goalSelector.addGoal(8, new LookAtPlayerGoal(this, Player.class, 12f));
        goalSelector.addGoal(9, new RandomLookAroundGoal(this));
    }

    /** Vanilla's charging laser is the stare's telegraph: it charges as long as the phase's telegraph lasts. */
    @Inject(method = "getAttackDuration", at = @At("HEAD"), cancellable = true)
    private void ww$stareTelegraph(CallbackInfoReturnable<Integer> cir) {
        cir.setReturnValue(ElderBoss.STARE_TELEGRAPH[ElderBoss.phase((ElderGuardian) (Object) this)]);
    }

    @Override
    public ElderBoss.State ww$boss() {
        return ww$boss;
    }

    @Override
    public int ww$attackRaw() {
        return entityData.get(WW_ATTACK);
    }

    @Override
    public void ww$setAttackRaw(int raw) {
        entityData.set(WW_ATTACK, raw);
    }

    @Override
    public Vector3f ww$aim() {
        return entityData.get(WW_AIM);
    }

    @Override
    public void ww$setAim(Vector3f aim) {
        entityData.set(WW_AIM, aim);
    }

    @Override
    public byte ww$phase() {
        return entityData.get(WW_PHASE);
    }

    @Override
    public void ww$setPhase(byte phase) {
        entityData.set(WW_PHASE, phase);
    }

    @Override
    public byte ww$fx() {
        return entityData.get(WW_FX);
    }

    @Override
    public void ww$setFx(byte fx) {
        entityData.set(WW_FX, fx);
    }

    @Override
    public Vector3f ww$column() {
        return entityData.get(WW_COLUMN);
    }

    @Override
    public void ww$setColumn(Vector3f column) {
        entityData.set(WW_COLUMN, column);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(WW_ATTACK, (int) ElderBoss.IDLE);
        builder.define(WW_AIM, new Vector3f());
        builder.define(WW_PHASE, (byte) 1);
        builder.define(WW_FX, (byte) 0);
        builder.define(WW_COLUMN, new Vector3f());
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (WW_ATTACK.equals(key) && level().isClientSide) {
            ElderBoss.attackSynced((ElderGuardian) (Object) this, entityData.get(WW_ATTACK));
        }
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) {
            ElderBoss.clientTick((ElderGuardian) (Object) this);
        } else {
            ElderBoss.tick((ElderGuardian) (Object) this);
        }
    }

    /** Its linked guardians shield it (ElderBoss.LINK_WARD). */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        return super.hurt(source, ElderBoss.incoming((ElderGuardian) (Object) this, source, amount));
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        ElderBoss.untrack((ElderGuardian) (Object) this, player);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        ElderBoss.save((ElderGuardian) (Object) this, tag);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        ElderBoss.load((ElderGuardian) (Object) this, tag);
    }
}
