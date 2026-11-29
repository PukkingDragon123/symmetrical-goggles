package dev.lowpix.winterworks.mixin.endgear.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.endgear.WandFx;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Who holds the item being drawn (first person and the third-person hand layer both come through here), so the Monolith
 * Wand's renderer can pose it from its holder's charge and aim (client.endgear.MonolithWandRenderer, WandFx).
 */
@Mixin(ItemInHandRenderer.class)
public abstract class WandHolderMixin {
    @Inject(method = "renderItem", at = @At("HEAD"))
    private void ww$wandHolder(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand, PoseStack pose,
                               MultiBufferSource buffers, int light, CallbackInfo ci) {
        WandFx.holder = entity;
    }

    @Inject(method = "renderItem", at = @At("RETURN"))
    private void ww$wandHolderDone(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand, PoseStack pose,
                                   MultiBufferSource buffers, int light, CallbackInfo ci) {
        WandFx.holder = null;
    }
}
