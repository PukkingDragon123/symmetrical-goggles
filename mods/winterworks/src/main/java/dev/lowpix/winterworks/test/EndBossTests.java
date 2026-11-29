package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.end.Eclipse;
import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.endboss.DragonLightBeam;
import dev.lowpix.winterworks.endboss.DragonRework;
import dev.lowpix.winterworks.endboss.EclipseState;
import dev.lowpix.winterworks.endboss.Monolith;
import dev.lowpix.winterworks.endboss.MonolithHand;
import dev.lowpix.winterworks.endboss.MonolithPart;
import dev.lowpix.winterworks.endmob.MonolithBrute;
import dev.lowpix.winterworks.endmob.Obolisk;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.boss.enderdragon.EndCrystal;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the Living End's bosses (docs/END_UPDATE.md sections 5, 10, 11). Tests that touch the End's one
 * eclipse, or put a boss in an arena (they reach 32 blocks), each run in a batch of their own.
 */
public class EndBossTests implements FabricGameTest {
    /** A 32x20x32 empty structure (data/winterworks/gametest/structure/boss_arena.snbt). */
    private static final String ARENA = "winterworks:boss_arena";

    @GameTest(template = EMPTY_STRUCTURE)
    public void registered(GameTestHelper h) {
        h.assertTrue(EndEntities.MONOLITH != null, "registered");
        h.succeed();
    }

