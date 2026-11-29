package dev.lowpix.winterworks.client.icons;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.fabricmc.fabric.api.resource.ResourcePackActivationType;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * The Winterworks Icons pack (docs/ROUND_2.md section 1.3): our own pixel-art icons for vanilla things (books, boats,
 * saplings, flowers, food, tools and more), drawn by examples/src/winterworks_icon_pack.py into
 * resources/resourcepacks/winterworks_icons. It is a built-in resource pack, on by default; players can switch it off
 * (or reorder it) in Options > Resource Packs like any other pack.
 */
public final class IconPack {
    public static final ResourceLocation ID = Winterworks.id("winterworks_icons");

    private IconPack() {}

    public static void init() {
        FabricLoader.getInstance().getModContainer(Winterworks.MOD_ID).ifPresent(mod ->
                ResourceManagerHelper.registerBuiltinResourcePack(ID, mod, Component.translatable("pack.winterworks.icons"),
                        ResourcePackActivationType.DEFAULT_ENABLED));
    }
}
