package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.boss.AncientIceBlock;
import dev.lowpix.winterworks.boss.DenChest;
import dev.lowpix.winterworks.boss.FallingIcicleEntity;
import dev.lowpix.winterworks.boss.FrostMaulerEntity;
import dev.lowpix.winterworks.boss.FrozenTomb;
import dev.lowpix.winterworks.boss.IcicleBlock;
import dev.lowpix.winterworks.boss.IcicleFalls;
import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the Cold Zone round 2 (ROUND_2.md 5): the much bigger den and its trapped chest, Ancient Ice shaking
 * icicles loose, the Frost Crystal and the tamed Frost Mauler. ./gradlew runGametest
 */
public class DenTests implements FabricGameTest {
    private static final String ARENA = "winterworks:boss_arena";

    private static ServerPlayer survivalPlayer(GameTestHelper h, Vec3 at) {
        @SuppressWarnings("removal")
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(GameType.SURVIVAL);
        Vec3 abs = h.absoluteVec(at);
        p.moveTo(abs.x, abs.y, abs.z, 0f, 0f);
        return p;
    }

    /** A stone room: floor at y = 0, roof at y = `roof`, `size` x `size`. */
    private static void room(GameTestHelper h, int size, int roof) {
        for (int x = 0; x < size; x++) {
            for (int z = 0; z < size; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
                h.setBlock(new BlockPos(x, roof, z), Blocks.PACKED_ICE);
            }
        }
    }

    private static FrostMaulerEntity mauler(GameTestHelper h, Vec3 at) {
        FrostMaulerEntity m = h.spawn(WWEntities.FROST_MAULER, at);
        m.holdSpecialAttacks(100000);
        return m;
    }

    private static int count(GameTestHelper h, net.minecraft.world.level.block.Block b, BlockPos lo, BlockPos hi) {
        int n = 0;
        for (BlockPos p : BlockPos.betweenClosed(h.absolutePos(lo), h.absolutePos(hi))) {
            if (h.getLevel().getBlockState(p).is(b)) {
                n++;
            }
        }
        return n;
    }

    // ------------------------------------------------------------------------------------------- the den

