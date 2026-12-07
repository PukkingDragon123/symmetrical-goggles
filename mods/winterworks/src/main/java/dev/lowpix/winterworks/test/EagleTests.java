package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.eagle.EagleEggs;
import dev.lowpix.winterworks.eagle.EagleEntity;
import dev.lowpix.winterworks.eagle.EagleNestBlock;
import dev.lowpix.winterworks.eagle.Eagles;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Husk;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the eagles (docs/feathers/EAGLES.md): brushing eggs out whole and smashing them otherwise, hatching only
 * in a nest, the nest recipe and what breaking a nest does, chicks crying from hunger and at strangers, feeding a chick
 * up and taming it, the mother hunting and feeding her chicks, and the Falconer's Glove (perching, fetching, attacking,
 * never the owner or their pets). ./gradlew runGametest
 */
public class EagleTests implements FabricGameTest {
    /** An empty 16x16x16 field (data/winterworks/gametest/structure/eagle_field.snbt, tools/data_eagle.py). */
    private static final String FIELD = "winterworks:eagle_field";
    private static final String BATCH = "winterworks_eagles";
    private static final BlockPos MIDDLE = new BlockPos(8, 1, 8);

    private static void floor(GameTestHelper h) {
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.GRASS_BLOCK);
            }
        }
    }

    private static ServerPlayer player(GameTestHelper h, Vec3 at, boolean survival) {
        @SuppressWarnings("removal")
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        if (survival) {
            p.setGameMode(GameType.SURVIVAL);
        }
        Vec3 a = h.absoluteVec(at);
        p.moveTo(a.x, a.y, a.z, 0f, 0f);
        return p;
    }

    private static EagleEntity adult(GameTestHelper h, Vec3 at) {
        EagleEntity e = h.spawn(Eagles.EAGLE, at);
        e.finalizeSpawn(h.getLevel(), h.getLevel().getCurrentDifficultyAt(e.blockPosition()), MobSpawnType.SPAWN_EGG, null);
        return e;
    }

    /** A nest at `rel` with `eggs` eggs; with a mother sitting on them (returned) if `mother`. */
    private static EagleEntity nest(GameTestHelper h, BlockPos rel, int eggs, boolean mother) {
        h.setBlock(rel, Eagles.EAGLE_NEST.defaultBlockState().setValue(EagleNestBlock.EGGS, eggs));
        if (!mother) {
            return null;
        }
        BlockPos abs = h.absolutePos(rel);
        Vec3 seat = EagleEntity.seat(abs);
        EagleEntity m = adult(h, h.relativeVec(seat));
        m.setNest(abs);
        m.startBrooding(6000);
        return m;
    }

    private static EagleEntity chick(GameTestHelper h, BlockPos nestRel, ServerPlayer raisedBy) {
        BlockPos abs = h.absolutePos(nestRel);
        EagleEntity c = h.spawn(Eagles.EAGLE, h.relativeVec(EagleEntity.seat(abs)));
        c.hatchIn(abs, raisedBy == null ? null : raisedBy.getUUID());
        return c;
    }

    private static int dropped(GameTestHelper h, Item item, BlockPos near) {
        return h.getEntities(EntityType.ITEM, near, 3.0).stream().filter(e -> e.getItem().is(item)).mapToInt(e -> e.getItem().getCount()).sum();
    }

    // --------------------------------------------------------------------------------------- eggs and nests

    @GameTest(template = FIELD, batch = BATCH)
    public void brushTakesEggsWholeAnythingElseBreaksThem(GameTestHelper h) {
        floor(h);
        ServerLevel level = h.getLevel();
        ServerPlayer p = player(h, new Vec3(8.5, 1, 6.5), true);
        ItemStack brush = new ItemStack(Items.BRUSH);
        p.setItemInHand(InteractionHand.MAIN_HAND, brush);
        nest(h, MIDDLE, 2, false);
        BlockPos nestAbs = h.absolutePos(MIDDLE);
        h.assertFalse(EagleEggs.brushStroke(level, nestAbs, p, brush, InteractionHand.MAIN_HAND, EagleEggs.STROKES - 1),
                "an egg takes " + EagleEggs.STROKES + " strokes");
        h.assertTrue(EagleEggs.brushStroke(level, nestAbs, p, brush, InteractionHand.MAIN_HAND, EagleEggs.STROKES), "brushed out");
        h.assertBlockProperty(MIDDLE, EagleNestBlock.EGGS, 1);
        h.assertTrue(p.getInventory().countItem(Eagles.EAGLE_EGG) == 1, "the egg is in the inventory, whole");
        h.assertTrue(brush.getDamageValue() == 1, "the brush wears");
        // eggs on the ground: the brush lifts one out, mining one smashes it (nothing drops)
        BlockPos ground = new BlockPos(4, 1, 4);
        h.setBlock(ground, Eagles.EAGLE_EGG_BLOCK.defaultBlockState().setValue(BlockStateProperties.EGGS, 3));
        h.assertTrue(EagleEggs.brushStroke(level, h.absolutePos(ground), p, brush, InteractionHand.MAIN_HAND, 2 * EagleEggs.STROKES), "brushed");
        h.assertBlockProperty(ground, BlockStateProperties.EGGS, 2);
        h.assertTrue(p.getInventory().countItem(Eagles.EAGLE_EGG) == 2, "two eggs collected");
        p.gameMode.destroyBlock(h.absolutePos(ground));
        h.assertBlockProperty(ground, BlockStateProperties.EGGS, 1);
        h.assertTrue(dropped(h, Eagles.EAGLE_EGG, ground) == 0, "a mined egg smashes: nothing drops");
        h.succeed();
    }

    @GameTest(template = FIELD, batch = BATCH)
    public void eggsHatchOnlyInANest(GameTestHelper h) {
        floor(h);
        ServerLevel level = h.getLevel();
        ServerPlayer p = player(h, new Vec3(8.5, 1, 5.5), false);
        nest(h, MIDDLE, 0, false);
        BlockPos nestAbs = h.absolutePos(MIDDLE);
        for (int i = 0; i < 2; i++) {   // the egg item goes into the nest
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Eagles.EAGLE_EGG));
            Eagles.EAGLE_EGG.useOn(new UseOnContext(p, InteractionHand.MAIN_HAND,
                    new BlockHitResult(Vec3.atCenterOf(nestAbs), Direction.UP, nestAbs, false)));
        }
        h.assertBlockProperty(MIDDLE, EagleNestBlock.EGGS, 2);
        BlockPos ground = new BlockPos(3, 1, 3);
        h.setBlock(ground, Eagles.EAGLE_EGG_BLOCK);
        h.assertFalse(h.getBlockState(ground).isRandomlyTicking(), "eggs on the ground never develop");
        h.assertFalse(EagleNestBlock.develop(level, h.absolutePos(ground), 1_000_000), "eggs on the ground never hatch");
        for (int stage = 0; stage < 2; stage++) {
            h.assertTrue(EagleNestBlock.develop(level, nestAbs, EagleNestBlock.STAGE_TICKS), "a crack stage");
            h.assertBlockProperty(MIDDLE, EagleNestBlock.HATCH, stage + 1);
        }
        h.assertTrue(EagleNestBlock.develop(level, nestAbs, EagleNestBlock.STAGE_TICKS), "hatched");
        h.assertBlockProperty(MIDDLE, EagleNestBlock.EGGS, 0);
        List<EagleEntity> chicks = h.getEntities(Eagles.EAGLE, MIDDLE, 2.0);
        h.assertTrue(chicks.size() == 2, "a chick an egg, got " + chicks.size());
        for (EagleEntity c : chicks) {
            h.assertTrue(c.isBaby() && nestAbs.equals(c.nestPos()), "a chick of this nest");
            h.assertTrue(p.getUUID().equals(c.raisedBy()), "raised by whoever put the eggs in");
        }
        h.assertBlockPresent(Eagles.EAGLE_EGG_BLOCK, ground);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH)
    public void nestRecipeIsThreeFeathersOverThreeSticks(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        ItemStack f = new ItemStack(Eagles.EAGLE_FEATHER), s = new ItemStack(Items.STICK);
        CraftingInput grid = CraftingInput.of(3, 2, List.of(f, f, f, s, s, s));
        var nest = level.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, grid, level);
        h.assertTrue(nest.isPresent() && nest.get().value().assemble(grid, level.registryAccess()).is(Eagles.EAGLE_NEST_ITEM),
                "feathers over sticks make a nest");
        CraftingInput upsideDown = CraftingInput.of(3, 2, List.of(s, s, s, f, f, f));
        h.assertTrue(level.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, upsideDown, level).isEmpty(), "sticks over feathers: nothing");
        h.succeed();
    }

    @GameTest(template = FIELD, batch = BATCH)
    public void breakingTheNestSmashesEggsAndEnragesTheMother(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(8.5, 1, 5.5), true);
        EagleEntity mother = nest(h, MIDDLE, 2, true);
        h.assertTrue(mother.isSittingInNest(), "the mother sits on the eggs");
        p.gameMode.destroyBlock(h.absolutePos(MIDDLE));
        h.assertBlockNotPresent(Eagles.EAGLE_NEST, MIDDLE);
        h.assertTrue(mother.isEnraged() && p.getUUID().equals(mother.foe()), "the mother is enraged at whoever broke it");
        h.assertFalse(mother.isSittingInNest(), "and leaves the nest");
        h.assertTrue(dropped(h, Items.STICK, MIDDLE) >= 2, "sticks drop");
        h.assertTrue(dropped(h, Eagles.EAGLE_FEATHER, MIDDLE) >= 1, "feathers drop");
        h.assertTrue(dropped(h, Eagles.EAGLE_EGG, MIDDLE) == 0, "the eggs smash");
        h.succeed();
    }

    // --------------------------------------------------------------------------------------- chicks

    @GameTest(template = FIELD, batch = BATCH, timeoutTicks = 400)
    public void hungryChicksCry(GameTestHelper h) {
        floor(h);
        nest(h, MIDDLE, 0, false);
        EagleEntity c = chick(h, MIDDLE, null);
        c.setHunger(EagleEntity.HUNGRY_AFTER + 10);
        h.assertTrue(c.isHungry(), "hungry");
        h.succeedWhen(() -> h.assertTrue(c.isCrying(), "a hungry chick cries"));
    }

    @GameTest(template = FIELD, batch = BATCH, timeoutTicks = 100)
    public void chicksCryAtStrangersAndCallTheMother(GameTestHelper h) {
        floor(h);
        EagleEntity mother = nest(h, MIDDLE, 0, true);
        EagleEntity c = chick(h, MIDDLE, null);
        ServerPlayer stranger = player(h, new Vec3(8.5, 1, 4.5), true);
        h.succeedWhen(() -> {
            h.assertTrue(c.isCrying(), "the chick cries at a stranger");
            h.assertTrue(stranger.getUUID().equals(mother.foe()), "and its mother comes for them");
        });
    }

    @GameTest(template = FIELD, batch = BATCH)
    public void chicksGrowOnMealsAndTheirRaiserTamesThem(GameTestHelper h) {
        floor(h);
        nest(h, MIDDLE, 0, false);
        ServerPlayer p = player(h, new Vec3(8.5, 1, 6.5), true), stranger = player(h, new Vec3(6.5, 1, 8.5), true);
        EagleEntity c = chick(h, MIDDLE, null);
        int meals = 0;
        while (c.isBaby() && meals < 10) {
            ItemStack food = new ItemStack(meals % 2 == 0 ? Items.RABBIT : Items.CHICKEN);
            p.setItemInHand(InteractionHand.MAIN_HAND, food);
            h.assertTrue(c.mobInteract(p, InteractionHand.MAIN_HAND).consumesAction(), "a chick takes raw rabbit and chicken");
            h.assertTrue(food.isEmpty(), "the meal is eaten");
            meals++;
        }
        h.assertTrue(!c.isBaby() && meals == 5, "grown after five meals, took " + meals);
        h.assertFalse(c.isTame(), "grown, not yet tame");
        for (int i = 0; i < 10; i++) {   // a stranger's food is refused
            stranger.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.RABBIT));
            c.mobInteract(stranger, InteractionHand.MAIN_HAND);
            h.assertFalse(stranger.getMainHandItem().isEmpty(), "a stranger's meal is refused");
        }
        h.assertFalse(c.isTame(), "a stranger can't tame it");
        for (int i = 0; i < 60 && !c.isTame(); i++) {
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.RABBIT));
            c.mobInteract(p, InteractionHand.MAIN_HAND);
        }
        h.assertTrue(c.isTame() && c.isOwnedBy(p), "the player who raised it tames it by feeding it");
        h.succeed();
    }

    @GameTest(template = FIELD, batch = BATCH, timeoutTicks = 600)
    public void motherHuntsARabbitAndFeedsHerChick(GameTestHelper h) {
        floor(h);
        EagleEntity mother = nest(h, MIDDLE, 0, true);
        EagleEntity c = chick(h, MIDDLE, null);
        c.setHunger(EagleEntity.HUNGRY_AFTER + 10);
        Rabbit rabbit = h.spawnWithNoFreeWill(EntityType.RABBIT, new BlockPos(2, 1, 2));
        mother.startHunt(rabbit);
        h.succeedWhen(() -> {
            h.assertTrue(rabbit.isRemoved(), "the rabbit is taken");
            h.assertFalse(c.isHungry(), "the chick is fed");
            h.assertTrue(mother.carried().isEmpty(), "with what she caught");
        });
    }

    // --------------------------------------------------------------------------------------- the glove

    @GameTest(template = FIELD, batch = BATCH, timeoutTicks = 300)
    public void tameEaglePerchesOnTheGloveAndCirclesWhenPutAway(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(8.5, 1, 8.5), false);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Eagles.FALCONERS_GLOVE));
        EagleEntity e = adult(h, new Vec3(4.5, 1, 4.5));
        e.tame(p);
        h.startSequence()
                .thenWaitUntil(() -> h.assertTrue(e.getVehicle() == p && e.isPerched(), "perched on the glove"))
                .thenExecuteAfter(2, () -> {   // it lands during its own tick; riding, it is put on the pad from the next
                    h.assertTrue(e.perchArm() == HumanoidArm.RIGHT, "on the glove's (main) arm");
                    Vec3 at = EagleEntity.perchPoint(p, HumanoidArm.RIGHT);
                    h.assertTrue(e.position().distanceTo(at) < 0.01, "standing on the pad");
                    p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
                })
                .thenWaitUntil(() -> h.assertTrue(!e.isPassenger() && e.task() == EagleEntity.Task.FOLLOW && e.isFlying(),
                        "glove put away: it takes off and circles over its owner"))
                .thenSucceed();
    }

    @GameTest(template = FIELD, batch = BATCH, timeoutTicks = 400)
    public void whistleFetchesADroppedItem(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(2.5, 1, 2.5), true);
        EagleEntity e = adult(h, new Vec3(4.5, 1, 2.5));
        e.tame(p);
        Vec3 drop = h.absoluteVec(new Vec3(12.5, 1.2, 12.5));
        ItemEntity item = new ItemEntity(h.getLevel(), drop.x, drop.y, drop.z, new ItemStack(Items.EMERALD, 3));
        h.getLevel().addFreshEntity(item);
        EagleEntity.command(p, item);
        h.assertTrue(e.task() == EagleEntity.Task.FETCH, "whistled at an item: fetch it");
        h.succeedWhen(() -> h.assertTrue(p.getInventory().countItem(Items.EMERALD) == 3, "the item is brought back"));
    }

    @GameTest(template = FIELD, batch = "winterworks_eagles_combat", timeoutTicks = 400)
    public void whistleAttacksMobsButNeverTheOwnerOrTheirPets(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(2.5, 1, 2.5), false);
        EagleEntity e = adult(h, new Vec3(3.5, 1, 3.5));
        e.tame(p);
        Wolf wolf = h.spawn(EntityType.WOLF, new BlockPos(4, 1, 2));
        wolf.tame(p);
        Husk husk = h.spawnWithNoFreeWill(EntityType.HUSK, new BlockPos(12, 1, 12));
        h.assertFalse(EagleEntity.mayAttackFor(p, p), "never its owner");
        h.assertFalse(EagleEntity.mayAttackFor(p, wolf), "never its owner's pets");
        h.assertFalse(EagleEntity.mayAttackFor(p, e), "never another of the owner's eagles");
        h.assertTrue(EagleEntity.mayAttackFor(p, husk), "a mob, yes");
        EagleEntity.command(p, wolf);
        h.assertTrue(e.task() != EagleEntity.Task.ATTACK && e.commandTarget() == null, "whistled at a pet: it comes back instead");
        EagleEntity.command(p, husk);
        h.assertTrue(e.task() == EagleEntity.Task.ATTACK, "whistled at a mob: attack");
        h.succeedWhen(() -> {
            h.assertTrue(husk.getLastHurtByMob() == e, "the eagle dives on the mob");
            h.assertTrue(wolf.getHealth() == wolf.getMaxHealth() && p.getHealth() == p.getMaxHealth(), "the owner and pet unhurt");
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH)
    public void eaglesLiveInMountainsHillsTaigaAndSavanna(GameTestHelper h) {
        var biomes = h.getLevel().registryAccess().registryOrThrow(Registries.BIOME);
        for (var b : List.of(Biomes.JAGGED_PEAKS, Biomes.WINDSWEPT_HILLS, Biomes.TAIGA, Biomes.SAVANNA, Biomes.SNOWY_TAIGA)) {
            h.assertTrue(biomes.getHolderOrThrow(b).is(Eagles.HABITAT), "eagles live in " + b.location());
        }
        h.assertTrue(biomes.getHolderOrThrow(Biomes.WINDSWEPT_GRAVELLY_HILLS).is(Eagles.CLIFFS), "cliff nests in windswept hills");
        h.assertFalse(biomes.getHolderOrThrow(Biomes.PLAINS).is(Eagles.HABITAT), "not on the plains");
        h.succeed();
    }
}
