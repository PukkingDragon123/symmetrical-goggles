package dev.lowpix.winterworks.mixin.endgear.client;

import dev.lowpix.winterworks.client.endgear.MonolithBulwarkRenderer;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Client: when a shield stops a blow aimed at an entity (entity event 29, the shield's clang), the Monolith Bulwark
 * flexes and flashes in its hands (client.endgear.MonolithBulwarkRenderer).
 */
@Mixin(LivingEntity.class)
public abstract class ShieldHitMixin {
    @Inject(method = "handleEntityEvent", at = @At("HEAD"))
    private void ww$shieldHit(byte id, CallbackInfo ci) {
        if (id == 29) {
            MonolithBulwarkRenderer.onBlocked((LivingEntity) (Object) this);
        }
    }
}
