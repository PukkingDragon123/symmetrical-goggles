package dev.lowpix.winterworks.mixin.parrot.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.parrot.ParrotClient;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.layers.ParrotOnShoulderLayer;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Tells ParrotRendererMixin which shoulder parrot is being drawn, so a rare one keeps its colours on a shoulder. */
@Mixin(ParrotOnShoulderLayer.class)
public abstract class ParrotOnShoulderLayerMixin {
    private static final String RENDER =
            "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;ILnet/minecraft/world/entity/player/Player;FFFFZ)V";

    @Inject(method = RENDER, at = @At("HEAD"))
    private void ww$shoulderBegin(PoseStack pose, MultiBufferSource buffers, int light, Player player, float a, float b, float c, float d,
                                  boolean left, CallbackInfo ci) {
        ParrotClient.shoulder = left ? player.getShoulderEntityLeft() : player.getShoulderEntityRight();
    }

    @Inject(method = RENDER, at = @At("RETURN"))
    private void ww$shoulderEnd(PoseStack pose, MultiBufferSource buffers, int light, Player player, float a, float b, float c, float d,
                                boolean left, CallbackInfo ci) {
        ParrotClient.shoulder = null;
    }
}
