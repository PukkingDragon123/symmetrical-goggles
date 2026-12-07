package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.parrot.ParrotBreed;
import dev.lowpix.winterworks.parrot.ParrotData;
import dev.lowpix.winterworks.parrot.ParrotItems;
import dev.lowpix.winterworks.parrot.ParrotLogic;
import dev.lowpix.winterworks.parrot.ParrotPost;
import dev.lowpix.winterworks.parrot.ParrotStats;
import dev.lowpix.winterworks.parrot.WWParrot;
import java.util.List;
import java.util.UUID;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Spider;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.BundleContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.NoteBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the parrots (docs/feathers/PARROTS.md): feathers, rare breeds and their inheritance, golden breeding,
 * the three-note memory, the alarm, and the delivery state machine (learn, send, deliver, return, wait, time out).
 * ./gradlew runGametest. Tests that play note blocks or fly deliveries each get a batch of their own, so no other
 * test's parrot hears them; every test removes its mobs and mock players at the end.
 */
public class ParrotTests implements FabricGameTest {
    private static final String BATCH = "winterworks_parrots";
    /** An empty 24x12x24 field (data/winterworks/gametest/structure/parrot_field.snbt, tools/data_parrots.py). */
    private static final String FIELD = "winterworks:parrot_field";

    // ------------------------------------------------------------------------------------------ helpers

