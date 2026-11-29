package dev.lowpix.winterworks.mixin.whale.client;

import dev.lowpix.winterworks.client.whale.WhaleDeckClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** After the crosshair pick, a whale deck cell nearer than what vanilla found becomes the target (client.whale.WhaleDeckClient). */
@Mixin(GameRenderer.class)
public abstract class DeckPickMixin {
    @Shadow
    @Final
    Minecraft minecraft;

    @Inject(method = "pick(F)V", at = @At("TAIL"))
    private void winterworks$deckPick(float partial, CallbackInfo ci) {
        WhaleDeckClient.pick(minecraft, partial);
    }
}
