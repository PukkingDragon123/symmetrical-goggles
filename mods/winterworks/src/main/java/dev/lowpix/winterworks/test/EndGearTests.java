package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.end.Eclipse;
import dev.lowpix.winterworks.end.FallingMeteorite;
import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.endgear.DragonEggs;
import dev.lowpix.winterworks.endgear.Dragonling;
import dev.lowpix.winterworks.endgear.EndGlider;
import dev.lowpix.winterworks.endgear.EndPower;
import dev.lowpix.winterworks.end.MeteorImpact;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endgear.MonolithBulwarkItem;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import dev.lowpix.winterworks.endmob.EndBloomBlock;
import dev.lowpix.winterworks.registry.EndBlocks;
import dev.lowpix.winterworks.registry.EndEffects;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Chicken;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.monster.warden.Warden;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.SmithingRecipeInput;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the Living End's gear (docs/END_UPDATE.md sections 9, 11-13 and 17): petrification, the Monolith Wand
 * (petrifying, and its charge and meteorite), the
 * Monolith Bulwark, the End Glider's rules, Dragon Egg cracking and hatching, and the Dragonling. ./gradlew runGametest
 * Mock players don't tick on their own: tests call {@code doTick()} where using an item over time matters.
 */
public class EndGearTests implements FabricGameTest {