    /**
     * The den: at least three times the old single chamber's floor (that was a dome of radius 10-11, about 330 blocks
     * of floor), with the Mauler frozen in its tomb ice, the den chest, pillars of old stone, a frozen waterfall, bones
     * and icicles.
     */
    @GameTest(template = BossTests.DEN_ARENA, timeoutTicks = 100, batch = "den_build")
    public void denIsThreeTimesBiggerAndHasItsRooms(GameTestHelper h) {
        BlockPos centre = BossTests.buildTomb(h, 7);
        ServerLevel level = h.getLevel();
        int floor = 0;   // floor cells: walkable (a solid block under an open cell with headroom)
        for (int x = 1; x < 47; x++) {
            for (int z = 1; z < 47; z++) {
                BlockPos p = h.absolutePos(new BlockPos(x, centre.getY(), z));
                if (!level.getBlockState(p).isCollisionShapeFullBlock(level, p) && level.getBlockState(p.above()).isAir()
                        && level.getBlockState(p.below()).isCollisionShapeFullBlock(level, p.below())) {
                    floor++;
                }
            }
        }
        // the old tomb was one dome of radius 10-11 (a floor of ~350 cells); the den's is over three times that
        int area = FrozenTomb.floorArea(net.minecraft.util.RandomSource.create(7));
        h.assertTrue(area >= 3 * Math.PI * 10.5 * 10.5, "the den's floor should be over three times the old chamber's, " + area);
        h.assertTrue(floor >= 800, "and most of it open to walk on (spikes, pillars and the tomb ice take the rest): " + floor);
        List<FrostMaulerEntity> ms = BossTests.maulers(h);
        h.assertTrue(ms.size() == 1 && ms.get(0).isDormant(), "one dormant Mauler in the den, found " + ms.size());
        BlockPos lo = new BlockPos(1, 1, 1), hi = new BlockPos(46, 21, 46);
        int chests = 0;
        for (BlockPos p : BlockPos.betweenClosed(h.absolutePos(lo), h.absolutePos(hi))) {
            if (level.getBlockEntity(p) instanceof ChestBlockEntity c) {
                chests++;
                h.assertTrue(DenChest.LOOT.equals(c.getLootTable()), "the den chest rolls the den's loot");
                h.assertTrue(level.getBlockState(p.above()).isAir(), "the chest can be opened");
                h.assertTrue(p.distSqr(ms.get(0).blockPosition()) > 6 * 6, "the chest stands away from the tomb ice");
            }
        }
        h.assertTrue(chests == 1, "one den chest, found " + chests);
        int stone = count(h, Blocks.STONE_BRICKS, lo, hi) + count(h, Blocks.CRACKED_STONE_BRICKS, lo, hi)
                + count(h, Blocks.CHISELED_STONE_BRICKS, lo, hi);
        h.assertTrue(stone >= 30, "pillars of old stone, standing and fallen: " + stone);
        h.assertTrue(count(h, Blocks.ICE, lo, hi) >= 15, "a frozen waterfall and its pool: " + count(h, Blocks.ICE, lo, hi));
        h.assertTrue(count(h, Blocks.BONE_BLOCK, lo, hi) >= 6, "bones: " + count(h, Blocks.BONE_BLOCK, lo, hi));
        h.assertTrue(count(h, WWBlocks.ICICLE, lo, hi) >= 40, "icicles: " + count(h, WWBlocks.ICICLE, lo, hi));
        h.assertTrue(count(h, WWBlocks.ANCIENT_ICE, lo, hi) >= 60, "the tomb ice");
        ms.get(0).discard();
        h.succeed();
    }

