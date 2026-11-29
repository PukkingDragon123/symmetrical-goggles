package dev.lowpix.winterworks.mixin.client;

import dev.lowpix.winterworks.client.nether.JavelinClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import org.jetbrains.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Withered Javelin's recall (docs/FIXES_0_4.md "The Withered Javelin"): sneak + use with an empty main hand, while
 * a javelin of yours is out there, pulls it home (client.nether.JavelinClient#tryRecall) instead of vanilla's use.
 */
@Mixin(Minecraft.class)
public abstract class JavelinMinecraftMixin {
    @Shadow @Nullable public LocalPlayer player;

    @Inject(method = "startUseItem", at = @At("HEAD"), cancellable = true)
    private void ww$javelinRecall(CallbackInfo ci) {
        if (player != null && !player.isHandsBusy() && JavelinClient.tryRecall(player)) {
            ci.cancel();
        }
    }
}
