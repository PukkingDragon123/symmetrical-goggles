package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.ocean.CalmSeas;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanEffects;
import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.whale.CannonBlockEntity;
import dev.lowpix.winterworks.whale.Cannonball;
import dev.lowpix.winterworks.whale.NautilusHornItem;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhaleBelly;
import dev.lowpix.winterworks.whale.WhaleDeck;
import dev.lowpix.winterworks.whale.WhaleDeckActions;
import dev.lowpix.winterworks.whale.WhaleFeature;
import dev.lowpix.winterworks.whale.WhaleFrame;
import dev.lowpix.winterworks.whale.WhaleLureBlockEntity;
import dev.lowpix.winterworks.whale.WhalePart;
import dev.lowpix.winterworks.whale.WhaleShape;
import dev.lowpix.winterworks.whale.WhaleSpecies;
import dev.lowpix.winterworks.whale.WhaleSpawns;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * GameTests for the whale (docs/OCEAN_UPDATE.md sections 8, 9; ROUND_2.md 7.7, 7.8, 7.10): health and armour, colour
 * variants, calves, spawn rules, part hitboxes, the deck (standing, carrying, blocks, 90-degree turns, saving, placing
 * and mining), the belly (swallowing, the room, the mouth's flood and escape, flesh), barnacles and irritation, the
 * shake, feeding, the lure and the song, the Nautilus Horn, cannons (block and deck), ambergris and Calm Seas. Each
 * runs in a 48 x 24 x 48 space of its own ({@code whale_sea}); the whales are discarded at the end.
 */
public class WhaleTests implements FabricGameTest {
    private static final String SEA = "winterworks:whale_sea";

    // ------------------------------------------------------------------------------------------ helpers

    private static Whale whale(GameTestHelper h, Vec3 rel, boolean ai) {
        Whale w = OceanEntities.WHALE.create(h.getLevel());
        Vec3 a = h.absoluteVec(rel);
        w.moveTo(a.x, a.y, a.z, 0f, 0f);
        w.setPersistenceRequired();
        w.setNoAi(!ai);
        h.getLevel().addFreshEntity(w);
        return w;
    }

    private static void water(GameTestHelper h, int x0, int y0, int z0, int x1, int y1, int z1) {
        ServerLevel l = h.getLevel();
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (int x = x0; x <= x1; x++) {
            for (int y = y0; y <= y1; y++) {
                for (int z = z0; z <= z1; z++) {
                    BlockPos a = h.absolutePos(new BlockPos(x, y, z));
                    l.setBlock(m.set(a), Blocks.WATER.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
    }

    private static ServerPlayer player(GameTestHelper h, Vec3 abs, GameType mode) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(mode);
        p.moveTo(abs.x, abs.y, abs.z, 0f, 0f);
        return p;
    }

    private static void done(GameTestHelper h, Entity... gone) {
        for (Entity e : gone) {
            if (e instanceof ServerPlayer p) {
                h.getLevel().getServer().getPlayerList().remove(p);
            } else if (e != null) {
                e.discard();
            }
        }
        h.succeed();
    }

    private static ArmorStand stand(GameTestHelper h, Vec3 abs) {
        ArmorStand s = new ArmorStand(h.getLevel(), abs.x, abs.y, abs.z);
        h.getLevel().addFreshEntity(s);
        return s;
    }

    // ------------------------------------------------------------------------------------------ the whale

    @GameTest(template = EMPTY_STRUCTURE)
    public void registered(GameTestHelper h) {
        h.assertTrue(OceanEntities.WHALE != null && OceanEntities.CANNONBALL != null, "registered");
        h.assertTrue(WhaleSpecies.BLUE.shape(false).length() > 30 && WhaleSpecies.BLUE.shape(false).slices.length >= 5, "whale body read from its export: " + WhaleSpecies.BLUE.shape(false).length());
        h.assertTrue(WhaleSpecies.BLUE.shape(true).length() > 6 && WhaleSpecies.BLUE.shape(true).length() < WhaleSpecies.BLUE.shape(false).length() * 0.6, "calf body read: " + WhaleSpecies.BLUE.shape(true).length());
        h.succeed();
    }

    @GameTest(template = SEA, batch = "whale")
    public void twoSpecies(GameTestHelper h) {
        for (WhaleSpecies s : WhaleSpecies.values()) {
            WhaleShape adult = s.shape(false), calf = s.shape(true);
            h.assertTrue(adult.length() > 20 && calf.length() < adult.length() * 0.7, s.id + ": adult and calf bodies read");
            h.assertTrue(adult.deck.y > adult.maxY * 0.6, s.id + ": the deck sits on the back: " + adult.deck);
        }
        List<Entity> gone = new ArrayList<>();
        for (WhaleSpecies s : WhaleSpecies.values()) {
            Whale w = whale(h, new Vec3(24, 6, 24), false);
            gone.add(w);
            w.setSpecies(s);
            h.assertTrue(Math.abs(w.deck.y0 - s.shape(false).deck.y) < 1e-6, "the deck follows the species' deck locator");
            CompoundTag t = w.saveWithoutId(new CompoundTag());
            Whale back = OceanEntities.WHALE.create(h.getLevel());
            back.load(t);
            h.assertTrue(back.species() == s, "species saved: " + s.id);
            h.assertTrue(back.shape() == s.shape(false) && back.deck.y0 == w.deck.y0, "its body and deck come back with it");
        }
        RandomSource r = RandomSource.create(11);
        int deep = 0, shallow = 0;
        for (int i = 0; i < 1000; i++) {
            deep += WhaleSpecies.forDepth(70, false, r) == WhaleSpecies.SPERM ? 1 : 0;
            shallow += WhaleSpecies.forDepth(30, false, r) == WhaleSpecies.SPERM ? 1 : 0;
        }
        h.assertTrue(deep > 600 && shallow < 250, "sperm whales in the deeper water (" + deep + " deep, " + shallow + " shallower of 1000)");
        done(h, gone.toArray(new Entity[0]));
    }

    @GameTest(template = SEA, batch = "whale")
    public void healthAndBlubber(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 6, 24), false);
        h.assertTrue(w.getMaxHealth() == 600f, "600 health, got " + w.getMaxHealth());
        w.hurt(h.getLevel().damageSources().generic(), 50f);
        h.assertTrue(Math.abs(w.getHealth() - 595f) < 0.01f, "outside damage cut by 90%: " + w.getHealth());
        w.invulnerableTime = 0;
        w.hurtFromInside(null, 20f);
        h.assertTrue(Math.abs(w.getHealth() - 575f) < 0.01f, "inside damage not cut: " + w.getHealth());
        h.assertTrue(w.isInvulnerableTo(h.getLevel().damageSources().drown()), "doesn't drown");
        h.assertTrue(w.getBbWidth() == 9f && w.getBbHeight() == 5.5f, "hitbox 9 x 5.5 (just under the deck)");
        done(h, w);
    }

    @GameTest(template = SEA, batch = "whale")
    public void variantsSyncedAndSaved(GameTestHelper h) {
        List<Entity> gone = new ArrayList<>();
        for (int v = 0; v < 4; v++) {
            Whale w = whale(h, new Vec3(24, 6, 24), false);
            gone.add(w);
            w.setVariant(v);
            w.setCalf(v == 2);
            CompoundTag t = w.saveWithoutId(new CompoundTag());
            Whale back = OceanEntities.WHALE.create(h.getLevel());
            back.load(t);
            h.assertTrue(back.getVariant() == v, "variant " + v + " saved, got " + back.getVariant());
            h.assertTrue(back.isCalf() == (v == 2), "calf flag saved");
        }
        RandomSource r = RandomSource.create(7);
        int white = 0, n = 4000;
        int[] count = new int[4];
        for (int i = 0; i < n; i++) {
            count[Whale.rollVariant(r)]++;
        }
        white = count[Whale.WHITE];
        h.assertTrue(white > 40 && white < 240, "white is rare (about 3%): " + white + " of " + n);
        h.assertTrue(count[0] > white * 5 && count[1] > white * 5 && count[2] > white * 5, "the other three are common");
        done(h, gone.toArray(new Entity[0]));
    }

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 400)
    public void calfFollowsMother(GameTestHelper h) {
        water(h, 2, 0, 2, 45, 16, 45);
        Whale mom = whale(h, new Vec3(24, 5, 30), false);
        Whale calf = whale(h, new Vec3(24, 8, 8), true);
        calf.setCalf(true);
        calf.setMother(mom.getUUID());
        calf.setVariant(mom.getVariant());
        double start = calf.distanceTo(mom);
        h.assertTrue(calf.getBbWidth() < 5f, "a calf is small: " + calf.getBbWidth());
        h.succeedWhen(() -> {
            h.assertTrue(calf.distanceTo(mom) < start - 8, "the calf swims to its mother (" + calf.distanceTo(mom) + " from " + start + ")");
            done(h, mom, calf);
        });
    }

    @GameTest(template = SEA, batch = "whale_spawn")
    public void spawnRules(GameTestHelper h) {
        water(h, 4, 0, 4, 12, 16, 12);
        BlockPos deep = h.absolutePos(new BlockPos(8, 1, 8)), shallow = h.absolutePos(new BlockPos(8, 12, 8));
        h.assertTrue(WhaleSpawns.deepEnough(h.getLevel(), deep), "deep water is good");
        h.assertTrue(!WhaleSpawns.deepEnough(h.getLevel(), shallow), "near the surface is not");
        h.assertTrue(WhaleSpawns.podAllowed(h.getLevel(), deep), "no whale near: a pod may spawn");
        Whale w = whale(h, new Vec3(30, 6, 30), false);
        h.assertTrue(!WhaleSpawns.podAllowed(h.getLevel(), deep), "at most one pod: a whale is near");
        h.assertTrue(!WhaleSpawns.canSpawn(OceanEntities.WHALE, h.getLevel(), net.minecraft.world.entity.MobSpawnType.NATURAL, deep, RandomSource.create(1)),
                "no natural spawn next to another whale");
        done(h, w);
    }

    @GameTest(template = SEA, batch = "whale")
    public void partsMakeItSolid(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 6, 24), false);
        h.runAfterDelay(2, () -> {
            WhalePart[] parts = w.parts();
            h.assertTrue(parts.length >= 5, "the length is cut into parts: " + parts.length);
            AABB reach = w.reach();
            h.assertTrue(reach.getZsize() > 30, "the parts cover the whale's length: " + reach.getZsize());
            WhaleFrame f = w.frame();
            Vec3 tail = f.toWorld(0, WhaleSpecies.BLUE.shape(false).maxY * 0.7, WhaleSpecies.BLUE.shape(false).minZ + 4);
            Vec3 head = f.toWorld(0, WhaleSpecies.BLUE.shape(false).maxY * 0.5, WhaleSpecies.BLUE.shape(false).maxZ - 2);
            List<Entity> atTail = h.getLevel().getEntities((Entity) null, new AABB(tail, tail).inflate(0.2), e -> e instanceof WhalePart);
            List<Entity> atHead = h.getLevel().getEntities((Entity) null, new AABB(head, head).inflate(0.2), e -> e instanceof WhalePart);
            h.assertTrue(!atTail.isEmpty() && !atHead.isEmpty(), "the tail and the head are solid and hittable");
            float before = w.getHealth();
            WhalePart p = (WhalePart) atTail.get(0);
            h.assertTrue(p.getId() == w.getId(), "a part reports its whale's id");
            p.hurt(h.getLevel().damageSources().generic(), 40f);
            h.assertTrue(w.getHealth() < before, "hitting the tail hurts the whale");
            h.assertTrue(w.nearestBox(tail.add(0, 0, -2)).distanceToSqr(tail.add(0, 0, -2)) < 9, "the reach check measures to the nearest part");
            done(h, w);
        });
    }

    // ------------------------------------------------------------------------------------------ the deck

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 200)
    public void deckCarriesWhatStandsOnIt(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        Vec3 onDeck = w.frame().toWorld(1.5, w.deck.y0 + 1.5, w.deck.z0 + 10);
        ArmorStand s = stand(h, onDeck);
        h.runAfterDelay(30, () -> {
            double top = w.getY() + w.deck.y0;
            h.assertTrue(Math.abs(s.getY() - top) < 0.08, "it stands on the invisible deck at " + top + ": " + s.getY());
            Vec3 rel = w.frame().toLocal(s.position());
            w.setDeltaMovement(0.12, 0, 0.05);
            h.runAfterDelay(40, () -> {
                w.setDeltaMovement(Vec3.ZERO);
                Vec3 now = w.frame().toLocal(s.position());
                h.assertTrue(now.distanceTo(rel) < 0.25, "carried along: it kept its place on the deck (" + rel + " -> " + now + ")");
                h.assertTrue(s.position().distanceTo(onDeck) > 3, "and it moved with the whale");
                done(h, w, s);
            });
        });
    }

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 200)
    public void deckBlocksAreSolidAndMoveWithIt(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        w.setYRot(37f);
        h.assertTrue(WhaleDeckActions.place(w, 4, 0, 10, Blocks.OAK_PLANKS.defaultBlockState()), "placed");
        h.assertTrue(Math.abs(w.getYRot() % 90f) < 0.01f, "the first deck block squares the whale up: " + w.getYRot());
        h.assertTrue(w.decked(), "decked");
        Vec3 c = w.deck.cellCentre(w.frame(), 4, 0, 10);
        List<VoxelShape> shapes = new ArrayList<>();
        w.deckCollisions(new AABB(c, c).inflate(0.3), shapes);
        h.assertTrue(shapes.stream().anyMatch(sh -> sh.bounds().contains(c)), "the block collides where it is drawn");
        ArmorStand s = stand(h, c.add(0, 2, 0));
        h.runAfterDelay(30, () -> {
            h.assertTrue(Math.abs(s.getY() - (w.getY() + w.deck.y0 + 1)) < 0.08, "it stands on the deck block: " + s.getY());
            w.setDeltaMovement(0, 0, 0.1);
            h.runAfterDelay(30, () -> {
                w.setDeltaMovement(Vec3.ZERO);
                Vec3 c2 = w.deck.cellCentre(w.frame(), 4, 0, 10);
                h.assertTrue(c2.distanceTo(c) > 1.5, "the block moved with the whale: " + c + " -> " + c2 + ", whale at " + w.position() + " moving " + w.getDeltaMovement());
                h.assertTrue(Math.abs(s.getX() - c2.x) < 0.3 && Math.abs(s.getZ() - c2.z) < 0.3, "and so did whoever stood on it");
                done(h, w, s);
            });
        });
    }

    @GameTest(template = SEA, batch = "whale")
    public void deckTurnsInRightAngles(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        WhaleDeckActions.place(w, 0, 0, 0, Blocks.STONE.defaultBlockState());
        ArmorStand s = stand(h, w.deck.cellCentre(w.frame(), 0, 1, 0).add(0, -0.5, 0));
        h.runAfterDelay(20, () -> {
            Vec3 local = w.frame().toLocal(s.position());
            Vec3 before = w.deck.cellCentre(w.frame(), 0, 0, 0);
            w.turnBy(90f);
            Vec3 after = w.deck.cellCentre(w.frame(), 0, 0, 0);
            h.assertTrue(Math.abs(w.getYRot() % 90f) < 0.01f, "still square: " + w.getYRot());
            double r0 = Math.hypot(before.x - w.getX(), before.z - w.getZ()), r1 = Math.hypot(after.x - w.getX(), after.z - w.getZ());
            h.assertTrue(Math.abs(r0 - r1) < 0.01 && before.distanceTo(after) > 5, "the grid turned with the whale");
            h.assertTrue(w.frame().toLocal(s.position()).distanceTo(local) < 0.05, "so did whoever stood on it");
            done(h, w, s);
        });
    }

    @GameTest(template = SEA, batch = "whale")
    public void deckIsSaved(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        WhaleDeckActions.place(w, 1, 0, 2, Blocks.OAK_PLANKS.defaultBlockState());
        WhaleDeckActions.place(w, 2, 0, 2, Blocks.CHEST.defaultBlockState());
        WhaleDeckActions.place(w, 3, 0, 2, OceanBlocks.CANNON.defaultBlockState());
        ((WhaleDeck.Storage) w.deck.data(WhaleDeck.idx(2, 0, 2))).setItem(4, new ItemStack(Items.DIAMOND, 3));
        ((WhaleDeck.Cannon) w.deck.data(WhaleDeck.idx(3, 0, 2))).ammo = 2;
        CompoundTag t = w.saveWithoutId(new CompoundTag());
        Whale back = OceanEntities.WHALE.create(h.getLevel());
        back.load(t);
        h.assertTrue(back.deck.get(1, 0, 2) != null && back.deck.get(1, 0, 2).is(Blocks.OAK_PLANKS), "deck blocks saved");
        h.assertTrue(((WhaleDeck.Storage) back.deck.data(WhaleDeck.idx(2, 0, 2))).getItem(4).is(Items.DIAMOND), "a deck chest's items saved");
        h.assertTrue(((WhaleDeck.Cannon) back.deck.data(WhaleDeck.idx(3, 0, 2))).ammo == 2, "a deck cannon's powder saved");
        h.assertTrue(!w.deck.syncTag().toString().contains("diamond"), "clients get the blocks, never the items");
        WhaleDeck client = new WhaleDeck(w.species().shape(false).deck);
        client.readSync(w.deck.syncTag());
        h.assertTrue(client.get(2, 0, 2) != null && client.built() == 3, "the sync tag rebuilds the grid");
        done(h, w);
    }

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 100)
    public void playersPlaceAndMineDeckBlocks(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        Vec3 stand = w.frame().toWorld(0, w.deck.y0 + 0.01, w.deck.z0 + 4);
        ServerPlayer p = player(h, stand, GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.OAK_STAIRS, 4));
        WhaleDeckActions.use(p, w, 4, -1, 8, Direction.UP, new Vec3(0, w.deck.y0, 0), InteractionHand.MAIN_HAND);
        BlockState placed = w.deck.get(4, 0, 8);
        h.assertTrue(placed != null && placed.is(Blocks.OAK_STAIRS), "a block placed on the plate");
        h.assertTrue(p.getMainHandItem().getCount() == 3, "and taken from the hand");
        WhaleDeckActions.use(p, w, 4, 0, 8, Direction.UP, new Vec3(0, w.deck.y0 + 1, 0), InteractionHand.MAIN_HAND);
        h.assertTrue(w.deck.get(4, 1, 8) != null, "and on top of a deck block");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_AXE));
        WhaleDeckActions.breakCell(p, w, 4, 1, 8);
        h.assertTrue(w.deck.get(4, 1, 8) == null, "mined off");
        h.runAfterDelay(2, () -> {
            boolean dropped = !h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(2), e -> e.getItem().is(Items.OAK_STAIRS)).isEmpty();
            h.assertTrue(dropped, "it dropped its item");
            done(h, w, p);
        });
    }

    // ------------------------------------------------------------------------------------------ the belly

    @GameTest(template = SEA, batch = "whale_belly", timeoutTicks = 200)
    public void bellySwallowsAndSpitsOut(GameTestHelper h) {
        ServerLevel belly = WhaleBelly.level(h.getLevel().getServer());
        h.assertTrue(belly != null, "the whale_belly dimension exists");
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        Cow cow = EntityType.COW.create(h.getLevel());
        Vec3 t = w.throatWorld();
        cow.moveTo(t.x, t.y, t.z);
        cow.setPersistenceRequired();
        h.getLevel().addFreshEntity(cow);
        w.swallow(h.getLevel(), cow);
        Integer slot = WhaleBelly.slotOf(h.getLevel().getServer(), w.getUUID());
        h.assertTrue(slot != null, "the whale has a room");
        BlockPos o = WhaleBelly.origin(slot);
        h.assertTrue(belly.getBlockState(o.offset(0, 0, 15)).is(OceanBlocks.WHALE_FLESH), "a flesh floor");
        h.assertTrue(belly.getBlockState(o.offset(0, -3, 15)).is(OceanBlocks.WHALE_HIDE) || belly.getBlockState(o.offset(0, -2, 15)).is(OceanBlocks.WHALE_HIDE),
                "on unbreakable hide");
        h.assertTrue(belly.getBlockState(o.offset(0, 1, 15)).isAir(), "room inside");
        boolean ribs = false;
        for (int y = 3; y < 11 && !ribs; y++) {
            for (int x = -7; x <= 7 && !ribs; x++) {
                ribs = belly.getBlockState(o.offset(x, y, 14)).is(Blocks.BONE_BLOCK);
            }
        }
        h.assertTrue(ribs, "rib bones arch over it");
        h.assertTrue(belly.getBlockState(o.offset(0, 1, 4)).is(Blocks.WATER), "a stomach pool");
        List<Cow> inside = belly.getEntitiesOfClass(Cow.class, WhaleBelly.roomBox(slot), e -> true);
        h.assertTrue(inside.size() == 1, "the cow is in the belly");
        h.assertTrue(cow.isRemoved(), "and gone from the sea");
        Cow c = inside.get(0);
        w.openMouth(h.getLevel());
        h.assertTrue(w.isMouthOpen(), "the mouth opens");
        for (int k = 1; k <= 25; k++) {
            WhaleBelly.tickOpenMouth(w, h.getLevel(), k);
        }
        h.assertTrue(belly.getBlockState(o.offset(0, 5, 15)).is(Blocks.WATER), "the belly floods");
        c.moveTo(o.getX() + 0.5, o.getY() + 2, o.getZ() + WhaleBelly.MOUTH_ZONE + 1.5);
        WhaleBelly.tickOpenMouth(w, h.getLevel(), 26);
        h.assertTrue(belly.getEntitiesOfClass(Cow.class, WhaleBelly.roomBox(slot), e -> true).isEmpty(), "the current carries it out");
        List<Cow> out = h.getLevel().getEntitiesOfClass(Cow.class, new AABB(w.throatWorld(), w.throatWorld()).inflate(8), e -> true);
        h.assertTrue(!out.isEmpty(), "spat out in front of the whale");
        WhaleBelly.onMouthClosed(w, h.getLevel());
        h.assertTrue(!belly.getBlockState(o.offset(0, 5, 15)).is(Blocks.WATER), "the water drains when the jaws shut");
        float hp = w.getHealth();
        WhaleBelly.onFleshMined(belly, null, o.offset(0, 0, 15));
        h.assertTrue(w.getHealth() < hp - 5, "mining its flesh hurts the whale from inside: " + hp + " -> " + w.getHealth());
        h.assertTrue(w.irritation() > 5, "and irritates it");
        out.forEach(Entity::discard);
        done(h, w);
    }

    @GameTest(template = SEA, batch = "whale")
    public void lungeTakesWhatsInFront(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        Zombie z = EntityType.ZOMBIE.create(h.getLevel());
        h.assertTrue(w.canBeSucked(z), "mobs are swallowed");
        ServerPlayer p = player(h, w.throatWorld(), GameType.SURVIVAL);
        h.assertTrue(!w.canBeSucked(p), "a creative player is not (mock players are creative)");
        Whale other = whale(h, new Vec3(24, 14, 24), false);
        h.assertTrue(!w.canBeSucked(other), "nor another whale");
        ItemEntity cod = new ItemEntity(h.getLevel(), 0, 0, 0, new ItemStack(Items.COD));
        ItemEntity gris = new ItemEntity(h.getLevel(), 0, 0, 0, new ItemStack(OceanItems.AMBERGRIS));
        h.assertTrue(w.canBeSucked(cod) && !w.canBeSucked(gris), "food is eaten, ambergris is left floating");
        z.discard();
        done(h, w, other, p);
    }

    // ------------------------------------------------------------------------------------------ care

    @GameTest(template = SEA, batch = "whale")
    public void barnaclesIrritateAndMineOff(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        RandomSource r = RandomSource.create(3);
        for (int k = 0; k < 24; k++) {
            w.growBarnacle(r);
        }
        h.assertTrue(w.deck.barnacles() == 24, "barnacles grew: " + w.deck.barnacles());
        h.assertTrue(!w.decked(), "barnacles alone don't make it a decked whale");
        int adjacent = 0;
        for (int i : w.deck.filled()) {
            int x = WhaleDeck.ix(i), z = WhaleDeck.iz(i);
            for (Direction d : Direction.Plane.HORIZONTAL) {
                BlockState n = w.deck.get(x + d.getStepX(), 0, z + d.getStepZ());
                if (n != null && n.is(OceanBlocks.BARNACLES)) {
                    adjacent++;
                    break;
                }
            }
        }
        h.assertTrue(adjacent > 16, "they spread in patches: " + adjacent);
        w.setIrritation(10f);
        w.setHunger(10f);
        for (int k = 0; k < 120; k++) {
            w.careTick(h.getLevel());
        }
        float irritated = w.irritation();
        h.assertTrue(irritated > 15f, "barnacles irritate it: " + irritated);
        int i = w.deck.filled().get(0);
        // stand right by the barnacle: the deck's extent follows the whale model, so a fixed spot may be out of reach
        ServerPlayer p = player(h, w.deck.cellCentre(w.frame(), WhaleDeck.ix(i), WhaleDeck.iy(i), WhaleDeck.iz(i)).add(0, 0.5, 0),
                GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_PICKAXE));
        WhaleDeckActions.breakCell(p, w, WhaleDeck.ix(i), WhaleDeck.iy(i), WhaleDeck.iz(i));
        h.assertTrue(w.deck.barnacles() == 23, "mined off");
        h.assertTrue(w.irritation() < irritated, "cleaning calms it");
        done(h, w, p);
    }

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 100)
    public void shakeThrowsEveryoneOff(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        for (int x = 0; x < 3; x++) {
            WhaleDeckActions.place(w, x, 0, 3, Blocks.OAK_PLANKS.defaultBlockState());
        }
        ArmorStand s = stand(h, w.frame().toWorld(2, w.deck.y0 + 0.5, w.deck.z0 + 15));
        h.runAfterDelay(20, () -> {
            w.setIrritation(90f);
            w.shakeOff(h.getLevel());
            h.assertTrue(s.getDeltaMovement().y > 0.4, "thrown into the air");
            h.assertTrue(w.deck.built() < 3, "deck blocks knocked loose: " + w.deck.built());
            h.assertTrue(w.irritation() < 90f, "a shake relieves it a little");
            h.runAfterDelay(2, () -> {
                h.assertTrue(!h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(2), e -> e.getItem().is(Items.OAK_PLANKS)).isEmpty(),
                        "the loose blocks drop");
                done(h, w, s);
            });
        });
    }

    @GameTest(template = SEA, batch = "whale")
    public void feedingInTheWater(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 18), false);
        Vec3 t = w.throatWorld();
        BlockPos at = BlockPos.containing(t);
        for (BlockPos b : BlockPos.betweenClosed(at.offset(-1, -1, -1), at.offset(1, 1, 1))) {
            h.getLevel().setBlock(b, Blocks.WATER.defaultBlockState(), Block.UPDATE_CLIENTS);
        }
        ItemEntity cod = new ItemEntity(h.getLevel(), at.getX() + 0.5, at.getY() + 0.3, at.getZ() + 0.5, new ItemStack(Items.COD, 2));
        h.getLevel().addFreshEntity(cod);
        w.setHunger(80f);
        w.setIrritation(50f);
        h.runAfterDelay(3, () -> {
            w.careTick(h.getLevel());
            h.assertTrue(cod.isRemoved(), "the fish in the water was eaten");
            h.assertTrue(w.hunger() < 80f && w.irritation() < 50f, "fed: hunger " + w.hunger() + ", irritation " + w.irritation());
            done(h, w);
        });
    }

    // ------------------------------------------------------------------------------------------ the lure, the song, the horn

    @GameTest(template = SEA, batch = "whale_lure", timeoutTicks = 500)
    public void lureCallsAWhaleToSing(GameTestHelper h) {
        water(h, 2, 0, 2, 45, 16, 45);
        BlockPos lure = h.absolutePos(new BlockPos(24, 2, 40));
        h.getLevel().setBlock(lure, OceanBlocks.WHALE_LURE.defaultBlockState().setValue(dev.lowpix.winterworks.whale.WhaleLureBlock.WATERLOGGED, true),
                Block.UPDATE_ALL);
        ((WhaleLureBlockEntity) h.getLevel().getBlockEntity(lure)).activateNow();
        Whale w = whale(h, new Vec3(24, 6, 14), true);
        h.succeedWhen(() -> {
            h.assertTrue(w.isSinging(), "the whale comes to the lure and sings (mode " + w.mode() + ", lure " + WhaleLureBlockEntity.nearest(h.getLevel(), w.position(), 96)
                    + " active " + WhaleLureBlockEntity.isActive(h.getLevel(), lure) + " block " + h.getLevel().getBlockState(lure) + " be " + h.getLevel().getBlockEntity(lure)
                    + " below " + h.getLevel().getBlockState(lure.below()) + " north " + h.getLevel().getBlockState(lure.north()) + ", whale at " + w.position() + " lure at " + lure + ", in water " + w.isInWater() + ")");
            h.assertTrue(w.song() != null && w.song().notes.length >= 4 && w.song().notes.length <= 6, "a song of 4-6 notes");
            h.getLevel().setBlock(lure, Blocks.WATER.defaultBlockState(), Block.UPDATE_ALL);
            done(h, w);
        });
    }

    @GameTest(template = SEA, batch = "whale")
    public void songTamesWithGoatHorns(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        Whale w2 = whale(h, new Vec3(24, 14, 24), false);
        ServerPlayer p = player(h, w.position().add(0, 8, 0), GameType.SURVIVAL);
        ServerLevel l = h.getLevel();
        long now = l.getGameTime();
        int[] notes = {0, 3, 5, 2, 7};
        for (int k = 0; k < 8; k++) {
            ItemStack horn = new ItemStack(Items.GOAT_HORN);
            horn.set(net.minecraft.core.component.DataComponents.INSTRUMENT,
                    l.registryAccess().registryOrThrow(net.minecraft.core.registries.Registries.INSTRUMENT).getHolderOrThrow(hornKey(k)));
            h.assertTrue(WhaleFeature.note(horn) == k, "goat horn " + k + " plays note " + k);
        }
        Whale.Song s = Whale.Song.forTest(w, notes, now - 400);   // already sung: listening
        h.assertTrue(s.listening(now) && w.isSinging(), "listening for the answer");
        for (int k = 0; k < notes.length; k++) {
            h.assertTrue(!w.isTamed(), "not yet, after " + k + " notes");
            s.hear(w, l, p, notes[k], now + (long) k * Whale.BEAT + (k % 2 == 0 ? 3 : -3));   // each within its beat window
        }
        h.assertTrue(w.isTamed() && p.getUUID().equals(w.owner()), "answered in rhythm: tamed to the player");
        h.assertTrue(!w.isSinging() && w.song() == null, "the song is over");
        Whale.Song wrong = Whale.Song.forTest(w2, notes, now - 400);
        wrong.hear(w2, l, p, 6, now);
        h.assertTrue(w2.song() == null && !w2.isTamed() && !w2.isSinging(), "a wrong note: it swims off");
        h.assertTrue(w2.mode() == Whale.Mode.FLEE, "and keeps away for a while");
        Whale.Song late = Whale.Song.forTest(w2, notes, now - 400);
        late.hear(w2, l, p, notes[0], now);
        late.hear(w2, l, p, notes[1], now + Whale.BEAT + Whale.BEAT_TOLERANCE + 4);
        h.assertTrue(w2.song() == null && !w2.isTamed(), "off the beat: it swims off");
        done(h, w, w2, p);
    }

    private static net.minecraft.resources.ResourceKey<net.minecraft.world.item.Instrument> hornKey(int note) {
        return switch (note) {
            case 0 -> net.minecraft.world.item.Instruments.PONDER_GOAT_HORN;
            case 1 -> net.minecraft.world.item.Instruments.SING_GOAT_HORN;
            case 2 -> net.minecraft.world.item.Instruments.SEEK_GOAT_HORN;
            case 3 -> net.minecraft.world.item.Instruments.FEEL_GOAT_HORN;
            case 4 -> net.minecraft.world.item.Instruments.ADMIRE_GOAT_HORN;
            case 5 -> net.minecraft.world.item.Instruments.CALL_GOAT_HORN;
            case 6 -> net.minecraft.world.item.Instruments.YEARN_GOAT_HORN;
            default -> net.minecraft.world.item.Instruments.DREAM_GOAT_HORN;
        };
    }

    @GameTest(template = SEA, batch = "whale")
    public void nautilusHornBindsAndCommands(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        ServerPlayer owner = player(h, w.position().add(10, 8, 0), GameType.SURVIVAL);
        ServerPlayer stranger = player(h, w.position().add(-10, 8, 0), GameType.SURVIVAL);
        ItemStack horn = new ItemStack(OceanItems.NAUTILUS_HORN);
        owner.setItemInHand(InteractionHand.MAIN_HAND, horn);
        w.interact(owner, InteractionHand.MAIN_HAND);
        h.assertTrue(NautilusHornItem.whale(horn) == null, "a wild whale can't be bound");
        w.tameTo(owner.getUUID());
        w.interact(owner, InteractionHand.MAIN_HAND);
        h.assertTrue(w.getUUID().equals(NautilusHornItem.whale(horn)), "bound by using it on the tamed whale");
        h.assertTrue(NautilusHornItem.hornId(horn).equals(w.hornId()), "one horn per whale");
        owner.setYRot(90f);
        owner.setXRot(0f);
        horn.use(h.getLevel(), owner, InteractionHand.MAIN_HAND);
        h.assertTrue(w.commanded() && Math.abs(net.minecraft.util.Mth.wrapDegrees(w.commandYaw() - 90f)) < 1f, "blown: it swims where you look (" + w.commandYaw() + ")");
        owner.setShiftKeyDown(true);
        owner.getCooldowns().removeCooldown(OceanItems.NAUTILUS_HORN);
        horn.use(h.getLevel(), owner, InteractionHand.MAIN_HAND);
        h.assertTrue(!w.commanded(), "a sneaking blow stops it");
        owner.setShiftKeyDown(false);
        ItemStack copy = horn.copy();
        stranger.setItemInHand(InteractionHand.MAIN_HAND, copy);
        copy.use(h.getLevel(), stranger, InteractionHand.MAIN_HAND);
        h.assertTrue(!w.commanded(), "a stranger's blow does nothing");
        ItemStack newer = new ItemStack(OceanItems.NAUTILUS_HORN);
        owner.setItemInHand(InteractionHand.MAIN_HAND, newer);
        w.interact(owner, InteractionHand.MAIN_HAND);
        owner.setItemInHand(InteractionHand.MAIN_HAND, horn);
        owner.getCooldowns().removeCooldown(OceanItems.NAUTILUS_HORN);
        horn.use(h.getLevel(), owner, InteractionHand.MAIN_HAND);
        h.assertTrue(!w.commanded(), "a newly bound horn replaces the old one");
        done(h, w, owner, stranger);
    }

    // ------------------------------------------------------------------------------------------ cannons

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 200)
    public void cannonAimsLoadsAndFires(GameTestHelper h) {
        BlockPos at = h.absolutePos(new BlockPos(10, 0, 10));
        h.getLevel().setBlock(at, OceanBlocks.CANNON.defaultBlockState(), Block.UPDATE_ALL);
        CannonBlockEntity be = (CannonBlockEntity) h.getLevel().getBlockEntity(at);
        for (int k = 0; k < 6; k++) {
            be.load();
        }
        h.assertTrue(be.ammo == CannonBlockEntity.MAX_AMMO, "up to 4 shots: " + be.ammo);
        ServerPlayer p = player(h, Vec3.atCenterOf(at).add(0, 1, -2), GameType.SURVIVAL);
        p.setYRot(0f);
        p.setXRot(-80f);
        be.aim(p);
        h.assertTrue(be.pitch == CannonBlockEntity.MAX_PITCH, "pitch clamped to 60: " + be.pitch);
        p.setXRot(-30f);
        be.aim(p);
        h.assertTrue(Math.abs(be.pitch - 30f) < 0.01f && Math.abs(be.yaw) < 0.01f, "aimed where the player looks");
        h.getLevel().setBlock(at.east(), Blocks.REDSTONE_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
        h.assertTrue(be.ammo == 3, "a redstone pulse fires: " + be.ammo);
        List<Cannonball> balls = h.getLevel().getEntitiesOfClass(Cannonball.class, new AABB(at).inflate(4), e -> true);
        h.assertTrue(!balls.isEmpty(), "a cannonball flies");
        Cannonball b = balls.get(0);
        h.assertTrue(b.getDeltaMovement().y > 0.5 && b.getDeltaMovement().z > 1, "along the aim: " + b.getDeltaMovement());
        h.succeedWhen(() -> {
            h.assertTrue(b.isRemoved(), "it bursts where it lands");
            done(h, p);
        });
    }

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 100)
    public void deckCannonFiresFromTheWhale(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        WhaleDeckActions.place(w, 4, 0, 18, OceanBlocks.CANNON.defaultBlockState());
        int i = WhaleDeck.idx(4, 0, 18);
        ServerPlayer p = player(h, w.deck.cellCentre(w.frame(), 4, 0, 16), GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GUNPOWDER, 2));
        WhaleDeckActions.use(p, w, 4, 0, 18, Direction.UP, new Vec3(0, w.deck.y0 + 1, 0), InteractionHand.MAIN_HAND);
        h.assertTrue(((WhaleDeck.Cannon) w.deck.data(i)).ammo == 1, "loaded on the deck");
        h.assertTrue(WhaleDeckActions.fireDeckCannon(h.getLevel(), w, i, p), "fired");
        List<Cannonball> balls = h.getLevel().getEntitiesOfClass(Cannonball.class, w.reach().inflate(6), e -> true);
        h.assertTrue(!balls.isEmpty(), "a cannonball from the deck");
        float hp = w.getHealth();
        h.runAfterDelay(10, () -> {
            h.assertTrue(w.getHealth() == hp && w.deck.get(4, 0, 18) != null, "its own whale and deck are never hit");
            balls.forEach(Entity::discard);
            done(h, w, p);
        });
    }

    // ------------------------------------------------------------------------------------------ ambergris and Calm Seas

    @GameTest(template = SEA, batch = "whale", timeoutTicks = 100)
    public void ambergris(GameTestHelper h) {
        Whale w = whale(h, new Vec3(24, 4, 24), false);
        w.dropAmbergris(h.getLevel());
        boolean lump = !h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(3), e -> e.getItem().is(OceanItems.AMBERGRIS)).isEmpty();
        h.assertTrue(lump, "a whale leaves a lump of ambergris now and then");
        h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(3), e -> true).forEach(Entity::discard);
        w.kill();
        h.runAfterDelay(25, () -> {
            long n = h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(6), e -> e.getItem().is(OceanItems.AMBERGRIS)).size();
            h.assertTrue(n >= 1, "a killed whale drops ambergris");
            h.getLevel().getEntitiesOfClass(ItemEntity.class, w.reach().inflate(6), e -> true).forEach(Entity::discard);
            h.succeed();
        });
    }

    @GameTest(template = SEA, batch = "whale_calm", timeoutTicks = 100)
    public void calmSeasCalmsAngryWhales(GameTestHelper h) {
        water(h, 4, 0, 4, 43, 14, 43);
        Whale w = whale(h, new Vec3(24, 3, 24), true);
        Zombie z = EntityType.ZOMBIE.create(h.getLevel());
        Vec3 near = w.throatWorld().add(0, 0, 3);
        z.moveTo(near.x, near.y, near.z);
        z.setPersistenceRequired();
        z.setNoAi(true);
        h.getLevel().addFreshEntity(z);
        w.hurt(h.getLevel().damageSources().mobAttack(z), 20f);
        h.assertTrue(w.isAngry() && w.isAngryAt(z), "hit, it turns on its attacker");
        z.addEffect(new MobEffectInstance(OceanEffects.CALM_SEAS, 200));
        h.assertTrue(CalmSeas.isCalm(z), "Calm Seas");
        h.runAfterDelay(3, () -> {
            h.assertTrue(!w.isAngry(), "a whale won't attack anyone under Calm Seas");
            w.setAngry(z);
            z.removeAllEffects();
            h.assertTrue(w.isAngry(), "angry again");
            w.addEffect(new MobEffectInstance(OceanEffects.CALM_SEAS, 200), null);
            h.assertTrue(!w.isAngry(), "Calm Seas put on an angry whale calms it at once");
            done(h, w, z);
        });
    }
}
