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
 * The Falconer's Glove arm (docs/feathers/EAGLES.md): held, or with an eagle on it, that arm is held out level in front
 * of the shoulder, like a crossbow hold, turned a little outward, the forearm's front (the gauntlet's pad) up. It stays
 * steady while walking and sneaking (sneaking only lowers the shoulder), so the eagle on the pad stays put
 * (client.eagle.GlovePerchLayer). PlayerModel copies the arm to its sleeve after this.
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
    private void ww$gloveArm(T entity, float limbSwing, float limbAmount, float age, float headYaw, float headPitch, CallbackInfo ci) {
        HumanoidArm arm = EagleClient.gloveArm(entity);
        if (arm == null) {
            return;
        }
        ModelPart p = arm == HumanoidArm.RIGHT ? rightArm : leftArm;
        p.xRot = -EagleEntity.ARM_PITCH;
        p.yRot = (arm == HumanoidArm.RIGHT ? 1f : -1f) * EagleEntity.ARM_YAW;
        p.zRot = 0f;
    }
}
