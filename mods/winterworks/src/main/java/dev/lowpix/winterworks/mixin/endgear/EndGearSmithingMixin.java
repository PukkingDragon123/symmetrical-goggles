package dev.lowpix.winterworks.mixin.endgear;

import dev.lowpix.winterworks.endgear.EndPowered;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.SmithingRecipeInput;
import net.minecraft.world.item.crafting.SmithingTransformRecipe;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * An End Power item smithed from a plain one (the Monolith Bulwark from a vanilla shield, docs/END_UPDATE.md section 18)
 * starts at full power: the base's wear would read as old-save durability (endgear.EndPower), so it is dropped, with
 * the shield's banner, which the Bulwark doesn't show. Its enchantments and name carry over as vanilla's smithing keeps
 * them. (A recipe's result components can't express this: removing a component the result item doesn't have by
 * default is dropped when the recipe loads.)
 */
@Mixin(SmithingTransformRecipe.class)
public abstract class EndGearSmithingMixin {
    @Inject(method = "assemble(Lnet/minecraft/world/item/crafting/SmithingRecipeInput;Lnet/minecraft/core/HolderLookup$Provider;)Lnet/minecraft/world/item/ItemStack;",
            at = @At("RETURN"))
    private void ww$freshEndGear(SmithingRecipeInput input, HolderLookup.Provider registries, CallbackInfoReturnable<ItemStack> cir) {
        ItemStack out = cir.getReturnValue();
        if (out.getItem() instanceof EndPowered && !(input.base().getItem() instanceof EndPowered)) {
            out.remove(DataComponents.DAMAGE);
            out.remove(DataComponents.BANNER_PATTERNS);
            out.remove(DataComponents.BASE_COLOR);
        }
    }
}
