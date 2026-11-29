package dev.lowpix.winterworks.mixin.endgear.client;

import dev.lowpix.winterworks.endgear.EndPower;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A Depleted End item (endgear.EndPower) looks dull wherever it sits: a dark, greyed veil over its icon (drawn like
 * vanilla's cooldown shade, under the dim bar), whatever its icon is.
 */
@Mixin(GuiGraphics.class)
public abstract class DepletedSlotMixin {
    private static final int VEIL = 0xA0141019;

    @Inject(method = "renderItemDecorations(Lnet/minecraft/client/gui/Font;Lnet/minecraft/world/item/ItemStack;IILjava/lang/String;)V",
            at = @At("HEAD"))
    private void ww$depletedVeil(Font font, ItemStack stack, int x, int y, @Nullable String text, CallbackInfo ci) {
        if (!stack.isEmpty() && EndPower.is(stack) && EndPower.depleted(stack)) {
            ((GuiGraphics) (Object) this).fill(RenderType.guiOverlay(), x, y, x + 16, y + 16, VEIL);
        }
    }
}
