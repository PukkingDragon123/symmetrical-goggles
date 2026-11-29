package dev.lowpix.winterworks.mixin.oceanfarm;

import dev.lowpix.winterworks.oceanfarm.OysterFilter;
import net.minecraft.world.entity.AgeableMob;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Filtered water speeds up breeding and growing up (docs/OCEAN_UPDATE.md section 13; OysterFilter#tickAgeable). */
@Mixin(AgeableMob.class)
public abstract class FilterMobMixin {
    @Inject(method = "aiStep", at = @At("TAIL"))
    private void ww$filtered(CallbackInfo ci) {
        OysterFilter.tickAgeable((AgeableMob) (Object) this);
    }
}
