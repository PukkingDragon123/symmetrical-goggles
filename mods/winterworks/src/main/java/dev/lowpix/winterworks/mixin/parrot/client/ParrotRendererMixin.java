package dev.lowpix.winterworks.mixin.parrot.client;

import dev.lowpix.winterworks.client.parrot.ParrotClient;
import dev.lowpix.winterworks.parrot.WWParrot;
import net.minecraft.client.renderer.entity.ParrotRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.animal.Parrot;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Rare parrot breeds (albino, lutino, hyacinth, scarlet, golden) wear our textures, on the ground and on shoulders. */
@Mixin(ParrotRenderer.class)
public abstract class ParrotRendererMixin {
    @Inject(method = "getTextureLocation(Lnet/minecraft/world/entity/animal/Parrot;)Lnet/minecraft/resources/ResourceLocation;",
            at = @At("HEAD"), cancellable = true)
    private void ww$rareTexture(Parrot parrot, CallbackInfoReturnable<ResourceLocation> cir) {
        ResourceLocation t = WWParrot.breed(parrot).texture();
        if (t != null) {
            cir.setReturnValue(t);
        }
    }

    /** Called by ParrotOnShoulderLayer for the parrot riding a shoulder (only its saved tag is known there). */
    @Inject(method = "getVariantTexture", at = @At("HEAD"), cancellable = true)
    private static void ww$shoulderTexture(Parrot.Variant variant, CallbackInfoReturnable<ResourceLocation> cir) {
        ResourceLocation t = ParrotClient.shoulderTexture();
        if (t != null) {
            cir.setReturnValue(t);
        }
    }
}
