package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.RegistryAliases;
import dev.lowpix.winterworks.oceanfarm.ShellGritItem;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.level.block.Block;

/**
 * Items of the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13): a block item for every block
 * (the sea glass pebbles are theirs), the oysters' Raw Oyster and Cooked Oyster, shell fragments and shell grit, and the
 * crab's egg. They join the Tides & Treasures creative tab. (Removed in 0.5.1: the pearl, the Pearl Compass, the Pearl
 * Necklace and the Pearl Sprinkler; old saves load them as Raw Oysters, the sprinkler as copper: {@link #init}.)
 */
public final class OceanFarmItems {
    private static final List<Item> TAB_ITEMS = new ArrayList<>();

    /** Raw oyster: a small snack with a raw food's risk (Hunger 15 s, 1 in 7; Nausea 6 s, 1 in 10). */
    public static final FoodProperties RAW_OYSTER_FOOD = new FoodProperties.Builder().nutrition(2).saturationModifier(0.1f).fast()
            .effect(new MobEffectInstance(MobEffects.HUNGER, 300), 0.15f).effect(new MobEffectInstance(MobEffects.CONFUSION, 120), 0.1f).build();
    /** Cooked oyster (furnace, smoker, campfire): better food, safe. */
    public static final FoodProperties COOKED_OYSTER_FOOD = new FoodProperties.Builder().nutrition(5).saturationModifier(0.6f).fast().build();
    public static final Item RAW_OYSTER = reg("raw_oyster", new Item(new Item.Properties().food(RAW_OYSTER_FOOD)));
    public static final Item COOKED_OYSTER = reg("cooked_oyster", new Item(new Item.Properties().food(COOKED_OYSTER_FOOD)));
    public static final Item SHELL_FRAGMENTS = reg("shell_fragments", new Item(new Item.Properties()));
    public static final Item SHELL_GRIT = reg("shell_grit", new ShellGritItem(new Item.Properties()));

    static {
        for (Block b : OceanFarmBlocks.ALL) {
            reg(BuiltInRegistries.BLOCK.getKey(b).getPath(), new BlockItem(b, new Item.Properties()));
        }
    }

    public static final Item HERMIT_CRAB_SPAWN_EGG = reg("hermit_crab_spawn_egg",
            new SpawnEggItem(OceanFarmEntities.HERMIT_CRAB, 0xD8573A, 0xE9D7B4, new Item.Properties()));

    private OceanFarmItems() {}

    private static Item reg(String name, Item item) {
        Registry.register(BuiltInRegistries.ITEM, Winterworks.id(name), item);
        return item;
    }

    /** The creative tab's order: the oysters and their meat, the nacre set, then the crabs and the farm, then the glass. */
    public static List<Item> tabOrder() {
        List<Item> out = new ArrayList<>(List.of(OceanFarmBlocks.OYSTER_CLUSTER.asItem(), RAW_OYSTER, COOKED_OYSTER));
        for (Block b : List.of(OceanFarmBlocks.POLISHED_NACRE, OceanFarmBlocks.POLISHED_NACRE_STAIRS, OceanFarmBlocks.POLISHED_NACRE_SLAB,
                OceanFarmBlocks.POLISHED_NACRE_WALL, OceanFarmBlocks.NACRE_BRICKS, OceanFarmBlocks.NACRE_BRICK_STAIRS,
                OceanFarmBlocks.NACRE_BRICK_SLAB, OceanFarmBlocks.NACRE_BRICK_WALL)) {
            out.add(b.asItem());
        }
        out.addAll(List.of(HERMIT_CRAB_SPAWN_EGG, OceanFarmBlocks.CRAB_BURROW.asItem(), OceanFarmBlocks.MOON_SHELL.asItem(),
                OceanFarmBlocks.CONCH_SHELL.asItem(), OceanFarmBlocks.TURBAN_SHELL.asItem(), SHELL_FRAGMENTS, SHELL_GRIT,
                OceanFarmBlocks.ENRICHED_FARMLAND.asItem()));
        OceanFarmBlocks.SEA_GLASS.values().forEach(b -> out.add(b.asItem()));
        OceanFarmBlocks.FROSTED_SEA_GLASS.values().forEach(b -> out.add(b.asItem()));
        OceanFarmBlocks.FROSTED_SEA_GLASS_PANE.values().forEach(b -> out.add(b.asItem()));
        out.add(OceanFarmBlocks.GREENHOUSE_GLASS.asItem());
        out.add(OceanFarmBlocks.GREENHOUSE_GLASS_PANE.asItem());
        return out;
    }

    /** Ids removed in 0.5.1 and what old saves load them as. */
    public static final List<String> REMOVED_TO_RAW_OYSTER = List.of("pearl", "pearl_compass", "pearl_necklace");

    public static void init() {
        for (String old : REMOVED_TO_RAW_OYSTER) {
            RegistryAliases.add(Registries.ITEM, Winterworks.id(old), Winterworks.id("raw_oyster"));
        }
        // the sprinkler's item comes back as the copper it was made of, its block as air; a compass's saved target as plain
        // custom data (a stack with a component of an unknown type would not load at all)
        RegistryAliases.add(Registries.ITEM, Winterworks.id("pearl_sprinkler"), ResourceLocation.withDefaultNamespace("copper_ingot"));
        RegistryAliases.add(Registries.BLOCK, Winterworks.id("pearl_sprinkler"), ResourceLocation.withDefaultNamespace("air"));
        RegistryAliases.add(Registries.DATA_COMPONENT_TYPE, Winterworks.id("pearl_target"), ResourceLocation.withDefaultNamespace("custom_data"));
        TAB_ITEMS.addAll(tabOrder());
        if (OceanItems.TAB != null) {
            ResourceKey<net.minecraft.world.item.CreativeModeTab> tab = ResourceKey.create(Registries.CREATIVE_MODE_TAB, Winterworks.id("ocean"));
            ItemGroupEvents.modifyEntriesEvent(tab).register(entries -> TAB_ITEMS.forEach(entries::accept));
        }
    }
}
