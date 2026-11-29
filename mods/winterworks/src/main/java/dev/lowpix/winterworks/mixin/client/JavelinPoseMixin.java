package dev.lowpix.winterworks.mixin.client;

import dev.lowpix.winterworks.client.nether.JavelinClient;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Withered Javelin's third-person poses (the jab, the throw's follow-through, the plunge, the recall, the catch,
 * the vault: client.nether.JavelinClient#pose), laid over the humanoid pose; PlayerModel copies them to the sleeves.
 */
@Mixin(HumanoidModel.class)
public abstract class JavelinPoseMixin<T extends LivingEntity> {
    @Inject(method = "setupAnim(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void ww$javelinPose(T entity, float limbSwing, float limbAmount, float age, float headYaw, float headPitch, CallbackInfo ci) {
        JavelinClient.pose((HumanoidModel<?>) (Object) this, entity, age);
    }
}
