package dev.lowpix.winterworks.mixin.oceangear.client;

import dev.lowpix.winterworks.client.oceangear.ElderFxLayer;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.GuardianRenderer;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.entity.monster.Guardian;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Vanilla draws a guardian only while it (or its laser) is in view; the Elder Guardian boss's beam, pressure ring and
 * air column (client.oceangear.ElderFxLayer) reach far past it, so they keep it drawn while they are on.
 */
@Mixin(GuardianRenderer.class)
public abstract class GuardianRendererMixin {
    @Inject(method = "shouldRender(Lnet/minecraft/world/entity/monster/Guardian;Lnet/minecraft/client/renderer/culling/Frustum;DDD)Z",
            at = @At("RETURN"), cancellable = true)
    private void ww$elderFxInView(Guardian g, Frustum frustum, double x, double y, double z, CallbackInfoReturnable<Boolean> cir) {
        if (!cir.getReturnValueZ() && g instanceof ElderGuardian eg && eg.distanceToSqr(x, y, z) < 80 * 80 && ElderFxLayer.active(eg)) {
            cir.setReturnValue(true);
        }
    }
}
