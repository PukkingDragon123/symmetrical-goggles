package dev.lowpix.winterworks.mixin.endgear;

import dev.lowpix.winterworks.endgear.EndPower;
import dev.lowpix.winterworks.endgear.ObsidianShieldItem;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * The Obsidian Shield and the Monolith Bulwark are worn by blocked hits and disabled by axes like the vanilla shield
 * (Player only does that for Items.SHIELD); the wear is End Power (endgear.EndPower), and run flat it is Depleted (kept,
 * lowered, useless until repaired) instead of breaking away.
 */
@Mixin(Player.class)
public abstract class EndGearPlayerMixin {
    @Inject(method = "hurtCurrentlyUsedShield", at = @At("HEAD"))
    private void ww$obsidianShieldWear(float amount, CallbackInfo ci) {
        Player self = (Player) (Object) this;
        ItemStack use = self.getUseItem();
        if (!(use.getItem() instanceof ObsidianShieldItem)) {
            return;
        }
        if (!self.level().isClientSide) {
            self.awardStat(Stats.ITEM_USED.get(use.getItem()));
        }
        if (amount >= 3.0f && !self.level().isClientSide && use.getItem() instanceof ObsidianShieldItem shield) {
            EndPower.drain(self, use, (1 + Mth.floor(amount)) * shield.powerPerPoint());
        }
    }

    @Inject(method = "disableShield", at = @At("HEAD"))
    private void ww$obsidianShieldDisabled(CallbackInfo ci) {
        Player self = (Player) (Object) this;
        if (self.getUseItem().getItem() instanceof ObsidianShieldItem shield) {
            self.getCooldowns().addCooldown(shield, 100);
        }
    }
}
