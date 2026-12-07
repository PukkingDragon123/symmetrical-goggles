package dev.lowpix.winterworks.mixin.eagle;

import dev.lowpix.winterworks.eagle.EagleEggs;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.BrushItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Brushing eagle eggs out (docs/feathers/EAGLES.md): on each brush stroke (vanilla's, every 10 ticks of brushing; it
 * plays the dust and sound for any block) the stroke is passed to eagle.EagleEggs, which lifts an egg out every few.
 */
@Mixin(BrushItem.class)
public abstract class BrushItemEagleMixin {
    @Inject(method = "onUseTick", at = @At("HEAD"))
    private void ww$brushEagleEggs(Level level, LivingEntity user, ItemStack stack, int remaining, CallbackInfo ci) {
        if (remaining < 0 || !(level instanceof ServerLevel sl) || !(user instanceof Player player)) {
            return;
        }
        int j = ((Item) (Object) this).getUseDuration(stack, user) - remaining + 1;
        if (j % 10 != 5) {
            return;
        }
        HitResult hit = ProjectileUtil.getHitResultOnViewVector(player, e -> !e.isSpectator() && e.isPickable(),
                player.blockInteractionRange());
        if (hit instanceof BlockHitResult bh && hit.getType() == HitResult.Type.BLOCK) {
            EagleEggs.brushStroke(sl, bh.getBlockPos(), player, stack, user.getUsedItemHand(), (j - 5) / 10 + 1);
        }
    }
}
