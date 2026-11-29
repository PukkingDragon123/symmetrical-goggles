package dev.lowpix.winterworks.mixin.endgear.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.endgear.PetrifyShell;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Petrified living entities, players included (client.endgear.PetrifyShell): the body is drawn as it is, then an
 * inflated obsidian crust of its own posed model grows over it with glowing cracks, and crystal shards jut out of it.
 */
@Mixin(LivingEntityRenderer.class)
public abstract class EndGearLivingEntityRendererMixin {
    private static final String RENDER =
            "render(Lnet/minecraft/world/entity/LivingEntity;FFLcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;I)V";

    @SuppressWarnings("rawtypes")
    @Shadow protected EntityModel model;

    @Inject(method = RENDER, at = @At("HEAD"))
    private void ww$petrifyBegin(LivingEntity entity, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light,
                                 CallbackInfo ci) {
        PetrifyShell.begin(entity, partial, pose);
    }

    @Inject(method = RENDER, at = @At(value = "INVOKE", target = "Lcom/mojang/blaze3d/vertex/PoseStack;popPose()V"))
    private void ww$petrifyCrust(LivingEntity entity, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light,
                                 CallbackInfo ci) {
        PetrifyShell.crust(entity, this.model, pose, buffers, light);
    }

    @Inject(method = RENDER, at = @At("TAIL"))
    private void ww$petrifyShards(LivingEntity entity, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light,
                                  CallbackInfo ci) {
        PetrifyShell.render(entity, partial, pose, buffers, light);
        PetrifyShell.end();
    }
}
