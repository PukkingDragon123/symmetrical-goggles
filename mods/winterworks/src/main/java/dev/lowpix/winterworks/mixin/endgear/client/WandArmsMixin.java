package dev.lowpix.winterworks.mixin.endgear.client;

import dev.lowpix.winterworks.client.endgear.WandFx;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Charging the Monolith Wand: the staff held up before the caster, the other hand reaching out, then the thrust at the
 * release (client.endgear.WandFx.poseArms; PlayerModel copies the arms to the sleeves after).
 */
@Mixin(HumanoidModel.class)
public abstract class WandArmsMixin<T extends LivingEntity> {
    @Inject(method = "setupAnim(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void ww$wandArms(T entity, float limbSwing, float limbAmount, float age, float headYaw, float headPitch, CallbackInfo ci) {
        WandFx.poseArms((HumanoidModel<?>) (Object) this, entity, age);
    }
}
