package dev.lowpix.winterworks.mixin.fletching;

import dev.lowpix.winterworks.fletching.FletchingFeature;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * The arrow sets the crossbow's charge time too (docs/feathers/FLETCHING.md "Stats"), scaled like the bow's draw by the
 * arrow it would load next. Used on both sides (the pull animation reads it), so both see the same time.
 */
@Mixin(CrossbowItem.class)
abstract class CrossbowChargeMixin {
    @Inject(method = "getChargeDuration", at = @At("RETURN"), cancellable = true)
    private static void ww$chargeTime(ItemStack crossbow, LivingEntity shooter, CallbackInfoReturnable<Integer> cir) {
        if (!CrossbowItem.isCharged(crossbow)) {
            float scale = FletchingFeature.drawScale(shooter, crossbow);
            if (scale != 1f) {
                cir.setReturnValue(Math.max(4, Math.round(cir.getReturnValueI() * scale)));
            }
        }
    }
}