    private static void floor(GameTestHelper h) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
    }

    /** A floor with a glass fence round it, two high. */
    private static void pen(GameTestHelper h) {
        floor(h);
        for (int i = 0; i < 8; i++) {
            for (int y = 1; y <= 2; y++) {
                h.setBlock(new BlockPos(i, y, 0), Blocks.GLASS);
                h.setBlock(new BlockPos(i, y, 7), Blocks.GLASS);
                h.setBlock(new BlockPos(0, y, i), Blocks.GLASS);
                h.setBlock(new BlockPos(7, y, i), Blocks.GLASS);
            }
        }
    }

    /** A mock player at `at` (relative), facing +X. */
    @SuppressWarnings("removal")
    private static ServerPlayer player(GameTestHelper h, Vec3 at) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        Vec3 abs = h.absoluteVec(at);
        p.moveTo(abs.x, abs.y, abs.z, -90f, 0f);
        p.setYHeadRot(-90f);
        return p;
    }

    private static void leave(GameTestHelper h, ServerPlayer p) {
        h.getLevel().getServer().getPlayerList().remove(p);
    }

    private static Zombie zombie(GameTestHelper h, BlockPos at) {
        Zombie z = h.spawn(EntityType.ZOMBIE, at);
        z.setPersistenceRequired();
        return z;
    }

    /** What a mob's hit of `amount` does to a player at this difficulty. */
    private static float scaled(GameTestHelper h, float amount) {
        Difficulty d = h.getLevel().getDifficulty();
        return switch (d) {
            case PEACEFUL -> 0f;
            case EASY -> Math.min(amount / 2f + 1f, amount);
            case NORMAL -> amount;
            case HARD -> amount * 1.5f;
        };
    }

    private static Dragonling dragonling(GameTestHelper h, BlockPos at, ServerPlayer owner) {
        Dragonling d = h.spawn(EndEntities.DRAGONLING, at);
        d.setPersistenceRequired();
        if (owner != null) {
            d.tame(owner);
        }
        return d;
    }

    // ------------------------------------------------------------------------------------------------ petrification

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100)
    public void petrifiedMobIsInvulnerableAndStill(GameTestHelper h) {
        floor(h);
        Zombie z = zombie(h, new BlockPos(2, 1, 2));
        Petrify.freeze(z, 200, true);
        h.assertTrue(Petrify.isFrozen(z) && Petrify.isInvulnerable(z), "the zombie should be frozen in an invulnerable shell");
        h.assertTrue(z.getEffect(EndEffects.PETRIFIED).getAmplifier() == 0, "the wand's shell is amplifier 0");
        Vec3 start = z.position();
        float hp = z.getHealth();
        h.assertFalse(z.hurt(h.getLevel().damageSources().generic(), 8f), "an invulnerable shell takes no damage");
        h.assertTrue(z.getHealth() == hp, "health unchanged, " + z.getHealth());
        z.getNavigation().moveTo(h.absoluteVec(new Vec3(6.5, 1, 6.5)).x, z.getY(), h.absoluteVec(new Vec3(6.5, 1, 6.5)).z, 1.2);
        z.setDeltaMovement(0.4, 0.3, 0.4);   // a push and a hop: both cancelled
        h.runAfterDelay(40, () -> {
            h.assertTrue(z.position().distanceTo(start) < 0.05, "a petrified mob doesn't move, moved " + z.position().distanceTo(start));
            h.assertFalse(z.isPushable(), "a petrified mob can't be pushed");
            z.kill();   // ... but /kill still works
            h.assertFalse(z.isAlive(), "/kill gets through the shell");
            h.succeed();
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60)
    public void monolithPetrifyIsVulnerableAndShatters(GameTestHelper h) {
        floor(h);
        Zombie z = zombie(h, new BlockPos(2, 1, 2));
        Petrify.freeze(z, 20, false);
        h.assertTrue(Petrify.isFrozen(z) && !Petrify.isInvulnerable(z), "the Monolith's shell is vulnerable");
        float hp = z.getHealth();
        z.hurt(h.getLevel().damageSources().generic(), 5f);
        h.assertTrue(z.getHealth() < hp, "a vulnerable shell takes damage, health " + z.getHealth());
        Petrify.freeze(z, 10, false);   // shorter: doesn't shorten it
        h.assertTrue(z.getEffect(EndEffects.PETRIFIED).getDuration() > 15, "a shorter freeze doesn't cut it short");
        h.runAfterDelay(25, () -> {
            h.assertFalse(Petrify.isFrozen(z), "the shell shatters when the effect ends");
            h.succeed();
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void bossesArePetrifyImmune(GameTestHelper h) {
        floor(h);
        for (EntityType<?> t : List.of(EntityType.ENDER_DRAGON, EntityType.WITHER, EntityType.WARDEN, EndEntities.MONOLITH)) {
            h.assertTrue(t.is(Petrify.IMMUNE), t + " should be in winterworks:petrify_immune");
        }
        h.assertFalse(EntityType.ZOMBIE.is(Petrify.IMMUNE), "zombies can be petrified");
        Warden w = h.spawn(EntityType.WARDEN, new BlockPos(3, 1, 3));
        w.setNoAi(true);
        Petrify.freeze(w, 100, true);
        h.assertFalse(Petrify.isFrozen(w), "a boss shrugs petrification off");
        w.discard();
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------------ the wand

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void wandPetrifiesWithCooldownAndWear(GameTestHelper h) {
        floor(h);
        Zombie z = zombie(h, new BlockPos(6, 1, 3));
        z.setNoAi(true);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        ItemStack wand = new ItemStack(EndItems.MONOLITH_WAND);
        p.setItemInHand(InteractionHand.MAIN_HAND, wand);
        h.assertTrue(MonolithWandItem.target(p) == z, "the wand should aim at the zombie, got " + MonolithWandItem.target(p));
        var r = wand.getItem().use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(r.getResult().consumesAction(), "using the wand on a mob succeeds");
        h.assertTrue(Petrify.isInvulnerable(z), "the zombie is petrified (invulnerable)");
        int petrified = z.getEffect(EndEffects.PETRIFIED).getDuration();
        h.assertTrue(petrified > 150 && petrified <= MonolithWandItem.PETRIFY_TICKS, "for 8 s, " + petrified);
        h.assertTrue(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_WAND), "3 s cooldown");
        int spent = EndPower.MAX - EndPower.get(p.getItemInHand(InteractionHand.MAIN_HAND));
        h.assertTrue(spent == MonolithWandItem.PETRIFY_COST, "each petrification costs End Power, not durability: " + spent);
        h.assertFalse(p.getItemInHand(InteractionHand.MAIN_HAND).isDamageableItem(), "no durability");
        // nothing in sight: nothing happens
        p.setXRot(-90f);
        h.assertTrue(MonolithWandItem.target(p) == null, "nothing overhead");
        p.setXRot(0f);
        // bosses resist: cooldown, but no wear
        Warden w = h.spawn(EntityType.WARDEN, new BlockPos(3, 1, 6));
        w.setNoAi(true);
        p.getCooldowns().removeCooldown(EndItems.MONOLITH_WAND);
        h.assertFalse(MonolithWandItem.fire(h.getLevel(), p, InteractionHand.MAIN_HAND, w), "a boss isn't petrified");
        h.assertFalse(Petrify.isFrozen(w), "the warden stays free");
        h.assertTrue(EndPower.MAX - EndPower.get(p.getItemInHand(InteractionHand.MAIN_HAND)) == MonolithWandItem.PETRIFY_COST,
                "a resisted shot costs nothing");
        w.discard();
        leave(h, p);
        h.succeed();
    }

    /** Charges the wand `p` holds (sneaking) for `ticks` ticks of use; returns the charge reached. */
    private static float charge(GameTestHelper h, ServerPlayer p, int ticks) {
        p.setShiftKeyDown(true);
        var r = p.getMainHandItem().getItem().use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(r.getResult().consumesAction() && p.isUsingItem(), "sneaking with the wand starts a charge");
        p.setShiftKeyDown(false);
        for (int i = 0; i < ticks; i++) {
            p.doTick();
        }
        return MonolithWandItem.charge(p, 0f);
    }

    /** Clears the test's barrier walls and ceiling (an empty test is walled in) in the box between `a` and `b`. */
    private static void clearBarriers(GameTestHelper h, BlockPos a, BlockPos b) {
        for (BlockPos q : BlockPos.betweenClosed(h.absolutePos(a), h.absolutePos(b))) {
            if (h.getLevel().getBlockState(q).is(Blocks.BARRIER)) {
                h.getLevel().setBlock(q, Blocks.AIR.defaultBlockState(), 2);
            }
        }
    }

    private static List<FallingMeteorite> wandMeteors(GameTestHelper h, Vec3 near, double r) {
        return h.getLevel().getEntitiesOfClass(FallingMeteorite.class, new AABB(near, near).inflate(r), m -> m.wand() && !m.isRemoved());
    }

    /** Sneak + hold use charges the wand over 3 s; letting go early (or at nothing) fizzles: no meteor, cooldown or wear. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 200)
    public void wandChargeTimingAndEarlyRelease(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        ItemStack wand = new ItemStack(EndItems.MONOLITH_WAND);
        p.setItemInHand(InteractionHand.MAIN_HAND, wand);
        p.setXRot(20f);   // at the floor
        // without sneaking (and nothing to petrify) it does nothing
        h.assertFalse(wand.getItem().use(h.getLevel(), p, InteractionHand.MAIN_HAND).getResult().consumesAction(), "no charge unsneaked");
        h.assertFalse(p.isUsingItem(), "not charging");
        float half = charge(h, p, 30);
        h.assertTrue(Math.abs(half - 0.5f) < 0.04f, "half charged after 1.5 s, " + half);
        h.assertTrue(MonolithWandItem.CHARGE_TICKS == 60, "full charge takes 3 s");
        p.releaseUsingItem();
        Vec3 at = p.position();
        h.assertTrue(wandMeteors(h, at, 120).isEmpty(), "an early release summons nothing");
        h.assertFalse(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_WAND), "... puts it on no cooldown");
        int trickle = EndPower.MAX - EndPower.get(p.getMainHandItem());
        h.assertTrue(trickle > 0 && trickle <= 31 * MonolithWandItem.CHARGE_DRAIN, "... and costs only the charging's trickle, " + trickle);
        // one tick short of full: still a fizzle
        float almost = charge(h, p, MonolithWandItem.CHARGE_TICKS - 1);
        h.assertTrue(almost < 1f, "not yet full at 59 ticks, " + almost);
        p.releaseUsingItem();
        h.assertTrue(wandMeteors(h, at, 120).isEmpty(), "59 ticks is still too early");
        // full, but aimed at the empty sky: nothing in reach, it fizzles (the test's barrier ceiling opened over the player)
        clearBarriers(h, new BlockPos(1, 2, 3), new BlockPos(1, 60, 3));
        p.setXRot(-90f);
        float full = charge(h, p, MonolithWandItem.CHARGE_TICKS + 5);
        h.assertTrue(full >= 1f, "fully charged, " + full);
        p.releaseUsingItem();
        h.assertTrue(wandMeteors(h, at, 120).isEmpty(), "with nothing in reach it fizzles");
        h.assertFalse(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_WAND), "and costs no cooldown");
        int spent = EndPower.MAX - EndPower.get(p.getMainHandItem());
        h.assertTrue(spent <= (31 + 60 + 61) * MonolithWandItem.CHARGE_DRAIN, "or more than the charging's trickle, " + spent);
        leave(h, p);
        h.succeed();
    }

    /**
     * A full charge released at the floor summons a meteorite onto the aimed block: it lands there, hurts, burns and
     * throws back what's near but spares its caster, lights the ground (and the light fades), digs a scorched crater
     * (mobGriefing) or leaves the blocks alone (no mobGriefing); 16 s cooldown and 1200 End Power. Its own batch: the
     * blast and the game rule touch nothing else.
     */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 200, batch = "endgear_wand_meteor")
    public void wandSummonsMeteoriteOnTarget(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        clearBarriers(h, new BlockPos(-3, -3, -3), new BlockPos(19, 14, 19));   // open sky for the meteor
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                for (int y = -2; y <= 0; y++) {
                    h.setBlock(new BlockPos(x, y, z), Blocks.STONE);
                }
            }
        }
        ServerPlayer p = player(h, new Vec3(1.5, 1, 8.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(EndItems.MONOLITH_WAND));
        p.setXRot((float) Math.toDegrees(Math.atan2(p.getEyeHeight(), 5.0)));   // at the floor 5 blocks ahead
        var aim = MonolithWandItem.aim(p);
        h.assertTrue(aim.getType() == net.minecraft.world.phys.HitResult.Type.BLOCK, "aiming at the floor");
        Vec3 target = MonolithWandItem.landing(level, aim);
        h.assertTrue(target.distanceTo(h.absoluteVec(new Vec3(6.5, 1, 8.5))) < 1.2, "the aim lands 5 blocks ahead, " + target);
        Zombie z = EntityType.ZOMBIE.create(level);
        z.moveTo(target.x + 1.5, target.y, target.z, 0f, 0f);
        z.setNoAi(true);
        z.setPersistenceRequired();
        level.addFreshEntity(z);
        Zombie far = EntityType.ZOMBIE.create(level);
        far.moveTo(target.x + 1.0, target.y, target.z + 7.5, 0f, 0f);
        far.setNoAi(true);
        level.addFreshEntity(far);
        float full = charge(h, p, MonolithWandItem.CHARGE_TICKS);
        h.assertTrue(full >= 1f, "fully charged after 3 s, " + full);
        p.releaseUsingItem();
        List<FallingMeteorite> ms = wandMeteors(h, target, 120);
        h.assertTrue(ms.size() == 1, "one meteorite summoned, " + ms.size());
        FallingMeteorite m = ms.get(0);
        h.assertTrue(m.flying() && m.getY() > target.y + 20, "it starts high in the sky, " + m.position());
        h.assertTrue(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_WAND)
                && p.getCooldowns().getCooldownPercent(EndItems.MONOLITH_WAND, 0f) > 0.99f, "16 s cooldown");
        h.assertTrue(MonolithWandItem.METEOR_COOLDOWN == 320, "of 320 ticks");
        int spent = EndPower.MAX - EndPower.get(p.getMainHandItem());
        h.assertTrue(spent >= MonolithWandItem.METEOR_COST && spent <= MonolithWandItem.METEOR_COST + 61 * MonolithWandItem.CHARGE_DRAIN,
                "it costs 1200 End Power (and the charging's trickle), " + spent);
        h.assertTrue(MeteorImpact.WAND_DAMAGE == 12f, "12 damage at the heart of the blast");
        Vec3 pv = p.getDeltaMovement();
        for (int i = 0; i < 300 && m.flying(); i++) {
            m.tick();
        }
        h.assertFalse(m.flying(), "it lands");
        h.assertTrue(m.impact().distanceTo(target) < 1.5, "on the target: " + m.impact() + " vs " + target);
        h.assertTrue(z.getHealth() < z.getMaxHealth() - 6f, "the blast hurts what's near, " + z.getHealth());
        h.assertTrue(z.isOnFire(), "... sets it burning");
        h.assertTrue(z.getDeltaMovement().x > 0.3 && z.getDeltaMovement().y > 0.2, "... and throws it back, " + z.getDeltaMovement());
        h.assertTrue(far.getHealth() == far.getMaxHealth(), "beyond the blast nothing happens");
        h.assertTrue(p.getDeltaMovement().distanceTo(pv) < 1e-6 && !p.isOnFire(), "its caster, in the blast, is spared");
        BlockPos hit = BlockPos.containing(target.x, target.y - 0.5, target.z);
        int dug = 0, magma = 0, lights = 0;
        for (BlockPos q : BlockPos.betweenClosed(hit.offset(-3, -2, -3), hit.offset(3, 3, 3))) {
            var s = level.getBlockState(q);
            dug += q.getY() <= hit.getY() && s.isAir() ? 1 : 0;
            magma += s.is(Blocks.MAGMA_BLOCK) ? 1 : 0;
            lights += s.is(EndBlocks.IMPACT_LIGHT) ? 1 : 0;
        }
        h.assertTrue(dug >= 6 && magma == 1, "a scorched crater with a magma heart (mobGriefing), dug " + dug + ", magma " + magma);
        h.assertTrue(lights >= 1, "a flash of light where it struck");
        // no mobGriefing: the next one leaves the blocks alone (the rule is put back in the same tick)
        GameRules.BooleanValue grief = level.getGameRules().getRule(GameRules.RULE_MOBGRIEFING);
        boolean was = grief.get();
        grief.set(false, level.getServer());
        try {
            p.getCooldowns().removeCooldown(EndItems.MONOLITH_WAND);
            p.setYRot(0f);   // turned to face +Z, well away from the first crater
            p.setYHeadRot(0f);
            var aim2 = MonolithWandItem.aim(p);
            Vec3 t2 = MonolithWandItem.landing(level, aim2);
            BlockPos h2 = BlockPos.containing(t2.x, t2.y - 0.5, t2.z);
            h.assertTrue(level.getBlockState(h2).is(Blocks.STONE), "aimed at untouched stone, " + level.getBlockState(h2));
            java.util.Map<BlockPos, net.minecraft.world.level.block.state.BlockState> before = new java.util.HashMap<>();
            for (BlockPos q : BlockPos.betweenClosed(h2.offset(-2, -1, -2), h2.offset(2, 0, 2))) {
                before.put(q.immutable(), level.getBlockState(q));
            }
            h.assertTrue(MonolithWandItem.summon(level, p, InteractionHand.MAIN_HAND), "a second meteorite");
            FallingMeteorite m2 = wandMeteors(h, t2, 120).stream().filter(FallingMeteorite::flying).findFirst().orElseThrow();
            for (int i = 0; i < 300 && m2.flying(); i++) {
                m2.tick();
            }
            h.assertFalse(m2.flying(), "the second lands too");
            int changed = 0;
            for (var e : before.entrySet()) {
                changed += level.getBlockState(e.getKey()) == e.getValue() ? 0 : 1;
            }
            h.assertTrue(changed == 0, "without mobGriefing no blocks change, " + changed);
        } finally {
            grief.set(was, level.getServer());
        }
        // the light fades by itself
        h.runAfterDelay(30, () -> {
            int left = 0;
            for (BlockPos q : BlockPos.betweenClosed(hit.offset(-5, -2, -5), hit.offset(5, 4, 5))) {
                left += level.getBlockState(q).is(EndBlocks.IMPACT_LIGHT) ? 1 : 0;
            }
            h.assertTrue(left == 0, "the flash fades away, " + left + " left");
            z.discard();
            far.discard();
            m.discard();
            leave(h, p);
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------------ the Bulwark

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100)
    public void bulwarkReflectsHalfTheBlockedHit(GameTestHelper h) {
        floor(h);
        IronGolem z = h.spawn(EntityType.IRON_GOLEM, new BlockPos(3, 1, 3));   // no armour
        z.setNoAi(true);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(EndItems.MONOLITH_BULWARK));
        p.startUsingItem(InteractionHand.OFF_HAND);
        for (int i = 0; i < 6; i++) {
            p.doTick();
        }
        h.assertTrue(p.isBlocking(), "the player should be blocking with the offhand Bulwark");
        h.runAfterDelay(62, () -> {   // past a new player's spawn invulnerability (the server ticks it down)
            h.assertTrue(p.isBlocking(), "still blocking");
            float hp = p.getHealth(), zhp = z.getHealth();
            float hit = 8f, dealt = scaled(h, hit);
            p.hurt(h.getLevel().damageSources().mobAttack(z), hit);
            h.assertTrue(p.getHealth() == hp, "a blocked hit does no damage, health " + p.getHealth());
            if (dealt > 0) {
                float lost = zhp - z.getHealth();
                h.assertTrue(Math.abs(lost - dealt * MonolithBulwarkItem.REFLECT) < 0.01f,
                        "half of the blocked " + dealt + " goes back at the attacker, it lost " + lost);
                int spent = EndPower.MAX - EndPower.get(p.getOffhandItem());
                h.assertTrue(spent == (1 + (int) dealt) * MonolithBulwarkItem.POWER_PER_POINT,
                        "the Bulwark spends End Power for what a vanilla shield would wear: " + spent);
            }
            leave(h, p);
            h.succeed();
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void bulwarkShockwaveOnSneakBlock(GameTestHelper h) {
        floor(h);
        h.setBlock(new BlockPos(3, 1, 5), Blocks.DIRT);
        Pig near = h.spawn(EntityType.PIG, new BlockPos(4, 1, 3));
        Pig far = h.spawn(EntityType.PIG, new BlockPos(7, 1, 7));
        near.setNoAi(true);
        far.setNoAi(true);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(EndItems.MONOLITH_BULWARK));
        float nearHp = near.getHealth(), farHp = far.getHealth();
        // blocking without sneaking: no shockwave
        EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(near.getHealth() == nearHp && !p.getCooldowns().isOnCooldown(EndItems.MONOLITH_BULWARK), "no shockwave unless sneaking");
        p.stopUsingItem();
        p.setShiftKeyDown(true);
        EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(p.isUsingItem(), "it still raises the shield");
        h.assertTrue(Math.abs(nearHp - near.getHealth() - MonolithBulwarkItem.DAMAGE) < 0.01f,
                "the shockwave deals 5.1, the near pig lost " + (nearHp - near.getHealth()));
        h.assertTrue(near.getDeltaMovement().x > 0.5, "and throws it back hard, " + near.getDeltaMovement());
        h.assertTrue(far.getHealth() == farHp, "a pig 7 blocks away is out of range");
        h.assertTrue(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_BULWARK), "5 s cooldown");
        h.assertTrue(EndPower.MAX - EndPower.get(p.getMainHandItem()) == MonolithBulwarkItem.SHOCKWAVE_COST, "a shockwave costs End Power");
        h.assertBlockPresent(Blocks.DIRT, new BlockPos(3, 1, 5));
        leave(h, p);
        h.succeed();
    }

    @SuppressWarnings("unchecked")
    private static <I extends net.minecraft.world.item.crafting.RecipeInput> Recipe<I> recipe(GameTestHelper h, String id) {
        RecipeHolder<?> r = h.getLevel().getRecipeManager().byKey(Winterworks.id(id)).orElse(null);
        h.assertTrue(r != null, "recipe " + id);
        return (Recipe<I>) r.value();
    }

    /** A vanilla shield, the Monolith Crest and a Monolith Plate make the Bulwark; old saves' Obsidian Shields are shields. */
    @GameTest(template = EMPTY_STRUCTURE)
    public void theCrestMakesABulwarkFromAShield(GameTestHelper h) {
        ItemStack p = new ItemStack(EndItems.MONOLITH_PLATE);
        Recipe<SmithingRecipeInput> bulwark = recipe(h, "monolith_bulwark_smithing");
        ItemStack worn = new ItemStack(Items.SHIELD);
        worn.setDamageValue(200);
        worn.set(DataComponents.BASE_COLOR, net.minecraft.world.item.DyeColor.RED);
        SmithingRecipeInput in = new SmithingRecipeInput(new ItemStack(EndItems.MONOLITH_CREST), worn, p.copy());
        h.assertTrue(bulwark.matches(in, h.getLevel()), "the Monolith's crest, a vanilla shield and a plate in a smithing table");
        ItemStack out = bulwark.assemble(in, h.getLevel().registryAccess());
        h.assertTrue(out.is(EndItems.MONOLITH_BULWARK) && EndPower.get(out) == EndPower.MAX,
                "make the Bulwark, at full End Power (the shield's wear doesn't carry over): " + EndPower.get(out));
        h.assertFalse(out.has(DataComponents.DAMAGE) || out.has(DataComponents.BASE_COLOR), "nor its wear or banner colour, " + out.getComponents());
        h.assertFalse(bulwark.matches(new SmithingRecipeInput(p.copy(), worn, p.copy()), h.getLevel()), "not without the crest");
        h.assertFalse(bulwark.matches(new SmithingRecipeInput(new ItemStack(EndItems.MONOLITH_CREST), new ItemStack(Items.IRON_INGOT), p.copy()),
                h.getLevel()), "not without a shield");
        // the Obsidian Shield is gone: an old save's loads as a vanilla shield
        net.minecraft.nbt.CompoundTag tag = new net.minecraft.nbt.CompoundTag();
        tag.putString("id", "winterworks:obsidian_shield");
        tag.putInt("count", 1);
        ItemStack loaded = ItemStack.parseOptional(h.getLevel().registryAccess(), tag);
        h.assertTrue(loaded.is(Items.SHIELD), "an old save's Obsidian Shield loads as a shield, got " + loaded);
        h.assertFalse(net.minecraft.core.registries.BuiltInRegistries.ITEM.keySet().contains(Winterworks.id("obsidian_shield")),
                "the item itself is gone (only its alias is left)");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60)
    public void bulwarkBlocksAWiderArcAndShovesHarder(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(3.5, 1, 3.5));   // facing +x
        p.setGameMode(GameType.SURVIVAL);
        Zombie flank = zombie(h, new BlockPos(2, 1, 6)), back = zombie(h, new BlockPos(0, 1, 3));   // ~117 degrees, behind
        flank.setNoAi(true);
        back.setNoAi(true);
        Pig pig = h.spawn(EntityType.PIG, new Vec3(3.5, 1, 3.5 + 5.3));
        pig.setNoAi(true);
        DamageSource fromFlank = h.getLevel().damageSources().mobAttack(flank), fromBack = h.getLevel().damageSources().mobAttack(back);
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
        p.startUsingItem(InteractionHand.OFF_HAND);
        for (int i = 0; i < 6; i++) {
            p.doTick();
        }
        h.assertTrue(p.isBlocking(), "blocking with a vanilla shield");
        h.assertFalse(p.isDamageSourceBlocked(fromFlank), "a vanilla shield doesn't cover a blow from 117 degrees round");
        p.stopUsingItem();
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(EndItems.MONOLITH_BULWARK));
        p.startUsingItem(InteractionHand.OFF_HAND);
        for (int i = 0; i < 6; i++) {
            p.doTick();
        }
        h.assertTrue(p.isBlocking(), "blocking with the Bulwark");
        h.assertTrue(p.isDamageSourceBlocked(fromFlank), "the Bulwark does");
        h.assertFalse(p.isDamageSourceBlocked(fromBack), "but not one from straight behind");
        p.stopUsingItem();
        float hp = pig.getHealth();
        p.setShiftKeyDown(true);
        EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.OFF_HAND);
        h.assertTrue(Math.abs(hp - pig.getHealth() - MonolithBulwarkItem.DAMAGE) < 0.01f,
                "its shockwave reaches 5.3 blocks (a radius of 6) and deals 5.1: lost " + (hp - pig.getHealth()));
        h.assertTrue(p.getCooldowns().isOnCooldown(EndItems.MONOLITH_BULWARK), "5 s cooldown");
        leave(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------------ the glider

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20)
    public void gliderGlidesAloneAndFliesWithAnElytra(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(3.5, 4, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setOnGround(false);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(EndItems.END_GLIDER));
        // alone: hold use in the air to hang-glide; free flight needs an Elytra
        p.startFallFlying();
        h.assertFalse(EndGlider.freeFlight(p), "no Elytra: no free flight");
        p.stopFallFlying();
        h.assertTrue(EndGlider.canHangGlide(p) && !EndGlider.hangGliding(p), "in the air with it: holding use would glide");
        EndItems.END_GLIDER.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(EndGlider.hangGliding(p) && EndGlider.inUse(p) && !EndGlider.boosting(p), "holding use: hang-gliding");
        p.fallDistance = 6f;
        p.setDeltaMovement(0, -0.2, 0.3);
        h.assertTrue(EndGlider.travel(p), "the glider carries the player");
        h.assertTrue(p.fallDistance == 0f, "no fall damage in a steady glide");
        p.fallDistance = 6f;
        p.setDeltaMovement(0, -1.2, 0.3);
        EndGlider.travel(p);
        h.assertTrue(p.fallDistance > 0f, "a steep dive still counts as a fall");
        p.stopUsingItem();
        p.setOnGround(true);
        h.assertFalse(EndGlider.canHangGlide(p), "not on the ground");
        p.setOnGround(false);
        // with an Elytra: free flight
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.ELYTRA));
        h.assertFalse(EndGlider.freeFlight(p), "not fall-flying: no free flight");
        p.startFallFlying();
        h.assertTrue(EndGlider.freeFlight(p), "fall-flying on an Elytra with the glider in hand: free flight");
        h.assertFalse(EndGlider.canHangGlide(p), "free flight, not hang-gliding");
        p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(EndItems.END_GLIDER));
        h.assertTrue(EndGlider.freeFlight(p), "the off hand works too");
        // with an Elytra the glider only beats its wings: one press, one push along the look, then a cooldown
        p.setXRot(-20f);
        p.setDeltaMovement(p.getLookAngle().scale(0.5));
        double before = p.getDeltaMovement().length();
        EndItems.END_GLIDER.use(h.getLevel(), p, InteractionHand.OFF_HAND);
        h.assertTrue(Math.abs(p.getDeltaMovement().length() - before - EndGlider.BEAT) < 1e-3, "a beat pushes " + EndGlider.BEAT);
        h.assertTrue(p.getCooldowns().isOnCooldown(EndItems.END_GLIDER), "then the wings need a moment");
        h.assertTrue(EndGlider.charge(p.getOffhandItem()) == EndGlider.MAX_CHARGE - EndGlider.BEAT_COST,
                "a beat spends charge, " + EndGlider.charge(p.getOffhandItem()));
        h.assertTrue(EndGlider.boosting(p), "the beat shows (sigils flare)");
        h.assertFalse(EndGlider.travel(p), "free flight is the Elytra's own physics");
        Vec3 fast = EndGlider.beat(new Vec3(0, 0, 1.1), new Vec3(0, 0, 1));
        h.assertTrue(Math.abs(fast.length() - EndGlider.BEAT_CAP) < 1e-6, "beats can't push past " + EndGlider.BEAT_CAP);
        Vec3 dive = EndGlider.beat(new Vec3(0, -2.0, 0), new Vec3(0, 0, 1));
        h.assertTrue(dive.length() >= 2.0 - 1e-6, "a beat never slows a faster dive");
        h.assertFalse(EndItems.END_GLIDER.isValidRepairItem(p.getOffhandItem(), new ItemStack(Items.PHANTOM_MEMBRANE)),
                "no repair with phantom membrane: it runs on charge");

        // hang-gliding: momentum. Level flight settles slow (about 0.32 blocks/tick, a 5:1 glide), far below the old 0.6
        Vec3 level = new Vec3(0, 0, 0), look0 = new Vec3(0, 0, 1);
        for (int i = 0; i < 400; i++) {
            level = EndGlider.glide(level, look0);
        }
        h.assertTrue(level.horizontalDistance() > 0.28 && level.horizontalDistance() < 0.36, "level glide ~0.32, got " + level);
        h.assertTrue(level.y < -0.04 && level.y > -0.09, "sinks gently, got " + level.y);
        // a dive builds speed, capped
        Vec3 down = new Vec3(0, -Math.sin(Math.toRadians(40)), Math.cos(Math.toRadians(40)));
        Vec3 d = level;
        for (int i = 0; i < 300; i++) {
            d = EndGlider.glide(d, down);
        }
        h.assertTrue(d.horizontalDistance() > 0.6 && d.horizontalDistance() <= EndGlider.MAX_GLIDE + 1e-6, "dive speed, got " + d);
        // pulling up after the dive zooms you higher on that speed, then the wings stall and you sink again
        Vec3 upLook = new Vec3(0, Math.sin(Math.toRadians(35)), Math.cos(Math.toRadians(35)));
        double y = 0, peak = 0;
        Vec3 z = d;
        for (int i = 0; i < 160; i++) {
            z = EndGlider.glide(z, upLook);
            y += z.y;
            peak = Math.max(peak, y);
        }
        h.assertTrue(peak > 2.5, "a zoom climb of a few blocks, got " + peak);
        h.assertTrue(z.horizontalDistance() < EndGlider.STALL && z.y < 0, "then it stalls and sinks: " + z);
        // steering follows the look with momentum (it swings round, not instantly)
        Vec3 turn = level;
        for (int i = 0; i < 3; i++) {
            turn = EndGlider.glide(turn, new Vec3(1, 0, 0));
        }
        h.assertTrue(turn.x > 0.02 && turn.z > turn.x, "turns gradually: " + turn);
        leave(h, p);
        h.succeed();
    }

    /** A survival mock player in the air at (3.5, 4, 3.5) with a fresh glider in the main hand. */
    private static ServerPlayer glider(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(3.5, 4, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setOnGround(false);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(EndItems.END_GLIDER));
        return p;
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20)
    public void gliderRunsOnChargeAndRechargesOnlyInTheEnd(GameTestHelper h) {
        ServerPlayer p = glider(h);
        ItemStack g = p.getMainHandItem();
        h.assertTrue(EndGlider.charge(g) == EndGlider.MAX_CHARGE, "a new glider is fully charged");
        h.assertFalse(g.isDamageableItem(), "no durability: it runs on End Power");
        h.assertTrue(g.getItem().isBarVisible(g) && g.getItem().getBarWidth(g) == 13, "a full charge bar");
        int color = g.getItem().getBarColor(g);
        h.assertTrue((color & 0xFF) > ((color >> 8) & 0xFF) && ((color >> 16) & 0xFF) > ((color >> 8) & 0xFF),
                "the bar is purple, " + Integer.toHexString(color));
        // gliding drains it
        EndItems.END_GLIDER.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(EndGlider.hangGliding(p), "gliding");
        EndGlider.update(p, g, 20, 0.3);
        h.assertTrue(EndGlider.charge(g) == EndGlider.MAX_CHARGE - 20 * EndGlider.HANG_DRAIN, "a second of gliding drains it, "
                + EndGlider.charge(g));
        h.assertTrue(EndGlider.MAX_CHARGE / EndGlider.HANG_DRAIN / 20 / 60.0 > 7, "minutes of flight from a full charge");
        // not carrying, outside the End: no recharge
        p.stopUsingItem();
        int before = EndGlider.charge(g);
        EndGlider.update(p, g, 200, 0.0);
        h.assertTrue(EndGlider.charge(g) == before, "no recharge outside the End");
        // flat: no gliding, and the bar is empty
        EndGlider.setCharge(g, 0);
        h.assertFalse(EndGlider.canHangGlide(p), "at 0 charge it can't glide");
        EndItems.END_GLIDER.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertFalse(EndGlider.hangGliding(p), "use does nothing when flat");
        h.assertTrue(EndPower.depleted(g) && !g.isEmpty(), "run flat it is Depleted, and the glider is still there");
        h.assertTrue(g.getItem().getBarColor(g) == EndPower.DEPLETED_BAR, "a dim bar");
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.ELYTRA));
        p.startFallFlying();
        h.assertFalse(EndGlider.freeFlight(p), "flat: no wing beats on an Elytra either");
        p.stopFallFlying();
        p.setItemSlot(EquipmentSlot.CHEST, ItemStack.EMPTY);
        leave(h, p);

        // in the End, in the inventory: empty to full in about 30 minutes (36000 ticks)
        ServerLevel end = h.getLevel().getServer().getLevel(Level.END);
        h.assertTrue(end != null, "the End is loaded");
        ServerPlayer q = glider(h);   // (the End's level is passed in: mock players don't change dimension)
        ItemStack e = q.getMainHandItem();
        EndGlider.setCharge(e, 1);   // all but flat (a flat one is Depleted, and only a repair brings it back)
        q.getInventory().setItem(5, e.copy());
        q.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        ItemStack bag = q.getInventory().getItem(5);
        EndGlider.update(q, bag, end, 18000, 0.0);
        h.assertTrue(Math.abs(EndGlider.chargeFraction(bag) - 0.5f) < 0.01f, "half charged after 15 minutes, " + EndGlider.chargeFraction(bag));
        EndGlider.update(q, bag, end, 18000, 0.0);
        h.assertTrue(EndGlider.charge(bag) == EndGlider.MAX_CHARGE, "full after 30 minutes");
        // through the item's own inventory tick (every STEP ticks of game time)
        EndGlider.setCharge(bag, 100);
        h.succeedWhen(() -> {
            bag.inventoryTick(end, q, 5, false);
            h.assertTrue(EndGlider.charge(bag) >= 100 + EndGlider.STEP, "the inventory tick recharges it, " + EndGlider.charge(bag));
            leave(h, q);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20)
    public void gliderOverheatsWhenFlownTooFast(GameTestHelper h) {
        // the heat rules: only above the line, faster builds more, cools slower or landed
        h.assertTrue(EndGlider.heatStep(0f, 0.40, true, false, false) == 0f, "below 0.45 alone: no heat");
        float slow = EndGlider.heatStep(0f, 0.55, true, false, false), fast = EndGlider.heatStep(0f, 0.75, true, false, false);
        h.assertTrue(slow > 0f && fast > slow, "faster builds more, " + slow + " < " + fast);
        h.assertTrue(EndGlider.heatStep(0f, 0.9, true, true, false) == 0f, "on an Elytra the line is 1.0");
        h.assertTrue(EndGlider.heatStep(0f, 1.3, true, true, false) > 0f, "an Elytra over 1.0 heats");
        h.assertTrue(EndGlider.heatStep(0.5f, 0.9, false, false, false) < 0.5f, "not carrying: it cools");
        h.assertTrue(EndGlider.heatStep(0.5f, 0.0, false, false, true) < EndGlider.heatStep(0.5f, 0.0, false, false, false),
                "landed cools faster");
        int ticks = 0;
        for (float heat = 0f; heat < 1f && ticks < 2000; ticks++) {
            heat = EndGlider.heatStep(heat, EndGlider.MAX_GLIDE, true, false, false);
        }
        h.assertTrue(ticks > 60 && ticks < 200, "a flat-out dive overheats in a few seconds, took " + ticks + " ticks");

        ServerPlayer p = glider(h);
        ItemStack g = p.getMainHandItem();
        EndItems.END_GLIDER.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(EndGlider.hangGliding(p), "gliding");
        EndGlider.update(p, g, 20, 0.3);
        h.assertTrue(EndGlider.heat(g) == 0f, "a gentle glide stays cool");
        EndGlider.update(p, g, 40, 0.7);
        h.assertTrue(EndGlider.heat(g) > 0.2f && !EndGlider.overheated(g), "a fast dive warms it, " + EndGlider.heat(g));
        EndGlider.update(p, g, 200, 0.7);
        h.assertTrue(EndGlider.overheated(g) && EndGlider.heat(g) >= 1f, "100%: overheated");
        h.assertTrue(p.isOnFire() && p.getRemainingFireTicks() >= 60, "and you burn, " + p.getRemainingFireTicks());
        h.assertFalse(p.isUsingItem() || EndGlider.inUse(p), "the glider cuts out");
        h.assertFalse(EndGlider.canHangGlide(p), "it can't be used while overheated");
        EndGlider.update(p, g, 100, 0.0);
        h.assertTrue(EndGlider.overheated(g) && EndGlider.heat(g) > EndGlider.COOLED, "still cooling, " + EndGlider.heat(g));
        p.setOnGround(true);
        EndGlider.update(p, g, 200, 0.0);
        h.assertFalse(EndGlider.overheated(g), "usable again at 40%, " + EndGlider.heat(g));
        p.setOnGround(false);
        h.assertTrue(EndGlider.canHangGlide(p), "and it glides again");
        p.clearFire();
        leave(h, p);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20)
    public void endBulbRechargesEveryGlider(GameTestHelper h) {
        ServerPlayer p = glider(h);
        EndGlider.setCharge(p.getMainHandItem(), 1);
        ItemStack second = new ItemStack(EndItems.END_GLIDER);
        EndGlider.setCharge(second, EndGlider.MAX_CHARGE - 1000);
        p.getInventory().setItem(7, second);
        ItemStack wand = new ItemStack(EndItems.MONOLITH_WAND), broken = new ItemStack(EndItems.MONOLITH_BULWARK);
        EndPower.set(wand, 2000);
        EndPower.set(broken, 0);
        p.getInventory().setItem(8, wand);
        p.getInventory().setItem(9, broken);
        ItemStack bulb = new ItemStack(EndItems.END_BULB);
        bulb.finishUsingItem(h.getLevel(), p);
        h.assertTrue(Math.abs(EndGlider.chargeFraction(p.getMainHandItem()) - 0.25f) < 1e-3f, "a quarter, anywhere, "
                + EndGlider.chargeFraction(p.getMainHandItem()));
        h.assertTrue(EndGlider.charge(p.getInventory().getItem(7)) == EndGlider.MAX_CHARGE, "every glider, capped at full");
        h.assertTrue(EndPower.get(p.getInventory().getItem(8)) == 9000 + 2000, "every End item: the wand too");
        h.assertTrue(EndPower.depleted(p.getInventory().getItem(9)), "but not a Depleted one");
        h.assertTrue(p.hasEffect(EndEffects.END_GLOW), "and it still glows");
        leave(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------------ End Power

    private static boolean saysDepleted(ItemStack s) {
        List<net.minecraft.network.chat.Component> lines = new java.util.ArrayList<>();
        s.getItem().appendHoverText(s, net.minecraft.world.item.Item.TooltipContext.EMPTY, lines,
                net.minecraft.world.item.TooltipFlag.NORMAL);
        return lines.stream().anyMatch(c -> c.getContents() instanceof net.minecraft.network.chat.contents.TranslatableContents t
                && t.getKey().equals("item.winterworks.end_power.depleted"));
    }

    /** Every End item runs on End Power: no durability, a purple bar, and the old wear is power now. */
    @GameTest(template = EMPTY_STRUCTURE)
    public void everyEndItemRunsOnEndPower(GameTestHelper h) {
        for (var item : List.of(EndItems.END_GLIDER, EndItems.MONOLITH_WAND, EndItems.MONOLITH_BULWARK)) {
            ItemStack s = new ItemStack(item);
            h.assertTrue(EndPower.is(s) && !s.isDamageableItem(), item + " runs on End Power, not durability");
            h.assertTrue(EndPower.get(s) == EndPower.MAX && s.getItem().getBarWidth(s) == 13, item + " starts full");
            h.assertFalse(saysDepleted(s), item + " isn't Depleted");
        }
        // old saves: durability becomes the same share of power, the glider's old charge carries over
        ItemStack old = new ItemStack(EndItems.MONOLITH_BULWARK);
        old.set(DataComponents.DAMAGE, 840);   // half of its old 1680
        h.assertTrue(EndPower.get(old) == EndPower.MAX / 2, "a half-worn old Bulwark has half its power, " + EndPower.get(old));
        EndPower.normalize(old);
        h.assertTrue(!old.has(DataComponents.DAMAGE) && old.get(EndEffects.END_POWER) == EndPower.MAX / 2, "and is rewritten as power");
        ItemStack oldWand = new ItemStack(EndItems.MONOLITH_WAND);
        oldWand.set(DataComponents.DAMAGE, 32);
        h.assertTrue(EndPower.get(oldWand) == EndPower.MAX * 3 / 4, "an old wand 32 of 128 worn: 75%");
        ItemStack oldGlider = new ItemStack(EndItems.END_GLIDER);
        oldGlider.set(EndEffects.GLIDER_CHARGE, 9000);
        h.assertTrue(EndPower.get(oldGlider) == 9000, "an old glider's charge carries over");
        ItemStack freshOld = new ItemStack(EndItems.MONOLITH_BULWARK);
        h.assertTrue(EndPower.get(freshOld) == EndPower.MAX, "an unworn old Bulwark: full");
        h.succeed();
    }

    /** At 0 an End item breaks: Depleted, still there, unusable, its effects stopped, a dim bar and a dark tooltip. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100)
    public void endItemsBreakIntoDepletedNotDeleted(GameTestHelper h) {
        floor(h);
        // the wand: the last petrification empties it
        Zombie z = zombie(h, new BlockPos(6, 1, 3));
        z.setNoAi(true);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        ItemStack wand = new ItemStack(EndItems.MONOLITH_WAND);
        EndPower.set(wand, MonolithWandItem.PETRIFY_COST);
        p.setItemInHand(InteractionHand.MAIN_HAND, wand);
        h.assertTrue(MonolithWandItem.fire(h.getLevel(), p, InteractionHand.MAIN_HAND, z), "its last charge petrifies");
        ItemStack held = p.getMainHandItem();
        h.assertTrue(held.is(EndItems.MONOLITH_WAND) && EndPower.depleted(held), "the wand is Depleted, not destroyed");
        h.assertTrue(held.getItem().getBarWidth(held) == 13 && held.getItem().getBarColor(held) == EndPower.DEPLETED_BAR, "a dim bar");
        h.assertTrue(saysDepleted(held), "a Depleted tooltip");
        p.getCooldowns().removeCooldown(EndItems.MONOLITH_WAND);
        Zombie z2 = zombie(h, new BlockPos(6, 1, 4));
        z2.setNoAi(true);
        p.setShiftKeyDown(true);
        h.assertFalse(held.getItem().use(h.getLevel(), p, InteractionHand.MAIN_HAND).getResult().consumesAction(), "no charging");
        h.assertFalse(p.isUsingItem(), "not charging");
        p.setShiftKeyDown(false);
        h.assertFalse(held.getItem().use(h.getLevel(), p, InteractionHand.MAIN_HAND).getResult().consumesAction(), "no petrifying");
        h.assertFalse(Petrify.isFrozen(z2), "the second zombie stays free");
        // the Bulwark: its shockwave empties it, and then it won't rise
        Pig pig = h.spawn(EntityType.PIG, new Vec3(3.5, 1, 3.5));
        pig.setNoAi(true);
        ItemStack bulwark = new ItemStack(EndItems.MONOLITH_BULWARK);
        EndPower.set(bulwark, MonolithBulwarkItem.SHOCKWAVE_COST);
        p.setItemInHand(InteractionHand.OFF_HAND, bulwark);
        p.setShiftKeyDown(true);
        float hp = pig.getHealth();
        EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.OFF_HAND);
        h.assertTrue(pig.getHealth() < hp, "its last shockwave goes off");
        h.assertTrue(EndPower.depleted(p.getOffhandItem()) && p.getOffhandItem().is(EndItems.MONOLITH_BULWARK), "and it is Depleted");
        h.assertFalse(p.isUsingItem() && p.getUseItem().is(EndItems.MONOLITH_BULWARK), "it drops from the guard");
        p.getCooldowns().removeCooldown(EndItems.MONOLITH_BULWARK);
        hp = pig.getHealth();
        h.assertFalse(EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.OFF_HAND).getResult().consumesAction(),
                "Depleted, it won't rise");
        h.assertFalse(p.isUsingItem(), "no blocking");
        h.assertTrue(pig.getHealth() == hp, "and no shockwave");
        p.setShiftKeyDown(false);
        p.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);
        // the glider: flown flat, it lets go and is Depleted
        ServerPlayer g = glider(h);
        ItemStack gl = g.getMainHandItem();
        EndGlider.setCharge(gl, 10);
        EndItems.END_GLIDER.use(h.getLevel(), g, InteractionHand.MAIN_HAND);
        h.assertTrue(EndGlider.hangGliding(g), "gliding");
        EndGlider.update(g, gl, 20, 0.3);
        h.assertTrue(EndPower.depleted(gl) && g.getMainHandItem() == gl, "flown flat, the glider is Depleted but still in hand");
        h.assertFalse(EndGlider.hangGliding(g) || EndGlider.canHangGlide(g), "and won't carry you");
        leave(h, g);
        // a fresh Bulwark: a blocked hit empties it (past a new player's spawn invulnerability)
        ItemStack shield = new ItemStack(EndItems.MONOLITH_BULWARK);
        EndPower.set(shield, 50);
        p.setItemInHand(InteractionHand.OFF_HAND, shield);
        p.startUsingItem(InteractionHand.OFF_HAND);
        for (int i = 0; i < 6; i++) {
            p.doTick();
        }
        h.runAfterDelay(62, () -> {
            h.assertTrue(p.isBlocking(), "blocking with the shield");
            p.hurt(h.getLevel().damageSources().mobAttack(z), 8f);   // the petrified zombie, still before it
            ItemStack s = p.getOffhandItem();
            if (scaled(h, 8f) >= 3f) {   // (a hit under 3 wears no shield, vanilla's rule)
                h.assertTrue(s.is(EndItems.MONOLITH_BULWARK) && EndPower.depleted(s), "the hit spends its last power: Depleted, kept");
                h.assertFalse(p.isBlocking(), "and it drops from the guard");
            }
            EndPower.set(s, 0);
            h.assertFalse(EndItems.MONOLITH_BULWARK.use(h.getLevel(), p, InteractionHand.OFF_HAND).getResult().consumesAction(),
                    "Depleted, it won't rise again");
            z.discard();
            z2.discard();
            pig.discard();
            leave(h, p);
            h.succeed();
        });
    }

    /** Each End item's own material repairs it, in an anvil or clicked onto it: a quarter a unit (plates a half, an eye all). */
    @GameTest(template = EMPTY_STRUCTURE)
    public void endItemsRepairWithTheirOwnMaterials(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(3.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.giveExperienceLevels(30);
        var menu = new net.minecraft.world.inventory.AnvilMenu(0, p.getInventory(),
                net.minecraft.world.inventory.ContainerLevelAccess.NULL);
        ItemStack broken = new ItemStack(EndItems.MONOLITH_BULWARK);
        EndPower.set(broken, 0);
        menu.getSlot(0).set(broken.copy());
        menu.getSlot(1).set(new ItemStack(EndItems.OBSIDIAN_SHARD));
        ItemStack out = menu.getSlot(2).getItem();
        h.assertTrue(out.is(EndItems.MONOLITH_BULWARK) && !EndPower.depleted(out) && EndPower.get(out) == EndPower.MAX / 4,
                "one shard in an anvil: Depleted no more, a quarter of its power, " + EndPower.get(out));
        h.assertTrue(menu.getCost() == 1, "one level a unit, " + menu.getCost());
        menu.getSlot(1).set(new ItemStack(EndItems.OBSIDIAN_SHARD, 6));
        out = menu.getSlot(2).getItem();
        h.assertTrue(EndPower.get(out) == EndPower.MAX && menu.getCost() == 4, "four shards fill it (cost " + menu.getCost() + ")");
        menu.getSlot(2).onTake(p, out);
        h.assertTrue(menu.getSlot(1).getItem().getCount() == 2, "and only four are used, " + menu.getSlot(1).getItem());
        menu.getSlot(0).set(broken.copy());
        menu.getSlot(1).set(new ItemStack(EndItems.END_POLLEN, 4));
        h.assertTrue(menu.getSlot(2).getItem().isEmpty(), "End Pollen repairs nothing");
        menu.getSlot(0).set(ItemStack.EMPTY);
        menu.getSlot(1).set(ItemStack.EMPTY);
        // each item's own material
        Object[][] cases = {{EndItems.MONOLITH_BULWARK, EndItems.MONOLITH_PLATE, 0.5f}, {EndItems.MONOLITH_BULWARK, EndItems.OBSIDIAN_SHARD, 0.25f},
                {EndItems.END_GLIDER, EndItems.ENDERFLY_WING, 0.25f}, {EndItems.MONOLITH_WAND, EndItems.MONOLITH_EYE, 1f}};
        for (Object[] c : cases) {
            var item = (net.minecraft.world.item.Item) c[0];
            var mat = (net.minecraft.world.item.Item) c[1];
            ItemStack s = new ItemStack(item);
            EndPower.set(s, 0);
            h.assertTrue(EndPower.repairFraction(s, new ItemStack(mat)) == (float) c[2], item + " takes " + mat);
            h.assertTrue(EndPower.repairFraction(s, new ItemStack(EndItems.END_POLLEN)) == 0f, item + ": pollen doesn't repair it");
            // clicked onto it in an inventory (right click)
            ItemStack m = new ItemStack(mat, 2);
            h.assertTrue(item.overrideOtherStackedOnMe(s, m, null, net.minecraft.world.inventory.ClickAction.SECONDARY, p,
                    net.minecraft.world.entity.SlotAccess.NULL), "clicking " + mat + " onto " + item + " repairs it");
            h.assertTrue(!EndPower.depleted(s) && Math.abs(EndPower.fraction(s) - Math.min(1f, (float) c[2])) < 1e-3f && m.getCount() == 1,
                    item + ": one unit's worth, " + EndPower.fraction(s));
        }
        // a Depleted item needs a repair first: the End won't bring it back by itself
        ServerLevel end = h.getLevel().getServer().getLevel(Level.END);
        ItemStack flat = new ItemStack(EndItems.MONOLITH_WAND);
        EndPower.set(flat, 0);
        EndPower.tick(p, flat, end, 2400, false);
        h.assertTrue(EndPower.depleted(flat) && EndPower.get(flat) == 0, "a Depleted wand takes no recharge in the End");
        EndPower.repair(flat, new ItemStack(EndItems.MONOLITH_EYE), 1);
        h.assertTrue(EndPower.usable(flat) && EndPower.get(flat) == EndPower.MAX, "a Monolith Eye restores it fully");
        leave(h, p);
        h.succeed();
    }

    /** In the End, End items recharge slowly (30 min from empty); under an eclipse fast (full in 2 minutes). Own batch. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "endgear_eclipse_power")
    public void eclipseRechargesEndItemsFast(GameTestHelper h) {
        ServerLevel level = h.getLevel(), end = level.getServer().getLevel(Level.END);
        h.assertTrue(end != null, "the End is loaded");
        Eclipse.stop(level);
        ServerPlayer p = player(h, new Vec3(3.5, 1, 3.5));
        ItemStack shield = new ItemStack(EndItems.MONOLITH_BULWARK), wand = new ItemStack(EndItems.MONOLITH_WAND);
        EndPower.set(shield, 1);
        EndPower.set(wand, 1);
        p.getInventory().setItem(3, shield);
        p.getInventory().setItem(4, wand);
        EndPower.tick(p, shield, level, 1200, false);
        h.assertTrue(EndPower.get(shield) == 1, "no recharge outside the End");
        EndPower.tick(p, shield, end, 1200, false);
        h.assertTrue(EndPower.get(shield) == 1 + 1200 * EndPower.PASSIVE, "slowly in the End, " + EndPower.get(shield));
        EndPower.tick(p, shield, end, 1200, true);
        h.assertTrue(EndPower.get(shield) == 1 + 1200 * EndPower.PASSIVE, "not while in use");
        Eclipse.start(level, 6000);
        try {
            h.assertTrue(EndPower.rate(end) == EndPower.ECLIPSE && EndPower.ECLIPSE >= 10 * EndPower.PASSIVE, "an eclipse: fast");
            EndPower.tick(p, wand, end, 2400, false);
            h.assertTrue(EndPower.get(wand) == EndPower.MAX, "under an eclipse an empty wand is full in 2 minutes");
            EndPower.set(shield, 1);
            EndPower.tick(p, shield, end, 1200, false);
            h.assertTrue(Math.abs(EndPower.fraction(shield) - 0.5f) < 0.01f, "half in a minute, " + EndPower.fraction(shield));
            // through the item's own inventory tick (every STEP ticks of game time)
            EndPower.set(shield, 100);
        } finally {
            Eclipse.stop(level);
        }
        Eclipse.start(level, 6000);
        h.succeedWhen(() -> {
            shield.inventoryTick(end, p, 3, false);
            h.assertTrue(EndPower.get(shield) >= 100 + EndPower.STEP * EndPower.ECLIPSE, "the inventory tick recharges it, " + EndPower.get(shield));
            Eclipse.stop(level);
            leave(h, p);
        });
    }

    // ------------------------------------------------------------------------------------------------ pollen and stew

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60)
    public void shearingAnOpenBloomDropsPollen(GameTestHelper h) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                h.setBlock(new BlockPos(x, 0, z), EndBlocks.END_GRASS_BLOCK);
            }
        }
        ServerLevel level = h.getLevel();
        BlockPos at = new BlockPos(4, 1, 4), abs = h.absolutePos(at);
        ServerPlayer p = player(h, new Vec3(4.5, 1, 2.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
        BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(abs), Direction.UP, abs, false);
        level.setBlockAndUpdate(abs, EndBlocks.END_BLOOM.defaultBlockState().setValue(EndBloomBlock.OPEN, true)
                .setValue(EndBloomBlock.BULB, true));
        level.getBlockState(abs).useItemOn(p.getMainHandItem(), level, p, InteractionHand.MAIN_HAND, hit);
        h.assertFalse(EndItems.END_POLLEN.components().has(DataComponents.FOOD), "End Pollen can't be eaten");
        h.succeedWhen(() -> {
            int pollen = 0, bulbs = 0;
            for (ItemEntity it : level.getEntitiesOfClass(ItemEntity.class, new AABB(abs).inflate(2))) {
                pollen += it.getItem().is(EndItems.END_POLLEN) ? it.getItem().getCount() : 0;
                bulbs += it.getItem().is(EndItems.END_BULB) ? it.getItem().getCount() : 0;
            }
            h.assertTrue(pollen >= 1 && pollen <= 2 && bulbs == 1, "a bulb and 1-2 pollen, got " + bulbs + " / " + pollen);
            for (ItemEntity it : level.getEntitiesOfClass(ItemEntity.class, new AABB(abs).inflate(2))) {
                it.discard();
            }
            leave(h, p);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20, batch = "endgear_stew")
    public void stewOfEclipseFeastsOnlyUnderTheEclipse(GameTestHelper h) {
        ServerLevel level = h.getLevel(), end = level.getServer().getLevel(Level.END);
        h.assertTrue(end != null, "the End is loaded");
        RecipeHolder<?> recipe = level.getRecipeManager().byKey(dev.lowpix.winterworks.Winterworks.id("stew_of_eclipse")).orElse(null);
        h.assertTrue(recipe != null && recipe.value().getResultItem(level.registryAccess()).is(EndItems.STEW_OF_ECLIPSE),
                "a shapeless recipe for the stew");
        h.assertTrue(recipe.value().getIngredients().size() == 3, "pollen, chorus fruit and a bowl");
        // a weak stew outside an eclipse: Regeneration I for 5 s, the bowl back
        Eclipse.stop(level);
        ServerPlayer p = player(h, new Vec3(3.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        ItemStack left = new ItemStack(EndItems.STEW_OF_ECLIPSE).finishUsingItem(end, p);
        h.assertTrue(left.is(Items.BOWL), "the bowl comes back, " + left);
        MobEffectInstance regen = p.getEffect(MobEffects.REGENERATION);
        h.assertTrue(regen != null && regen.getAmplifier() == 0 && regen.getDuration() <= 100, "Regeneration I for 5 s");
        h.assertFalse(p.hasEffect(MobEffects.DAMAGE_BOOST), "no feast outside the eclipse");
        var food = EndItems.STEW_OF_ECLIPSE.components().get(DataComponents.FOOD);
        h.assertTrue(food != null && food.nutrition() == 6 && food.canAlwaysEat(), "a stew: 6 hunger, always edible");
        p.removeAllEffects();
        // under the eclipse: the boss-fight feast for 3 minutes
        Eclipse.start(level, 1000);
        left = new ItemStack(EndItems.STEW_OF_ECLIPSE).finishUsingItem(end, p);
        Eclipse.stop(level);
        h.assertTrue(left.is(Items.BOWL), "the bowl comes back");
        Object[][] want = {{MobEffects.DAMAGE_BOOST, 1}, {MobEffects.DAMAGE_RESISTANCE, 1}, {MobEffects.REGENERATION, 1},
                {MobEffects.MOVEMENT_SPEED, 1}, {MobEffects.JUMP, 1}, {MobEffects.ABSORPTION, 3}, {MobEffects.FIRE_RESISTANCE, 0}};
        for (Object[] w : want) {
            @SuppressWarnings("unchecked")
            MobEffectInstance e = p.getEffect((net.minecraft.core.Holder<net.minecraft.world.effect.MobEffect>) w[0]);
            h.assertTrue(e != null && e.getAmplifier() == (int) w[1] && e.getDuration() > 3500, "feast: " + w[0] + " " + e);
        }
        h.assertTrue(p.getAbsorptionAmount() >= 15f, "Absorption IV: 16 extra hearts' worth, " + p.getAbsorptionAmount());
        leave(h, p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------------ the Dragon Egg

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void dragonEggCracksOnItsWayBack(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(3.5, 1, 3.5));
        Vec3 at = h.absoluteVec(new Vec3(5.5, 2, 5.5));
        ItemEntity egg = new ItemEntity(h.getLevel(), at.x, at.y, at.z, new ItemStack(Items.DRAGON_EGG));
        egg.setThrower(p);
        h.getLevel().addFreshEntity(egg);
        Vec3 land = DragonEggs.landing(h.getLevel(), egg);
        h.assertTrue(Math.abs(land.x - p.getX()) < 0.01 && Math.abs(land.z - p.getZ()) < 0.01 && land.y > p.getEyeY(),
                "it comes back above its thrower, " + land);
        DragonEggs.comeBack(h.getLevel(), egg);
        h.assertTrue(DragonEggs.cracks(egg.getItem()) == 1, "first crack");
        DragonEggs.comeBack(h.getLevel(), egg);
        h.assertTrue(DragonEggs.cracks(egg.getItem()) == 2, "second crack");
        h.assertFalse(DragonEggs.fromVoid(egg), "only the End's void brings eggs back");
        egg.discard();
        leave(h, p);

        // in the End: falling out of the world brings it back over the exit portal (the mixin on onBelowWorld)
        ServerLevel end = h.getLevel().getServer().getLevel(Level.END);
        h.assertTrue(end != null, "the End is loaded");
        ItemEntity lost = new ItemEntity(end, 30.5, 70, 30.5, new ItemStack(Items.DRAGON_EGG));
        end.addFreshEntity(lost);
        lost.setPos(30.5, end.getMinBuildHeight() - 100, 30.5);
        lost.checkBelowWorld();
        h.assertFalse(lost.isRemoved(), "the egg isn't lost to the void");
        h.assertTrue(DragonEggs.cracks(lost.getItem()) == 1, "it came back with a crack");
        h.assertTrue(lost.getY() > end.getMinBuildHeight() && Math.abs(lost.getX() - 0.5) < 0.01 && Math.abs(lost.getZ() - 0.5) < 0.01,
                "above the exit portal, at " + lost.position());
        lost.discard();
        ItemEntity stone = new ItemEntity(end, 30.5, end.getMinBuildHeight() - 100, 30.5, new ItemStack(Items.STONE));
        end.addFreshEntity(stone);
        stone.checkBelowWorld();
        h.assertTrue(stone.isRemoved(), "anything else is lost as usual");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100)
    public void thirdCrackHatchesADragonling(GameTestHelper h) {
        floor(h);
        ItemStack stack = new ItemStack(Items.DRAGON_EGG);
        stack.set(EndEffects.EGG_CRACKS, 2);
        Vec3 at = h.absoluteVec(new Vec3(3.5, 3, 3.5));
        ItemEntity egg = new ItemEntity(h.getLevel(), at.x, at.y, at.z, stack);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 1.5));   // mock players don't tick, so it won't pick the egg up
        egg.setThrower(p);
        h.getLevel().addFreshEntity(egg);
        DragonEggs.comeBack(h.getLevel(), egg);
        h.assertTrue(DragonEggs.cracks(egg.getItem()) == DragonEggs.HATCHING, "the third time it's ready to hatch");
        egg.teleportTo(at.x, at.y, at.z);   // away from the thrower's head
        egg.setDeltaMovement(Vec3.ZERO);
        leave(h, p);
        h.succeedWhen(() -> {
            h.assertTrue(egg.isRemoved(), "the egg hatches once it lands");
            List<Dragonling> babies = h.getLevel().getEntitiesOfClass(Dragonling.class, egg.getBoundingBox().inflate(3));
            h.assertTrue(babies.size() == 1 && !babies.get(0).isTeen(), "into one baby Dragonling, " + babies.size());
            babies.get(0).discard();
        });
    }

    // ------------------------------------------------------------------------------------------------ the Dragonling

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void dragonlingTamesWithChorusFruit(GameTestHelper h) {
        floor(h);
        Dragonling d = dragonling(h, new BlockPos(4, 1, 3), null);
        h.assertTrue(d.getBbWidth() == 0.8f && d.getBbHeight() == 0.7f && d.getMaxHealth() == 20f, "a baby is 0.8 x 0.7, 20 health");
        ServerPlayer p = player(h, new Vec3(2.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.CHORUS_FRUIT, 64));
        int tries = 0;
        while (!d.isTame() && tries < 60) {
            d.mobInteract(p, InteractionHand.MAIN_HAND);
            tries++;
        }
        h.assertTrue(d.isTame() && d.isOwnedBy(p), "chorus fruit tames it (1 in 3), " + tries + " tries");
        h.assertTrue(p.getMainHandItem().getCount() == 64 - tries, "each try eats a fruit");
        leave(h, p);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void dragonlingGrowsIntoATeen(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 1.5));
        Dragonling d = dragonling(h, new BlockPos(4, 1, 4), p);
        for (int i = 0; i < 9; i++) {
            d.eat(EntityType.ENDERMITE);
        }
        h.assertTrue(d.getGrowth() == 36 && !d.isTeen(), "nine Endermites: 36, still a baby");
        d.eat(EntityType.CHICKEN);
        h.assertFalse(d.isTeen(), "38: still a baby");
        d.eat(EntityType.RABBIT);
        h.assertTrue(d.isTeen(), "at 40 it's a teen");
        h.assertTrue(Math.abs(d.getBbWidth() - 2.2f) < 1e-4 && Math.abs(d.getBbHeight() - 1.6f) < 1e-4,
                "a teen is 2.2 x 1.6, got " + d.getBbWidth() + " x " + d.getBbHeight());
        h.assertTrue(d.getMaxHealth() == 60f && d.getHealth() == 60f, "60 health, full: " + d.getHealth() + "/" + d.getMaxHealth());
        leave(h, p);
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 600)
    public void tamedBabyHuntsAndGrows(GameTestHelper h) {
        pen(h);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 1.5));
        Dragonling d = dragonling(h, new BlockPos(2, 1, 5), p);
        Chicken c = h.spawn(EntityType.CHICKEN, new BlockPos(5, 1, 2));
        h.assertTrue(Dragonling.isPrey(c), "chickens are prey");
        h.assertFalse(Dragonling.isPrey(p), "players never are");
        h.succeedWhen(() -> {
            h.assertFalse(c.isAlive(), "the baby should catch the chicken");
            h.assertTrue(d.getGrowth() == 2, "a chicken is worth 2, growth " + d.getGrowth());
            leave(h, p);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40)
    public void teenTakesBreathSaddleAndArmour(GameTestHelper h) {
        floor(h);
        ServerPlayer p = player(h, new Vec3(1.5, 1, 3.5));
        p.setGameMode(GameType.SURVIVAL);
        Dragonling d = dragonling(h, new BlockPos(3, 1, 3), p);
        d.growUp();
        d.setNoAi(true);
        // Dragon's Breath: 6 charges a bottle, up to 24, and the bottle comes back
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DRAGON_BREATH, 5));
        for (int i = 0; i < 4; i++) {
            d.mobInteract(p, InteractionHand.MAIN_HAND);
        }
        h.assertTrue(d.getBreath() == Dragonling.MAX_BREATH, "four bottles: 24 charges, got " + d.getBreath());
        h.assertTrue(p.getMainHandItem().getCount() == 1, "four bottles used");
        h.assertTrue(p.getInventory().countItem(Items.GLASS_BOTTLE) == 4, "the glass bottles come back");
        d.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(d.getBreath() == Dragonling.MAX_BREATH && p.getMainHandItem().getCount() == 1, "no more than 24");
        // saddle and armour
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SADDLE));
        d.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(d.isSaddled(), "saddled");
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_HORSE_ARMOR));
        d.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(d.getBodyArmorItem().is(Items.DIAMOND_HORSE_ARMOR) && "diamond".equals(d.armorVariant()), "wears the armour");
        // riding
        p.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        d.mobInteract(p, InteractionHand.MAIN_HAND);
        h.assertTrue(p.getVehicle() == d && d.getControllingPassenger() == p, "the owner rides a saddled teen");
        Zombie z = zombie(h, new BlockPos(6, 1, 3));
        z.setNoAi(true);
        Zombie behind = zombie(h, new BlockPos(0, 1, 6));
        behind.setNoAi(true);
        h.runAfterDelay(2, () -> {
            h.assertTrue(d.getAttributeValue(Attributes.ARMOR) >= 10, "diamond horse armour: armour " + d.getAttributeValue(Attributes.ARMOR));
            // fire breath: a cone in front, 6 damage and fire, one charge
            d.setYRot(-90f);
            d.yBodyRot = d.yHeadRot = -90f;
            p.setYRot(-90f);
            p.setXRot(10f);
            float hp = z.getHealth(), hpBehind = behind.getHealth();   // (NoAI zombies may already smoulder in daylight)
            h.assertTrue(d.breathe(p), "it breathes fire");
            h.assertTrue(hp - z.getHealth() >= 5f && z.isOnFire(), "the zombie in front is burnt: " + (hp - z.getHealth()));
            h.assertTrue(behind.getHealth() == hpBehind, "the one behind isn't");
            h.assertTrue(d.getBreath() == Dragonling.MAX_BREATH - 1, "one charge used");
            h.assertFalse(d.breathe(p), "it needs a second to draw breath again");
            p.stopRiding();
            leave(h, p);
            h.succeed();
        });
    }
}
