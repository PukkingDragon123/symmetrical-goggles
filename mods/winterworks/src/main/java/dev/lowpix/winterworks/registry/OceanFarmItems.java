package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.oceanfarm.PearlCompassItem;
import dev.lowpix.winterworks.oceanfarm.PearlNecklaceItem;
import dev.lowpix.winterworks.oceanfarm.ShellGritItem;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.level.block.Block;

/**
 * Items of the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13): a block item for every block
 * (the sea glass pebbles are theirs), the pearl and what it makes, shell fragments and shell grit, and the crab's egg.
 * They join the Tides & Treasures creative tab (shown with -Dwinterworks.ocean=true).
 */
public final class OceanFarmItems {
    private static final List<Item> TAB_ITEMS = new ArrayList<>();

    /** A Pearl Compass's target: what it points at, where it last searched, the treasures it has seen emptied. */
    public static final DataComponentType<PearlCompassItem.Target> PEARL_TARGET = Registry.register(BuiltInRegistries.DATA_COMPONENT_TYPE,
            Winterworks.id("pearl_target"), DataComponentType.<PearlCompassItem.Target>builder().persistent(PearlCompassItem.Target.CODEC)
                    .networkSynchronized(PearlCompassItem.Target.STREAM_CODEC).build());

    public static final Item PEARL = reg("pearl", new Item(new Item.Properties().rarity(Rarity.UNCOMMON)));
    public static final Item PEARL_COMPASS = reg("pearl_compass", new PearlCompassItem(new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON)));
    public static final Item PEARL_NECKLACE = reg("pearl_necklace", new PearlNecklaceItem(new Item.Properties().stacksTo(1).rarity(Rarity.RARE)));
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

    /** The creative tab's order: the oysters and what pearls make, then the crabs and the farm, then the glass. */
    public static List<Item> tabOrder() {
        List<Item> out = new ArrayList<>(List.of(OceanFarmBlocks.OYSTER_CLUSTER.asItem(), PEARL, PEARL_COMPASS, PEARL_NECKLACE,
                OceanFarmBlocks.PEARL_SPRINKLER.asItem()));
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

    public static void init() {
        TAB_ITEMS.addAll(tabOrder());
        if (OceanItems.TAB != null) {
            ResourceKey<net.minecraft.world.item.CreativeModeTab> tab = ResourceKey.create(Registries.CREATIVE_MODE_TAB, Winterworks.id("ocean"));
            ItemGroupEvents.modifyEntriesEvent(tab).register(entries -> TAB_ITEMS.forEach(entries::accept));
        }
    }
}
