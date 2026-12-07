package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.express.Couplings;
import dev.lowpix.winterworks.express.LocomotiveEngineer;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.DoubleTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.vehicle.AbstractMinecart;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RailBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.RailShape;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** GameTests for Rails and trains, round 2 (docs/ROUND_2.md section 4). */
public class RailsTests implements FabricGameTest {
    private static final String TRACK = "winterworks:express_track";

    private static ItemStack result(GameTestHelper h, String ns, String path) {
        RecipeHolder<?> r = h.getLevel().getRecipeManager().byKey(ResourceLocation.fromNamespaceAndPath(ns, path)).orElse(null);
        if (r == null) {
            throw new net.minecraft.gametest.framework.GameTestAssertException("missing recipe " + ns + ":" + path);
        }
        return r.value().getResultItem(h.getLevel().registryAccess());
    }

    /** How many of `item` a recipe takes. */
    private static int uses(GameTestHelper h, String path, Item item) {
        RecipeHolder<?> r = h.getLevel().getRecipeManager().byKey(ResourceLocation.fromNamespaceAndPath("winterworks", path)).orElseThrow();
        int n = 0;
        for (Ingredient ing : r.value().getIngredients()) {
            if (!ing.isEmpty() && ing.test(new ItemStack(item))) {
                n++;
            }
        }
        return n;
    }

    // ------------------------------------------------------------------------------------------------ recipes

