package dev.lowpix.winterworks.mixin.client;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.nether.JavelinClient;
import dev.lowpix.winterworks.registry.WWItems;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Withered Javelin in first person (docs/FIXES_0_4.md "The Withered Javelin"): its jab is a straight thrust drawn
 * by client.nether.WitheredJavelinRenderer, so vanilla's sword arc is skipped for it; and the empty hand takes the
 * javelin's poses (reaching after a plunge, held out during a recall, thrown ahead on a vault: JavelinClient).
 */
@Mixin(ItemInHandRenderer.class)
public abstract class JavelinHandMixin {
    @WrapOperation(method = "renderArmWithItem", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/renderer/ItemInHandRenderer;applyItemArmAttackTransform(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/world/entity/HumanoidArm;F)V"))
    private void ww$javelinJab(ItemInHandRenderer self, PoseStack pose, HumanoidArm arm, float swing, Operation<Void> original,
                               @Local(argsOnly = true) ItemStack stack) {
        if (!stack.is(WWItems.WITHERED_JAVELIN)) {
            original.call(self, pose, arm, swing);
        }
    }

    @Inject(method = "renderPlayerArm", at = @At("HEAD"))
    private void ww$javelinArm(PoseStack pose, MultiBufferSource buffers, int light, float equip, float swing, HumanoidArm side,
                               CallbackInfo ci) {
        JavelinClient.firstPersonArm(pose, side);
    }
}
