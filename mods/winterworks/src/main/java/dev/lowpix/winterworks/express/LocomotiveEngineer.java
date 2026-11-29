package dev.lowpix.winterworks.express;

import com.google.common.collect.ImmutableSet;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import java.util.List;
import net.fabricmc.fabric.api.object.builder.v1.trade.TradeOfferHelper;
import net.fabricmc.fabric.api.object.builder.v1.world.poi.PointOfInterestHelper;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.block.Blocks;

/**
 * The Locomotive Engineer (docs/ROUND_2.md section 4): a villager profession whose job site is a plain
 * {@code minecraft:rail}. An unemployed villager that finds a placed rail claims it like any other job block and dresses
 * for the railway (client/express/EngineerClothes: a cap with goggles, a red neckerchief, overalls and soot, one look
 * per biome type, and our own level badges). At work he taps the rail and blows a little steam (his work sound).
 * Trades over five levels: coal and charcoal, rails of every kind, minecarts, our rails and train parts, and at master
 * level a locomotive.
 */
public final class LocomotiveEngineer {
    public static final ResourceLocation ID = Winterworks.id("locomotive_engineer");
    public static final ResourceKey<PoiType> POI = ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE, ID);
    public static final VillagerProfession PROFESSION = Registry.register(BuiltInRegistries.VILLAGER_PROFESSION, ID,
            new VillagerProfession("locomotive_engineer", h -> h.is(POI), h -> h.is(POI), ImmutableSet.of(), ImmutableSet.of(),
                    WWSounds.ENGINEER_WORK));

    private LocomotiveEngineer() {}

    public static void init() {
        // every state of the plain rail is the job site (one villager per rail, like any job block)
        PointOfInterestHelper.register(ID, 1, 1, Blocks.RAIL);
        trades(1, sell(Items.RAIL, 16, 1, 16, 1), buy(Items.COAL, 15, 16, 2), buy(Items.CHARCOAL, 15, 16, 2),
                sell(Items.MINECART, 1, 2, 12, 1));
        trades(2, sell(Items.POWERED_RAIL, 8, 2, 12, 5), sell(Items.DETECTOR_RAIL, 6, 1, 12, 5),
                sell(Items.ACTIVATOR_RAIL, 6, 1, 12, 5), buy(Items.IRON_INGOT, 4, 12, 10), sell(Items.COAL, 8, 1, 16, 5));
        trades(3, sell(Items.FURNACE_MINECART, 1, 3, 12, 10), sell(WWItems.COASTER_RAIL, 16, 2, 12, 10),
                sell(WWItems.BOOSTER_RAIL, 8, 3, 12, 10), sell(Items.CHEST_MINECART, 1, 3, 12, 10),
                buy(Items.REDSTONE, 12, 12, 20));
        trades(4, sell(WWItems.SWITCH_RAIL, 4, 3, 12, 15), sell(WWItems.LIFT_RAIL, 8, 3, 12, 15),
                sell(Items.CHAIN, 4, 2, 12, 15), sell(WWItems.FOX_CART, 1, 5, 6, 15), sell(WWItems.ZOMBIE_CART, 1, 4, 6, 15),
                sell(Items.HOPPER_MINECART, 1, 4, 12, 15));
        trades(5, sell(WWItems.LOCOMOTIVE, 1, 12, 3, 30), sell(WWItems.DRAGON_LOCOMOTIVE, 1, 22, 2, 30));
    }

    private static void trades(int level, VillagerTrades.ItemListing... listings) {
        TradeOfferHelper.registerVillagerOffers(PROFESSION, level, (list, rebalanced) -> list.addAll(List.of(listings)));
    }

    /** The engineer sells `count` of an item for some emeralds. */
    static VillagerTrades.ItemListing sell(ItemLike item, int count, int emeralds, int maxUses, int xp) {
        return (trader, random) -> new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), new ItemStack(item, count),
                maxUses, xp, 0.05f);
    }

    /** The engineer buys `count` of an item for an emerald. */
    static VillagerTrades.ItemListing buy(ItemLike item, int count, int maxUses, int xp) {
        return (trader, random) -> new MerchantOffer(new ItemCost(item, count), new ItemStack(Items.EMERALD), maxUses, xp, 0.05f);
    }
}
