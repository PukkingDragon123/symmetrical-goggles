package dev.lowpix.winterworks.mixin.fletching.client;

import dev.lowpix.winterworks.fletching.FletchingFeature;
import net.minecraft.client.player.AbstractClientPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/** The bow's zoom follows the arrow's draw time (docs/feathers/FLETCHING.md "Stats"), like the pull animation. */
@Mixin(AbstractClientPlayer.class)
abstract class BowZoomMixin {
    @ModifyConstant(method = "getFieldOfViewModifier", constant = @Constant(floatValue = 20.0F))
    private float ww$drawTicks(float ticks) {
        AbstractClientPlayer self = (AbstractClientPlayer) (Object) this;
        return ticks * FletchingFeature.drawScale(self, self.getUseItem());
    }
}
