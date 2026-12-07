package dev.lowpix.winterworks.mixin.endgear;

import dev.lowpix.winterworks.endgear.EndPower;
import dev.lowpix.winterworks.endgear.MonolithBulwarkItem;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Monolith Bulwark is worn by blocked hits and disabled by axes like the vanilla shield
 * (Player only does that for Items.SHIELD); the wear is End Power (endgear.EndPower), and run flat it is Depleted (kept,
 * lowered, useless until repaired) instead of breaking away.
 */
@Mixin(Player.class)
public abstract class EndGearPlayerMixin {
    @Inject(method = "hurtCurrentlyUsedShield", at = @At("HEAD"))
    private void ww$bulwarkWear(float amount, CallbackInfo ci) {
        Player self = (Player) (Object) this;
        ItemStack use = self.getUseItem();
        if (!(use.getItem() instanceof MonolithBulwarkItem)) {
            return;
        }
        if (!self.level().isClientSide) {
            self.awardStat(Stats.ITEM_USED.get(use.getItem()));
        }
        if (amount >= 3.0f && !self.level().isClientSide) {
            EndPower.drain(self, use, (1 + Mth.floor(amount)) * MonolithBulwarkItem.POWER_PER_POINT);
        }
    }

    @Inject(method = "disableShield", at = @At("HEAD"))
    private void ww$bulwarkDisabled(CallbackInfo ci) {
        Player self = (Player) (Object) this;
        if (self.getUseItem().getItem() instanceof MonolithBulwarkItem shield) {
            self.getCooldowns().addCooldown(shield, 100);
        }
    }
}