    private static void floor(GameTestHelper h, int size) {
        for (int x = 0; x < size; x++) {
            for (int z = 0; z < size; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.GRASS_BLOCK);
            }
        }
    }

    private static Parrot parrot(GameTestHelper h, double x, double z, ParrotBreed breed, ServerPlayer owner) {
        Parrot p = h.spawn(EntityType.PARROT, new Vec3(x, 1, z));
        p.setVariant(breed.base);
        WWParrot.of(p).ww$setBreed(breed);
        if (owner != null) {
            p.tame(owner);
        }
        return p;
    }

    private static ServerPlayer player(GameTestHelper h, double x, double z) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();   // creative: what it hands over is not used up
        p.moveTo(h.absoluteVec(new Vec3(x, 1, z)));
        return p;
    }

    private static ItemStack bundle() {
        ItemStack b = new ItemStack(Items.BUNDLE);
        b.set(DataComponents.BUNDLE_CONTENTS, new BundleContents(List.of(new ItemStack(Items.DIAMOND, 3))));
        return b;
    }

    /** A note block on planks (bass), returning its state (the instrument and pitch a parrot learns). */
    private static BlockState noteBlock(GameTestHelper h, BlockPos pos, int note) {
        h.setBlock(pos.below(), Blocks.OAK_PLANKS);
        h.setBlock(pos, Blocks.NOTE_BLOCK.defaultBlockState().setValue(NoteBlock.INSTRUMENT, NoteBlockInstrument.BASS).setValue(NoteBlock.NOTE, note));
        return h.getBlockState(pos);
    }

    /** `player` plays the note block (a left click, as in game; NoteBlockMixin tells the parrots). */
    private static void play(GameTestHelper h, BlockPos pos, ServerPlayer player) {
        BlockPos abs = h.absolutePos(pos);
        h.getLevel().getBlockState(abs).attack(h.getLevel(), abs, player);
    }

    private static void cleanup(GameTestHelper h, ServerPlayer... players) {
        for (ServerPlayer p : players) {
            h.getLevel().getServer().getPlayerList().remove(p);
        }
        for (Entity e : h.getLevel().getEntities((Entity) null, h.getBounds().inflate(40), e -> !(e instanceof ServerPlayer))) {
            e.discard();
        }
    }

    private static List<ItemEntity> items(GameTestHelper h, AABB box, net.minecraft.world.item.Item item) {
        return h.getLevel().getEntitiesOfClass(ItemEntity.class, box, it -> it.isAlive() && it.getItem().is(item));
    }

    // ------------------------------------------------------------------------------------------ feathers

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void feathersDropInTheParrotsColour(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        LootTable table = level.getServer().reloadableRegistries().getLootTable(EntityType.PARROT.getDefaultLootTable());
        for (ParrotBreed breed : new ParrotBreed[]{ParrotBreed.HYACINTH, ParrotBreed.GREEN, ParrotBreed.GOLDEN}) {
            Parrot p = parrot(h, 2.5, 2.5, breed, null);
            p.setNoAi(true);
            int feathers = 0, max = 0;
            for (int roll = 0; roll < 60; roll++) {
                LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.THIS_ENTITY, p)
                        .withParameter(LootContextParams.ORIGIN, p.position())
                        .withParameter(LootContextParams.DAMAGE_SOURCE, level.damageSources().generic()).create(LootContextParamSets.ENTITY);
                int n = 0;
                for (ItemStack s : table.getRandomItems(params)) {
                    if (breed == ParrotBreed.GOLDEN) {
                        h.assertFalse(s.is(ParrotItems.PARROT_FEATHER), "a golden parrot drops golden feathers, not coloured ones");
                        n += s.is(ParrotItems.GOLDEN_FEATHER) ? s.getCount() : 0;
                    } else if (s.is(ParrotItems.PARROT_FEATHER)) {
                        var dyed = s.get(DataComponents.DYED_COLOR);
                        h.assertTrue(dyed != null && dyed.rgb() == breed.feather,
                                "a " + breed.id + " parrot's feathers should be its colour, got " + dyed);
                        n += s.getCount();
                    }
                }
                h.assertTrue(n <= 2, "0-2 feathers without looting, got " + n);
                feathers += n;
                max = Math.max(max, n);
            }
            h.assertTrue(feathers > 20 && max == 2, "60 kills should drop plenty of feathers (" + feathers + ", max " + max + ")");
            // it sheds one now and then, like a chicken lays an egg
            ParrotLogic.shed(p);
            List<ItemEntity> shed = items(h, p.getBoundingBox().inflate(2), breed == ParrotBreed.GOLDEN ? ParrotItems.GOLDEN_FEATHER
                    : ParrotItems.PARROT_FEATHER);
            h.assertTrue(shed.size() == 1, "shedding should drop one feather");
            if (breed != ParrotBreed.GOLDEN) {
                h.assertTrue(shed.get(0).getItem().get(DataComponents.DYED_COLOR).rgb() == breed.feather, "a shed feather is the parrot's colour");
            }
            shed.get(0).discard();
            p.discard();
        }
        cleanup(h);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ breeds and breeding

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void rareBreedsAreSavedAndInherited(GameTestHelper h) {
        Parrot p = parrot(h, 2.5, 2.5, ParrotBreed.ALBINO, null);
        p.setNoAi(true);
        ParrotLogic.stats(p);
        h.assertTrue(p.getVariant() == Parrot.Variant.GRAY, "an albino is a gray parrot underneath (vanilla's variant)");
        CompoundTag tag = p.saveWithoutId(new CompoundTag());
        Parrot copy = EntityType.PARROT.create(h.getLevel());
        copy.load(tag);
        h.assertTrue(WWParrot.breed(copy) == ParrotBreed.ALBINO, "the breed should survive a save, got " + WWParrot.breed(copy));
        h.assertTrue(WWParrot.data(copy).stats != null, "its stats should survive a save");

        RandomSource r = RandomSource.create(42);
        int same = 0, rare = 0;
        for (int i = 0; i < 400; i++) {
            ParrotBreed b = ParrotLogic.inheritBreed(ParrotBreed.SCARLET, ParrotBreed.SCARLET, r);
            same += b == ParrotBreed.SCARLET ? 1 : 0;
            ParrotBreed m = ParrotLogic.inheritBreed(ParrotBreed.RED_BLUE, ParrotBreed.BLUE, r);
            h.assertTrue(m != ParrotBreed.GOLDEN, "two normal parrots never have a golden chick");
            h.assertTrue(m == ParrotBreed.RED_BLUE || m == ParrotBreed.BLUE || m.rare, "a chick is like a parent or a rare mutation");
            rare += m.rare ? 1 : 0;
        }
        h.assertTrue(same >= 370, "two scarlets should almost always have a scarlet chick (" + same + "/400)");
        h.assertTrue(rare >= 2 && rare <= 30, "rare mutations should be rare, not absent (" + rare + "/400)");

        // horse-like stats: the chick's are near its parents' average, within bounds
        ParrotStats fast = new ParrotStats(1.1, 2800, 11), slow = new ParrotStats(0.6, 500, 7);
        double sum = 0;
        for (int i = 0; i < 200; i++) {
            ParrotStats c = ParrotStats.inherit(fast, fast, r);
            h.assertTrue(c.speed() >= ParrotStats.SPEED_MIN && c.speed() <= ParrotStats.SPEED_MAX && c.range() >= ParrotStats.RANGE_MIN
                    && c.range() <= ParrotStats.RANGE_MAX && c.health() >= ParrotStats.HEALTH_MIN && c.health() <= ParrotStats.HEALTH_MAX,
                    "stats out of bounds: " + c);
            sum += c.speed() - ParrotStats.inherit(slow, slow, r).speed();
        }
        h.assertTrue(sum / 200 > 0.3, "fast parents should have faster chicks than slow ones (" + sum / 200 + ")");
        cleanup(h);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void tamedParrotsBreedBabies(GameTestHelper h) {
        ServerPlayer owner = player(h, 1.5, 1.5);
        Parrot a = parrot(h, 2.5, 2.5, ParrotBreed.LUTINO, owner), b = parrot(h, 3.5, 2.5, ParrotBreed.LUTINO, owner);
        a.setNoAi(true);
        b.setNoAi(true);
        h.assertFalse(a.canMate(b), "parrots not in love shouldn't mate");
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS));
        a.mobInteract(owner, InteractionHand.MAIN_HAND);
        b.mobInteract(owner, InteractionHand.MAIN_HAND);
        h.assertTrue(a.isInLove() && b.isInLove(), "seeds should put tamed parrots in love");
        h.assertTrue(a.canMate(b), "two tamed parrots in love should mate");
        a.spawnChildFromBreeding(h.getLevel(), b);
        List<Parrot> babies = h.getLevel().getEntitiesOfClass(Parrot.class, h.getBounds().inflate(2), Parrot::isBaby);
        h.assertTrue(babies.size() == 1, "breeding should hatch one baby, found " + babies.size());
        Parrot baby = babies.get(0);
        h.assertTrue(baby.isOwnedBy(owner), "the baby belongs to its parents' owner");
        h.assertTrue(WWParrot.breed(baby) == ParrotBreed.LUTINO || WWParrot.breed(baby).rare, "a lutino pair has a lutino (or mutated) chick");
        h.assertTrue(WWParrot.data(baby).stats != null, "the baby inherits stats");
        h.assertFalse(ParrotLogic.canSitOnShoulder(baby), "babies don't ride shoulders");
        cleanup(h, owner);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void goldenParrotsOnlyEatGoldenCarrots(GameTestHelper h) {
        ServerPlayer player = player(h, 1.5, 1.5);
        Parrot gold = parrot(h, 2.5, 2.5, ParrotBreed.GOLDEN, null), red = parrot(h, 4.5, 2.5, ParrotBreed.RED_BLUE, null);
        gold.setNoAi(true);
        red.setNoAi(true);
        h.assertTrue(gold.getVariant() == Parrot.Variant.YELLOW_BLUE, "a golden parrot is a yellow-blue parrot underneath");
        h.assertFalse(gold.isFood(new ItemStack(Items.WHEAT_SEEDS)), "golden parrots don't breed on seeds");
        h.assertTrue(gold.isFood(new ItemStack(Items.GOLDEN_CARROT)), "golden parrots breed on golden carrots");
        h.assertTrue(red.isFood(new ItemStack(Items.WHEAT_SEEDS)), "other parrots breed on seeds");
        h.assertFalse(red.isFood(new ItemStack(Items.GOLDEN_CARROT)), "other parrots don't breed on golden carrots");
        // a wild golden parrot turns seeds down, and is tamed (now and then) with golden carrots
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS, 64));
        for (int i = 0; i < 20; i++) {
            gold.mobInteract(player, InteractionHand.MAIN_HAND);
        }
        h.assertFalse(gold.isTame(), "seeds should never tame a golden parrot");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GOLDEN_CARROT, 64));
        for (int i = 0; i < 40 && !gold.isTame(); i++) {
            gold.mobInteract(player, InteractionHand.MAIN_HAND);
        }
        h.assertTrue(gold.isOwnedBy(player), "golden carrots should tame a golden parrot");
        // golden x golden: golden; golden x normal: golden one time in ten
        RandomSource r = RandomSource.create(7);
        int golden = 0;
        for (int i = 0; i < 4000; i++) {
            h.assertTrue(ParrotLogic.inheritBreed(ParrotBreed.GOLDEN, ParrotBreed.GOLDEN, r) == ParrotBreed.GOLDEN, "golden x golden is golden");
            ParrotBreed c = ParrotLogic.inheritBreed(ParrotBreed.GOLDEN, ParrotBreed.GREEN, r);
            golden += c == ParrotBreed.GOLDEN ? 1 : 0;
            h.assertTrue(c == ParrotBreed.GOLDEN || c == ParrotBreed.GREEN || c.rare, "golden x green gives golden or green");
        }
        h.assertTrue(golden >= 320 && golden <= 480, "golden x normal should be golden about 10% of the time (" + golden + "/4000)");
        cleanup(h, player);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ memory

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void remembersOnlyThreeNotes(GameTestHelper h) {
        ParrotData d = new ParrotData();
        UUID a = UUID.randomUUID(), b = UUID.randomUUID(), c = UUID.randomUUID(), e = UUID.randomUUID();
        h.assertTrue(d.learn(new ParrotData.Recipient(a, "a", NoteBlockInstrument.HARP, 1)) == null, "nothing to forget yet");
        d.learn(new ParrotData.Recipient(b, "b", NoteBlockInstrument.HARP, 2));
        d.learn(new ParrotData.Recipient(c, "c", NoteBlockInstrument.BELL, 2));
        ParrotData.Recipient forgotten = d.learn(new ParrotData.Recipient(e, "e", NoteBlockInstrument.FLUTE, 9));
        h.assertTrue(d.memory.size() == ParrotData.MEMORY, "it remembers three notes, not " + d.memory.size());
        h.assertTrue(forgotten != null && forgotten.player().equals(a), "the fourth note pushes out the oldest");
        h.assertTrue(d.recipientFor(NoteBlockInstrument.HARP, 1) == null, "the forgotten note no longer calls anyone");
        h.assertTrue(d.recipientFor(NoteBlockInstrument.BELL, 2).player().equals(c), "the same pitch on another instrument is another note");
        // a player has one note: relearning replaces it
        d.learn(new ParrotData.Recipient(b, "b", NoteBlockInstrument.HARP, 20));
        h.assertTrue(d.memory.size() == 3 && d.recipientFor(NoteBlockInstrument.HARP, 2) == null
                && d.recipientFor(NoteBlockInstrument.HARP, 20).player().equals(b), "relearning a player replaces their note");
        // a note calls one player: someone else's note takes it over
        d.learn(new ParrotData.Recipient(a, "a", NoteBlockInstrument.FLUTE, 9));
        h.assertTrue(d.recipientFor(NoteBlockInstrument.FLUTE, 9).player().equals(a) && d.recipient(e) == null, "a note calls one player");
        // the memory is saved
        ParrotData loaded = new ParrotData();
        loaded.load(d.save());
        h.assertTrue(loaded.memory.equals(d.memory), "the memory should survive a save");
        h.succeed();
    }

    /** The owner introduces a friend: fed beside them, the parrot trusts them; the friend's note is learned and sung back. */
    @GameTest(template = FIELD, batch = BATCH + "_learn", timeoutTicks = 300)
    public void learnsANoteFromATrustedPlayer(GameTestHelper h) {
        floor(h, 24);
        BlockPos block = new BlockPos(6, 1, 6);
        BlockState note = noteBlock(h, block, 7);
        ServerPlayer owner = player(h, 4.5, 4.5), friend = player(h, 5.5, 4.5), stranger = player(h, 14.5, 14.5);
        Parrot p = parrot(h, 6.5, 8.5, ParrotBreed.GREEN, owner);
        p.setOrderedToSit(true);
        ParrotData d = WWParrot.data(p);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS));
        ParrotLogic.interact(p, owner, InteractionHand.MAIN_HAND);
        h.assertTrue(d.trusts(friend.getUUID()), "a player beside the owner while it is fed should be trusted");
        h.assertFalse(d.trusts(stranger.getUUID()), "only players beside the owner");
        h.startSequence()
                .thenExecute(() -> play(h, block, friend))
                .thenExecute(() -> {
                    ParrotData.Recipient r = d.recipient(friend.getUUID());
                    h.assertTrue(r != null && r.instrument() == note.getValue(NoteBlock.INSTRUMENT) && r.note() == 7,
                            "it should remember the friend's note (instrument and pitch), got " + r);
                    h.assertTrue(d.songTicks >= 0, "it should sing the note back");
                })
                .thenWaitUntil(() -> h.assertTrue(d.songTicks < 0, "the song should end"))
                .thenExecute(() -> {
                    owner.moveTo(h.absoluteVec(new Vec3(4.5, 1, 4.5)).add(60, 0, 0));   // the owner walks off
                    play(h, block, stranger);
                    h.assertTrue(d.recipient(stranger.getUUID()) == null, "a stranger can't teach it a note without its owner there");
                    h.assertTrue(d.memory.size() == 1, "it knows one note");
                    // the owner's own note doesn't teach it anything (it's who it comes home to)
                    owner.moveTo(h.absoluteVec(new Vec3(4.5, 1, 4.5)));
                    play(h, block, owner);
                    h.assertTrue(d.recipient(owner.getUUID()) == null, "the owner isn't a recipient");
                })
                .thenExecute(() -> cleanup(h, owner, friend, stranger))
                .thenSucceed();
    }

    // ------------------------------------------------------------------------------------------ the alarm

    @GameTest(template = FIELD, batch = BATCH + "_alarm", timeoutTicks = 200)
    public void screamsAtStrangersAndMonsters(GameTestHelper h) {
        floor(h, 24);
        ServerPlayer owner = player(h, 3.5, 3.5), stranger = player(h, 9.5, 3.5);
        Parrot p = parrot(h, 4.5, 3.5, ParrotBreed.BLUE, owner);
        p.setOrderedToSit(true);
        ParrotData d = WWParrot.data(p);
        ServerLevel level = h.getLevel();
        h.assertTrue(ParrotLogic.findIntruder(p, d, level) == stranger, "a player its owner doesn't trust is an intruder");
        d.trust(stranger.getUUID());
        h.assertTrue(ParrotLogic.findIntruder(p, d, level) == null, "a trusted player is not");
        Spider spider = h.spawn(EntityType.SPIDER, new Vec3(12.5, 1, 3.5));
        spider.setNoAi(true);
        LivingEntity found = ParrotLogic.findIntruder(p, d, level);
        h.assertTrue(found == spider, "a monster in range is an intruder, got " + found);
        Parrot wild = parrot(h, 15.5, 3.5, ParrotBreed.GREEN, null);
        wild.setNoAi(true);
        h.assertFalse(ParrotLogic.isIntruder(wild, WWParrot.data(wild), stranger), "wild parrots don't mind players");
        h.assertTrue(ParrotLogic.isIntruder(wild, WWParrot.data(wild), spider), "wild parrots do mind monsters");
        h.assertTrue(d.alarmCooldown == 0, "no scream yet");
        // left to itself it screams at the spider (once, then a cooldown)
        h.succeedWhen(() -> {
            h.assertTrue(d.alarmCooldown > 0 && d.alarmed.containsKey(spider.getUUID()), "it should scream at the spider");
            cleanup(h, owner, stranger);
        });
    }

    // ------------------------------------------------------------------------------------------ deliveries

    /** Learn, send (the owner plays the note), fly, deliver at the recipient's feet, fly home. */
    @GameTest(template = FIELD, batch = BATCH + "_deliver", timeoutTicks = 1200)
    public void deliversABundleAndFliesHome(GameTestHelper h) {
        floor(h, 24);
        BlockPos block = new BlockPos(2, 1, 5);
        noteBlock(h, block, 12);
        ServerPlayer owner = player(h, 2.5, 2.5), friend = player(h, 21.5, 21.5);
        Parrot p = parrot(h, 3.5, 3.5, ParrotBreed.RED_BLUE, owner);
        ParrotData d = WWParrot.data(p);
        d.trust(friend.getUUID());
        h.startSequence()
                .thenExecute(() -> {
                    // the friend comes over and plays their note (any note block; the parrot is within 16 blocks)
                    friend.moveTo(h.absoluteVec(new Vec3(4.5, 1, 6.5)));
                    play(h, block, friend);
                    h.assertTrue(d.recipient(friend.getUUID()) != null, "it should learn the friend's note");
                    friend.moveTo(h.absoluteVec(new Vec3(21.5, 1, 21.5)));
                })
                .thenWaitUntil(() -> h.assertTrue(d.songTicks < 0, "the song should end"))
                .thenExecute(() -> {
                    owner.setItemInHand(InteractionHand.MAIN_HAND, bundle());
                    ParrotLogic.interact(p, owner, InteractionHand.MAIN_HAND);
                    h.assertTrue(WWParrot.of(p).ww$carried().is(Items.BUNDLE), "the owner hands it the bundle");
                    play(h, block, owner);
                    h.assertTrue(d.state == ParrotData.State.OUTBOUND, "the friend's note should send it off, state " + d.state);
                    h.assertFalse(ParrotLogic.canSitOnShoulder(p), "a parrot on a delivery doesn't ride shoulders");
                })
                .thenWaitUntil(() -> h.assertTrue(d.delivered, "it should reach the friend and deliver (state " + d.state + ")"))
                .thenExecute(() -> {
                    h.assertTrue(WWParrot.of(p).ww$carried().isEmpty(), "it no longer carries the bundle");
                    List<ItemEntity> drop = items(h, friend.getBoundingBox().inflate(3), Items.BUNDLE);
                    h.assertTrue(drop.size() == 1 && drop.get(0).getItem().get(DataComponents.BUNDLE_CONTENTS).size() == 1,
                            "the bundle (contents and all) should be at the friend's feet");
                    CompoundTag saved = drop.get(0).saveWithoutId(new CompoundTag());
                    h.assertTrue(saved.hasUUID("Owner") && friend.getUUID().equals(saved.getUUID("Owner")), "only the friend can pick it up");
                })
                .thenWaitUntil(() -> h.assertTrue(d.state == ParrotData.State.IDLE, "it should fly home (state " + d.state + ")"))
                .thenExecute(() -> {
                    h.assertTrue(p.distanceTo(owner) < 4, "it should be back with its owner, " + p.distanceTo(owner) + " away");
                    cleanup(h, owner, friend);
                })
                .thenSucceed();
    }

    /** The recipient is shut in: it waits at the nearest spot it can reach, screams, then times out and brings the bundle back. */
    @GameTest(template = FIELD, batch = BATCH + "_wait", timeoutTicks = 1400)
    public void waitsForAShutInRecipientThenGivesUp(GameTestHelper h) {
        floor(h, 24);
        // a stone hut, closed on every side, with the friend inside
        for (int x = 17; x <= 22; x++) {
            for (int y = 1; y <= 4; y++) {
                for (int z = 17; z <= 22; z++) {
                    boolean wall = x == 17 || x == 22 || z == 17 || z == 22 || y == 4;
                    h.setBlock(new BlockPos(x, y, z), wall ? Blocks.STONE.defaultBlockState() : Blocks.AIR.defaultBlockState());
                }
            }
        }
        ServerPlayer owner = player(h, 2.5, 2.5), friend = player(h, 19.5, 19.5);
        Parrot p = parrot(h, 3.5, 3.5, ParrotBreed.SCARLET, owner);
        ParrotData d = WWParrot.data(p);
        d.learn(new ParrotData.Recipient(friend.getUUID(), "friend", NoteBlockInstrument.HARP, 5));
        WWParrot.of(p).ww$setCarried(bundle());
        ParrotPost.send(p, d, owner, NoteBlockInstrument.HARP, 5);
        h.assertTrue(d.state == ParrotData.State.OUTBOUND, "it should set off, state " + d.state);
        h.startSequence()
                .thenWaitUntil(() -> h.assertTrue(d.state == ParrotData.State.WAITING && d.arrived,
                        "it should find it can't get in and wait outside (state " + d.state + ")"))
                .thenExecute(() -> {
                    h.assertTrue(d.alarmCooldown > 0, "it should scream to announce itself");
                    h.assertTrue(d.waitLeft > ParrotPost.WAIT_TICKS - 200, "it waits five minutes (" + d.waitLeft + " ticks left)");
                    BlockPos spot = d.spot;
                    h.assertTrue(spot != null && h.getLevel().getBlockState(spot).isAir(), "it waits somewhere it can reach");
                    d.waitLeft = 5;   // five minutes later
                })
                .thenWaitUntil(() -> h.assertTrue(d.state == ParrotData.State.IDLE, "it should give up and fly home (state " + d.state + ")"))
                .thenExecute(() -> {
                    h.assertTrue(WWParrot.of(p).ww$carried().is(Items.BUNDLE), "it brings the bundle back");
                    h.assertTrue(p.distanceTo(owner) < 4, "it should be back with its owner");
                    cleanup(h, owner, friend);
                })
                .thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void theRecipientTakesTheBundleByHand(GameTestHelper h) {
        ServerPlayer owner = player(h, 1.5, 1.5), friend = player(h, 4.5, 4.5);
        Parrot p = parrot(h, 4.5, 3.5, ParrotBreed.GRAY, owner);
        p.setNoAi(true);
        ParrotData d = WWParrot.data(p);
        WWParrot.of(p).ww$setCarried(bundle());
        d.learn(new ParrotData.Recipient(friend.getUUID(), "friend", NoteBlockInstrument.HARP, 5));
        ParrotPost.depart(p, d, friend);
        d.setState(ParrotData.State.WAITING);
        friend.getInventory().clearContent();
        // only the recipient can take it
        ParrotLogic.interact(p, owner, InteractionHand.MAIN_HAND);
        h.assertTrue(WWParrot.of(p).ww$carried().is(Items.BUNDLE), "the owner can't take it back mid-delivery");
        ParrotLogic.interact(p, friend, InteractionHand.MAIN_HAND);
        h.assertTrue(friend.getInventory().items.stream().anyMatch(s -> s.is(Items.BUNDLE) && !s.get(DataComponents.BUNDLE_CONTENTS).isEmpty()),
                "a right-click hands the bundle (contents and all) to the recipient");
        h.assertTrue(d.delivered && d.state == ParrotData.State.RETURNING, "then it flies home");
        cleanup(h, owner, friend);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void shakesItsHeadWhenItCannotGo(GameTestHelper h) {
        ServerPlayer owner = player(h, 1.5, 1.5), friend = player(h, 7.5, 7.5);
        Parrot p = parrot(h, 2.5, 2.5, ParrotBreed.YELLOW_BLUE, owner);
        p.setNoAi(true);
        ParrotData d = WWParrot.data(p);
        WWParrot.of(p).ww$setCarried(bundle());
        UUID gone = UUID.randomUUID();
        d.learn(new ParrotData.Recipient(gone, "gone", NoteBlockInstrument.BELL, 3));
        ParrotPost.send(p, d, owner, NoteBlockInstrument.BELL, 3);
        h.assertTrue(d.state == ParrotData.State.IDLE, "an offline recipient: it stays");
        h.assertTrue("offline".equals(ParrotPost.whyNot(p, d, d.recipient(gone), h.getLevel())), "offline");
        d.stats = new ParrotStats(0.8, 3, 8);   // a range of 3 blocks: the friend 7 away is too far
        d.learn(new ParrotData.Recipient(friend.getUUID(), "friend", NoteBlockInstrument.BELL, 4));
        ParrotPost.send(p, d, owner, NoteBlockInstrument.BELL, 4);
        h.assertTrue(d.state == ParrotData.State.IDLE, "a recipient beyond its range: it stays");
        h.assertTrue("too_far".equals(ParrotPost.whyNot(p, d, d.recipient(friend.getUUID()), h.getLevel())), "too far");
        h.assertTrue(WWParrot.of(p).ww$carried().is(Items.BUNDLE), "it keeps the bundle");
        cleanup(h, owner, friend);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH, timeoutTicks = 100)
    public void aParrotThatDiesDropsItsBundle(GameTestHelper h) {
        Parrot p = parrot(h, 2.5, 2.5, ParrotBreed.HYACINTH, null);
        p.setNoAi(true);
        WWParrot.of(p).ww$setCarried(bundle());
        p.kill();
        h.succeedWhen(() -> {
            h.assertTrue(items(h, h.getBounds().inflate(2), Items.BUNDLE).size() == 1, "the bundle is never lost");
            cleanup(h);
        });
    }
}
