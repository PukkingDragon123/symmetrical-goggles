package dev.lowpix.winterworks.mixin.ocean;

import dev.lowpix.winterworks.ocean.CalmSeas;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.ThrownPotion;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Marks a splash potion's splash, so ocean.CalmSeas can tell a splash hit (an angry whale calms at once). */
@Mixin(ThrownPotion.class)
public abstract class CalmSplashMixin {
    @Inject(method = "applySplash", at = @At("HEAD"))
    private void ww$splashStart(Iterable<MobEffectInstance> effects, Entity source, CallbackInfo ci) {
        CalmSeas.splashing(true);
    }

    @Inject(method = "applySplash", at = @At("RETURN"))
    private void ww$splashEnd(Iterable<MobEffectInstance> effects, Entity source, CallbackInfo ci) {
        CalmSeas.splashing(false);
    }
}
