package dev.lowpix.winterworks.mixin.parrot.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.parrot.WWParrot;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.ParrotModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.animal.Parrot;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The parrot's head: a quick shake (no: it can't, or won't), a nod along to the song it sings when it learns a note,
 * and a baby's bigger head (the body is drawn smaller by ParrotBabyScaleMixin).
 */
@Mixin(ParrotModel.class)
public abstract class ParrotModelMixin {
    private static final int SHAKE_TICKS = 20, NOD_TICKS = 12;

    @Shadow @Final private ModelPart head;

    @Inject(method = "setupAnim(Lnet/minecraft/world/entity/animal/Parrot;FFFFF)V", at = @At("TAIL"))
    private void ww$headMoves(Parrot parrot, float limbSwing, float limbAmount, float bob, float yaw, float pitch, CallbackInfo ci) {
        WWParrot w = WWParrot.of(parrot);
        // the renderer's "age" for parrots is its wing flap, so time the head by the tick count
        float now = parrot.tickCount + Minecraft.getInstance().getTimer().getGameTimeDeltaPartialTick(false);
        float s = now - w.ww$shakeStart();
        if (s >= 0 && s < SHAKE_TICKS) {
            head.yRot += Mth.sin(s * 1.9f) * 0.75f * (1f - s / SHAKE_TICKS);
        }
        float n = now - w.ww$nodStart();
        if (n >= 0 && n < NOD_TICKS) {
            head.xRot += Mth.sin(n / NOD_TICKS * Mth.PI) * 0.5f;
        }
        float scale = parrot.isBaby() ? 1.4f : 1f;
        head.xScale = scale;
        head.yScale = scale;
        head.zScale = scale;
    }

    @Inject(method = "renderOnShoulder", at = @At("HEAD"))
    private void ww$shoulderHead(PoseStack pose, VertexConsumer buffer, int light, int overlay, float limbSwing, float limbAmount,
                                 float yaw, float pitch, int age, CallbackInfo ci) {
        head.xScale = 1f;
        head.yScale = 1f;
        head.zScale = 1f;
    }
}
