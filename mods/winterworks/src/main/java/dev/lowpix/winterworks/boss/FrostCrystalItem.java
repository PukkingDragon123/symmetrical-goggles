package dev.lowpix.winterworks.boss;

import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * The Frost Crystal (ROUND_2.md 5): a rare find in a frozen den's chest. Used on a Frost Mauler that is below 25%
 * health or stunned, it tames it (FrostMaulerEntity#mobInteract does the work).
 */
public class FrostCrystalItem extends Item {
    public FrostCrystalItem(Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.frost_crystal.tip").withStyle(ChatFormatting.AQUA));
    }
}
