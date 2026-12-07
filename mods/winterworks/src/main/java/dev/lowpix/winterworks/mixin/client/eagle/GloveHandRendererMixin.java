package dev.lowpix.winterworks.mixin.client.eagle;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.eagle.FalconersGloveRenderer;
import dev.lowpix.winterworks.eagle.Eagles;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Falconer's Glove in first person (docs/feathers/EAGLES.md): the hand holding it shows the player's own forearm
 * held out in the gauntlet, with vanilla's equip and swing motion, and a perched eagle on it
 * (client.eagle.FalconersGloveRenderer#firstPerson).
 */
@Mixin(ItemInHandRenderer.class)
public abstract class GloveHandRendererMixin {
    @Inject(method = "renderArmWithItem", at = @At("HEAD"), cancellable = true)
    private void ww$falconersGlove(AbstractClientPlayer player, float partial, float pitch, InteractionHand hand, float swing, ItemStack stack,
                                   float equip, PoseStack pose, MultiBufferSource buffers, int light, CallbackInfo ci) {
        if (!stack.is(Eagles.FALCONERS_GLOVE) || player.isScoping()) {
            return;
        }
        ci.cancel();
        if (player.isInvisible()) {
            return;
        }
        HumanoidArm arm = hand == InteractionHand.MAIN_HAND ? player.getMainArm() : player.getMainArm().getOpposite();
        FalconersGloveRenderer.firstPerson(player, arm, partial, equip, swing, pose, buffers, light, stack);
    }
}
