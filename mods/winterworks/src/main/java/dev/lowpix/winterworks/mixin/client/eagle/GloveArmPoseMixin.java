package dev.lowpix.winterworks.mixin.client.eagle;

import dev.lowpix.winterworks.client.eagle.EagleClient;
import dev.lowpix.winterworks.eagle.EagleEntity;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * An eagle perched on a player's glove (docs/feathers/EAGLES.md): that arm is held up and forward, the forearm's front
 * (the gauntlet's pad) facing up, where the eagle stands (eagle.EagleEntity.perchPoint). PlayerModel copies the arm to
 * its sleeve after this.
 */
@Mixin(HumanoidModel.class)
public abstract class GloveArmPoseMixin<T extends LivingEntity> {
    @Shadow
    @Final
    public ModelPart rightArm;

    @Shadow
    @Final
    public ModelPart leftArm;

    @Inject(method = "setupAnim(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void ww$eagleOnArm(T entity, float limbSwing, float limbAmount, float age, float headYaw, float headPitch, CallbackInfo ci) {
        HumanoidArm arm = EagleClient.perchArm(entity);
        if (arm == null) {
            return;
        }
        ModelPart p = arm == HumanoidArm.RIGHT ? rightArm : leftArm;
        p.xRot = -EagleEntity.ARM_RAISE;
        p.yRot = arm == HumanoidArm.RIGHT ? -0.12f : 0.12f;
        p.zRot = 0f;
    }
}
