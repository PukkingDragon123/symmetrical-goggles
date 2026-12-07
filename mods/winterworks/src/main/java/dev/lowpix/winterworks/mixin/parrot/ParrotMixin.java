package dev.lowpix.winterworks.mixin.parrot;

import dev.lowpix.winterworks.parrot.ParrotBreed;
import dev.lowpix.winterworks.parrot.ParrotData;
import dev.lowpix.winterworks.parrot.ParrotLogic;
import dev.lowpix.winterworks.parrot.WWParrot;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.animal.ShoulderRidingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Feathers & Flight (docs/feathers/PARROTS.md): every vanilla parrot gets a breed (rare colours included, synced), a
 * bundle it can carry (synced, drawn in its feet), stats, trust, a memory of three notes and the delivery state machine
 * (parrot.ParrotData, saved under "WinterworksParrot"). It can be a baby and breeds (seeds; golden carrots for golden
 * parrots). The behaviour itself lives in parrot.ParrotLogic and parrot.ParrotPost; this class only wires it in.
 */
@Mixin(Parrot.class)
public abstract class ParrotMixin extends ShoulderRidingEntity implements WWParrot {
    @Unique
    private static final EntityDataAccessor<Byte> WW_RARE = SynchedEntityData.defineId(Parrot.class, EntityDataSerializers.BYTE);
    @Unique
    private static final EntityDataAccessor<ItemStack> WW_CARRIED = SynchedEntityData.defineId(Parrot.class, EntityDataSerializers.ITEM_STACK);

    @Unique
    private ParrotData ww$data;
    @Unique
    private int ww$shake = Integer.MIN_VALUE;
    @Unique
    private int ww$nod = Integer.MIN_VALUE;

    protected ParrotMixin(EntityType<? extends ShoulderRidingEntity> type, Level level) {
        super(type, level);
    }

    // ------------------------------------------------------------------------------------------ WWParrot
    @Override
    public ParrotBreed ww$breed() {
        ParrotBreed rare = ParrotBreed.fromRareIndex(this.entityData.get(WW_RARE));
        return rare != null ? rare : ParrotBreed.ofVanilla(((Parrot) (Object) this).getVariant());
    }

    @Override
    public void ww$setBreed(ParrotBreed breed) {
        ((Parrot) (Object) this).setVariant(breed.base);
        this.entityData.set(WW_RARE, (byte) breed.rareIndex());
    }

    @Override
    public ItemStack ww$carried() {
        return this.entityData.get(WW_CARRIED);
    }

    @Override
    public void ww$setCarried(ItemStack stack) {
        this.entityData.set(WW_CARRIED, stack.copy());
    }

    @Override
    public ParrotData ww$data() {
        if (ww$data == null) {
            ww$data = new ParrotData();
        }
        return ww$data;
    }

    @Override
    public int ww$shakeStart() {
        return ww$shake;
    }

    @Override
    public int ww$nodStart() {
        return ww$nod;
    }

    @Override
    public void handleEntityEvent(byte id) {
        if (id == EVENT_SHAKE) {
            ww$shake = this.tickCount;
        } else if (id == EVENT_NOD) {
            ww$nod = this.tickCount;
        } else {
            super.handleEntityEvent(id);
        }
    }

    @Override
    public boolean canSitOnShoulder() {
        return ParrotLogic.canSitOnShoulder((Parrot) (Object) this) && super.canSitOnShoulder();
    }

    // ------------------------------------------------------------------------------------------ data
    @Inject(method = "defineSynchedData", at = @At("TAIL"))
    private void ww$define(SynchedEntityData.Builder builder, CallbackInfo ci) {
        builder.define(WW_RARE, (byte) 0);
        builder.define(WW_CARRIED, ItemStack.EMPTY);
    }

    @Inject(method = "addAdditionalSaveData", at = @At("TAIL"))
    private void ww$save(CompoundTag tag, CallbackInfo ci) {
        CompoundTag t = ww$data().save();
        t.putString("Breed", ww$breed().id);
        ItemStack carried = ww$carried();
        if (!carried.isEmpty()) {
            t.put("Carried", carried.save(this.registryAccess()));
        }
        tag.put("WinterworksParrot", t);
    }

    @Inject(method = "readAdditionalSaveData", at = @At("TAIL"))
    private void ww$load(CompoundTag tag, CallbackInfo ci) {
        if (!tag.contains("WinterworksParrot")) {
            return;
        }
        CompoundTag t = tag.getCompound("WinterworksParrot");
        ww$data().load(t);
        if (t.contains("Breed")) {
            ww$setBreed(ParrotBreed.byId(t.getString("Breed")));
        }
        ww$setCarried(t.contains("Carried") ? ItemStack.parse(this.registryAccess(), t.getCompound("Carried")).orElse(ItemStack.EMPTY)
                : ItemStack.EMPTY);
        if (ww$data().stats != null) {
            ww$data().stats.apply((Parrot) (Object) this);
        }
    }

    // ------------------------------------------------------------------------------------------ behaviour
    @Inject(method = "finalizeSpawn", at = @At("TAIL"))
    private void ww$spawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType type, SpawnGroupData data,
                          CallbackInfoReturnable<SpawnGroupData> cir) {
        ParrotLogic.onSpawn((Parrot) (Object) this, level, type);
    }

    @Inject(method = "registerGoals", at = @At("TAIL"))
    private void ww$goals(CallbackInfo ci) {
        ParrotLogic.addGoals((Parrot) (Object) this, this.goalSelector);
    }

    @Inject(method = "aiStep", at = @At("TAIL"))
    private void ww$tick(CallbackInfo ci) {
        ParrotLogic.tick((Parrot) (Object) this);
    }

    @Inject(method = "mobInteract", at = @At("HEAD"), cancellable = true)
    private void ww$interact(Player player, InteractionHand hand, CallbackInfoReturnable<InteractionResult> cir) {
        InteractionResult r = ParrotLogic.interact((Parrot) (Object) this, player, hand);
        if (r != null) {
            cir.setReturnValue(r);
        }
    }

    @Inject(method = "isBaby", at = @At("HEAD"), cancellable = true)
    private void ww$baby(CallbackInfoReturnable<Boolean> cir) {
        cir.setReturnValue(this.getAge() < 0);
    }

    @Inject(method = "isFood", at = @At("HEAD"), cancellable = true)
    private void ww$food(ItemStack stack, CallbackInfoReturnable<Boolean> cir) {
        cir.setReturnValue(ParrotLogic.isBreedingFood((Parrot) (Object) this, stack));
    }

    @Inject(method = "canMate", at = @At("HEAD"), cancellable = true)
    private void ww$canMate(Animal other, CallbackInfoReturnable<Boolean> cir) {
        cir.setReturnValue(ParrotLogic.canMate((Parrot) (Object) this, other));
    }

    @Inject(method = "getBreedOffspring", at = @At("HEAD"), cancellable = true)
    private void ww$offspring(ServerLevel level, AgeableMob mate, CallbackInfoReturnable<AgeableMob> cir) {
        cir.setReturnValue(ParrotLogic.offspring((Parrot) (Object) this, level, mate));
    }
}
