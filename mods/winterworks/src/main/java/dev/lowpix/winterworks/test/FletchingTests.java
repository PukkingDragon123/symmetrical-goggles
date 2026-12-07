package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.fletching.ArrowSpec;
import dev.lowpix.winterworks.fletching.FletchedArrow;
import dev.lowpix.winterworks.fletching.FletcherTrades;
import dev.lowpix.winterworks.fletching.Fletching;
import dev.lowpix.winterworks.fletching.FletchingItems;
import dev.lowpix.winterworks.fletching.FletchingRecipes;
import dev.lowpix.winterworks.fletching.FletchingTableMenu;
import dev.lowpix.winterworks.fletching.Head;
import dev.lowpix.winterworks.fletching.TableStore;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerData;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.CrossbowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the Fletching Table (docs/feathers/FLETCHING.md): one potion tips 16 arrows, glowstone and tipping,
 * the vanilla arrow recipes are gone and arrowheads are crafted, the heads' numbers (and the bow's draw and crossbow's
 * charge that follow them), the gunpowder blast (and that only a player's arrow breaks blocks), golden homing, the
 * parrot curve, eagle arrows flying flat, Infinity on plain arrows, the fletcher's trades and golden arrows in loot.
 * Feather behaviour is tested through {@link Fletching} with vanilla feathers, so the tests don't need the other areas'
 * feathers. Each flight test is its own batch, so no arrow strays into a neighbour.
 */
public class FletchingTests implements FabricGameTest {
    private static final String BATCH = "winterworks_fletching_";
    /** A 20 x 10 x 20 empty structure: its chunks are loaded and entity-ticking all the way to the wall. */
    private static final String YARD = "winterworks:harvester_field";

    // ------------------------------------------------------------------------------------------ helpers

    @SuppressWarnings("removal")
    private static ServerPlayer player(GameTestHelper h) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(GameType.SURVIVAL);
        p.getInventory().clearContent();
        return p;
    }

    private static ItemStack potion(Holder<Potion> potion, int count) {
        ItemStack s = new ItemStack(Items.POTION, count);
        s.set(DataComponents.POTION_CONTENTS, new PotionContents(potion));
        return s;
    }

    /** A floor of `floor` at y 0 and air above, over the yard. */
    private static void yard(GameTestHelper h, Block floor) {
        for (int x = 0; x < 20; x++) {
            for (int z = 0; z < 20; z++) {
                h.setBlock(new BlockPos(x, 0, z), floor);
                for (int y = 1; y <= 9; y++) {
                    h.setBlock(new BlockPos(x, y, z), Blocks.AIR);
                }
            }
        }
    }

    /** An arrow of `spec` at (x, y, z) in the test's frame, launched along `dir` at `velocity` (before the spec's speed). */
    private static FletchedArrow launch(GameTestHelper h, ArrowSpec spec, Player owner, double x, double y, double z, Vec3 dir, float velocity) {
        Vec3 at = h.absoluteVec(new Vec3(x, y, z));
        FletchedArrow a = new FletchedArrow(h.getLevel(), at.x, at.y, at.z, FletchingItems.arrow(spec, 1), null);
        a.setOwner(owner);
        a.setCurve(0);
        a.pickup = AbstractArrow.Pickup.DISALLOWED;
        a.shoot(dir.x, dir.y, dir.z, velocity, 0f);
        h.getLevel().addFreshEntity(a);
        return a;
    }

    private static Zombie target(GameTestHelper h, double x, double z) {
        Zombie zombie = h.spawn(EntityType.ZOMBIE, new Vec3(x, 1, z));
        zombie.setNoAi(true);
        zombie.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.LEATHER_HELMET));   // no burning in the sun
        return zombie;
    }

    // ------------------------------------------------------------------------------------------ the table

    @GameTest(template = EMPTY_STRUCTURE)
    public void onePotionTipsSixteenArrows(GameTestHelper h) {
        ServerPlayer p = player(h);
        ServerLevel level = h.getLevel();
        BlockPos pos = h.absolutePos(new BlockPos(0, 1, 0));
        level.setBlockAndUpdate(pos, Blocks.FLETCHING_TABLE.defaultBlockState());
        FletchingTableMenu menu = new FletchingTableMenu(0, p.getInventory(), ContainerLevelAccess.create(level, pos));
        menu.getSlot(FletchingTableMenu.FEATHER_SLOT).set(new ItemStack(Items.FEATHER, 5));        // 20 quills
        menu.getSlot(FletchingTableMenu.HEAD_SLOT).set(new ItemStack(FletchingItems.FLINT_ARROWHEAD, 20));
        menu.getSlot(FletchingTableMenu.COAT_SLOT).set(potion(Potions.POISON, 1));
        h.assertTrue(menu.preview().is(Items.TIPPED_ARROW), "flint, feather and a potion make a vanilla tipped arrow, not "
                + menu.preview());
        h.assertTrue(menu.clickMenuButton(p, FletchingTableMenu.BUTTON_RUN), "the table starts");
        int made = -1;
        for (int i = 0; i < 2000 && !menu.blocked(); i++) {
            menu.tick(level, pos);
            ItemStack out = menu.slotItem(FletchingTableMenu.OUTPUT_SLOT);
            h.assertTrue(out.getCount() >= made, "arrows come out one at a time");
            h.assertTrue(out.getCount() <= made + 1 || made < 0, "never more than one arrow a step");
            made = out.getCount();
        }
        ItemStack out = menu.slotItem(FletchingTableMenu.OUTPUT_SLOT);
        h.assertTrue(out.is(Items.TIPPED_ARROW) && out.getCount() == FletchingRecipes.VIAL_SIZE,
                "one potion should tip 16 arrows, got " + out);
        PotionContents contents = out.get(DataComponents.POTION_CONTENTS);
        h.assertTrue(contents != null && contents.is(Potions.POISON), "the arrows carry the poison");
        h.assertTrue(menu.slotItem(FletchingTableMenu.COAT_SLOT).isEmpty() && menu.charges() == 0, "the bottle and vial are used up");
        h.assertTrue(menu.preview().is(Items.ARROW), "the 17th would be a plain arrow, held back by the tipped ones in the output");
        h.assertTrue(p.getInventory().countItem(Items.GLASS_BOTTLE) == 1, "the glass bottle comes back");
        h.assertTrue(menu.slotItem(FletchingTableMenu.HEAD_SLOT).getCount() == 4, "one arrowhead an arrow");
        h.assertTrue(menu.slotItem(FletchingTableMenu.FEATHER_SLOT).getCount() == 1 && menu.quills() == 0,
                "one feather fletches four arrows (16 arrows: 4 feathers)");
        TableStore.get(level).remove(pos);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void glowstoneAndTipping(GameTestHelper h) {
        TableStore.Reservoir none = new TableStore.Reservoir();
        ItemStack feather = new ItemStack(Items.FEATHER);
        ItemStack glow = new ItemStack(Items.GLOWSTONE_DUST);
        FletchingRecipes.Plan spectral = FletchingRecipes.plan(feather, new ItemStack(FletchingItems.FLINT_ARROWHEAD), glow, none);
        h.assertTrue(spectral.ok() && spectral.result().is(Items.SPECTRAL_ARROW), "glowstone on a plain arrow: a spectral arrow");
        FletchingRecipes.Plan glowing = FletchingRecipes.plan(feather, new ItemStack(FletchingItems.IRON_ARROWHEAD), glow, none);
        h.assertTrue(glowing.result().is(FletchingItems.FLETCHED_ARROW)
                        && FletchingRecipes.isGlowCoat(glowing.result().get(DataComponents.POTION_CONTENTS)),
                "glowstone on an iron arrow: a glowing iron arrow");
        FletchingRecipes.Plan tip = FletchingRecipes.plan(ItemStack.EMPTY, new ItemStack(Items.ARROW, 8), potion(Potions.HEALING, 1), none);
        h.assertTrue(tip.ok() && tip.mode() == FletchingRecipes.Mode.TIP && tip.result().is(Items.TIPPED_ARROW),
                "finished arrows in the arrowhead slot are tipped");
        h.assertTrue(FletchingRecipes.plan(ItemStack.EMPTY, new ItemStack(Items.ARROW), ItemStack.EMPTY, none).problem()
                == FletchingRecipes.NO_COAT, "tipping needs a coat");
        h.assertTrue(FletchingRecipes.plan(ItemStack.EMPTY, tip.result(), potion(Potions.HEALING, 1), none).problem()
                == FletchingRecipes.NOT_TIPPABLE, "a tipped arrow isn't tipped again");
        h.assertTrue(FletchingRecipes.plan(feather, ItemStack.EMPTY, ItemStack.EMPTY, none).problem() == FletchingRecipes.NO_HEAD,
                "feathers alone make nothing");
        h.assertTrue(FletchingRecipes.plan(ItemStack.EMPTY, new ItemStack(FletchingItems.GOLDEN_ARROWHEAD), ItemStack.EMPTY, none)
                .problem() == FletchingRecipes.NO_FEATHER, "a head alone makes nothing");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void arrowsAreMadeOnlyAtTheTable(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        var recipes = level.getRecipeManager();
        for (String id : new String[]{"arrow", "spectral_arrow", "tipped_arrow"}) {
            h.assertTrue(recipes.byKey(ResourceLocation.withDefaultNamespace(id)).isEmpty(), "minecraft:" + id + " should be gone");
        }
        ItemStack e = ItemStack.EMPTY;
        CraftingInput vanillaArrow = CraftingInput.of(3, 3, List.of(e, new ItemStack(Items.FLINT), e, e, new ItemStack(Items.STICK), e,
                e, new ItemStack(Items.FEATHER), e));
        h.assertTrue(recipes.getRecipeFor(RecipeType.CRAFTING, vanillaArrow, level).isEmpty(), "flint, stick, feather crafts nothing");
        Object[][] heads = {
                {List.of(Items.FLINT, Items.STICK), FletchingItems.FLINT_ARROWHEAD, 4},
                {List.of(Items.IRON_NUGGET, Items.IRON_NUGGET, Items.IRON_NUGGET, Items.STICK), FletchingItems.IRON_ARROWHEAD, 4},
                {List.of(Items.GOLD_NUGGET, Items.GOLD_NUGGET, Items.GOLD_NUGGET, Items.STICK), FletchingItems.GOLDEN_ARROWHEAD, 4},
                {List.of(Items.GUNPOWDER, Items.FLINT, Items.STICK), FletchingItems.GUNPOWDER_ARROWHEAD, 2}};
        for (Object[] r : heads) {
            @SuppressWarnings("unchecked")
            List<Item> in = (List<Item>) r[0];
            List<ItemStack> grid = new ArrayList<>();
            for (Item i : in) {
                grid.add(new ItemStack(i));
            }
            CraftingInput input = CraftingInput.of(2, 2, grid.size() == 4 ? grid : List.of(grid.get(0), grid.get(1),
                    grid.size() > 2 ? grid.get(2) : e, e));
            ItemStack made = recipes.getRecipeFor(RecipeType.CRAFTING, input, level)
                    .map(rh -> rh.value().assemble(input, level.registryAccess())).orElse(ItemStack.EMPTY);
            h.assertTrue(made.is((Item) r[1]) && made.getCount() == (Integer) r[2], "should craft " + r[2] + " " + r[1] + ", got " + made);
        }
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ the numbers

    @GameTest(template = EMPTY_STRUCTURE)
    public void headsTradeSpeedForDamage(GameTestHelper h) {
        h.assertTrue(Fletching.of(new ItemStack(Items.FEATHER)) == Fletching.FEATHER, "a feather is the plain fletching");
        h.assertTrue(FletchingItems.arrow(ArrowSpec.PLAIN, 1).is(Items.ARROW), "flint and feather is the vanilla arrow");
        h.assertTrue(ArrowSpec.PLAIN.bowDamage() == 6 && ArrowSpec.PLAIN.drawTicks() == 20, "the plain arrow hits and draws as vanilla");
        h.assertTrue(ArrowSpec.PLAIN.speed() > 1f, "plain feathers fly a little faster");
        ArrowSpec flint = spec(Head.FLINT), iron = spec(Head.IRON), gold = spec(Head.GOLD), powder = spec(Head.GUNPOWDER);
        h.assertTrue(gold.speed() > flint.speed() && flint.speed() > iron.speed(), "gold flies fastest, iron slowest");
        h.assertTrue(iron.bowDamage() > flint.bowDamage() && flint.bowDamage() > gold.bowDamage(),
                "iron hits hardest, gold softest: " + iron.bowDamage() + " " + flint.bowDamage() + " " + gold.bowDamage());
        h.assertTrue(gold.drawTicks() < flint.drawTicks() && flint.drawTicks() < iron.drawTicks() && iron.drawTicks() < powder.drawTicks(),
                "draw: gold quick, flint vanilla, iron slow, gunpowder slowest");
        ArrowSpec eagle = new ArrowSpec(Head.FLINT, Fletching.EAGLE), golden = new ArrowSpec(Head.FLINT, Fletching.GOLDEN);
        h.assertTrue(eagle.speed() >= 2f && eagle.gravity() < 0.01 && eagle.bowDamage() > 6, "eagle: twice as fast, flat, harder");
        h.assertTrue(golden.speed() > 1.5f && golden.bowDamage() > 6, "golden: very fast and powerful");
        h.assertTrue(FletchingItems.arrow(golden, 1).is(FletchingItems.GOLDEN_ARROW), "golden fletching makes golden arrows");
        h.succeed();
    }

    private static ArrowSpec spec(Head head) {
        return new ArrowSpec(head, Fletching.FEATHER);
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH + "draw")
    public void theBowDrawsWithTheArrow(GameTestHelper h) {
        ServerPlayer p = player(h);
        p.moveTo(h.absoluteVec(new Vec3(0.5, 2, 0.5)));
        ItemStack bow = new ItemStack(Items.BOW);
        p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, bow);
        float iron = shotSpeed(h, p, bow, new ArrowSpec(Head.IRON, Fletching.FEATHER));
        float gold = shotSpeed(h, p, bow, new ArrowSpec(Head.GOLD, Fletching.FEATHER));
        float ironFull = 3f * new ArrowSpec(Head.IRON, Fletching.FEATHER).speed(), goldFull = 3f * new ArrowSpec(Head.GOLD, Fletching.FEATHER).speed();
        h.assertTrue(iron < 0.8f * ironFull, "an iron arrow isn't fully drawn in a second: " + iron + " of " + ironFull);
        h.assertTrue(gold > 0.95f * goldFull, "a gold arrow is fully drawn in a second: " + gold + " of " + goldFull);
        ItemStack crossbow = new ItemStack(Items.CROSSBOW);
        p.getInventory().clearContent();
        p.getInventory().add(FletchingItems.arrow(new ArrowSpec(Head.IRON, Fletching.FEATHER), 8));
        int ironCharge = CrossbowItem.getChargeDuration(crossbow, p);
        p.getInventory().clearContent();
        p.getInventory().add(FletchingItems.arrow(new ArrowSpec(Head.GOLD, Fletching.FEATHER), 8));
        int goldCharge = CrossbowItem.getChargeDuration(crossbow, p);
        p.getInventory().clearContent();
        p.getInventory().add(new ItemStack(Items.ARROW, 8));
        int plainCharge = CrossbowItem.getChargeDuration(crossbow, p);
        h.assertTrue(goldCharge < plainCharge && plainCharge < ironCharge, "crossbow charge follows the head: " + goldCharge + " "
                + plainCharge + " " + ironCharge);
        h.succeed();
    }

    /** Release a bow drawn for 20 ticks with `spec` arrows; the speed the arrow leaves at. */
    private static float shotSpeed(GameTestHelper h, ServerPlayer p, ItemStack bow, ArrowSpec spec) {
        p.getInventory().clearContent();
        p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, bow);
        p.getInventory().add(FletchingItems.arrow(spec, 4));
        ((BowItem) Items.BOW).releaseUsing(bow, h.getLevel(), p, bow.getUseDuration(p) - 20);
        List<FletchedArrow> arrows = h.getLevel().getEntitiesOfClass(FletchedArrow.class, p.getBoundingBox().inflate(4),
                a -> a.spec().head() == spec.head());
        h.assertTrue(!arrows.isEmpty(), "the bow shoots a " + spec.head().getSerializedName() + " arrow");
        FletchedArrow a = arrows.get(0);
        float speed = (float) a.getDeltaMovement().length();
        arrows.forEach(AbstractArrow::discard);
        return speed;
    }

    // ------------------------------------------------------------------------------------------ flight

    @GameTest(template = YARD, batch = BATCH + "blast")
    public void gunpowderHeadsExplode(GameTestHelper h) {
        yard(h, Blocks.DIRT);
        ServerPlayer p = player(h);
        ArrowSpec powder = new ArrowSpec(Head.GUNPOWDER, Fletching.FEATHER);
        launch(h, powder, p, 5.5, 4, 5.5, new Vec3(0, -1, 0), 1f);
        launch(h, powder, null, 14.5, 4, 14.5, new Vec3(0, -1, 0), 1f);   // a dispenser's: no owner
        Zombie near = target(h, 6.8, 5.5);
        float full = near.getHealth();
        h.runAfterDelay(30, () -> {
            h.assertBlockPresent(Blocks.AIR, new BlockPos(5, 0, 5));
            h.assertBlockPresent(Blocks.DIRT, new BlockPos(14, 0, 14));
            h.assertTrue(near.getHealth() < full, "the blast hurts what stands near");
            h.assertTrue(h.getLevel().getEntitiesOfClass(FletchedArrow.class, new net.minecraft.world.phys.AABB(h.absolutePos(BlockPos.ZERO))
                    .inflate(30)).isEmpty(), "the arrows are spent in the blast");
            h.succeed();
        });
    }

    @GameTest(template = YARD, batch = BATCH + "homing", timeoutTicks = 120)
    public void goldenArrowsHomeIn(GameTestHelper h) {
        yard(h, Blocks.STONE);
        ServerPlayer p = player(h);
        Zombie mark = target(h, 3.5, 13.5);   // two blocks off the golden arrow's line
        Zombie aside = target(h, 18.5, 13.5);   // two blocks off the plain arrow's line
        float full = mark.getHealth();
        FletchedArrow golden = launch(h, new ArrowSpec(Head.FLINT, Fletching.GOLDEN), p, 1.5, 2.3, 1.5, new Vec3(0, 0, 1), 0.9f);
        FletchedArrow plain = launch(h, new ArrowSpec(Head.IRON, Fletching.FEATHER), p, 16.5, 2.3, 1.5, new Vec3(0, 0, 1), 1.2f);
        double plainX = plain.getX();
        h.succeedWhen(() -> {
            h.assertTrue(mark.getHealth() < full, "the golden arrow should bend onto the zombie");
            h.assertTrue(aside.getHealth() == aside.getMaxHealth(), "the plain arrow flies straight past its zombie");
            h.assertTrue(Math.abs(plain.getX() - plainX) < 0.05, "the plain arrow doesn't turn");
        });
    }

    @GameTest(template = YARD, batch = BATCH + "curve")
    public void parrotArrowsCurve(GameTestHelper h) {
        yard(h, Blocks.STONE);
        FletchedArrow parrot = launch(h, new ArrowSpec(Head.FLINT, Fletching.PARROT, 0x2F5FD0), null, 5.5, 8, 1.5, new Vec3(0, 0, 1), 1f);
        parrot.setCurve(1);
        FletchedArrow plain = launch(h, new ArrowSpec(Head.IRON, Fletching.FEATHER), null, 14.5, 8, 1.5, new Vec3(0, 0, 1), 1f);
        double px = parrot.getX(), qx = plain.getX();
        h.runAfterDelay(12, () -> {
            h.assertTrue(Math.abs(parrot.getX() - px) > 0.8, "a parrot arrow bends sideways, moved " + (parrot.getX() - px));
            h.assertTrue(Math.abs(plain.getX() - qx) < 0.05, "a feather arrow flies straight");
            h.succeed();
        });
    }

    @GameTest(template = YARD, batch = BATCH + "eagle")
    public void eagleArrowsFlyFlat(GameTestHelper h) {
        yard(h, Blocks.STONE);
        FletchedArrow eagle = launch(h, new ArrowSpec(Head.IRON, Fletching.EAGLE), null, 5.5, 7, 1.5, new Vec3(0, 0, 1), 0.5f);
        FletchedArrow plain = launch(h, new ArrowSpec(Head.IRON, Fletching.FEATHER), null, 14.5, 7, 1.5, new Vec3(0, 0, 1), 0.5f);
        double ey = eagle.getY(), py = plain.getY(), ez = eagle.getZ(), pz = plain.getZ();
        h.runAfterDelay(10, () -> {
            double eDrop = ey - eagle.getY(), pDrop = py - plain.getY();
            h.assertTrue(eDrop < 0.25 * pDrop, "an eagle arrow barely drops: " + eDrop + " against " + pDrop);
            h.assertTrue(eagle.getZ() - ez > 1.8 * (plain.getZ() - pz), "and flies about twice as far");
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------ Infinity, trades, loot

    @GameTest(template = EMPTY_STRUCTURE)
    public void infinityStillSavesPlainArrows(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        ItemStack bow = new ItemStack(Items.BOW);
        bow.enchant(level.registryAccess().registryOrThrow(Registries.ENCHANTMENT).getHolderOrThrow(Enchantments.INFINITY), 1);
        ItemStack fromTable = FletchingRecipes.plan(new ItemStack(Items.FEATHER), new ItemStack(FletchingItems.FLINT_ARROWHEAD),
                ItemStack.EMPTY, new TableStore.Reservoir()).result();
        h.assertTrue(fromTable.is(Items.ARROW), "the table's flint-and-feather arrow is minecraft:arrow");
        h.assertTrue(EnchantmentHelper.processAmmoUse(level, bow, fromTable, 1) == 0, "Infinity keeps it");
        h.assertTrue(EnchantmentHelper.processAmmoUse(level, bow, FletchingItems.arrow(spec(Head.IRON), 1), 1) == 1,
                "Infinity doesn't copy crafted arrows, as with vanilla tipped arrows");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void fletchersSellTheNewArrows(GameTestHelper h) {
        Villager v = h.spawn(EntityType.VILLAGER, new Vec3(1.5, 1, 1.5));
        v.setNoAi(true);
        v.setVillagerData(new VillagerData(VillagerType.PLAINS, VillagerProfession.FLETCHER, 1));
        var byLevel = VillagerTrades.TRADES.get(VillagerProfession.FLETCHER);
        RandomSource rnd = RandomSource.create(3);
        List<List<Item>> sold = new ArrayList<>();
        for (int level = 1; level <= 5; level++) {
            List<Item> items = new ArrayList<>();
            for (VillagerTrades.ItemListing l : byLevel.get(level)) {
                MerchantOffer o = l.getOffer(v, rnd);
                if (o != null) {
                    items.add(o.getResult().getItem());
                }
            }
            sold.add(items);
        }
        h.assertTrue(sold.get(0).contains(FletchingItems.FLINT_ARROWHEAD), "novice: flint arrowheads");
        h.assertTrue(sold.get(1).contains(FletchingItems.IRON_ARROWHEAD) && sold.get(1).contains(FletchingItems.GOLDEN_ARROWHEAD),
                "apprentice: iron and golden arrowheads");
        h.assertTrue(sold.get(2).contains(FletchingItems.GUNPOWDER_ARROWHEAD), "journeyman: gunpowder arrowheads");
        h.assertTrue(sold.get(3).contains(FletchingItems.FLETCHED_ARROW) && sold.get(4).contains(FletchingItems.FLETCHED_ARROW),
                "expert and master: fletched arrows");
        Villager master = h.spawn(EntityType.VILLAGER, new Vec3(3.5, 1, 1.5));
        master.setNoAi(true);
        master.setVillagerData(new VillagerData(VillagerType.PLAINS, VillagerProfession.FLETCHER, 5));
        h.assertTrue(master.getOffers().stream().anyMatch(o -> o.getResult().is(FletchingItems.GOLDEN_ARROW)
                        && o.getResult().getCount() == FletcherTrades.GOLDEN_ARROW_COUNT),
                "every master fletcher sells golden arrows");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE)
    public void goldenArrowsInDesertPyramids(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        LootTable table = level.getServer().reloadableRegistries().getLootTable(BuiltInLootTables.DESERT_PYRAMID);
        int found = 0;
        for (int i = 0; i < 60; i++) {
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, h.absoluteVec(Vec3.ZERO))
                    .create(LootContextParamSets.CHEST);
            for (ItemStack s : table.getRandomItems(params)) {
                if (s.is(FletchingItems.GOLDEN_ARROW)) {
                    found++;
                    break;
                }
            }
        }
        h.assertTrue(found >= 10 && found <= 45, "about 45 % of desert pyramid chests hold golden arrows, got " + found + "/60");
        h.succeed();
    }
}