    /** The den chest's loot: bones and cold things, and a Frost Crystal in roughly one chest in four. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20, batch = "den")
    public void denChestSometimesHoldsAFrostCrystal(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        LootTable table = level.getServer().reloadableRegistries().getLootTable(DenChest.LOOT);
        int crystals = 0, bones = 0;
        net.minecraft.util.RandomSource seeds = net.minecraft.util.RandomSource.create(42);
        for (int i = 0; i < 400; i++) {
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, h.absoluteVec(Vec3.ZERO))
                    .create(LootContextParamSets.CHEST);
            boolean crystal = false;
            for (ItemStack s : table.getRandomItems(params, seeds.nextLong())) {
                crystal |= s.is(WWItems.FROST_CRYSTAL);
                bones += s.is(Items.BONE) ? 1 : 0;
            }
            crystals += crystal ? 1 : 0;
        }
        h.assertTrue(crystals > 50 && crystals < 160, "a Frost Crystal in about a quarter of den chests, got " + crystals + "/400");
        h.assertTrue(bones > 0, "bones in the hoard");
        h.succeed();
    }

    /**
     * Opening the den chest springs its trap: the ceiling cracks for 2 s (no icicle yet), then icicles drop around the
     * player, each telegraphed first, the first one right on them. It springs only once.
     */
    @GameTest(template = ARENA, timeoutTicks = 200, batch = "den_trap")
    public void openingTheDenChestBringsTheCeilingDown(GameTestHelper h) {
        room(h, 13, 8);
        BlockPos chest = new BlockPos(6, 1, 6);
        h.setBlock(chest, Blocks.CHEST.defaultBlockState());
        ServerLevel level = h.getLevel();
        if (level.getBlockEntity(h.absolutePos(chest)) instanceof ChestBlockEntity c) {
            c.setLootTable(DenChest.LOOT, 5L);
        }
        ServerPlayer p = survivalPlayer(h, new Vec3(6.5, 1, 8.5));
        BlockPos abs = h.absolutePos(chest);
        p.gameMode.useItemOn(p, level, ItemStack.EMPTY, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(abs), Direction.UP, abs, false));
        h.assertTrue(DenChest.springing(level, abs), "opening the den chest should spring its trap");
        h.assertFalse(DenChest.isDenChest(level, abs), "its loot was rolled: it can't spring again");
        long start = h.getTick();
        long[] firstIcicle = {-1};
        double[] nearest = {99};
        h.onEachTick(() -> {
            for (FallingIcicleEntity e : h.getEntities(WWEntities.FALLING_ICICLE)) {
                if (firstIcicle[0] < 0) {
                    firstIcicle[0] = h.getTick() - start;
                }
                nearest[0] = Math.min(nearest[0], Math.hypot(e.getX() - p.getX(), e.getZ() - p.getZ()));
            }
        });
        h.runAfterDelay(DenChest.CRACK_TICKS + 2, () -> {
            h.assertFalse(DenChest.springing(level, abs), "the cracking is over");
            h.assertTrue(IcicleFalls.count(level) >= 3, "icicles are on their way: " + IcicleFalls.count(level));
            p.gameMode.useItemOn(p, level, ItemStack.EMPTY, InteractionHand.MAIN_HAND,
                    new BlockHitResult(Vec3.atCenterOf(abs), Direction.UP, abs, false));
            h.assertFalse(DenChest.springing(level, abs), "an opened den chest is just a chest");
        });
        h.succeedWhen(() -> {
            h.assertTrue(firstIcicle[0] >= DenChest.CRACK_TICKS + 8, "no icicle while the ice cracks, nor before the drip warning; the first"
                    + " fell at " + firstIcicle[0]);
            h.assertTrue(nearest[0] < 0.75, "one falls right on the player, " + nearest[0]);
            h.assertTrue(IcicleFalls.count(level) == 0, "every icicle has come down");
        });
    }

    // ------------------------------------------------------------------------------------------- ancient ice

    /** Breaking ancient ice under a roof shakes icicles loose: a moment of dripping first, then they fall. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100, batch = "den_ice")
    public void breakingAncientIceShakesIciclesLoose(GameTestHelper h) {
        room(h, 8, 7);
        h.setBlock(new BlockPos(2, 6, 2), WWBlocks.ICICLE.defaultBlockState().setValue(IcicleBlock.TIP, true));
        BlockPos ice = new BlockPos(3, 1, 3);
        h.setBlock(ice, WWBlocks.ANCIENT_ICE);
        ServerPlayer p = survivalPlayer(h, new Vec3(3.5, 1, 6.5));
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.NETHERITE_AXE));
        ServerLevel level = h.getLevel();
        int before = IcicleFalls.count(level);
        p.gameMode.destroyBlock(h.absolutePos(ice));
        h.assertBlockNotPresent(WWBlocks.ANCIENT_ICE, ice);
        int coming = IcicleFalls.count(level) - before;
        h.assertTrue(coming >= AncientIceBlock.LOOSE_MIN && coming <= AncientIceBlock.LOOSE_MAX,
                "breaking it should shake 2-4 icicles loose, " + coming);
        h.runAfterDelay(4, () -> h.assertEntityNotPresent(WWEntities.FALLING_ICICLE));   // the warning first
        boolean[] fell = {false};
        h.onEachTick(() -> fell[0] |= !h.getEntities(WWEntities.FALLING_ICICLE).isEmpty());
        h.succeedWhen(() -> {
            h.assertTrue(fell[0], "icicles should come down from the roof");
            h.assertTrue(IcicleFalls.count(level) == before, "and all of them land");
        });
    }

    /** In the open, with no roof over it, nothing falls. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20, batch = "den_ice_open", skyAccess = true)
    public void ancientIceInTheOpenShakesNothingLoose(GameTestHelper h) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        BlockPos ice = new BlockPos(3, 1, 3);
        h.setBlock(ice, WWBlocks.ANCIENT_ICE);
        h.assertTrue(AncientIceBlock.shakeLoose(h.getLevel(), h.absolutePos(ice)) == 0, "no roof, no icicles");
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------- taming

    /** A Frost Crystal does nothing to a healthy Mauler; below 25% health it tames it (and is used up). */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "den_tame")
    public void frostCrystalTamesOnlyAWornDownMauler(GameTestHelper h) {
        FrostMaulerEntity m = mauler(h, new Vec3(2.5, 1, 2.5));
        ServerPlayer p = survivalPlayer(h, new Vec3(6.5, 1, 6.5));
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(WWItems.FROST_CRYSTAL, 2));
        m.interact(p, InteractionHand.MAIN_HAND);
        h.assertFalse(m.isTamed(), "a healthy Mauler shrugs the crystal off");
        h.assertTrue(p.getMainHandItem().getCount() == 2, "and the crystal is kept");
        m.setHealth(m.getMaxHealth() * 0.2f);
        m.setTarget(p);
        m.interact(p, InteractionHand.MAIN_HAND);
        h.assertTrue(m.isTamed() && p.getUUID().equals(m.ownerId()), "below a quarter of its health it is tamed");
        h.assertTrue(p.getMainHandItem().getCount() == 1, "the crystal is used up");
        h.assertTrue(m.getTarget() == null && !m.canAttack(p), "it never attacks its owner");
        m.setTarget(p);
        h.assertTrue(m.getTarget() == null, "not even when told to");
        m.discard();
        h.succeed();
    }

    /** A stunned (recharging) Mauler can be tamed at full health. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "den_tame")
    public void frostCrystalTamesAStunnedMauler(GameTestHelper h) {
        FrostMaulerEntity m = mauler(h, new Vec3(2.5, 1, 2.5));
        ServerPlayer p = survivalPlayer(h, new Vec3(6.5, 1, 6.5));
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(WWItems.FROST_CRYSTAL));
        h.runAfterDelay(2, () -> {
            m.exhaust();
            h.assertTrue(m.isStunned() && m.getHealth() == m.getMaxHealth(), "stunned at full health");
            m.interact(p, InteractionHand.MAIN_HAND);
            h.assertTrue(m.isTamed(), "a stunned Mauler can be tamed");
            h.assertFalse(m.isStunned(), "and it calms at once");
            m.discard();
            h.succeed();
        });
    }

    /** Tamed: it follows its owner, sits when they sneak-use it (and stays), and regenerates; both survive a save. */
    @GameTest(template = ARENA, timeoutTicks = 400, batch = "den_tame_follow")
    public void tamedMaulerFollowsSitsAndHeals(GameTestHelper h) {
        for (int x = 0; x < 32; x++) {
            for (int z = 0; z < 32; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        FrostMaulerEntity m = mauler(h, new Vec3(4.5, 1, 4.5));
        ServerPlayer p = survivalPlayer(h, new Vec3(24.5, 1, 24.5));
        m.tame(p);
        m.setHealth(100f);
        float hp = m.getHealth();
        h.runAfterDelay(160, () -> {
            h.assertTrue(m.distanceTo(p) < 9, "it should come to its owner, " + m.distanceTo(p) + " blocks away");
            h.assertTrue(m.getHealth() > hp + 4, "and heal slowly while it does: " + m.getHealth());
            p.setShiftKeyDown(true);
            p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            m.interact(p, InteractionHand.MAIN_HAND);
            p.setShiftKeyDown(false);
            h.assertTrue(m.isSitting(), "sneak-use: it sits");
            CompoundTag tag = m.saveWithoutId(new CompoundTag());
            FrostMaulerEntity copy = WWEntities.FROST_MAULER.create(h.getLevel());
            copy.load(tag);
            h.assertTrue(copy.isTamed() && copy.isSitting() && p.getUUID().equals(copy.ownerId()), "owner and sitting are saved");
            Vec3 abs = h.absoluteVec(new Vec3(4.5, 1, 26.5));
            p.moveTo(abs.x, abs.y, abs.z);   // the owner walks off
        });
        Vec3[] sat = {null};
        h.runAfterDelay(165, () -> sat[0] = m.position());
        h.runAfterDelay(260, () -> {
            h.assertTrue(m.position().distanceTo(sat[0]) < 0.5, "sitting, it stays put");
            m.discard();
            h.succeed();
        });
    }

    /** Tamed: it turns on whatever hurts its owner. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100, batch = "den_tame")
    public void tamedMaulerDefendsItsOwner(GameTestHelper h) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        FrostMaulerEntity m = mauler(h, new Vec3(2.5, 1, 2.5));
        ServerPlayer p = survivalPlayer(h, new Vec3(6.5, 1, 2.5));
        m.tame(p);
        Zombie z = h.spawn(EntityType.ZOMBIE, new Vec3(6.5, 1, 6.5));
        z.setNoAi(true);
        p.setLastHurtByMob(z);   // (a mock player can't be hurt: it never ticks off its spawn invulnerability)
        h.succeedWhen(() -> {
            h.assertTrue(m.getTarget() == z || !z.isAlive(), "it should go for the zombie that hurt its owner, target " + m.getTarget());
            m.discard();
            z.discard();
        });
    }

    /**
     * A tamed Mauler's roar and icicle rain hit its owner's enemies, never its owner nor the owner's pets (a mock player
     * can't be hurt anyway, so a tamed wolf stands in for the owner under the icicles).
     */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 120, batch = "den_tame_rain")
    public void tamedRoarAndIcicleRainSpareTheOwner(GameTestHelper h) {
        room(h, 8, 7);
        FrostMaulerEntity m = mauler(h, new Vec3(1.5, 1, 1.5));
        m.setNoAi(true);
        ServerPlayer p = survivalPlayer(h, new Vec3(4.5, 1, 1.5));
        Pig pig = h.spawn(EntityType.PIG, new Vec3(1.5, 1, 5.5));
        pig.setNoAi(true);
        net.minecraft.world.entity.animal.Wolf wolf = h.spawn(EntityType.WOLF, new Vec3(5.5, 1, 5.5));
        wolf.setNoAi(true);
        wolf.tame(p);
        m.tame(p);
        m.setTarget(pig);
        ServerLevel level = h.getLevel();
        m.roarBlast(level);
        h.assertFalse(p.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the roar never slows its owner");
        h.assertTrue(pig.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "but it does its target");
        IcicleFalls.cancel(level, m.getId());
        float hp = p.getHealth(), wolfHp = wolf.getHealth();
        float pigHp = pig.getHealth();
        h.assertTrue(m.isFriend(wolf) && !m.canAttack(wolf), "the owner's pets are friends");
        // icicles right over the owner and its wolf (as if the rain strayed), and one on the pig
        IcicleFalls.schedule(level, p.position(), 20, true, m.getId(), m.ownerId());
        IcicleFalls.schedule(level, wolf.position(), 20, true, m.getId(), m.ownerId());
        IcicleFalls.schedule(level, pig.position(), 20, true, m.getId(), m.ownerId());
        FallingIcicleEntity thrown = m.hurlIcicle(level, pig, null);
        h.assertTrue(thrown != null, "it can still hurl");
        h.succeedWhen(() -> {
            h.assertTrue(m.pendingIcicles() == 0 && h.getEntities(WWEntities.FALLING_ICICLE).isEmpty(), "all the icicles have landed");
            h.assertTrue(p.getHealth() == hp, "its owner is never hit, health " + p.getHealth());
            h.assertTrue(wolf.getHealth() == wolfHp, "nor the owner's wolf, health " + wolf.getHealth());
            h.assertTrue(pig.getHealth() < pigHp || !pig.isAlive(), "its target is");
            m.discard();
            wolf.discard();
        });
    }
}
