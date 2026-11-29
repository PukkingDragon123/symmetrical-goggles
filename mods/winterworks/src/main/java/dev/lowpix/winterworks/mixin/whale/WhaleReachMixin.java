package dev.lowpix.winterworks.mixin.whale;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import dev.lowpix.winterworks.whale.Whale;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;

/**
 * A hit or a use on a whale's head or tail is a hit on the whale (its parts report its id), so the server's reach
 * check measures to the whale's nearest body box, not to its 9 x 6 middle 15 blocks away.
 */
@Mixin(ServerGamePacketListenerImpl.class)
public abstract class WhaleReachMixin {
    @Shadow
    public ServerPlayer player;

    @ModifyExpressionValue(method = "handleInteract", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/Entity;getBoundingBox()Lnet/minecraft/world/phys/AABB;"))
    private AABB winterworks$whaleReach(AABB box, @com.llamalad7.mixinextras.sugar.Local Entity target) {
        return target instanceof Whale w ? w.nearestBox(player.getEyePosition()) : box;
    }
}
