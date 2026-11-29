package dev.lowpix.winterworks.oceangear;

import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/**
 * A piece of the Turtle Shell diving set (docs/OCEAN_UPDATE.md section 5): armour like iron, toughness 1, +10% swim
 * speed ({@link TurtleShell}); the helmet also holds 10 s of air like vanilla's Turtle Shell. The helmet, chestplate,
 * knee guards and boots are drawn as 3D models (client.oceangear.TurtleShellRenderers) over the material's layers.
 */
public class TurtleShellArmorItem extends ArmorItem {
    public TurtleShellArmorItem(Holder<ArmorMaterial> material, Type type, Properties p) {
        super(material, type, p);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.turtle_shell_armor.swim").withStyle(ChatFormatting.BLUE));
        if (getType() == Type.HELMET) {
            lines.add(Component.translatable("item.winterworks.turtle_shell_helmet.air").withStyle(ChatFormatting.BLUE));
        }
    }
}
