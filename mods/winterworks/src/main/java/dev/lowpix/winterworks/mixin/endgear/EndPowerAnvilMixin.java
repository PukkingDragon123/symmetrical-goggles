package dev.lowpix.winterworks.mixin.endgear;

import dev.lowpix.winterworks.endgear.EndPower;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.util.StringUtil;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.ItemCombinerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Repairing End gear in an anvil (docs/END_UPDATE.md section 19, endgear.EndPower): an End item on the left and its
 * repair material on the right restores End Power (each unit its share; a Depleted item works again after one), using
 * as many units as it needs to be full. One level per unit (plus one for a rename). Anything else is vanilla's.
 */
@Mixin(AnvilMenu.class)
public abstract class EndPowerAnvilMixin extends ItemCombinerMenu {
    @Shadow @Final private DataSlot cost;
    @Shadow private int repairItemCountCost;
    @Shadow private String itemName;

    private EndPowerAnvilMixin(MenuType<?> type, int id, Inventory inv, ContainerLevelAccess access) {
        super(type, id, inv, access);
    }

    @Inject(method = "createResult", at = @At("HEAD"), cancellable = true)
    private void ww$endPowerRepair(CallbackInfo ci) {
        ItemStack left = this.inputSlots.getItem(0), right = this.inputSlots.getItem(1);
        if (!EndPower.is(left) || EndPower.repairFraction(left, right) <= 0f) {
            return;
        }
        ci.cancel();
        ItemStack out = left.copy();
        int units = EndPower.needsRepair(left) ? EndPower.repair(out, right, right.getCount()) : 0;
        if (units <= 0) {
            this.resultSlots.setItem(0, ItemStack.EMPTY);
            this.cost.set(0);
            return;
        }
        int levels = units;
        if (this.itemName != null && !StringUtil.isBlank(this.itemName)) {
            if (!this.itemName.equals(left.getHoverName().getString())) {
                out.set(DataComponents.CUSTOM_NAME, Component.literal(this.itemName));
                levels++;
            }
        } else if (left.has(DataComponents.CUSTOM_NAME)) {
            out.remove(DataComponents.CUSTOM_NAME);
            levels++;
        }
        this.repairItemCountCost = units;
        this.cost.set(levels);
        this.resultSlots.setItem(0, out);
        this.broadcastChanges();
    }
}
