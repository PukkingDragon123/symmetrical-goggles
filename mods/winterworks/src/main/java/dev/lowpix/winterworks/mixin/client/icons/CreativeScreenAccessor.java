package dev.lowpix.winterworks.mixin.client.icons;

import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.world.item.CreativeModeTab;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.gen.Invoker;

/** Dev-only (client.icons.IconShots): pick a creative tab, type a search and scroll, as a player would. */
@Mixin(CreativeModeInventoryScreen.class)
public interface CreativeScreenAccessor {
    @Invoker("selectTab")
    void ww$selectTab(CreativeModeTab tab);

    @Invoker("refreshSearchResults")
    void ww$refreshSearchResults();

    @Accessor("searchBox")
    EditBox ww$searchBox();

    @Accessor("scrollOffs")
    void ww$setScrollOffs(float scroll);
}
