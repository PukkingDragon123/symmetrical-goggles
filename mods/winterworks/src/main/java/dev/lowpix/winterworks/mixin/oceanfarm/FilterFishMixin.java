package dev.lowpix.winterworks.mixin.oceanfarm;

import dev.lowpix.winterworks.oceanfarm.OysterFilter;
import net.minecraft.world.entity.animal.AbstractFish;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Schooling fish multiply in filtered water (docs/OCEAN_UPDATE.md section 13; OysterFilter#tickFish). */
@Mixin(AbstractFish.class)
public abstract class FilterFishMixin {
    @Inject(method = "aiStep", at = @At("TAIL"))
    private void ww$filtered(CallbackInfo ci) {
        OysterFilter.tickFish((AbstractFish) (Object) this);
    }
}