    private static void floor(GameTestHelper h, int size) {
        for (int x = 0; x < size; x++) {
            for (int z = 0; z < size; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
    }

    private static ServerPlayer survivalPlayer(GameTestHelper h, Vec3 at) {
        @SuppressWarnings("removal")
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(GameType.SURVIVAL);
        Vec3 abs = h.absoluteVec(at);
        p.moveTo(abs.x, abs.y, abs.z, 0f, 0f);
        return p;
    }

    private static ServerLevel end(GameTestHelper h) {
        return h.getLevel().getServer().getLevel(Level.END);
    }

    // ------------------------------------------------------------------------------------------- the eclipse

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 300, batch = "endboss_eclipse")
    public void eclipseStartsFadesAndStops(GameTestHelper h) {
        ServerLevel level = h.getLevel(), end = end(h);
        h.assertTrue(end != null, "the test server has an End");
        Eclipse.stop(level);
        h.assertFalse(Eclipse.isActive(end), "stopped: no eclipse");
        Eclipse.start(level, 1000);
        h.assertTrue(Eclipse.isActive(end), "started from any level, it is on in the End at once");
        h.assertTrue(Eclipse.fraction(end) < 0.01f, "it fades in from nothing");
        h.assertFalse(Eclipse.isActive(level), "the eclipse is the End's only");
        Eclipse.start(level, 200);
        h.assertTrue(EclipseState.get(end).remaining() >= 999, "starting a shorter one never shortens it");
        h.runAfterDelay(60, () -> {
            float f = Eclipse.fraction(end);
            h.assertTrue(f > 0.07f && f < 0.13f, "after 60 of its 600 fade-in ticks it is about a tenth on, was " + f);
            h.assertTrue(Eclipse.fraction(level) == 0f, "the overworld never darkens");
            // saved state
            EclipseState s = EclipseState.get(end);
            h.assertTrue(s.isDirty(), "the eclipse marks its saved data dirty");
            CompoundTag tag = s.save(new CompoundTag(), level.registryAccess());
            EclipseState back = EclipseState.load(tag, level.registryAccess());
            h.assertTrue(back.remaining() == s.remaining() && Math.abs(back.level() - s.level()) < 1.0E-6, "it saves and loads");
            Eclipse.stop(level);
            h.assertFalse(Eclipse.isActive(end), "stopped");
            h.assertTrue(Eclipse.fraction(end) == 0f, "stopped: no fraction left");
            Eclipse.start(level, 120);   // a short one: it fades out over its last ticks
        });
        h.runAfterDelay(150, () -> {
            float f = Eclipse.fraction(end);
            h.assertTrue(f > 0f && f <= 34f / EclipseState.FADE, "it fades out with the ticks it has left (about 30), was " + f);
        });
        h.runAfterDelay(185, () -> {
            h.assertFalse(Eclipse.isActive(end), "a 120-tick eclipse is over after 120 ticks");
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------- the Ender Dragon

    /** A 3x3 obsidian tower at (x, z), 6 tall, capped with bedrock; returns its pillar (absolute). */
    private static DragonRework.Pillar tower(GameTestHelper h, int x, int z, boolean crystal) {
        for (int y = 1; y <= 6; y++) {
            for (int dx = -1; dx <= 1; dx++) {
                for (int dz = -1; dz <= 1; dz++) {
                    h.setBlock(new BlockPos(x + dx, y, z + dz), Blocks.OBSIDIAN);
                }
            }
        }
        h.setBlock(new BlockPos(x, 7, z), Blocks.BEDROCK);
        if (crystal) {
            h.spawn(EntityType.END_CRYSTAL, new Vec3(x + 0.5, 8, z + 0.5));
        }
        BlockPos abs = h.absolutePos(new BlockPos(x, 7, z));
        return new DragonRework.Pillar(abs.getX(), abs.getZ(), 1, abs.getY());
    }

    @GameTest(template = ARENA, timeoutTicks = 400, batch = "endboss_dragon")
    public void dragonSecondPhaseOnceAtHalfHealth(GameTestHelper h) {
        ServerLevel level = h.getLevel(), end = end(h);
        Eclipse.stop(level);
        DragonRework.Pillar a = tower(h, 6, 6, true), b = tower(h, 25, 25, false);
        EnderDragon d = h.spawn(EntityType.ENDER_DRAGON, new Vec3(16, 14, 16));
        d.setNoAi(true);   // stays put: a NoAI dragon keeps its second phase's world changes, without attacks
        DragonRework.setPillars(d, List.of(a, b));
        h.runAfterDelay(5, () -> {
            h.assertFalse(DragonRework.phaseTwo(d), "above half health: first phase");
            h.assertFalse(Eclipse.isActive(end), "no eclipse yet");
            d.setHealth(d.getMaxHealth() * 0.5f - 1f);
        });
        h.runAfterDelay(8, () -> {
            h.assertTrue(DragonRework.phaseTwo(d), "at half health its second phase begins");
            h.assertTrue(Eclipse.isActive(end), "its second phase starts an eclipse");
            DragonRework.state(d).crystalTimer = 1;   // the 40 s regrowth, now
        });
        h.runAfterDelay(12, () -> {
            List<EndCrystal> onB = level.getEntitiesOfClass(EndCrystal.class,
                    new AABB(b.x() - 2, b.height() - 1, b.z() - 2, b.x() + 3, b.height() + 20, b.z() + 3));
            h.assertTrue(onB.size() == 1, "a crystal regrows on the bare tower top, found " + onB.size());
            d.setHealth(d.getMaxHealth());   // healed above half: the second phase stays, and doesn't start twice
        });
        h.runAfterDelay(240, () -> {
            for (DragonRework.Pillar p : List.of(a, b)) {
                BlockPos top = new BlockPos(p.x(), p.height() + DragonRework.TOWER_STEPS, p.z());
                h.assertTrue(level.getBlockState(top.below()).is(Blocks.OBSIDIAN), "the tower grew 10 blocks of obsidian");
                h.assertTrue(level.getBlockState(top).is(Blocks.BEDROCK), "its bedrock cap rose with it");
                List<EndCrystal> crystals = level.getEntitiesOfClass(EndCrystal.class, new AABB(top).inflate(2, 3, 2));
                h.assertTrue(crystals.size() == 1, "its crystal was carried up, found " + crystals.size());
                h.assertTrue(crystals.get(0).getY() >= top.getY() + 0.9, "the crystal sits on the new top");
            }
            h.assertTrue(DragonRework.state(d).towerSteps == DragonRework.TOWER_STEPS, "towers stop at 10");
            h.assertTrue(DragonRework.phaseTwo(d), "still enraged");
            h.assertTrue(Eclipse.isActive(end), "the eclipse lasts while it lives");
            d.discard();
            Eclipse.stop(level);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_beam")
    public void lightBeamWarnsThenBurnsAndBlinds(GameTestHelper h) {
        floor(h, 12);
        IronGolem golem = h.spawn(EntityType.IRON_GOLEM, new Vec3(5.5, 1, 5.5));
        golem.setNoAi(true);
        Pig aside = h.spawn(EntityType.PIG, new Vec3(9.5, 1, 9.5));   // off the beam's line: untouched
        aside.setNoAi(true);
        Vec3 g = golem.position();
        DragonLightBeam beam = DragonLightBeam.fire(h.getLevel(), g.add(0, 12, 0), g, null);
        float max = golem.getMaxHealth();
        h.runAfterDelay(DragonLightBeam.WARNING - 4, () -> {
            h.assertTrue(golem.getHealth() == max, "the warning line doesn't hurt");
            h.assertTrue(beam.end().y < -11, "the beam reaches down to the ground");
        });
        h.runAfterDelay(DragonLightBeam.WARNING + 3, () -> {
            h.assertTrue(golem.getHealth() <= max - DragonLightBeam.DAMAGE + 0.5f, "the beam hits for 10, health " + golem.getHealth());
            MobEffectInstance blind = golem.getEffect(MobEffects.BLINDNESS);
            h.assertTrue(blind != null && blind.getDuration() > 100, "and blinds for 6 s");
        });
        h.runAfterDelay(DragonLightBeam.WARNING + DragonLightBeam.FIRING + 3, () -> {
            h.assertTrue(golem.getHealth() <= max - 2 * DragonLightBeam.DAMAGE + 0.5f, "every half second: twice in its 1 s");
            h.assertTrue(aside.getHealth() == aside.getMaxHealth() && !aside.hasEffect(MobEffects.BLINDNESS), "only what is in it");
            h.assertTrue(beam.isRemoved(), "then it is gone");
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------- the Monolith
    // It stands at the middle of the 32 x 32 arena on a stone floor (y 0); its eye 2 looks north (-z), eye 1 east.

    private static final Vec3 CENTRE = new Vec3(16.5, 1, 16.5);

    private static Monolith monolith(GameTestHelper h) {
        return h.spawn(EndEntities.MONOLITH, CENTRE);
    }

    private static <T extends net.minecraft.world.entity.Mob> T still(GameTestHelper h, EntityType<T> type, Vec3 at) {
        T e = h.spawn(type, at);
        e.setNoAi(true);
        return e;
    }

    private static void clearHands(GameTestHelper h) {
        h.getLevel().getEntitiesOfClass(MonolithHand.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(48)).forEach(e -> e.discard());
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_stare")
    public void monolithStarePetrifies(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        Pig target = still(h, EntityType.PIG, new Vec3(16.5, 1, 2.5));
        // does the gear agent's Petrify work yet? (a stub does nothing; then only the call is checked)
        Pig probe = still(h, EntityType.PIG, new Vec3(2.5, 1, 30.5));
        Petrify.freeze(probe, 40, true);
        boolean petrifyWorks = Petrify.isFrozen(probe);
        h.runAfterDelay(2, () -> {
            m.wakeFor(target);
            m.holdActions(100000);   // no hands: just the stare
            h.assertTrue(m.startStare(target), "an eye sees the pig");
            h.assertTrue(m.stareEye() == 2, "the north eye stares at the pig to its north, not " + m.stareEye());
            h.assertFalse(m.sees(0, target) || m.sees(1, target) || m.sees(3, target), "only the north eye can see it");
        });
        h.runAfterDelay(2 + 45, () -> {
            MobEffectInstance slow = target.getEffect(MobEffects.MOVEMENT_SLOWDOWN);
            h.assertTrue(slow != null && slow.getAmplifier() >= 1, "Slowness builds while it stares");
            h.assertTrue(m.petrifyCalls() == 0, "not petrified before 4 s");
        });
        h.runAfterDelay(2 + Monolith.STARE_PETRIFY + 3, () -> {
            h.assertTrue(m.petrifyCalls() == 1, "4 s of unbroken stare petrifies");
            if (petrifyWorks) {
                h.assertTrue(Petrify.isFrozen(target), "the stared-at pig is encased in obsidian");
            }
            h.assertTrue(m.stareTarget() < 0, "then the stare ends");
            h.assertTrue(m.eyeShut(2), "and that eye shuts to rest");
            m.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_stare_break")
    public void monolithStareBrokenByCover(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        Pig target = still(h, EntityType.PIG, new Vec3(16.5, 1, 2.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(target);
            m.holdActions(100000);
            m.startStare(target);
        });
        h.runAfterDelay(50, () -> {   // a wall goes up between them before 4 s
            for (int x = 10; x <= 23; x++) {
                for (int y = 1; y <= 16; y++) {
                    h.setBlock(new BlockPos(x, y, 6), Blocks.OBSIDIAN);
                }
            }
        });
        h.runAfterDelay(130, () -> {
            h.assertTrue(m.petrifyCalls() == 0, "breaking line of sight escapes the stare");
            h.assertTrue(m.stareTarget() < 0, "the stare is over");
            m.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_stare_circle")
    public void monolithStareBrokenByCirclingTheCorner(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        Pig target = still(h, EntityType.PIG, new Vec3(16.5, 1, 2.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(target);
            m.holdActions(100000);
            m.startStare(target);
        });
        h.runAfterDelay(55, () -> {   // round the corner to the east side before the north eye is done
            h.assertTrue(m.stareEye() == 2 && m.stareProgress() > 0.5f, "the north eye was halfway there: " + m.stareProgress());
            Vec3 east = h.absoluteVec(new Vec3(30.5, 1, 16.5));
            target.teleportTo(east.x, east.y, east.z);
        });
        h.runAfterDelay(55 + Monolith.STARE_GRACE + 4, () -> {
            h.assertTrue(m.stareEye() != 2, "the north eye lost it");
            h.assertTrue(m.eyeShut(2), "and shut to rest");
            h.assertTrue(m.sees(1, target) && !m.sees(2, target), "the east eye sees it now, the north one can't");
            m.holdStares(0);   // let it look again (its hands stay still)
        });
        h.runAfterDelay(55 + Monolith.STARE_GRACE + 30, () -> {
            h.assertTrue(m.stareEye() == 1, "the east eye takes over: " + m.stareEye());
            h.assertTrue(m.stareProgress() < 0.6f, "and starts over: " + m.stareProgress());
            h.assertTrue(m.petrifyCalls() == 0, "not petrified yet: circling bought time");
            m.discard();
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_solid")
    public void monolithIsSolidAndHasLedges(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerLevel level = h.getLevel();
        Vec3 c = h.absoluteVec(CENTRE);
        h.runAfterDelay(2, () -> {
            h.assertTrue(m.getBbWidth() >= 7f && m.getBbHeight() >= 17f, "its box holds every mass");
            AABB inBase = new AABB(c.x - 0.3, c.y + 0.5, c.z - 0.3, c.x + 0.3, c.y + 1.5, c.z + 0.3);
            h.assertFalse(level.noCollision(inBase), "you can't walk into its footing");
            AABB inHead = new AABB(c.x + 2.0, c.y + 11, c.z - 0.3, c.x + 2.4, c.y + 12, c.z + 0.3);
            h.assertFalse(level.noCollision(inHead), "or its eye stone");
            AABB beside = new AABB(c.x + 3.0, c.y + 11, c.z - 0.3, c.x + 3.4, c.y + 12, c.z + 0.3);
            h.assertTrue(level.noCollision(beside), "but the air beside it is free");
            var parts = level.getEntities((net.minecraft.world.entity.Entity) null, inBase.inflate(1), e -> e instanceof MonolithPart);
            h.assertTrue(!parts.isEmpty() && parts.get(0).getId() == m.getId(), "its parts are found (and answer to its id)");
            // an armour stand dropped over the eye stone's ledge lands on it; one dropped on the fallen step lands there
            for (Vec3 at : new Vec3[]{new Vec3(16.5 + 2.27, 18.5, 16.5), new Vec3(16.5 + 3.05, 4, 16.5 + 1.4)}) {
                h.spawn(EntityType.ARMOR_STAND, at);
            }
        });
        h.runAfterDelay(70, () -> {
            List<ArmorStand> stands = level.getEntitiesOfClass(ArmorStand.class, m.getBoundingBox().inflate(2));
            h.assertTrue(stands.size() == 2, "two armour stands");
            for (ArmorStand stand : stands) {
                double y = stand.getY() - c.y;
                h.assertTrue(Math.abs(y - 13.5) < 0.05 || Math.abs(y - 1.0) < 0.05, "they stand on its ledges, one is at " + y);
                h.assertTrue(m.onPole(stand), "on the pole");
                stand.discard();
            }
            m.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_slam")
    public void monolithHandRisesAndSlams(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem g = still(h, EntityType.IRON_GOLEM, new Vec3(16.5, 1, 3.5));
        int hit = MonolithHand.TELEGRAPH + MonolithHand.RISE + MonolithHand.STRIKE_HIT;
        h.runAfterDelay(2, () -> {
            m.wakeFor(g);
            m.holdActions(100000);
            m.startSlam(h.getLevel(), g);
            h.assertTrue(m.handCalls(MonolithHand.SLAM) == 1 && m.hands().size() == 1, "a slam hand");
            MonolithHand hand = m.hands().get(0);
            double d = Math.sqrt(hand.distanceToSqr(g));
            h.assertTrue(Math.abs(d - MonolithHand.SLAM_REACH) < 0.6, "it rises 6 blocks from its prey: " + d);
            h.assertTrue(hand.state() == MonolithHand.S_TELEGRAPH, "the floor cracks first");
        });
        h.runAfterDelay(2 + MonolithHand.TELEGRAPH + 3, () -> {
            h.assertTrue(m.hands().get(0).state() == MonolithHand.S_RISE, "then it bursts up");
            h.assertTrue(g.getHealth() == g.getMaxHealth(), "not hit yet");
        });
        h.runAfterDelay(2 + hit + 3, () -> {
            float lost = g.getMaxHealth() - g.getHealth();
            h.assertTrue(lost >= MonolithHand.SLAM_DAMAGE * 0.9f, "the slam lands on it: " + lost);
        });
        h.runAfterDelay(2 + hit + 40, () -> {
            h.assertTrue(m.hands().isEmpty() && h.getLevel().getEntitiesOfClass(MonolithHand.class, m.getBoundingBox().inflate(20)).isEmpty(),
                    "and sinks away");
            m.discard();
            g.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_grab")
    public void monolithHandGrabsCrushesAndThrows(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem g = still(h, EntityType.IRON_GOLEM, new Vec3(16.5, 1, 6.5));
        Vec3 start = h.absoluteVec(new Vec3(16.5, 1, 6.5));
        int caught = MonolithHand.GRAB_TELEGRAPH + MonolithHand.RISE;
        h.runAfterDelay(2, () -> {
            m.wakeFor(g);
            m.holdActions(100000);
            m.startGrab(h.getLevel(), g);
        });
        h.runAfterDelay(2 + caught + MonolithHand.CLOSE + 4, () -> {
            MonolithHand hand = m.hands().get(0);
            h.assertTrue(hand.victim() == g, "the golem stood on the cracks: caught");
            h.assertTrue(g.getY() > start.y + 3.5, "lifted up in the fist: " + (g.getY() - start.y));
        });
        h.runAfterDelay(2 + caught + MonolithHand.CLOSE + MonolithHand.HOLD - 2, () -> {
            float lost = g.getMaxHealth() - g.getHealth();
            h.assertTrue(lost >= MonolithHand.CRUSH_DAMAGE * 3, "crushed: " + lost);
        });
        h.runAfterDelay(2 + caught + MonolithHand.CLOSE + MonolithHand.HOLD + MonolithHand.THROW + 2, () -> {
            h.assertTrue(m.hands().isEmpty() || m.hands().get(0).victim() == null, "then thrown");
            Vec3 c = h.absoluteVec(CENTRE);
            h.assertTrue(g.getDeltaMovement().horizontalDistance() > 0.1 || g.position().distanceTo(c) > start.distanceTo(c),
                    "away from the Monolith");
            m.discard();
            g.discard();
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_grab_escape")
    public void monolithGrabCanBeEscapedOrDodged(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem g = still(h, EntityType.IRON_GOLEM, new Vec3(16.5, 1, 6.5));
        Pig dodger = still(h, EntityType.PIG, new Vec3(30.5, 1, 16.5));
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5, 1, 1.5));
        int caught = MonolithHand.GRAB_TELEGRAPH + MonolithHand.RISE;
        h.runAfterDelay(2, () -> {
            m.wakeFor(g);
            m.holdActions(100000);
            m.startGrab(h.getLevel(), g);
            m.startGrab(h.getLevel(), dodger);
        });
        h.runAfterDelay(10, () -> {   // the pig steps off its ring of cracks in time
            Vec3 away = h.absoluteVec(new Vec3(30.5, 1, 20.5));
            dodger.teleportTo(away.x, away.y, away.z);
        });
        h.runAfterDelay(2 + caught + MonolithHand.CLOSE + 2, () -> {
            MonolithHand golemHand = null;
            for (MonolithHand hand : m.hands()) {
                if (hand.victim() == g) {
                    golemHand = hand;
                } else {
                    h.assertTrue(hand.victim() == null, "the pig got away");
                }
            }
            h.assertTrue(golemHand != null, "the golem is caught");
            for (int i = 0; i < MonolithHand.ESCAPE_HITS; i++) {
                h.assertFalse(golemHand.hurt(m.damageSources().playerAttack(p), 6f), "a hand takes no damage");
            }
            h.assertTrue(golemHand.victim() == null && golemHand.state() == MonolithHand.S_SINK, "three hits and it lets go");
            m.discard();
            g.discard();
            dodger.discard();
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 400, batch = "endboss_sweep")
    public void monolithHandSweepsRoundIt(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem low = still(h, EntityType.IRON_GOLEM, new Vec3(16.5, 1, 7.5));
        // one up on a two-block pillar across the arena: the sweep passes under it
        for (int y = 1; y <= 2; y++) {
            h.setBlock(new BlockPos(25, y, 16), Blocks.STONE);
        }
        IronGolem high = still(h, EntityType.IRON_GOLEM, new Vec3(25.5, 3, 16.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(low);
            m.holdActions(100000);
            m.startSweep(h.getLevel(), low, 1);   // round from the west through the north to the east
            h.assertTrue(m.hands().size() == 1 && m.hands().get(0).kind() == MonolithHand.SWEEP, "a sweeping hand");
        });
        h.runAfterDelay(2 + MonolithHand.TELEGRAPH + MonolithHand.RISE + MonolithHand.STRIKE + 70, () -> {
            float lost = low.getMaxHealth() - low.getHealth();
            h.assertTrue(lost >= MonolithHand.SWEEP_DAMAGE * 0.4f, "the sweep caught the one on the floor: " + lost);
            h.assertTrue(high.getHealth() == high.getMaxHealth(), "not the one up on the pillar");
            m.discard();
            low.discard();
            high.discard();
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_quake")
    public void monolithQuakeShockwaveCanBeJumped(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem low = still(h, EntityType.IRON_GOLEM, new Vec3(26.5, 1, 26.5));
        h.setBlock(new BlockPos(6, 1, 26), Blocks.STONE);
        IronGolem up = still(h, EntityType.IRON_GOLEM, new Vec3(6.5, 2, 26.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(low);
            m.holdActions(100000);
            m.startQuake(h.getLevel());
            h.assertTrue(m.hands().size() == 4, "four hands, one on each side");
        });
        h.runAfterDelay(2 + MonolithHand.TELEGRAPH + MonolithHand.RISE + MonolithHand.STRIKE_HIT + 2, () ->
                h.assertTrue(m.ringActive(), "they land and the shockwave goes out"));
        h.runAfterDelay(2 + MonolithHand.TELEGRAPH + MonolithHand.RISE + MonolithHand.STRIKE_HIT + 30, () -> {
            float lost = low.getMaxHealth() - low.getHealth();
            h.assertTrue(lost >= Monolith.QUAKE_DAMAGE * 0.5f, "the ring hits the one on the floor: " + lost);
            h.assertTrue(up.getHealth() == up.getMaxHealth(), "not the one a block up");
            m.discard();
            low.discard();
            up.discard();
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 300, batch = "endboss_shrug")
    public void monolithWakesAndShrugsYouOffItsLedges(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5, 1, 4.5));
        h.runAfterDelay(15, () -> {
            h.assertTrue(m.isAwake(), "a player walking up wakes it");
            m.holdActions(100000);
            Vec3 ledge = h.absoluteVec(new Vec3(16.5 + 2.15, 1 + 13.5, 16.5));
            p.teleportTo(ledge.x, ledge.y, ledge.z);
            p.setOnGround(true);
        });
        h.runAfterDelay(20, () -> h.assertTrue(m.onPole(p), "standing on the eye stone's ledge"));
        h.runAfterDelay(15 + 100 + Monolith.SHRUG_WARN + 6, () -> {
            h.assertTrue(m.shrugs() == 1, "it shrugs");
            h.assertTrue(p.getHealth() < p.getMaxHealth(), "and throws you off (4 damage)");
            m.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 100, batch = "endboss_eye")
    public void monolithEyesAreItsWeakSpots(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5, 1, 1.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(p);
            m.holdActions(100000);
            MonolithPart head = m.part("head").orElseThrow(), base = m.part("base").orElseThrow();
            Vec3 eye = m.eyePos(2);   // the north eye
            Arrow atEye = new Arrow(h.getLevel(), eye.x, eye.y, eye.z - 1.2, new ItemStack(Items.ARROW), null);
            atEye.setDeltaMovement(0, 0, 2.0);
            float before = m.getHealth();
            head.hurt(m.damageSources().arrow(atEye, p), 10f);
            float eyeDamage = before - m.getHealth();
            h.assertTrue(m.eyeHits() == 1 && m.eyeShut(2), "a hit eye flinches shut");
            m.invulnerableTime = 0;
            Vec3 low = m.position().add(0, 1, -3.7);
            Arrow atBody = new Arrow(h.getLevel(), low.x, low.y, low.z, new ItemStack(Items.ARROW), null);
            atBody.setDeltaMovement(0, 0, 2.0);
            before = m.getHealth();
            base.hurt(m.damageSources().arrow(atBody, p), 10f);
            float bodyDamage = before - m.getHealth();
            h.assertTrue(bodyDamage > 0 && eyeDamage > bodyDamage * 3, "an eye takes far more than the stone: " + eyeDamage + " vs " + bodyDamage);
            m.invulnerableTime = 0;
            before = m.getHealth();
            m.hurt(m.damageSources().playerAttack(p), 10f);
            float melee = before - m.getHealth();
            h.assertTrue(melee > bodyDamage * 1.5f, "projectiles on the stone do half: melee " + melee + ", arrow " + bodyDamage);
            h.assertTrue(m.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR) == 20, "armour 20");
            m.discard();
            h.succeed();
        });
    }

    private static int obolisks(GameTestHelper h) {
        return h.getLevel().getEntitiesOfClass(Obolisk.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(40), Obolisk::isAlive).size();
    }

    private static int brutes(GameTestHelper h) {
        return h.getLevel().getEntitiesOfClass(MonolithBrute.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(40),
                MonolithBrute::isAlive).size();
    }

    @GameTest(template = ARENA, timeoutTicks = 400, batch = "endboss_summon")
    public void monolithSummonsAtItsThresholds(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5, 1, 4.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(p);
            m.holdActions(100000);   // no hands or stares, but the threshold summons still come
            m.hurt(m.damageSources().playerAttack(p), 300f);
            h.assertTrue(m.getHealth() < m.getMaxHealth() * 0.66f && m.getHealth() > m.getMaxHealth() * 0.33f,
                    "below 66%: " + m.getHealth());
        });
        h.runAfterDelay(2 + Monolith.SUMMON_AT + 12, () -> {
            h.assertTrue(m.summonCalls() == 2, "2 at 66%, asked for " + m.summonCalls());
            if (obolisks(h) + brutes(h) > 0) {
                h.assertTrue(obolisks(h) == 1 && brutes(h) == 1, "an Obolisk and, in place of the other, a Monolith Brute: "
                        + obolisks(h) + " / " + brutes(h));
            }
            m.invulnerableTime = 0;
            m.hurt(m.damageSources().playerAttack(p), 300f);
            h.assertTrue(m.getHealth() < m.getMaxHealth() * 0.33f, "below 33%: " + m.getHealth());
        });
        h.runAfterDelay(2 + Monolith.SUMMON_AT + 12 + Monolith.SUMMON_TICKS + Monolith.SUMMON_AT + 12, () -> {
            h.assertTrue(m.summonCalls() == 4, "2 more at 33%, asked for " + m.summonCalls());
            if (obolisks(h) + brutes(h) > 0) {
                h.assertTrue(obolisks(h) == 3 && brutes(h) == 1, "2 more Obolisks (the Brute is its second phase's): "
                        + obolisks(h) + " / " + brutes(h));
            }
            h.assertTrue(m.phase() == 3, "its last phase");
            m.discard();
            h.getLevel().getEntitiesOfClass(Obolisk.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(40)).forEach(o -> o.discard());
            h.getLevel().getEntitiesOfClass(MonolithBrute.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(40)).forEach(o -> o.discard());
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------- its serpents

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_cobra_strike")
    public void monolithCobraStrikesAtItsFoot(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        IronGolem g = still(h, EntityType.IRON_GOLEM, new Vec3(16.5 + 3.9, 1, 16.5 + 1.4));
        h.runAfterDelay(2, () -> {
            m.wakeFor(g);
            m.holdActions(100000);
            h.assertTrue(m.nearPole(g), "right at its foot");
            int k = m.strikerFor(g);
            h.assertTrue(k >= 0 && k < Monolith.GREAT, "a cobra reaches it (in the first phase the great serpent doesn't lead): " + k);
            m.startCobraStrike(h.getLevel(), k, g);
            h.assertTrue(m.cobraKind() == Monolith.COBRA_STRIKE, "the strike begins");
        });
        h.runAfterDelay(2 + Monolith.STRIKE_WARN, () ->
                h.assertTrue(g.getHealth() == g.getMaxHealth(), "the hood flares first: no bite yet"));
        h.runAfterDelay(2 + Monolith.STRIKE_WARN + Monolith.STRIKE_LUNGE + 2, () -> {
            h.assertTrue(m.strikeHits() == 1, "the cobra bites");
            h.assertTrue(g.getMaxHealth() - g.getHealth() >= Monolith.STRIKE_DAMAGE - 0.01f, "hard: " + (g.getMaxHealth() - g.getHealth()));
        });
        h.runAfterDelay(2 + Monolith.STRIKE_WARN + Monolith.STRIKE_LUNGE + Monolith.STRIKE_HOLD + Monolith.STRIKE_BACK + 3, () -> {
            h.assertTrue(m.cobraKind() == 0, "then it draws back");
            m.discard();
            g.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_cobra_spit")
    public void monolithCobraSpitsVenom(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        Pig target = still(h, EntityType.PIG, new Vec3(16.5 + 9.5, 1, 16.5 + 5.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(target);
            m.holdActions(100000);
            h.assertFalse(m.nearPole(target), "out on the arena, beyond a strike");
            m.startVenomSpit(h.getLevel(), 0, target);
        });
        h.runAfterDelay(2 + Monolith.SPIT_WARN + 50, () -> {
            h.assertTrue(m.spits() == 1, "one glob in its first phase, spat " + m.spits());
            h.assertTrue(target.hasEffect(MobEffects.POISON) && target.hasEffect(MobEffects.MOVEMENT_SLOWDOWN),
                    "the venom poisons and slows");
            m.discard();
            target.discard();
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "endboss_cobra_coil")
    public void monolithCoilSweepThrowsYouOffItsLedges(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5 + 2.15, 3, 16.5 + 0.3));   // on the plinth's east ledge
        h.runAfterDelay(2, () -> {
            m.wakeFor(p);
            m.holdActions(100000);
            m.setHealth(m.getMaxHealth() * 0.25f);
        });
        int t0 = 62;   // past the new players' spawn invulnerability
        h.runAfterDelay(t0, () -> {
            h.assertTrue(m.onPole(p), "standing on its ledge");
            m.startCoilSweep(h.getLevel());
        });
        h.runAfterDelay(t0 + Monolith.COIL_WARN + Monolith.COIL_HIT + 2, () -> {
            h.assertTrue(m.coilHits() == 1, "the coils tighten and the cobras sweep: one hit, got " + m.coilHits());
            h.assertTrue(p.getHealth() < p.getMaxHealth(), "the one on its ledge is hit");
        });
        h.runAfterDelay(t0 + Monolith.COIL_WARN + Monolith.COIL_TICKS + 3, () -> {
            h.assertTrue(m.cobraKind() == 0, "and it is over");
            h.getLevel().getEntitiesOfClass(Obolisk.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(40)).forEach(o -> o.discard());
            m.discard();
            h.getLevel().getServer().getPlayerList().remove(p);
            h.succeed();
        });
    }

    private static int count(List<ItemEntity> items, Item item) {
        return items.stream().filter(e -> e.getItem().is(item)).mapToInt(e -> e.getItem().getCount()).sum();
    }

    @GameTest(template = ARENA, timeoutTicks = 250, batch = "endboss_drops")
    public void monolithCollapsesAndDrops(GameTestHelper h) {
        floor(h, 32);
        Monolith m = monolith(h);
        ServerPlayer p = survivalPlayer(h, new Vec3(16.5, 1, 2.5));
        h.runAfterDelay(2, () -> {
            m.wakeFor(p);
            m.holdActions(100000);
            m.startSlam(h.getLevel(), p);
            m.hurt(m.damageSources().playerAttack(p), 5000f);
            h.assertTrue(m.isDeadOrDying(), "dead");
            Vec3 c = h.absoluteVec(CENTRE);
            AABB inBase = new AABB(c.x - 0.3, c.y + 0.5, c.z - 0.3, c.x + 0.3, c.y + 1.5, c.z + 0.3);
            h.assertTrue(h.getLevel().noCollision(inBase), "a dead Monolith is no longer solid");
        });
        h.runAfterDelay(2 + Monolith.DEATH_TICKS / 2, () -> {
            AABB around = m.getBoundingBox().inflate(8);
            h.assertTrue(h.getLevel().getEntitiesOfClass(ItemEntity.class, around).isEmpty(), "nothing drops while it collapses");
            h.assertTrue(h.getLevel().getEntitiesOfClass(MonolithHand.class, around).stream().allMatch(x -> x.state() == MonolithHand.S_SINK),
                    "its hands sink");
        });
        h.runAfterDelay(2 + Monolith.DEATH_TICKS + 10, () -> {
            AABB around = new AABB(h.absolutePos(BlockPos.ZERO)).expandTowards(32, 20, 32).inflate(4);
            List<ItemEntity> items = h.getLevel().getEntitiesOfClass(ItemEntity.class, around);
            h.assertTrue(count(items, EndItems.MONOLITH_EYE) == 4, "4 Monolith Eyes, got " + count(items, EndItems.MONOLITH_EYE));
            h.assertTrue(count(items, EndBlocks.METEORITE_CORE.asItem()) == 1, "a Meteorite Core");
            h.assertTrue(count(items, EndItems.MONOLITH_CREST) == 1, "always one Monolith Crest (the Bulwark's template), got "
                    + count(items, EndItems.MONOLITH_CREST));
            h.assertTrue(count(items, EndItems.OBSIDIAN_SHARD) >= 6, "its loot table (obsidian shards)");
            int xp = h.getLevel().getEntitiesOfClass(ExperienceOrb.class, around).stream().mapToInt(ExperienceOrb::getValue).sum();
            h.assertTrue(xp == Monolith.XP, "500 XP, got " + xp);
            h.assertTrue(m.isRemoved(), "the body is gone");
            items.forEach(ItemEntity::discard);
            clearHands(h);
            h.succeed();
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = "endboss_save")
    public void monolithLoadsOldSaves(GameTestHelper h) {
        CompoundTag old = new CompoundTag();   // a 0.4 Monolith: hovering hands, no eyes on the sides
        old.putDouble("HomeX", 1.5);
        old.putDouble("HomeY", 2.0);
        old.putDouble("HomeZ", 1.5);
        old.putDouble("FloorY", 1.0);
        old.putBoolean("Awake", true);
        old.putInt("Phase", 2);
        Monolith m = EndEntities.MONOLITH.create(h.getLevel());
        m.readAdditionalSaveData(old);
        h.assertTrue(m.isAwake() && m.phase() == 2 && m.home() != null, "an old save loads");
        h.succeed();
    }
}
