package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.mixin.oceanfarm.CropBlockAccessor;
import dev.lowpix.winterworks.oceanfarm.EnrichedFarmlandBlock;
import dev.lowpix.winterworks.oceanfarm.Greenhouse;
import dev.lowpix.winterworks.oceanfarm.HermitCrab;
import dev.lowpix.winterworks.oceanfarm.OceanFarmWorldgen;
import dev.lowpix.winterworks.oceanfarm.OysterClusterBlock;
import dev.lowpix.winterworks.oceanfarm.OysterFilter;
import dev.lowpix.winterworks.oceanfarm.PearlCompassItem;
import dev.lowpix.winterworks.oceanfarm.PearlSprinklerBlock;
import dev.lowpix.winterworks.oceanfarm.SeaGlassBlock;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import dev.lowpix.winterworks.registry.OceanItems;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Cod;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.animal.Turtle;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.BaseFireBlock;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13): oysters stacking 1-4 like
 * sea pickles, glowing, growing, shearing and regrowing; ripe oysters filling a hopper and a dropper under them;
 * filtered water (breeding, fish); the Pearl Compass's target; the Pearl Sprinkler's watering and mist; the nacre set
 * and the other recipes; hermit crabs swapping shells, sheared out of them, wearing blocks, a nautilus and a Heart of
 * the Sea (the Heart Crab's conduit power and stings), finding a shell, saving it, being tamed, sleeping and carrying
 * items to a chest; Shell Grit on farmland and underwater; Enriched Farmland's
 * harvest and trampling; Greenhouse Glass growth and frost; sea glass piles and the worldgen; the loot.
 */
public class OceanFarmTests implements FabricGameTest {
    // ------------------------------------------------------------------------------------------ helpers

    private static void floor(GameTestHelper h, Block b) {
        for (int x = 0; x < 9; x++) {
            for (int z = 0; z < 9; z++) {
                h.setBlock(new BlockPos(x, 0, z), b);
            }
        }
    }

    /** A glass-walled pool on a sand floor, water up to `top`. */
    private static void pool(GameTestHelper h, int top, Block bed) {
        for (int x = 0; x < 9; x++) {
            for (int z = 0; z < 9; z++) {
                h.setBlock(new BlockPos(x, 0, z), bed);
                for (int y = 1; y <= top; y++) {
                    boolean wall = x == 0 || z == 0 || x == 8 || z == 8;
                    h.setBlock(new BlockPos(x, y, z), wall ? Blocks.GLASS : Blocks.WATER);
                }
            }
        }
    }

    @SuppressWarnings("removal")
    private static ServerPlayer survivor(GameTestHelper h, double x, double y, double z, ItemStack inHand) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(GameType.SURVIVAL);
        Vec3 at = h.absoluteVec(new Vec3(x, y, z));
        p.moveTo(at.x, at.y, at.z, 0f, 0f);
        p.setItemInHand(InteractionHand.MAIN_HAND, inHand);
        return p;
    }

    private static void cleanup(GameTestHelper h, ServerPlayer... players) {
        for (ServerPlayer p : players) {
            h.getLevel().getServer().getPlayerList().remove(p);
        }
        for (Entity e : h.getLevel().getEntities((Entity) null, h.getBounds().inflate(6), e -> !(e instanceof ServerPlayer))) {
            e.discard();
        }
    }

    private static int items(GameTestHelper h, Item item, BlockPos at, double r) {
        int n = 0;
        for (ItemEntity it : h.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(h.absolutePos(at)).inflate(r),
                it -> it.isAlive() && it.getItem().is(item))) {
            n += it.getItem().getCount();
        }
        return n;
    }

    private static int count(Container c, Item item) {
        int n = 0;
        for (int i = 0; i < c.getContainerSize(); i++) {
            n += c.getItem(i).is(item) ? c.getItem(i).getCount() : 0;
        }
        return n;
    }

    private static BlockState oyster(int pearl, boolean water) {
        return oysters(1, pearl, water);
    }

    private static BlockState oysters(int n, int pearl, boolean water) {
        return OceanFarmBlocks.OYSTER_CLUSTER.defaultBlockState().setValue(OysterClusterBlock.OYSTERS, n).setValue(OysterClusterBlock.PEARL, pearl)
                .setValue(OysterClusterBlock.WATERLOGGED, water);
    }

    private static HermitCrab crab(GameTestHelper h, double x, double y, double z) {
        HermitCrab c = h.spawn(OceanFarmEntities.HERMIT_CRAB, new Vec3(x, y, z));
        c.insomnia = true;
        return c;
    }

    /** A spot far from the test grid, for builds that need room or a biome of their own. */
    private static BlockPos farAway(GameTestHelper h, int dx) {
        return h.absolutePos(BlockPos.ZERO).offset(5200 + dx, 0, 4100);
    }

    // ------------------------------------------------------------------------------------------ oysters

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_oyster", timeoutTicks = 100)
    public void oystersStackGlowGrowAndShear(GameTestHelper h) {
        pool(h, 3, Blocks.SAND);
        BlockPos at = new BlockPos(4, 1, 4);
        h.setBlock(at, oyster(0, true));
        ServerLevel level = h.getLevel();
        BlockPos abs = h.absolutePos(at);
        // placed like sea pickles: an oyster used on oysters adds one, up to four
        ServerPlayer p = survivor(h, 4.5, 2, 2.5, new ItemStack(OceanFarmBlocks.OYSTER_CLUSTER, 8));
        for (int i = 0; i < 4; i++) {
            h.useBlock(at, p);
        }
        h.assertTrue(h.getBlockState(at).getValue(OysterClusterBlock.OYSTERS) == 4, "four oysters to a block at most");
        h.assertTrue(h.getBlockState(new BlockPos(4, 1, 3)).getValue(OysterClusterBlock.OYSTERS) == 1 && p.getMainHandItem().getCount() == 4,
                "the fifth goes beside them: " + p.getMainHandItem().getCount());
        // they glow like sea pickles: brighter the more there are, dark out of water
        for (int n = 1; n <= 4; n++) {
            h.assertTrue(oysters(n, 0, true).getLightEmission() == 3 + 3 * n, "underwater, " + n + " oysters give light " + (3 + 3 * n));
        }
        h.assertTrue(oysters(4, 0, false).getLightEmission() == 0, "dry oysters don't glow");
        for (int i = 0; i < 3; i++) {
            OysterClusterBlock.grow(level.getBlockState(abs), level, abs, level.random, true);
        }
        h.assertTrue(h.getBlockState(at).getValue(OysterClusterBlock.PEARL) == OysterClusterBlock.RIPE, "three steps: ripe");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
        h.useBlock(at, p);
        h.assertTrue(h.getBlockState(at).getValue(OysterClusterBlock.PEARL) == 0, "shears open them: back to stage 0");
        h.assertTrue(p.getMainHandItem().getDamageValue() == 1, "the shears wear");
        h.useBlock(at, p);
        h.assertTrue(h.getBlockState(at).getValue(OysterClusterBlock.PEARL) == 0 && p.getMainHandItem().getDamageValue() == 1,
                "unripe oysters won't open");
        OysterClusterBlock.grow(h.getBlockState(at), level, abs, level.random, true);
        h.assertTrue(h.getBlockState(at).getValue(OysterClusterBlock.PEARL) == 1, "and start new pearls");
        // no sand needed: on stone they grow too; out of water nothing grows
        h.setBlock(new BlockPos(2, 0, 2), Blocks.STONE);
        h.setBlock(new BlockPos(2, 1, 2), oyster(0, true));
        BlockPos onStone = h.absolutePos(new BlockPos(2, 1, 2));
        OysterClusterBlock.grow(level.getBlockState(onStone), level, onStone, level.random, true);
        h.assertTrue(h.getBlockState(new BlockPos(2, 1, 2)).getValue(OysterClusterBlock.PEARL) == 1, "on stone it grows a pearl too");
        h.assertFalse(oysters(2, 0, false).isRandomlyTicking(), "out of water it doesn't even tick");
        h.assertTrue(OysterClusterBlock.GROW_CHANCE == 5, "a random tick moves a pearl on 1 time in 5 (about 17 minutes to ripen)");
        // more oysters, more pearls; breaking them gives every oyster back
        int got = 0;
        for (int i = 0; i < 20; i++) {
            got += OysterClusterBlock.pearls(oysters(3, 3, true), level.random);
        }
        h.assertTrue(got >= 60 && got <= 120, "three ripe oysters give three pearls (sometimes more): " + got);
        int back = 0;
        for (ItemStack st : Block.getDrops(oysters(3, 3, true), level, abs, null)) {
            back += st.is(OceanFarmBlocks.OYSTER_CLUSTER.asItem()) ? st.getCount() * 100 : st.is(OceanFarmItems.PEARL) ? st.getCount() : 0;
        }
        h.assertTrue(back == 303, "broken, three ripe oysters drop all three and a pearl each: " + back);
        h.startSequence().thenExecuteAfter(3, () -> {
            int pearls = items(h, OceanFarmItems.PEARL, at, 3);
            h.assertTrue(pearls >= 4 && pearls <= 8, "four ripe oysters popped a pearl each (sometimes two), got " + pearls);
            cleanup(h, p);
        }).thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_bed", timeoutTicks = 100)
    public void ripeOystersFillHopperAndDropperUnderThem(GameTestHelper h) {
        floor(h, Blocks.STONE);
        for (int x = 0; x < 9; x++) {
            for (int z = 0; z < 9; z++) {
                boolean wall = x == 0 || z == 0 || x == 8 || z == 8;
                h.setBlock(new BlockPos(x, 1, z), wall ? Blocks.GLASS : Blocks.STONE);
                for (int y = 2; y <= 3; y++) {
                    h.setBlock(new BlockPos(x, y, z), wall ? Blocks.GLASS : Blocks.WATER);
                }
            }
        }
        BlockPos hopper = new BlockPos(3, 1, 4), dropper = new BlockPos(5, 1, 4);
        h.setBlock(hopper, Blocks.HOPPER);
        h.setBlock(dropper, Blocks.DROPPER);
        BlockPos o1 = new BlockPos(3, 2, 4), o2 = new BlockPos(5, 2, 4), o3 = new BlockPos(4, 2, 2);
        h.setBlock(o1, oysters(2, 2, true));
        h.setBlock(o2, oysters(1, 2, true));
        h.setBlock(o3, oysters(3, 2, true));
        ServerLevel level = h.getLevel();
        h.assertTrue(h.getBlockState(o1).is(OceanFarmBlocks.OYSTER_CLUSTER), "oysters sit on a hopper's rim");
        for (BlockPos o : List.of(o1, o2, o3)) {
            BlockPos a = h.absolutePos(o);
            OysterClusterBlock.grow(level.getBlockState(a), level, a, level.random, true);
        }
        Container hc = (Container) level.getBlockEntity(h.absolutePos(hopper)), dc = (Container) level.getBlockEntity(h.absolutePos(dropper));
        h.assertTrue(count(hc, OceanFarmItems.PEARL) >= 2, "two ripe oysters on a hopper: two pearls (or more) in it");
        h.assertTrue(count(dc, OceanFarmItems.PEARL) >= 1, "and one in the dropper");
        h.assertTrue(h.getBlockState(o1).getValue(OysterClusterBlock.PEARL) == 0 && h.getBlockState(o2).getValue(OysterClusterBlock.PEARL) == 0,
                "the oysters over collectors start over");
        h.assertTrue(h.getBlockState(o3).getValue(OysterClusterBlock.PEARL) == OysterClusterBlock.RIPE, "with stone under them they stay ripe");
        // a collector put under ripe oysters later gets their pearls on their next random tick
        h.setBlock(new BlockPos(4, 1, 2), Blocks.HOPPER);
        BlockPos a3 = h.absolutePos(o3);
        level.getBlockState(a3).randomTick(level, a3, level.random);
        Container late = (Container) level.getBlockEntity(h.absolutePos(new BlockPos(4, 1, 2)));
        h.assertTrue(count(late, OceanFarmItems.PEARL) >= 3 && h.getBlockState(o3).getValue(OysterClusterBlock.PEARL) == 0,
                "a ripe oyster block's next random tick fills a hopper put under it");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_filter", timeoutTicks = 200)
    public void oystersFilterTheWater(GameTestHelper h) {
        pool(h, 4, Blocks.SAND);
        h.setBlock(new BlockPos(1, 1, 1), oyster(0, true));
        ServerLevel level = h.getLevel();
        Turtle near = h.spawn(EntityType.TURTLE, new Vec3(3.5, 1, 3.5));
        near.setNoAi(true);
        near.setAge(6000);
        h.startSequence().thenExecuteAfter(2, () -> {
            h.assertTrue(OysterFilter.filtered(level, h.absolutePos(new BlockPos(5, 2, 5))), "the water within 6 blocks of an oyster is filtered");
            h.assertFalse(OysterFilter.filtered(level, h.absolutePos(new BlockPos(9, 2, 9))), "but not 11 blocks off");
            // fish multiply: two cod in filtered water make a third; alone, or in unfiltered water, nothing
            Cod a = h.spawn(EntityType.COD, new Vec3(2.5, 2, 2.5)), b = h.spawn(EntityType.COD, new Vec3(3.5, 2, 2.5));
            a.setNoAi(true);
            b.setNoAi(true);
            h.assertTrue(OysterFilter.spawnFry(level, a) != null, "two cod in filtered water spawn a fry");
            h.assertTrue(level.getEntitiesOfClass(Cod.class, h.getBounds().inflate(4)).size() == 3, "three cod now");
        }).thenExecuteAfter(80, () -> {
            // the turtle's breeding cooldown ran twice as fast (80 ticks: 80 by vanilla, 80 more filtered)
            int age = near.getAge();
            h.assertTrue(age <= 6000 - 150 && age >= 6000 - 215, "filtered, the breeding cooldown runs twice as fast: " + age);
            h.setBlock(new BlockPos(1, 1, 1), Blocks.WATER);
        }).thenExecuteAfter(2, () -> {
            h.assertFalse(OysterFilter.filtered(level, h.absolutePos(new BlockPos(3, 2, 3))), "the oyster gone, the water isn't filtered");
            Cod c = level.getEntitiesOfClass(Cod.class, h.getBounds().inflate(4)).get(0);
            h.assertTrue(OysterFilter.spawnFry(level, c) == null, "no fry in unfiltered water");
            cleanup(h);
        }).thenSucceed();
    }

    // ------------------------------------------------------------------------------------------ the compass

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_compass", timeoutTicks = 100)
    public void pearlCompassFindsTheChest(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos base = farAway(h, 0);
        for (BlockPos corner : List.of(base, base.offset(12, 0, 0), base.offset(0, 0, 12), base.offset(12, 0, 12))) {
            level.getChunk(corner);   // the wreck's whole box loaded, wherever the chunk borders fall
        }
        BlockPos chestA = base.offset(2, 1, 2), chestB = base.offset(9, 1, 3);
        for (BlockPos c : List.of(chestA, chestB)) {
            level.setBlock(c.below(), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
            level.setBlock(c, Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL);
            ((ChestBlockEntity) level.getBlockEntity(c)).setLootTable(
                    ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.parse("winterworks:chests/sunken_treasure")), 7L);
        }
        @SuppressWarnings("removal")
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.moveTo(base.getX() + 8.5, base.getY() + 1, base.getZ() + 3.5, 0f, 0f);
        ItemStack compass = new ItemStack(OceanFarmItems.PEARL_COMPASS);
        long start = 12345L;
        compass.set(OceanFarmItems.PEARL_TARGET, new PearlCompassItem.Target(Optional.of(GlobalPos.of(level.dimension(), base)),
                GlobalPos.of(level.dimension(), p.blockPosition()), base, base.offset(12, 6, 12), start, List.of()));
        PearlCompassItem.update(compass, level, p, true);
        h.assertTrue(base.offset(9, 1, 3).equals(PearlCompassItem.aim(compass).pos()), "near the wreck it points at the nearest unopened chest: "
                + PearlCompassItem.aim(compass));
        ((ChestBlockEntity) level.getBlockEntity(chestB)).setLootTable(null);
        PearlCompassItem.update(compass, level, p, true);
        h.assertTrue(chestA.equals(PearlCompassItem.aim(compass).pos()), "that one opened, the next");
        ((ChestBlockEntity) level.getBlockEntity(chestA)).setLootTable(null);
        PearlCompassItem.update(compass, level, p, true);
        PearlCompassItem.Target t = compass.get(OceanFarmItems.PEARL_TARGET);
        h.assertTrue(t.found().contains(start), "every chest opened: it remembers the wreck as found");
        h.assertTrue(t.target().isEmpty() || t.start() != start, "and never points back at it");
        // this flat test world has no deep sea: the search finds nothing (and the needle spins)
        h.assertTrue(PearlCompassItem.find(level, base, Set.of(), PearlCompassItem.RADIUS).isEmpty(), "no wrecks in a flat world");
        h.assertTrue(PearlCompassItem.TREASURES.size() == 2, "it seeks sunken treasure and deep shipwrecks");
        cleanup(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ the sprinkler

    private static void field(GameTestHelper h) {
        floor(h, Blocks.STONE);
        for (int x = 0; x < 9; x++) {
            for (int z = 0; z < 9; z++) {
                h.setBlock(new BlockPos(x, 1, z), Blocks.FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 3));
            }
        }
        h.setBlock(new BlockPos(1, 1, 1), Blocks.STONE);
        h.setBlock(new BlockPos(1, 2, 1), OceanFarmBlocks.PEARL_SPRINKLER);
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_sprinkler", timeoutTicks = 100)
    public void sprinklerKeepsFarmlandWet(GameTestHelper h) {
        field(h);
        ServerLevel level = h.getLevel();
        h.startSequence().thenExecuteAfter(2, () -> {
            BlockPos inside = new BlockPos(5, 1, 4), outside = new BlockPos(7, 1, 7);
            for (BlockPos f : List.of(inside, outside)) {
                BlockPos a = h.absolutePos(f);
                level.getBlockState(a).randomTick(level, a, level.random);
            }
            h.assertTrue(h.getBlockState(inside).getValue(FarmBlock.MOISTURE) == FarmBlock.MAX_MOISTURE,
                    "farmland 4 blocks from a sprinkler is soaked, with no water anywhere");
            h.assertTrue(h.getBlockState(outside).getValue(FarmBlock.MOISTURE) == 2, "6 blocks off it dries as usual");
            h.assertTrue(PearlSprinklerBlock.waters(level, h.absolutePos(new BlockPos(1, 1, 5))), "the square reaches 4 each way");
            h.assertFalse(PearlSprinklerBlock.waters(level, h.absolutePos(new BlockPos(1, 3, 5))), "nothing over it");
        }).thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_mist", timeoutTicks = 200)
    public void sprinklerMistPutsOutFireAndGrowsCrops(GameTestHelper h) {
        field(h);
        ServerLevel level = h.getLevel();
        // a permanent fire on netherrack, a burning pig and a field of wheat in the mist's square
        h.setBlock(new BlockPos(3, 1, 1), Blocks.NETHERRACK);
        h.setBlock(new BlockPos(3, 2, 1), BaseFireBlock.getState(level, h.absolutePos(new BlockPos(3, 2, 1))));
        Pig z = h.spawn(EntityType.PIG, new Vec3(2.5, 2, 3.5));
        z.setNoAi(true);
        z.setRemainingFireTicks(400);
        List<BlockPos> wheat = new ArrayList<>();
        for (int x = 2; x <= 5; x++) {
            for (int zz = 2; zz <= 5; zz++) {
                BlockPos c = new BlockPos(x, 2, zz);
                if (!(x == 2 && zz == 3)) {
                    h.setBlock(c, Blocks.WHEAT);
                    wheat.add(c);
                }
            }
        }
        BlockPos sprinkler = new BlockPos(1, 2, 1);
        h.setBlock(new BlockPos(1, 2, 0), Blocks.REDSTONE_BLOCK);   // the pulse
        h.startSequence().thenExecuteAfter(1, () -> {
            h.assertTrue(h.getBlockState(sprinkler).getValue(PearlSprinklerBlock.MIST) >= 1, "a redstone pulse starts the mist");
        }).thenExecuteAfter(35, () -> {
            h.assertTrue(h.getBlockState(new BlockPos(3, 2, 1)).isAir(), "the mist put the fire out");
            h.assertFalse(z.isOnFire(), "and the burning pig");
            h.assertTrue(h.getBlockState(sprinkler).getValue(PearlSprinklerBlock.MIST) == 4, "then it rests");
            // repowering while it rests does nothing
            h.setBlock(new BlockPos(1, 2, 0), Blocks.AIR);
        }).thenExecuteAfter(2, () -> h.setBlock(new BlockPos(1, 2, 0), Blocks.REDSTONE_BLOCK)).thenExecuteAfter(2, () -> {
            h.assertTrue(h.getBlockState(sprinkler).getValue(PearlSprinklerBlock.MIST) == 4, "no new mist while it rests");
            h.assertTrue(PearlSprinklerBlock.COOLDOWN == 600, "it rests 30 seconds");
            // the last burst gives each crop a 1 in 4 chance of a growth tick: over many bursts the field grows
            BlockPos a = h.absolutePos(sprinkler);
            for (int i = 0; i < 80; i++) {
                PearlSprinklerBlock.mist(level, a, level.getBlockState(a), 3, level.random);
            }
            int grown = 0;
            for (BlockPos c : wheat) {
                grown += ((CropBlock) Blocks.WHEAT).getAge(h.getBlockState(c));
            }
            h.assertTrue(grown > 0, "the mist gave the crops extra growth ticks: " + grown + " stages");
            cleanup(h);
        }).thenSucceed();
    }

    // ------------------------------------------------------------------------------------------ recipes

    private static ItemStack craft(GameTestHelper h, int w, int ht, Item... grid) {
        List<ItemStack> in = new ArrayList<>();
        for (Item i : grid) {
            in.add(i == null ? ItemStack.EMPTY : new ItemStack(i));
        }
        ServerLevel level = h.getLevel();
        return level.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(w, ht, in), level)
                .map(r -> r.value().getResultItem(level.registryAccess())).orElse(ItemStack.EMPTY);
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_recipes", timeoutTicks = 40)
    public void nacreAndTheOtherRecipes(GameTestHelper h) {
        Item c = Items.CALCITE, p = OceanFarmItems.PEARL, polished = OceanFarmBlocks.POLISHED_NACRE.asItem();
        ItemStack nacre = craft(h, 3, 3, null, c, null, c, p, c, null, c, null);
        h.assertTrue(nacre.is(polished) && nacre.getCount() == 4, "a pearl in four calcite makes four polished nacre: " + nacre);
        ItemStack bricks = craft(h, 2, 2, polished, polished, polished, polished);
        h.assertTrue(bricks.is(OceanFarmBlocks.NACRE_BRICKS.asItem()) && bricks.getCount() == 4, "four polished make four bricks");
        ServerLevel level = h.getLevel();
        var cuts = level.getRecipeManager().getRecipesFor(RecipeType.STONECUTTING, new SingleRecipeInput(new ItemStack(polished)), level);
        h.assertTrue(cuts.size() == 7, "the stonecutter makes bricks, and the stairs, slabs and walls of both: " + cuts.size());
        Item b = OceanFarmBlocks.NACRE_BRICKS.asItem();
        ItemStack stairs = craft(h, 3, 3, b, null, null, b, b, null, b, b, b);
        h.assertTrue(stairs.is(OceanFarmBlocks.NACRE_BRICK_STAIRS.asItem()) && stairs.getCount() == 4, "nacre brick stairs");
        ItemStack slab = craft(h, 3, 1, polished, polished, polished);
        h.assertTrue(slab.is(OceanFarmBlocks.POLISHED_NACRE_SLAB.asItem()) && slab.getCount() == 6, "polished nacre slabs");
        ItemStack wall = craft(h, 3, 2, b, b, b, b, b, b);
        h.assertTrue(wall.is(OceanFarmBlocks.NACRE_BRICK_WALL.asItem()) && wall.getCount() == 6, "nacre brick walls");
        // the rest of the set
        h.assertTrue(craft(h, 3, 3, null, p, null, p, Items.COMPASS, p, null, p, null).is(OceanFarmItems.PEARL_COMPASS), "the Pearl Compass");
        Item cu = Items.COPPER_INGOT;
        h.assertTrue(craft(h, 3, 3, null, p, null, cu, Items.BUCKET, cu, null, cu, null).is(OceanFarmBlocks.PEARL_SPRINKLER.asItem()),
                "the Pearl Sprinkler: a pearl, copper and a bucket");
        Item s = Items.STRING;
        h.assertTrue(craft(h, 3, 3, s, null, s, p, null, p, p, p, p).is(OceanFarmItems.PEARL_NECKLACE), "the Pearl Necklace");
        h.assertTrue(craft(h, 1, 1, OceanFarmItems.SHELL_FRAGMENTS).is(OceanFarmItems.SHELL_GRIT), "shell fragments crush into shell grit");
        var grit = level.getRecipeManager().getRecipeFor(RecipeType.STONECUTTING, new SingleRecipeInput(new ItemStack(OceanFarmItems.SHELL_FRAGMENTS)), level);
        h.assertTrue(grit.isPresent() && grit.get().value().getResultItem(level.registryAccess()).getCount() == 2, "the stonecutter grinds two");
        Item g = Items.GLASS, green = OceanFarmBlocks.SEA_GLASS.get("green").asItem(), amber = OceanFarmBlocks.SEA_GLASS.get("amber").asItem();
        ItemStack frosted = craft(h, 3, 3, g, g, g, g, green, g, g, g, g);
        h.assertTrue(frosted.is(OceanFarmBlocks.FROSTED_SEA_GLASS.get("green").asItem()) && frosted.getCount() == 8, "green frosted sea glass");
        Item fg = OceanFarmBlocks.FROSTED_SEA_GLASS.get("green").asItem();
        h.assertTrue(craft(h, 3, 2, fg, fg, fg, fg, fg, fg).getCount() == 16, "sixteen panes");
        ItemStack house = craft(h, 3, 3, g, g, g, green, amber, green, g, g, g);
        h.assertTrue(house.is(OceanFarmBlocks.GREENHOUSE_GLASS.asItem()) && house.getCount() == 6, "greenhouse glass from any sea glass");
        Item sand = Items.SAND, frag = OceanFarmItems.SHELL_FRAGMENTS;
        h.assertTrue(craft(h, 3, 2, sand, frag, sand, sand, sand, sand).isEmpty(), "the Crab Burrow's recipe is gone");
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ hermit crabs

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_shells", timeoutTicks = 100)
    public void crabSwapsShells(GameTestHelper h) {
        floor(h, Blocks.SAND);
        HermitCrab c = crab(h, 4.5, 1, 4.5);
        c.setNoAi(true);
        c.setShell(HermitCrab.MOON);
        c.outgrowShell();
        h.assertTrue(c.shell() != HermitCrab.MOON && c.shell() < HermitCrab.SEA_SHELLS, "outgrown, it moves into a different sea shell");
        h.assertTrue(c.outgrowIn() >= HermitCrab.OUTGROW && c.outgrowIn() < 2 * HermitCrab.OUTGROW, "and outgrows that one in a day or two");
        ServerPlayer p = survivor(h, 4.5, 1, 2.5, new ItemStack(Items.NAUTILUS_SHELL, 2));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.shell() == HermitCrab.NAUTILUS && p.getMainHandItem().getCount() == 1, "a nautilus shell given to it is taken at once");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(OceanItems.TURTLE_SHELL_SHARD));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.shell() == HermitCrab.TURBAN, "so is a turtle shell shard (a turban)");
        // it outgrows on its own when the time comes
        c.setNoAi(false);
        c.setOutgrow(2);
        int before = c.shell();
        h.startSequence().thenExecuteAfter(6, () -> {
            h.assertTrue(c.shell() != before, "the time come, it swapped by itself");
            int frags = items(h, OceanFarmItems.SHELL_FRAGMENTS, new BlockPos(4, 1, 4), 3);
            h.assertTrue(frags >= 3, "each old sea shell was dropped as shell fragments: " + frags);
            h.assertTrue(items(h, Items.NAUTILUS_SHELL, new BlockPos(4, 1, 4), 3) == 1, "and the nautilus given back whole");
            cleanup(h, p);
        }).thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_shear", timeoutTicks = 300)
    public void crabShearedWearsBlocksAndSaves(GameTestHelper h) {
        floor(h, Blocks.SAND);
        ServerLevel level = h.getLevel();
        HermitCrab c = crab(h, 4.5, 1, 4.5);
        c.setNoAi(true);
        c.setShell(HermitCrab.CONCH);
        ServerPlayer p = survivor(h, 4.5, 1, 2.5, new ItemStack(Items.SHEARS));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.isNaked() && p.getMainHandItem().getDamageValue() == 1, "shears pop it out of its shell");
        h.assertTrue(items(h, OceanFarmBlocks.CONCH_SHELL.asItem(), new BlockPos(4, 1, 4), 3) == 1, "its whelk drops as a decoration block");
        c.hurt(level.damageSources().generic(), 1f);
        h.assertFalse(c.inShell(), "naked, it can't hide in a shell");
        // any block item makes a shell; shearing gives the block back; it's saved
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.LANTERN, 2));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.shell() == HermitCrab.BLOCK && c.shellItem().is(Items.LANTERN) && p.getMainHandItem().getCount() == 1,
                "a lantern given to it becomes its shell");
        h.assertFalse(c.adoptable(new ItemStack(Items.KELP)) || c.adoptable(new ItemStack(Items.SEAGRASS))
                || c.adoptable(new ItemStack(Items.WHEAT_SEEDS)) || c.adoptable(new ItemStack(Items.STICK)), "not its food, kelp, seeds or a stick");
        h.assertTrue(c.adoptable(new ItemStack(Items.DECORATED_POT)) && c.adoptable(new ItemStack(Items.SKELETON_SKULL))
                && c.adoptable(new ItemStack(Items.COBBLESTONE)), "but pots, skulls and full blocks");
        net.minecraft.nbt.CompoundTag tag = new net.minecraft.nbt.CompoundTag();
        c.saveWithoutId(tag);
        HermitCrab copy = OceanFarmEntities.HERMIT_CRAB.create(level);
        copy.load(tag);
        h.assertTrue(copy.shell() == HermitCrab.BLOCK && copy.shellItem().is(Items.LANTERN), "its block shell is saved");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.isNaked() && items(h, Items.LANTERN, new BlockPos(4, 1, 4), 3) == 1, "sheared again, the lantern comes back");
        // a naked crab finds a shell lying near it and moves in
        level.getEntitiesOfClass(ItemEntity.class, h.getBounds().inflate(4)).forEach(Entity::discard);
        HermitCrab bare = crab(h, 2.5, 1, 6.5);
        bare.setShell(HermitCrab.NONE);
        ItemEntity shell = new ItemEntity(level, h.absoluteVec(new Vec3(5.5, 1.1, 6.5)).x, h.absoluteVec(new Vec3(5.5, 1.1, 6.5)).y,
                h.absoluteVec(new Vec3(5.5, 1.1, 6.5)).z, new ItemStack(OceanFarmBlocks.MOON_SHELL));
        shell.setDeltaMovement(Vec3.ZERO);
        level.addFreshEntity(shell);
        h.getLevel().getServer().getPlayerList().remove(p);
        h.succeedWhen(() -> {
            h.assertTrue(bare.shell() == HermitCrab.MOON, "the naked crab walked to the moon shell and moved in, shell " + bare.shell());
            cleanup(h);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_heart", timeoutTicks = 100)
    public void heartCrabIsALittleConduit(GameTestHelper h) {
        pool(h, 4, Blocks.SAND);
        ServerLevel level = h.getLevel();
        HermitCrab c = crab(h, 4.5, 1, 4.5);
        c.setNoAi(true);
        ServerPlayer p = survivor(h, 2.5, 2, 2.5, new ItemStack(Items.NAUTILUS_SHELL));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.shell() == HermitCrab.NAUTILUS, "a nautilus shell is worn as a nautilus");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.HEART_OF_THE_SEA));
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.isHeart() && c.shellItem().is(Items.HEART_OF_THE_SEA), "a Heart of the Sea makes it a Heart Crab");
        var drowned = h.spawn(EntityType.DROWNED, new Vec3(6.5, 1, 6.5));
        drowned.setNoAi(true);
        var far = h.spawn(EntityType.DROWNED, new Vec3(4.5, 1, 4.5).add(0, 0, 0));
        far.setNoAi(true);
        far.moveTo(h.absoluteVec(new Vec3(4.5, 1, 4.5)).add(20, 0, 0));
        h.startSequence().thenExecuteAfter(3, () -> {
            int hurt = c.heartPulse(level);
            h.assertTrue(p.hasEffect(net.minecraft.world.effect.MobEffects.CONDUIT_POWER), "a player in the water near it gets Conduit Power");
            h.assertTrue(hurt >= 1 && drowned.getHealth() < drowned.getMaxHealth(), "a drowned in the water within 8 blocks is stung: " + hurt);
            h.assertTrue(far.getHealth() == far.getMaxHealth(), "but not one 20 blocks off");
            net.minecraft.nbt.CompoundTag tag = new net.minecraft.nbt.CompoundTag();
            c.saveWithoutId(tag);
            HermitCrab copy = OceanFarmEntities.HERMIT_CRAB.create(level);
            copy.load(tag);
            h.assertTrue(copy.isHeart(), "the Heart Crab is saved");
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
            c.mobInteract(p, InteractionHand.MAIN_HAND);
            h.assertTrue(c.isNaked() && items(h, Items.HEART_OF_THE_SEA, new BlockPos(4, 1, 4), 3) == 1
                    && items(h, Items.NAUTILUS_SHELL, new BlockPos(4, 1, 4), 3) == 1, "sheared, the heart comes back (the nautilus came back before)");
            cleanup(h, p);
        }).thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_tame", timeoutTicks = 100)
    public void crabTamesBreedsHidesAndSleeps(GameTestHelper h) {
        floor(h, Blocks.SAND);
        HermitCrab c = crab(h, 4.5, 1, 4.5);
        c.setNoAi(true);
        ServerPlayer p = survivor(h, 4.5, 1, 2.5, new ItemStack(Items.KELP, 64));
        for (int i = 0; i < 40 && !c.isTame(); i++) {
            c.mobInteract(p, InteractionHand.MAIN_HAND);
        }
        h.assertTrue(c.isTame() && c.isOwnedBy(p), "kelp tames it (one in three)");
        h.assertTrue(c.isFood(new ItemStack(Items.SEAGRASS)) && !c.isFood(new ItemStack(Items.KELP)), "it breeds with seagrass");
        HermitCrab mate = crab(h, 5.5, 1, 4.5);
        var baby = (HermitCrab) c.getBreedOffspring(h.getLevel(), mate);
        h.assertTrue(baby != null && baby.isTame() && p.getUUID().equals(baby.getOwnerUUID()), "a tamed crab's baby is tamed too");
        // empty hand: sit
        p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.isOrderedToSit(), "an empty hand makes it sit");
        // hurt, it hides in its shell and takes half damage there
        c.hurt(h.getLevel().damageSources().generic(), 2f);
        h.assertTrue(c.isHiding() && c.inShell(), "hurt, it pulls into its shell");
        float hp = c.getHealth();
        c.invulnerableTime = 0;
        c.hurt(h.getLevel().damageSources().generic(), 2f);
        h.assertTrue(Math.abs((hp - c.getHealth()) - 1f) < 0.01f, "in its shell it takes half damage: " + (hp - c.getHealth()));
        // night: it falls asleep in its shell (in a few checks), day wakes it
        HermitCrab sleeper = crab(h, 2.5, 1, 2.5);
        for (int i = 0; i < 60 && !sleeper.isSleeping(); i++) {
            sleeper.sleepCheck(true);
        }
        h.assertTrue(sleeper.isSleeping() && sleeper.inShell(), "at night it sleeps in its shell");
        sleeper.sleepCheck(false);
        h.assertFalse(sleeper.isSleeping(), "and wakes at dawn");
        cleanup(h, p);
        if (baby != null) {
            baby.discard();
        }
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_collect", timeoutTicks = 1200)
    public void crabCarriesItemsToTheChest(GameTestHelper h) {
        floor(h, Blocks.SAND);
        for (int x = 0; x < 9; x++) {
            for (int z = 0; z < 9; z++) {
                if (x == 0 || z == 0 || x == 8 || z == 8) {
                    h.setBlock(new BlockPos(x, 1, z), Blocks.GLASS);
                    h.setBlock(new BlockPos(x, 2, z), Blocks.GLASS);
                }
            }
        }
        h.setBlock(new BlockPos(6, 1, 6), Blocks.CHEST);
        HermitCrab c = crab(h, 3.5, 1, 3.5);
        ServerPlayer p = survivor(h, 4.5, 1, 4.5, ItemStack.EMPTY);
        c.tame(p);
        for (BlockPos at : List.of(new BlockPos(6, 1, 2), new BlockPos(5, 1, 3))) {
            h.spawnItem(Items.WHEAT_SEEDS, at).setNoPickUpDelay();
        }
        ItemEntity stone = h.spawnItem(Items.COBBLESTONE, new BlockPos(2, 1, 6));
        stone.setNoPickUpDelay();
        Container chest = (Container) h.getLevel().getBlockEntity(h.absolutePos(new BlockPos(6, 1, 6)));
        h.succeedWhen(() -> {
            h.assertTrue(h.absolutePos(new BlockPos(3, 1, 3)).equals(c.home()), "home is where it was tamed: " + c.home());
            h.assertTrue(count(chest, Items.WHEAT_SEEDS) == 2, "it carried both seeds to the chest, one at a time: " + count(chest, Items.WHEAT_SEEDS)
                    + " (carrying " + c.carried() + " at " + c.blockPosition() + ", seeds left " + items(h, Items.WHEAT_SEEDS, new BlockPos(4, 1, 4), 6)
                    + ", goals " + c.runningGoals() + ")");
            h.assertTrue(count(chest, Items.COBBLESTONE) == 0 && stone.isAlive(), "and left the cobblestone");
            h.assertTrue(c.carried().isEmpty(), "its claws are empty again");
            cleanup(h, p);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_collect", timeoutTicks = 40)
    public void crabStaysWhereItsOwnerSays(GameTestHelper h) {
        floor(h, Blocks.SAND);
        HermitCrab c = crab(h, 1.5, 1, 1.5);
        ServerPlayer p = survivor(h, 4.5, 1, 4.5, ItemStack.EMPTY);
        c.tame(p);
        h.assertTrue(h.absolutePos(new BlockPos(1, 1, 1)).equals(c.home()), "tamed, its home is the spot it was tamed on: " + c.home());
        c.setOrderedToSit(true);
        Vec3 there = h.absoluteVec(new Vec3(6.5, 1, 6.5));
        c.moveTo(there.x, there.y, there.z, 0f, 0f);
        p.setShiftKeyDown(true);
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(h.absolutePos(new BlockPos(6, 1, 6)).equals(c.home()), "sneak-use by its owner: home is here now: " + c.home());
        h.assertFalse(c.isOrderedToSit(), "and it gets up to work from there");
        p.setShiftKeyDown(false);
        c.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(c.isOrderedToSit() && h.absolutePos(new BlockPos(6, 1, 6)).equals(c.home()), "a plain use still makes it sit, home kept");
        // old worlds: a placed Crab Burrow loads as air
        var tag = new net.minecraft.nbt.CompoundTag();
        tag.putString("Name", "winterworks:crab_burrow");
        var props = new net.minecraft.nbt.CompoundTag();
        props.putString("facing", "north");
        props.putString("waterlogged", "true");
        tag.put("Properties", props);
        BlockState old = BlockState.CODEC.parse(net.minecraft.nbt.NbtOps.INSTANCE, tag).result().orElse(null);
        h.assertTrue(old != null && old.isAir(), "an old Crab Burrow becomes air: " + old);
        cleanup(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ shell grit, farmland

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_grit", timeoutTicks = 60)
    public void shellGritEnrichesFarmland(GameTestHelper h) {
        floor(h, Blocks.STONE);
        ServerLevel level = h.getLevel();
        BlockPos plain = new BlockPos(2, 1, 2), rich = new BlockPos(5, 1, 2);
        for (BlockPos f : List.of(plain, rich)) {
            h.setBlock(f, Blocks.FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 7));
        }
        ServerPlayer p = survivor(h, 4.5, 2, 4.5, new ItemStack(OceanFarmItems.SHELL_GRIT, 4));
        h.useBlock(rich, p);
        h.assertTrue(h.getBlockState(rich).is(OceanFarmBlocks.ENRICHED_FARMLAND) && h.getBlockState(rich).getValue(FarmBlock.MOISTURE) == 7,
                "shell grit on farmland makes it enriched (and keeps it wet)");
        h.assertTrue(p.getMainHandItem().getCount() == 3, "using one grit");
        // a ripe crop on it drops one more
        for (BlockPos f : List.of(plain, rich)) {
            h.setBlock(f.above(), ((CropBlock) Blocks.WHEAT).getStateForAge(7));
        }
        h.assertTrue(Blocks.WHEAT.defaultBlockState().canSurvive(level, h.absolutePos(rich.above())), "crops grow on it");
        int plainWheat = 0, richWheat = 0;
        for (ItemStack s : Block.getDrops(h.getBlockState(plain.above()), level, h.absolutePos(plain.above()), null)) {
            plainWheat += s.is(Items.WHEAT) ? s.getCount() : 0;
        }
        for (ItemStack s : Block.getDrops(h.getBlockState(rich.above()), level, h.absolutePos(rich.above()), null)) {
            richWheat += s.is(Items.WHEAT) ? s.getCount() : 0;
        }
        h.assertTrue(plainWheat == 1 && richWheat == 2, "ripe wheat drops 1 wheat on farmland, 2 on enriched: " + plainWheat + ", " + richWheat);
        // it counts as farmland for growth speed
        float a = CropBlockAccessor.ww$growthSpeed(Blocks.WHEAT, level, h.absolutePos(plain.above()));
        float b = CropBlockAccessor.ww$growthSpeed(Blocks.WHEAT, level, h.absolutePos(rich.above()));
        h.assertTrue(Math.abs(a - b) < 1e-4, "a crop on enriched farmland grows as fast as on farmland: " + a + " vs " + b);
        // trampling never turns it to dirt (vanilla farmland always does, from this height)
        h.setBlock(plain.above(), Blocks.AIR);
        h.setBlock(rich.above(), Blocks.AIR);
        Zombie z = h.spawn(EntityType.ZOMBIE, new Vec3(2.5, 2, 2.5));
        Blocks.FARMLAND.fallOn(level, h.getBlockState(plain), h.absolutePos(plain), z, 10f);
        OceanFarmBlocks.ENRICHED_FARMLAND.fallOn(level, h.getBlockState(rich), h.absolutePos(rich), z, 10f);
        h.assertTrue(h.getBlockState(plain).is(Blocks.DIRT), "vanilla farmland is trampled to dirt");
        h.assertTrue(h.getBlockState(rich).is(OceanFarmBlocks.ENRICHED_FARMLAND), "enriched farmland is never trampled");
        // grit on a crop enriches the farmland under it
        h.setBlock(new BlockPos(5, 1, 5), Blocks.FARMLAND);
        h.setBlock(new BlockPos(5, 2, 5), Blocks.CARROTS);
        h.useBlock(new BlockPos(5, 2, 5), p);
        h.assertTrue(h.getBlockState(new BlockPos(5, 1, 5)).is(OceanFarmBlocks.ENRICHED_FARMLAND), "used on a crop, it enriches the farmland under it");
        cleanup(h, p);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_grit_sea", timeoutTicks = 60)
    public void shellGritGrowsTheSea(GameTestHelper h) {
        pool(h, 4, Blocks.SAND);
        ServerLevel level = h.getLevel();
        h.setBlock(new BlockPos(2, 1, 2), Blocks.KELP);
        ServerPlayer p = survivor(h, 4.5, 5, 4.5, new ItemStack(OceanFarmItems.SHELL_GRIT, 16));
        BlockPos kelp = h.absolutePos(new BlockPos(2, 1, 2));
        h.useBlock(new BlockPos(2, 1, 2), p, new BlockHitResult(Vec3.atCenterOf(kelp), Direction.UP, kelp, false));
        int tall = 0;
        for (int y = 1; y <= 4; y++) {
            BlockState s = h.getBlockState(new BlockPos(2, y, 2));
            tall += s.is(Blocks.KELP) || s.is(Blocks.KELP_PLANT) ? 1 : 0;
        }
        h.assertTrue(tall >= 2, "grit grows kelp: " + tall + " tall");
        // on the sea floor: seagrass and coral sprout (in any ocean)
        for (int i = 0; i < 3; i++) {
            BlockPos floor = h.absolutePos(new BlockPos(5, 0, 5));
            h.useBlock(new BlockPos(5, 0, 5), p, new BlockHitResult(Vec3.atCenterOf(floor).add(0, 0.5, 0), Direction.UP, floor, false));
        }
        int grass = 0, coral = 0;
        for (BlockPos q : BlockPos.betweenClosed(h.absolutePos(new BlockPos(1, 1, 1)), h.absolutePos(new BlockPos(7, 3, 7)))) {
            BlockState s = level.getBlockState(q);
            grass += s.is(Blocks.SEAGRASS) || s.is(Blocks.TALL_SEAGRASS) ? 1 : 0;
            coral += s.is(BlockTags.UNDERWATER_BONEMEALS) && !s.is(Blocks.SEAGRASS) ? 1 : 0;
        }
        h.assertTrue(grass > 0, "seagrass sprouts round it: " + grass);
        h.assertTrue(coral > 0, "and coral, even outside warm oceans: " + coral);
        int left = p.getMainHandItem().getCount();
        h.assertTrue(left >= 12 && left <= 14, "one grit a use (none once the spot is grown over): " + left);
        cleanup(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ greenhouse glass

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_greenhouse", timeoutTicks = 200)
    public void greenhouseGlassGrowsAndShelters(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        BlockPos base = farAway(h, 64);
        for (int cx = -1; cx <= 2; cx++) {
            for (int cz = -1; cz <= 1; cz++) {
                level.getChunk((base.getX() >> 4) + cx, (base.getZ() >> 4) + cz);
            }
        }
        // a cold biome (snowy plains) for the frost
        level.getServer().getCommands().performPrefixedCommand(level.getServer().createCommandSourceStack().withSuppressedOutput().withLevel(level),
                String.format("fillbiome %d %d %d %d %d %d minecraft:snowy_plains", base.getX() - 4, base.getY() - 2, base.getZ() - 4, base.getX() + 20,
                        base.getY() + 16, base.getZ() + 4));
        BlockPos open = base.offset(2, 1, 0), housed = base.offset(6, 1, 0), roofed = base.offset(10, 1, 0);
        for (BlockPos c : List.of(open, housed, roofed)) {
            level.setBlock(c.below(2), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
            level.setBlock(c.below(), Blocks.FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, 7), Block.UPDATE_ALL);
            level.setBlock(c, ((CropBlock) Blocks.WHEAT).getStateForAge(3), Block.UPDATE_ALL);
        }
        level.setBlock(housed.above(6), OceanFarmBlocks.GREENHOUSE_GLASS.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(roofed.above(3), OceanFarmBlocks.GREENHOUSE_GLASS.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(roofed.above(4), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);   // no daylight comes through this glass
        h.startSequence().thenExecuteAfter(20, () -> {
            h.assertTrue(Greenhouse.covered(level, housed), "glass 6 blocks over the crop, open sky over the glass: covered");
            h.assertFalse(Greenhouse.covered(level, roofed), "glass under a stone roof lets no daylight in");
            h.assertTrue(Math.abs(Greenhouse.growthFactor(level, housed) - Greenhouse.BOOST) < 1e-4, "under greenhouse glass crops grow 25% faster");
            h.assertTrue(Greenhouse.frosty(level, open), "out in the snowy plains a crop feels the frost");
            h.assertTrue(Math.abs(Greenhouse.growthFactor(level, open) - Greenhouse.FROST) < 1e-4, "frost halves its growth");
            h.assertTrue(Math.abs(Greenhouse.growthFactor(level, housed) - Greenhouse.BOOST) < 1e-4, "the greenhouse keeps the frost off");
            float vanilla = CropBlockAccessor.ww$growthSpeed(Blocks.WHEAT, level, housed);
            float frost = CropBlockAccessor.ww$growthSpeed(Blocks.WHEAT, level, open);
            h.assertTrue(Math.abs(vanilla / frost - Greenhouse.BOOST / Greenhouse.FROST) < 1e-3, "vanilla's growth speed carries the factors");
            // a snowstorm: the exposed crop freezes back now and then, the sheltered one never
            RandomSource r = RandomSource.create(5);
            boolean froze = false, housedFroze = false;
            for (int i = 0; i < 80; i++) {
                froze |= Greenhouse.freezeInStorm(level.getBlockState(open), level, open, r);
                housedFroze |= Greenhouse.freezeInStorm(level.getBlockState(housed), level, housed, r);
            }
            h.assertTrue(froze && ((CropBlock) Blocks.WHEAT).getAge(level.getBlockState(open)) < 3, "the storm froze the exposed wheat back");
            h.assertFalse(housedFroze, "never under greenhouse glass");
            h.assertTrue(((CropBlock) Blocks.WHEAT).getAge(level.getBlockState(housed)) == 3, "the sheltered wheat kept its growth");
        }).thenSucceed();
    }

    // ------------------------------------------------------------------------------------------ sea glass, worldgen, loot

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_glass", timeoutTicks = 60)
    public void seaGlassAndTheWorldgen(GameTestHelper h) {
        floor(h, Blocks.SAND);
        ServerLevel level = h.getLevel();
        BlockPos at = new BlockPos(4, 1, 4);
        h.setBlock(at, OceanFarmBlocks.SEA_GLASS.get("aqua").defaultBlockState().setValue(SeaGlassBlock.PEBBLES, 3));
        int n = 0;
        for (ItemStack s : Block.getDrops(h.getBlockState(at), level, h.absolutePos(at), null)) {
            n += s.is(OceanFarmBlocks.SEA_GLASS.get("aqua").asItem()) ? s.getCount() : 0;
        }
        h.assertTrue(n == 3, "a pile of three drops three pebbles: " + n);
        // beach sea glass lies on sand
        RandomSource r = RandomSource.create(3);
        BlockPos spot = h.absolutePos(new BlockPos(2, 1, 2));
        h.assertTrue(OceanFarmWorldgen.seaGlassAt(level, spot, r), "sea glass washes up on the sand");
        h.assertTrue(level.getBlockState(spot).getBlock() instanceof SeaGlassBlock, "a pebble lies there");
        h.assertFalse(OceanFarmWorldgen.seaGlassAt(level, h.absolutePos(new BlockPos(2, 3, 2)), r), "not in the air");
        // an oyster patch on a sand floor under water
        pool(h, 3, Blocks.SAND);
        int laid = OceanFarmWorldgen.layOysters(level, h.absolutePos(new BlockPos(4, 1, 4)), RandomSource.create(9));
        h.assertTrue(laid >= 3, "a patch of oysters on the sand: " + laid);
        int glowing = 0;
        for (BlockPos q : BlockPos.betweenClosed(h.absolutePos(new BlockPos(1, 1, 1)), h.absolutePos(new BlockPos(7, 2, 7)))) {
            BlockState st = level.getBlockState(q);
            glowing += st.is(OceanFarmBlocks.OYSTER_CLUSTER) && st.getLightEmission() >= 6 ? 1 : 0;
        }
        h.assertTrue(glowing == laid, "every spot of them glows in the water: " + glowing);
        h.assertTrue(OceanFarmWorldgen.oysterPatch(level, h.absolutePos(new BlockPos(4, 1, 4)).atY(10), r) == 0, "only in the shallows");
        h.succeed();
    }

    private static Map<Item, Integer> roll(GameTestHelper h, String table, int n) {
        ServerLevel level = h.getLevel();
        LootTable t = level.getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.parse(table)));
        h.assertTrue(t != LootTable.EMPTY, "the loot table " + table + " exists");
        Map<Item, Integer> got = new HashMap<>();
        for (int i = 0; i < n; i++) {
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, h.absoluteVec(Vec3.ZERO))
                    .create(table.contains("archaeology") ? LootContextParamSets.ARCHAEOLOGY : LootContextParamSets.CHEST);
            for (ItemStack st : t.getRandomItems(params, (long) i * 7919 + 13)) {
                got.merge(st.getItem(), st.getCount(), Integer::sum);
            }
        }
        return got;
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "oceanfarm_loot", timeoutTicks = 60)
    public void pearlsAndSeaGlassInTheTreasure(GameTestHelper h) {
        Item pearl = OceanFarmItems.PEARL;
        for (String t : List.of("minecraft:chests/buried_treasure", "minecraft:chests/shipwreck_treasure", "winterworks:chests/sunken_treasure",
                "winterworks:chests/deep_shipwreck_treasure")) {
            h.assertTrue(roll(h, t, 60).getOrDefault(pearl, 0) > 0, "pearls in " + t);
        }
        Map<Item, Integer> supply = roll(h, "minecraft:chests/shipwreck_supply", 80);
        h.assertTrue(OceanFarmBlocks.SEA_GLASS.values().stream().anyMatch(b -> supply.getOrDefault(b.asItem(), 0) > 0), "sea glass in shipwreck supplies");
        Map<Item, Integer> beach = roll(h, "winterworks:archaeology/beach_sand", 60);
        h.assertTrue(OceanFarmBlocks.SEA_GLASS.values().stream().anyMatch(b -> beach.getOrDefault(b.asItem(), 0) > 0), "sea glass in beach sand");
        Map<Item, Integer> ruin = roll(h, "minecraft:archaeology/ocean_ruin_warm", 200);
        h.assertTrue(OceanFarmBlocks.SEA_GLASS.values().stream().anyMatch(b -> ruin.getOrDefault(b.asItem(), 0) > 0), "and in warm ocean ruins' sand");
        for (int i = 0; i < 30; i++) {   // archaeology still gives one find a brush
            ServerLevel level = h.getLevel();
            LootTable t = level.getServer().reloadableRegistries().getLootTable(
                    ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.parse("minecraft:archaeology/ocean_ruin_warm")));
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, h.absoluteVec(Vec3.ZERO))
                    .create(LootContextParamSets.ARCHAEOLOGY);
            h.assertTrue(t.getRandomItems(params, i).size() == 1, "one find a brush");
        }
        h.succeed();
    }
}
