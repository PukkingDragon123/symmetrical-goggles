package dev.lowpix.winterworks.fletching;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * The Fletching Table's items (docs/feathers/FLETCHING.md): the four arrowheads, the fletched arrow (any head and
 * fletching but flint and plain feathers, which make the vanilla arrow) and the golden arrow, plus the
 * {@code winterworks:arrow} component that says what an arrow is made of.
 */
public final class FletchingItems {
    public static final DataComponentType<ArrowSpec> ARROW_SPEC = Registry.register(BuiltInRegistries.DATA_COMPONENT_TYPE,
            Winterworks.id("arrow"), DataComponentType.<ArrowSpec>builder().persistent(ArrowSpec.CODEC)
                    .networkSynchronized(ArrowSpec.STREAM_CODEC).cacheEncoding().build());

    public static final Item FLINT_ARROWHEAD = reg("flint_arrowhead", new Item(new Item.Properties()));
    public static final Item IRON_ARROWHEAD = reg("iron_arrowhead", new Item(new Item.Properties()));
    public static final Item GOLDEN_ARROWHEAD = reg("golden_arrowhead", new Item(new Item.Properties()));
    public static final Item GUNPOWDER_ARROWHEAD = reg("gunpowder_arrowhead", new Item(new Item.Properties()));
    public static final Item FLETCHED_ARROW = reg("fletched_arrow", new FletchedArrowItem(false, new Item.Properties()
            .component(ARROW_SPEC, new ArrowSpec(Head.IRON, Fletching.FEATHER))));
    public static final Item GOLDEN_ARROW = reg("golden_arrow", new FletchedArrowItem(true, new Item.Properties()
            .rarity(Rarity.RARE).component(ARROW_SPEC, new ArrowSpec(Head.FLINT, Fletching.GOLDEN))));

    /** Arrowheads (the Fletching Table's middle slot also takes finished arrows to tip). */
    public static final TagKey<Item> ARROWHEADS = TagKey.create(Registries.ITEM, Winterworks.id("fletching/arrowheads"));

    private FletchingItems() {}

    public static void init() {}

    private static Item reg(String name, Item item) {
        return Registry.register(BuiltInRegistries.ITEM, Winterworks.id(name), item);
    }

    /**
     * One kind of arrow as an item stack: flint with plain feathers is the vanilla arrow (so Infinity, dispensers and
     * every vanilla recipe keep working), a golden fletching is the golden arrow, anything else a fletched arrow.
     */
    public static ItemStack arrow(ArrowSpec spec, int count) {
        if (spec.plain()) {
            return new ItemStack(Items.ARROW, count);
        }
        ItemStack stack = new ItemStack(spec.fletching() == Fletching.GOLDEN ? GOLDEN_ARROW : FLETCHED_ARROW, count);
        stack.set(ARROW_SPEC, spec);
        return stack;
    }

    /** The arrow tipped with a potion: the vanilla tipped arrow for plain arrows, a potion component on ours. */
    public static ItemStack tipped(ArrowSpec spec, PotionContents potion, int count) {
        ItemStack stack = spec.plain() ? new ItemStack(Items.TIPPED_ARROW, count) : arrow(spec, count);
        stack.set(DataComponents.POTION_CONTENTS, potion);
        return stack;
    }

    /** The arrow coated with glowstone: the vanilla spectral arrow for plain arrows, a Glowing coat on ours. */
    public static ItemStack spectral(ArrowSpec spec, int count) {
        if (spec.plain()) {
            return new ItemStack(Items.SPECTRAL_ARROW, count);
        }
        return tipped(spec, FletchingRecipes.GLOW_COAT, count);
    }
}
