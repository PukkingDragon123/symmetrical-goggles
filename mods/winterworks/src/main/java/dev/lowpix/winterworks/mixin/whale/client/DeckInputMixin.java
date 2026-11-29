package dev.lowpix.winterworks.mixin.whale.client;

import dev.lowpix.winterworks.client.whale.WhaleDeckClient;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Attacks and uses aimed at a whale deck cell go to client.whale.WhaleDeckClient instead of vanilla's block handling. */
@Mixin(Minecraft.class)
public abstract class DeckInputMixin {
    @Shadow
    private int rightClickDelay;
    @Shadow
    protected int missTime;

    @Inject(method = "startAttack", at = @At("HEAD"), cancellable = true)
    private void winterworks$deckAttack(CallbackInfoReturnable<Boolean> cir) {
        if (WhaleDeckClient.active() && missTime <= 0) {
            cir.setReturnValue(WhaleDeckClient.startAttack((Minecraft) (Object) this));
        }
    }

    @Inject(method = "continueAttack", at = @At("HEAD"), cancellable = true)
    private void winterworks$deckMine(boolean down, CallbackInfo ci) {
        if (WhaleDeckClient.active()) {
            WhaleDeckClient.continueAttack((Minecraft) (Object) this, down);
            ci.cancel();
        }
    }

    @Inject(method = "startUseItem", at = @At("HEAD"), cancellable = true)
    private void winterworks$deckUse(CallbackInfo ci) {
        if (WhaleDeckClient.active() && WhaleDeckClient.use((Minecraft) (Object) this)) {
            rightClickDelay = 4;
            ci.cancel();
        }
    }
}