    @GameTest(template = EMPTY_STRUCTURE)
    public void railRecipesYieldFourTimesAsMuch(GameTestHelper h) {
        String[] rails = {"booster_rail", "lift_rail", "trap_rail", "drop_rail", "switch_rail"};
        int[] counts = {48, 48, 24, 24, 8};   // 0.4: 12, 12, 6, 6, 2
        for (int i = 0; i < rails.length; i++) {
            ItemStack out = result(h, "winterworks", rails[i]);
            h.assertTrue(out.getCount() == counts[i], rails[i] + " should make " + counts[i] + ", makes " + out.getCount());
        }
        // the coaster rail (32 in 0.4) makes a full stack from half the iron (6 -> 3)
        ItemStack coaster = result(h, "winterworks", "coaster_rail");
        h.assertTrue(coaster.is(WWItems.COASTER_RAIL) && coaster.getCount() == 64, "coaster rails: a stack of 64, got " + coaster);
        h.assertTrue(uses(h, "coaster_rail", Items.IRON_INGOT) == 3, "coaster rails take 3 iron");
        // vanilla rail recipes are untouched by round 2 (the 0.4 data-pack yields stay)
        h.assertTrue(result(h, "minecraft", "rail").getCount() == 32, "vanilla rail recipe");
        h.assertTrue(result(h, "minecraft", "powered_rail").getCount() == 12, "vanilla powered rail recipe");
        h.assertTrue(result(h, "minecraft", "detector_rail").getCount() == 6, "vanilla detector rail recipe");
        h.assertTrue(result(h, "minecraft", "activator_rail").getCount() == 6, "vanilla activator rail recipe");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void trainPartsCostAboutHalf(GameTestHelper h) {
        // locomotive: was 4 iron + 2 furnaces + a minecart (9 iron, 16 cobble), now a minecart shape round a furnace
        h.assertTrue(result(h, "winterworks", "locomotive").is(WWItems.LOCOMOTIVE), "locomotive recipe");
        h.assertTrue(uses(h, "locomotive", Items.IRON_INGOT) == 4 && uses(h, "locomotive", Items.FURNACE) == 1
                && uses(h, "locomotive", Items.MINECART) == 0, "the locomotive takes 4 iron and 1 furnace");
        // wagons: 2 iron instead of a whole minecart (5 iron)
        for (String w : new String[]{"fox_cart", "zombie_cart"}) {
            h.assertTrue(uses(h, w, Items.IRON_INGOT) == 2 && uses(h, w, Items.MINECART) == 0, w + " is built on 2 iron");
        }
        h.assertTrue(uses(h, "dragon_locomotive", Items.GOLD_INGOT) == 0 && uses(h, "dragon_locomotive", WWItems.LOCOMOTIVE) == 1,
                "the dragon head no longer needs a gold ingot");
        h.succeed();
    }

    @GameTest(template = TRACK, timeoutTicks = 100)
    public void oneChainMakesTwoCouplings(GameTestHelper h) {
        for (int x = 0; x <= 10; x++) {
            h.setBlock(new BlockPos(x, 0, 3), Blocks.STONE);
            h.setBlock(new BlockPos(x, 1, 3), Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE, RailShape.EAST_WEST));
        }
        AbstractMinecart a = h.spawn(EntityType.MINECART, new Vec3(6.5, 1.1, 3.5));
        AbstractMinecart b = h.spawn(EntityType.MINECART, new Vec3(4.95, 1.1, 3.5));
        AbstractMinecart c = h.spawn(EntityType.MINECART, new Vec3(3.4, 1.1, 3.5));
        ServerPlayer player = h.makeMockServerPlayerInLevel();
        player.setGameMode(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.CHAIN, 1));
        for (AbstractMinecart[] pair : new AbstractMinecart[][]{{a, b}, {b, c}}) {
            UseEntityCallback.EVENT.invoker().interact(player, h.getLevel(), InteractionHand.MAIN_HAND, pair[0], null);
            UseEntityCallback.EVENT.invoker().interact(player, h.getLevel(), InteractionHand.MAIN_HAND, pair[1], null);
        }
        h.assertTrue(Couplings.trainLength(a) == 3, "one chain should couple three carts, train of " + Couplings.trainLength(a));
        h.assertTrue(player.getMainHandItem().isEmpty(), "the one chain should be used up, left " + player.getMainHandItem());
        // uncoupling everything gives back the one chain, never two
        Couplings.unlinkAll(h.getLevel(), b, true);
        h.runAfterDelay(2, () -> {
            int chains = 0;
            for (ItemEntity it : h.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(16))) {
                if (it.getItem().is(Items.CHAIN)) {
                    chains += it.getItem().getCount();
                }
            }
            h.assertTrue(chains == 1, "uncoupling should give back exactly 1 chain, got " + chains);
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------------ the loop is gone

    @GameTest(template = EMPTY_STRUCTURE)
    public void theCoasterLoopIsGoneAndOldWorldsLoad(GameTestHelper h) {
        ResourceLocation id = ResourceLocation.fromNamespaceAndPath("winterworks", "coaster_loop");
        h.assertTrue(!BuiltInRegistries.BLOCK.containsKey(id), "the coaster loop block should be gone");
        h.assertTrue(!BuiltInRegistries.ITEM.containsKey(id), "the coaster loop item should be gone");
        h.assertTrue(!BuiltInRegistries.BLOCK_ENTITY_TYPE.containsKey(id), "the coaster loop block entity should be gone");
        h.assertTrue(h.getLevel().getRecipeManager().byKey(id).isEmpty(), "the coaster loop recipe should be gone");
        var lookup = h.getLevel().registryAccess();
        // a saved loop block (a chunk palette or structure entry) reads back as air
        CompoundTag state = new CompoundTag();
        state.putString("Name", "winterworks:coaster_loop");
        CompoundTag props = new CompoundTag();
        props.putString("shape", "east_west");
        state.put("Properties", props);
        BlockState read = NbtUtils.readBlockState(h.getLevel().holderLookup(Registries.BLOCK), state);
        h.assertTrue(read.isAir(), "an old coaster loop should load as air, got " + read);
        // its block entity is skipped, and a loop item in a chest is dropped, without an error
        CompoundTag be = new CompoundTag();
        be.putString("id", "winterworks:coaster_loop");
        BlockEntity loaded = BlockEntity.loadStatic(h.absolutePos(new BlockPos(1, 1, 1)), Blocks.AIR.defaultBlockState(), be, lookup);
        h.assertTrue(loaded == null, "an old coaster loop block entity should be skipped");
        CompoundTag item = new CompoundTag();
        item.putString("id", "winterworks:coaster_loop");
        item.putInt("count", 3);
        h.assertTrue(ItemStack.parseOptional(lookup, item).isEmpty(), "an old coaster loop item should load as nothing");
        // a minecart saved in the middle of a loop ride loads as a plain minecart and rolls on
        CompoundTag cart = new CompoundTag();
        cart.putString("id", "minecraft:minecart");
        ListTag pos = new ListTag();
        Vec3 at = h.absoluteVec(new Vec3(2.5, 2, 2.5));
        pos.add(DoubleTag.valueOf(at.x));
        pos.add(DoubleTag.valueOf(at.y));
        pos.add(DoubleTag.valueOf(at.z));
        cart.put("Pos", pos);
        CompoundTag ride = new CompoundTag();
        ride.putDouble("theta", 2.0);
        ride.putDouble("speed", 0.8);
        ride.put("loop", NbtUtils.writeBlockPos(h.absolutePos(new BlockPos(1, 1, 1))));
        cart.put("WinterworksLoop", ride);
        Entity e = EntityType.create(cart, h.getLevel()).orElse(null);
        h.assertTrue(e instanceof Minecart, "an old looping minecart should load as a minecart, got " + e);
        h.getLevel().addFreshEntity(e);
        h.runAfterDelay(5, () -> {
            h.assertTrue(e.isAlive(), "the old minecart should tick on");
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------------ the engineer

    /**
     * A villager walks to a job site only in its idle, work or play hours (vanilla GoToPotentialJobSite), not while it
     * meets (9000-11000) or rests (12000-24000): the GameTest server's day runs on, so this test pins the morning (its
     * own batch, so no other test sees the clock move) and gives the day its time back after.
     */
    @GameTest(template = TRACK, batch = "rails_engineer", timeoutTicks = 900)
    public void anUnemployedVillagerTakesARailJob(GameTestHelper h) {
        long dayTime = h.getLevel().getDayTime(), gameTime = h.getLevel().getGameTime();
        h.getLevel().setDayTime(Math.floorDiv(dayTime, 24000L) * 24000L + 1000L);   // the villagers' idle morning, before work
        for (int x = 0; x <= 12; x++) {
            for (int z = 0; z <= 8; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        BlockPos rail = new BlockPos(8, 1, 4);
        h.setBlock(rail, Blocks.RAIL);
        h.assertTrue(h.getLevel().getPoiManager().existsAtPosition(LocomotiveEngineer.POI, h.absolutePos(rail)),
                "a placed plain rail should be a Locomotive Engineer job site");
        Villager v = h.spawn(EntityType.VILLAGER, new Vec3(3.5, 1, 4.5));
        h.succeedWhen(() -> {
            h.assertTrue(v.getVillagerData().getProfession() == LocomotiveEngineer.PROFESSION,
                    "the villager should take the rail and become a Locomotive Engineer, is " + v.getVillagerData().getProfession());
            h.assertTrue(h.getLevel().getPoiManager().getCountInRange(p -> p.is(LocomotiveEngineer.POI), h.absolutePos(rail), 1,
                    PoiManager.Occupancy.IS_OCCUPIED) == 1, "his rail should be taken");
            h.getLevel().setDayTime(dayTime + h.getLevel().getGameTime() - gameTime);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void theEngineerTradesOverFiveLevels(GameTestHelper h) {
        VillagerProfession p = LocomotiveEngineer.PROFESSION;
        h.assertTrue(BuiltInRegistries.VILLAGER_PROFESSION.getKey(p).equals(LocomotiveEngineer.ID), "the profession is registered");
        h.assertTrue(p.workSound() == WWSounds.ENGINEER_WORK, "the engineer has his own work sound");
        var byLevel = VillagerTrades.TRADES.get(p);
        h.assertTrue(byLevel != null, "the engineer should have trades");
        Villager v = h.spawn(EntityType.VILLAGER, new Vec3(1.5, 1, 1.5));
        v.setVillagerData(v.getVillagerData().setProfession(p));
        RandomSource rnd = RandomSource.create(7);
        List<List<Item>> sold = new ArrayList<>();
        List<Item> bought = new ArrayList<>();
        for (int level = 1; level <= 5; level++) {
            VillagerTrades.ItemListing[] listings = byLevel.get(level);
            h.assertTrue(listings != null && listings.length >= 2, "level " + level + " should offer at least 2 trades");
            List<Item> items = new ArrayList<>();
            for (VillagerTrades.ItemListing l : listings) {
                MerchantOffer o = l.getOffer(v, rnd);
                h.assertTrue(o != null, "level " + level + " trade should make an offer");
                items.add(o.getResult().getItem());
                if (o.getResult().is(Items.EMERALD)) {
                    bought.add(o.getBaseCostA().getItem());
                }
            }
            sold.add(items);
        }
        h.assertTrue(sold.get(0).contains(Items.RAIL) && sold.get(0).contains(Items.MINECART), "novice: rails and minecarts");
        h.assertTrue(bought.contains(Items.COAL) && bought.contains(Items.CHARCOAL), "the engineer buys coal and charcoal");
        h.assertTrue(sold.get(1).contains(Items.POWERED_RAIL) && sold.get(1).contains(Items.DETECTOR_RAIL)
                && sold.get(1).contains(Items.ACTIVATOR_RAIL), "apprentice: powered, detector and activator rails");
        h.assertTrue(sold.get(2).contains(Items.FURNACE_MINECART) && sold.get(2).contains(WWItems.COASTER_RAIL)
                && sold.get(2).contains(WWItems.BOOSTER_RAIL), "journeyman: furnace minecarts, coaster and booster rails");
        h.assertTrue(sold.get(3).contains(WWItems.SWITCH_RAIL) && sold.get(3).contains(Items.CHAIN)
                && sold.get(3).contains(WWItems.FOX_CART), "expert: switch rails, couplings and wagons");
        h.assertTrue(sold.get(4).contains(WWItems.LOCOMOTIVE), "master: a locomotive");
        // a new engineer opens with two novice trades
        int n = v.getOffers().size();
        h.assertTrue(n == 2, "a novice engineer should have 2 offers, has " + n);
        h.succeed();
    }
}
