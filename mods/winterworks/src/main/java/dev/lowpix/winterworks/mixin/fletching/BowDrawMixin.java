package dev.lowpix.winterworks.mixin.fletching;

import com.llamalad7.mixinextras.sugar.Local;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/**
 * The arrow sets the bow's draw time (docs/feathers/FLETCHING.md "Stats"): the ticks the bow was held are scaled by the
 * arrow it is about to shoot (the one {@code getProjectile} picked), so a gold head reaches full power sooner and a
 * gunpowder head later. Vanilla arrows draw in the vanilla 20 ticks.
 */
@Mixin(BowItem.class)
abstract class BowDrawMixin {
    @ModifyArg(method = "releaseUsing", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/item/BowItem;getPowerForTime(I)F"))
    private int ww$drawTime(int ticks, @Local(ordinal = 1) ItemStack arrow) {
        ArrowSpec spec = ArrowSpec.of(arrow);
        return spec == null ? ticks : Math.round(ticks / spec.drawScale());
    }
}
