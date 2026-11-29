package dev.lowpix.winterworks.mixin.client.icons;

import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.world.item.CreativeModeTab;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.gen.Invoker;

/** Dev-only (client.icons.ModIconShots): pick a creative tab and scroll it, as a player would. */
@Mixin(CreativeModeInventoryScreen.class)
public interface CreativeScreenAccessor {
    @Invoker("selectTab")
    void ww$selectTab(CreativeModeTab tab);

    @Accessor("scrollOffs")
    void ww$setScrollOffs(float scroll);
}
