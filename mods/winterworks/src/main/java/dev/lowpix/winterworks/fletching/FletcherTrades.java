package dev.lowpix.winterworks.fletching;

import dev.lowpix.winterworks.Winterworks;
import java.util.List;
import net.fabricmc.fabric.api.object.builder.v1.trade.TradeOfferHelper;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.DyedItemColor;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ItemLike;

/**
 * The fletcher's new trades (docs/feathers/FLETCHING.md "Villagers"), added to the vanilla pools of each level, plus
 * golden arrows that every master fletcher sells (added after vanilla picks its two master trades). The parrot and eagle
 * feathers belong to other areas: they are only offered when those items exist.
 */
public final class FletcherTrades {
    /** Parrot plumage colours for the feathers a fletcher sells (red, blue, green, cyan, grey). */
    static final int[] PARROT_COLOURS = {0xE23A2E, 0x2F5FD0, 0x5DBE2D, 0x22B8C8, 0xA9A9A9};
    public static final int GOLDEN_ARROW_PRICE = 6, GOLDEN_ARROW_COUNT = 4;

    private FletcherTrades() {}

    static void init() {
        trades(1, sell(FletchingItems.FLINT_ARROWHEAD, 12, 1, 16, 1), buy(Items.FEATHER, 16, 16, 2));
        trades(2, sell(FletchingItems.IRON_ARROWHEAD, 8, 1, 12, 5), sell(FletchingItems.GOLDEN_ARROWHEAD, 8, 2, 12, 5),
                buy(Items.GOLD_NUGGET, 18, 12, 10));
        trades(3, sell(FletchingItems.GUNPOWDER_ARROWHEAD, 6, 2, 12, 10), parrotFeathers(), arrows(Head.IRON, Fletching.FEATHER, 8, 2));
        trades(4, arrows(Head.GUNPOWDER, Fletching.FEATHER, 4, 3), arrows(Head.GOLD, Fletching.FEATHER, 8, 2), eagleFeather());
        trades(5, arrows(Head.IRON, Fletching.PARROT, 8, 4));
    }

    private static void trades(int level, VillagerTrades.ItemListing... listings) {
        TradeOfferHelper.registerVillagerOffers(VillagerProfession.FLETCHER, level, (list, rebalanced) -> list.addAll(List.of(listings)));
    }

    static VillagerTrades.ItemListing sell(ItemLike item, int count, int emeralds, int maxUses, int xp) {
        return (trader, random) -> new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), new ItemStack(item, count), maxUses, xp, 0.05f);
    }

    static VillagerTrades.ItemListing buy(ItemLike item, int count, int maxUses, int xp) {
        return (trader, random) -> new MerchantOffer(new ItemCost(item, count), new ItemStack(Items.EMERALD), maxUses, xp, 0.05f);
    }

    static VillagerTrades.ItemListing arrows(Head head, Fletching fletching, int count, int emeralds) {
        return (trader, random) -> {
            int trail = fletching == Fletching.PARROT ? PARROT_COLOURS[random.nextInt(PARROT_COLOURS.length)] : -1;
            return new MerchantOffer(new ItemCost(Items.EMERALD, emeralds),
                    FletchingItems.arrow(new ArrowSpec(head, fletching, trail), count), 12, 15, 0.05f);
        };
    }

    /** Two parrot feathers of one plumage colour (only once the parrot feather exists). */
    static VillagerTrades.ItemListing parrotFeathers() {
        return (trader, random) -> {
            Item feather = BuiltInRegistries.ITEM.getOptional(Winterworks.id("parrot_feather")).orElse(null);
            if (feather == null) {
                return null;
            }
            ItemStack stack = new ItemStack(feather, 2);
            stack.set(DataComponents.DYED_COLOR, new DyedItemColor(PARROT_COLOURS[random.nextInt(PARROT_COLOURS.length)], false));
            return new MerchantOffer(new ItemCost(Items.EMERALD, 3), stack, 8, 10, 0.05f);
        };
    }

    /** An eagle feather (only once the eagle feather exists). */
    static VillagerTrades.ItemListing eagleFeather() {
        return (trader, random) -> BuiltInRegistries.ITEM.getOptional(Winterworks.id("eagle_feather"))
                .map(f -> new MerchantOffer(new ItemCost(Items.EMERALD, 7), new ItemStack(f), 6, 20, 0.05f)).orElse(null);
    }

    /** Every master fletcher sells golden arrows (called after a villager picks new trades). */
    public static void ensureGoldenArrows(Villager villager) {
        if (villager.getVillagerData().getProfession() != VillagerProfession.FLETCHER || villager.getVillagerData().getLevel() < 5) {
            return;
        }
        MerchantOffers offers = villager.getOffers();
        for (MerchantOffer o : offers) {
            if (o.getResult().is(FletchingItems.GOLDEN_ARROW)) {
                return;
            }
        }
        offers.add(goldenArrows());
    }

    public static MerchantOffer goldenArrows() {
        return new MerchantOffer(new ItemCost(Items.EMERALD, GOLDEN_ARROW_PRICE), new ItemStack(FletchingItems.GOLDEN_ARROW, GOLDEN_ARROW_COUNT),
                8, 30, 0.05f);
    }
}
