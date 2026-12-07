package dev.lowpix.winterworks.parrot;

import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.DyedItemColor;

/**
 * winterworks:parrot_feather. Its colour is vanilla's `minecraft:dyed_color` (the shared contract with the fletching
 * agent: an RGB int); the icon is that colour shaded with a hue-shifted ramp (client.parrot.ParrotClient). The tooltip
 * names the breed it came from when the colour is one of theirs.
 */
public class ParrotFeatherItem extends Item {
    public ParrotFeatherItem(Properties properties) {
        super(properties);
    }

    public static ItemStack of(ParrotBreed breed, int count) {
        ItemStack s = new ItemStack(ParrotItems.PARROT_FEATHER, count);
        s.set(DataComponents.DYED_COLOR, new DyedItemColor(breed.feather, false));
        return s;
    }

    /** The feather's colour (the red macaw's when it has none). */
    public static int color(ItemStack stack) {
        DyedItemColor c = stack.get(DataComponents.DYED_COLOR);
        return c == null ? ParrotBreed.RED_BLUE.feather : c.rgb() & 0xFFFFFF;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        ParrotBreed breed = ParrotBreed.byFeather(color(stack));
        if (breed != null) {
            lines.add(Component.translatable(breed.translationKey()).withStyle(ChatFormatting.GRAY));
        }
    }
}
