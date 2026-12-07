package dev.lowpix.winterworks.mixin.fletching;

import dev.lowpix.winterworks.fletching.FletcherTrades;
import net.minecraft.world.entity.npc.Villager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Every master fletcher sells golden arrows (docs/feathers/FLETCHING.md "Villagers"), whatever two trades vanilla picked. */
@Mixin(Villager.class)
abstract class FletcherTradesMixin {
    @Inject(method = "updateTrades", at = @At("TAIL"))
    private void ww$goldenArrows(CallbackInfo ci) {
        FletcherTrades.ensureGoldenArrows((Villager) (Object) this);
    }
}
