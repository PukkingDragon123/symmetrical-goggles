package dev.lowpix.winterworks.mixin.parrot.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Parrot;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Baby parrots (Winterworks parrots breed) are drawn at 60 %, their hitbox already halves (LivingEntity.getAgeScale). */
@Mixin(LivingEntityRenderer.class)
public abstract class ParrotBabyScaleMixin {
    @Inject(method = "scale", at = @At("HEAD"))
    private void ww$babyParrot(LivingEntity entity, PoseStack pose, float partial, CallbackInfo ci) {
        if (entity instanceof Parrot p && p.isBaby()) {
            pose.scale(0.6f, 0.6f, 0.6f);
        }
    }
}
