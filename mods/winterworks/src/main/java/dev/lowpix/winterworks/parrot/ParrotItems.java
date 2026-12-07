package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;

/** The parrots' items (ids fixed by the Feathers & Flight contract): the parrot feather and the golden feather. */
public final class ParrotItems {
    public static final Item PARROT_FEATHER = Registry.register(BuiltInRegistries.ITEM, Winterworks.id("parrot_feather"),
            new ParrotFeatherItem(new Item.Properties()));
    public static final Item GOLDEN_FEATHER = Registry.register(BuiltInRegistries.ITEM, Winterworks.id("golden_feather"),
            new Item(new Item.Properties().rarity(Rarity.UNCOMMON)));

    private ParrotItems() {}

    static void init() {}
}
