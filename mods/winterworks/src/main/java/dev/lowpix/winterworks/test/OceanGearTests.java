package dev.lowpix.winterworks.test;

import com.mojang.authlib.GameProfile;
import com.mojang.brigadier.tree.CommandNode;
import dev.lowpix.winterworks.ocean.Trust;
import dev.lowpix.winterworks.oceangear.ElderBoss;
import dev.lowpix.winterworks.oceangear.ElderBubble;
import dev.lowpix.winterworks.oceangear.EyeOfTheOceanBlock;
import dev.lowpix.winterworks.oceangear.EyeOfTheOceanBlockEntity;
import dev.lowpix.winterworks.oceangear.LionfishDart;
import dev.lowpix.winterworks.oceangear.LionfishDartItem;
import dev.lowpix.winterworks.oceangear.TrustData;
import dev.lowpix.winterworks.ocean.CalmSeas;
import dev.lowpix.winterworks.oceangear.TurtleShell;
import dev.lowpix.winterworks.registry.OceanEffects;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanItems;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for Tides & Treasures' gear and boss (docs/OCEAN_UPDATE.md sections 4-6): lionfish darts underwater, the
 * Turtle Shell diving set (swim bonus, the helmet's air, no retreat), guardian scales, the Elder Guardian's bubbles / stare / tail whip / summons / eye, the Eye of
 * the Ocean, and trust. The boss tests each run in a batch of their own (its beam reaches 32 blocks, its aura 50).
 */
public class OceanGearTests implements FabricGameTest {
    /** A 32x20x32 empty structure (data/winterworks/gametest/structure/boss_arena.snbt). */
    private static final String ARENA = "winterworks:boss_arena";
    private static final AtomicInteger NAMES = new AtomicInteger();

    @GameTest(template = EMPTY_STRUCTURE)
    public void registered(GameTestHelper h) {
        h.assertTrue(OceanItems.TURTLE_SHELL_CHESTPLATE != null, "registered");
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------- helpers

    /** A survival player that is not creative (the vanilla mock player always is), with a name of its own. */
    private static ServerPlayer player(GameTestHelper h, Vec3 at, float yaw) {
        ServerLevel level = h.getLevel();
        String name = "gear" + NAMES.incrementAndGet();
        CommonListenerCookie cookie = CommonListenerCookie.createInitial(new GameProfile(UUID.randomUUID(), name), false);
        ServerPlayer p = new ServerPlayer(level.getServer(), level, cookie.gameProfile(), cookie.clientInformation()) {
            @Override
            public boolean isSpectator() {
                return false;
            }

            @Override
            public boolean isCreative() {
                return false;
            }
        };
        Connection connection = new Connection(PacketFlow.SERVERBOUND);
        new EmbeddedChannel(connection);
        level.getServer().getPlayerList().placeNewPlayer(connection, p, cookie);
        p.setGameMode(GameType.SURVIVAL);
        Vec3 abs = h.absoluteVec(at);
        p.moveTo(abs.x, abs.y, abs.z, yaw, 0f);
        p.yBodyRot = yaw;
        p.yHeadRot = yaw;
        for (int i = 0; i < 61; i++) {   // past a new player's 3 s of spawn invulnerability (mock players only get the light tick)
            p.tick();
        }
        return p;
    }

    private static void leave(ServerPlayer... players) {
        for (ServerPlayer p : players) {
            p.getServer().getPlayerList().remove(p);
        }
    }

    /** Fills the box (relative, inclusive) with `inside`, walled with glass. */
    private static void box(GameTestHelper h, int x0, int y0, int z0, int x1, int y1, int z1, BlockState inside) {
        ServerLevel level = h.getLevel();
        BlockState glass = Blocks.GLASS.defaultBlockState();
        for (int x = x0 - 1; x <= x1 + 1; x++) {
            for (int y = y0 - 1; y <= y1 + 1; y++) {
                for (int z = z0 - 1; z <= z1 + 1; z++) {
                    boolean wall = x < x0 || x > x1 || y < y0 || y > y1 || z < z0 || z > z1;
                    level.setBlock(h.absolutePos(new BlockPos(x, y, z)), wall ? glass : inside, Block.UPDATE_CLIENTS);
                }
            }
        }
    }

    private static void water(GameTestHelper h, int x0, int y0, int z0, int x1, int y1, int z1) {
        box(h, x0, y0, z0, x1, y1, z1, Blocks.WATER.defaultBlockState());
    }

    private static void wearShell(ServerPlayer p) {
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.TURTLE_HELMET));
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(OceanItems.TURTLE_SHELL_CHESTPLATE));
        p.setItemSlot(EquipmentSlot.LEGS, new ItemStack(OceanItems.TURTLE_SHELL_LEGGINGS));
        p.setItemSlot(EquipmentSlot.FEET, new ItemStack(OceanItems.TURTLE_SHELL_BOOTS));
    }

    private static ElderGuardian boss(GameTestHelper h, Vec3 at, float yaw, boolean ai) {
        ElderGuardian eg = h.spawn(EntityType.ELDER_GUARDIAN, at);
        eg.setNoAi(!ai);
        eg.setYRot(yaw);
        eg.yBodyRot = yaw;
        eg.yHeadRot = yaw;
        return eg;
    }

    // ------------------------------------------------------------------------------------------- lionfish darts

    /** A bow at full draw (the vanilla path: projectile selection, draw, shoot). */
    private static void loose(ServerPlayer p, Item ammo) {
        ItemStack bow = new ItemStack(Items.BOW);
        p.setItemInHand(InteractionHand.MAIN_HAND, bow);
        p.getInventory().add(new ItemStack(ammo, 8));
        ((BowItem) Items.BOW).releaseUsing(bow, p.level(), p, bow.getUseDuration(p) - 30);
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "oceangear_darts")
    public void dartsFromABowGoFarUnderwaterAndPoison(GameTestHelper h) {
        // three channels of water: a dart, an arrow, a dart at a pig
        water(h, 1, 1, 1, 3, 4, 30);
        water(h, 5, 1, 1, 7, 4, 30);
        water(h, 9, 1, 1, 11, 4, 30);
        ServerPlayer a = player(h, new Vec3(2.5, 1, 1.5), 0f), b = player(h, new Vec3(6.5, 1, 1.5), 0f);
        ServerPlayer c = player(h, new Vec3(10.5, 1, 1.5), 0f);
        h.assertTrue(a.getProjectile(new ItemStack(Items.BOW)).isEmpty(), "no ammo yet");
        a.getInventory().add(new ItemStack(OceanItems.LIONFISH_DART, 2));
        h.assertTrue(a.getProjectile(new ItemStack(Items.BOW)).is(OceanItems.LIONFISH_DART), "a bow takes lionfish darts as ammunition");
        h.assertTrue(a.getProjectile(new ItemStack(Items.CROSSBOW)).is(OceanItems.LIONFISH_DART), "so does a crossbow");
        a.getInventory().clearContent();
        Pig pig = h.spawn(EntityType.PIG, new Vec3(10.5, 2.1, 23.5));
        pig.setNoAi(true);
        pig.setNoGravity(true);
        Vec3 start = a.getEyePosition();
        loose(a, OceanItems.LIONFISH_DART);
        loose(b, Items.ARROW);
        loose(c, OceanItems.LIONFISH_DART);
        AABB area = new AABB(h.absolutePos(BlockPos.ZERO)).expandTowards(32, 20, 32);
        List<LionfishDart> darts = h.getLevel().getEntitiesOfClass(LionfishDart.class, area);
        List<Arrow> arrows = h.getLevel().getEntitiesOfClass(Arrow.class, area);
        h.assertTrue(darts.size() == 2, "the bows loosed lionfish darts (" + darts.size() + ")");
        h.assertTrue(arrows.size() == 1, "and an arrow");
        LionfishDart dart = darts.stream().filter(d -> d.getX() < h.absoluteVec(new Vec3(4, 0, 0)).x).findFirst().orElseThrow();
        Arrow arrow = arrows.get(0);
        h.assertTrue(dart.getBaseDamage() == LionfishDart.BOW_DAMAGE, "a bow dart's damage");
        h.runAfterDelay(7, () -> {
            double far = dart.position().subtract(start).horizontalDistance();
            double arrowFar = arrow.position().subtract(b.getEyePosition()).horizontalDistance();
            h.assertTrue(far > 16, "underwater a dart keeps its speed: " + String.format("%.1f", far) + " blocks in 7 ticks");
            h.assertTrue(Math.abs(dart.getY() - start.y) < 0.6, "and flies straight (no sinking)");
            h.assertTrue(arrowFar < 8, "an arrow stalls underwater (" + String.format("%.1f", arrowFar) + " blocks)");
        });
        h.succeedWhen(() -> {
            MobEffectInstance poison = pig.getEffect(MobEffects.POISON);
            h.assertTrue(poison != null, "the dart that hit the pig poisoned it");
            h.assertTrue(poison.getDuration() > LionfishDart.POISON_TICKS - 40 && poison.getDuration() <= LionfishDart.POISON_TICKS,
                    "for 5 s");
            h.assertTrue(pig.getHealth() < pig.getMaxHealth(), "and hurt it");
            leave(a, b, c);
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60, batch = "oceangear_shell")
    public void dartsThrownByHandAreWeaker(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(4, 2, 1), 0f);
        ItemStack darts = new ItemStack(OceanItems.LIONFISH_DART, 5);
        p.setItemInHand(InteractionHand.MAIN_HAND, darts);
        OceanItems.LIONFISH_DART.use(h.getLevel(), p, InteractionHand.MAIN_HAND);
        h.assertTrue(p.getMainHandItem().getCount() == 4, "a throw uses one dart");
        List<LionfishDart> thrown = h.getLevel().getEntitiesOfClass(LionfishDart.class, p.getBoundingBox().inflate(3));
        h.assertTrue(thrown.size() == 1, "and throws it");
        LionfishDart d = thrown.get(0);
        h.assertTrue(d.getBaseDamage() < LionfishDart.BOW_DAMAGE, "weaker than from a bow");
        h.assertTrue(d.getDeltaMovement().length() < LionfishDartItem.THROW_SPEED + 0.1 && d.getDeltaMovement().length() < 3.0,
                "and slower than a full bow (3.0)");
        h.assertTrue(d.pickup == AbstractArrow.Pickup.ALLOWED, "and it can be picked up again");
        h.assertTrue(p.getCooldowns().isOnCooldown(OceanItems.LIONFISH_DART), "a short cooldown between throws");
        d.discard();   // not into the next test along
        leave(p);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------- the Turtle Shell

    /** Round 2: the full set swims faster but no longer retreats (sneaking in it is just sneaking: hits, knockback, fighting). */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60, batch = "oceangear_shell")
    public void shellSwimsFastButHasNoRetreat(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(4, 2, 4), 0f);   // facing +z
        Zombie back = h.spawn(EntityType.ZOMBIE, new Vec3(4, 2, 1.5));
        back.setNoAi(true);
        h.assertTrue(TurtleShell.pieces(p) == 0 && TurtleShell.swimFactor(p) == 1f, "no shell, no bonus");
        wearShell(p);
        h.assertTrue(TurtleShell.pieces(p) == 4 && TurtleShell.swimFactor(p) > 1.39f, "four pieces swim 40% faster");
        p.setShiftKeyDown(true);
        ServerLevel level = h.getLevel();
        ItemStack chest = p.getItemBySlot(EquipmentSlot.CHEST);
        int worn = chest.getDamageValue();
        p.setDeltaMovement(Vec3.ZERO);
        p.setHealth(20f);
        p.hurt(level.damageSources().mobAttack(back), 10f);
        float lost = 20f - p.getHealth();
        // armour like iron (2+6+5+2 = 15 points, toughness 1) takes a good part of a 10 hit, but nothing like a 90% shell
        h.assertTrue(lost > 3f, "sneaking in the full set is no retreat: the hit lands, lost " + lost);
        h.assertTrue(p.getDeltaMovement().horizontalDistanceSqr() > 1.0E-4, "and knocks you back");
        h.assertTrue(AttackEntityCallback.EVENT.invoker().interact(p, level, InteractionHand.MAIN_HAND, back, null) == InteractionResult.PASS,
                "you can fight while sneaking");
        h.assertTrue(AttackBlockCallback.EVENT.invoker().interact(p, level, InteractionHand.MAIN_HAND, p.blockPosition().below(), Direction.UP)
                == InteractionResult.PASS, "and dig");
        h.assertTrue(chest.getDamageValue() <= worn + 3, "armour wears as usual (no shield-like wear)");
        leave(p);
        h.succeed();
    }

    /** Round 3: the full diving set with our own helmet. */
    private static void wearDivingSet(ServerPlayer p) {
        wearShell(p);
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(OceanItems.TURTLE_SHELL_HELMET));
    }

    /** Round 3: the diving helmet is a real helmet of the set, and either helmet counts toward the swim bonus. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60, batch = "oceangear_shell")
    public void divingSetCountsEitherHelmet(GameTestHelper h) {
        ServerPlayer p = player(h, new Vec3(4, 2, 4), 0f);
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(OceanItems.TURTLE_SHELL_HELMET));
        h.assertTrue(TurtleShell.pieces(p) == 1 && Math.abs(TurtleShell.swimFactor(p) - 1.1f) < 1e-4,
                "the diving helmet is a piece of the set: +10% swim speed");
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.TURTLE_HELMET));
        h.assertTrue(TurtleShell.pieces(p) == 1, "and so is vanilla's Turtle Shell");
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
        h.assertTrue(TurtleShell.pieces(p) == 0, "but not an iron helmet");
        wearDivingSet(p);
        h.assertTrue(TurtleShell.pieces(p) == 4 && Math.abs(TurtleShell.swimFactor(p) - 1.4f) < 1e-4, "the whole set: +40%");
        p.doTick();   // equipment attributes update on the entity tick
        h.assertTrue(p.getArmorValue() == 15, "armour like iron: 2 + 6 + 5 + 2 = 15, got " + p.getArmorValue());
        h.assertTrue(Math.abs(p.getAttributeValue(Attributes.ARMOR_TOUGHNESS) - 4.0) < 1e-3, "toughness 1 a piece");
        ItemStack helm = new ItemStack(OceanItems.TURTLE_SHELL_HELMET);
        h.assertTrue(helm.getItem() instanceof ArmorItem a && a.getEquipmentSlot() == EquipmentSlot.HEAD, "worn on the head");
        h.assertTrue(helm.is(ItemTags.HEAD_ARMOR) && helm.is(ItemTags.HEAD_ARMOR_ENCHANTABLE), "enchantable like any helmet");
        h.assertTrue(helm.getItem().isValidRepairItem(helm, new ItemStack(Items.TURTLE_SCUTE)), "mended with turtle scutes");
        h.assertTrue(helm.getMaxDamage() == new ItemStack(Items.TURTLE_HELMET).getMaxDamage(), "as durable as vanilla's (275)");
        for (Item piece : List.of(OceanItems.TURTLE_SHELL_CHESTPLATE, OceanItems.TURTLE_SHELL_LEGGINGS, OceanItems.TURTLE_SHELL_BOOTS)) {
            h.assertTrue(piece instanceof ArmorItem, "a piece of armour: " + piece);
        }
        leave(p);
        h.succeed();
    }

    /** Round 3: the diving helmet keeps 10 s of air ready while your head is out of water, exactly like vanilla's. */
    @GameTest(template = ARENA, timeoutTicks = 120, batch = "oceangear_diving")
    public void divingHelmetHoldsTenSecondsOfAir(GameTestHelper h) {
        water(h, 2, 1, 2, 4, 5, 4);   // a well to dive into
        ServerPlayer diver = player(h, new Vec3(12.5, 1, 12.5), 0f), vanilla = player(h, new Vec3(16.5, 1, 12.5), 0f);
        ServerPlayer bare = player(h, new Vec3(20.5, 1, 12.5), 0f);
        diver.setItemSlot(EquipmentSlot.HEAD, new ItemStack(OceanItems.TURTLE_SHELL_HELMET));
        vanilla.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.TURTLE_HELMET));
        for (ServerPlayer p : List.of(diver, vanilla, bare)) {
            p.doTick();
        }
        MobEffectInstance air = diver.getEffect(MobEffects.WATER_BREATHING), theirs = vanilla.getEffect(MobEffects.WATER_BREATHING);
        h.assertTrue(air != null && air.getDuration() == TurtleShell.AIR_TICKS, "out of water the helmet keeps 10 s of air ready");
        h.assertTrue(!air.isAmbient() && !air.isVisible() && air.showIcon(), "no particles, just the icon");
        h.assertTrue(theirs != null && theirs.getDuration() == air.getDuration() && theirs.isVisible() == air.isVisible()
                && theirs.showIcon() == air.showIcon(), "the same as vanilla's Turtle Shell");
        h.assertFalse(bare.hasEffect(MobEffects.WATER_BREATHING), "no helmet, no air");
        // dive: the air runs down and isn't topped up while the head is under
        Vec3 well = h.absoluteVec(new Vec3(3.5, 1, 3.5));
        diver.moveTo(well.x, well.y, well.z, 0f, 0f);
        for (int i = 0; i < 40; i++) {
            diver.doTick();
        }
        air = diver.getEffect(MobEffects.WATER_BREATHING);
        h.assertTrue(diver.isEyeInFluid(FluidTags.WATER), "the diver's head is under");
        h.assertTrue(air != null && Math.abs(air.getDuration() - (TurtleShell.AIR_TICKS - 40)) <= 1,
                "underwater the air runs down: " + (air == null ? "none" : air.getDuration()));
        h.assertTrue(diver.getAirSupply() == diver.getMaxAirSupply(), "while it lasts the diver doesn't use their own breath");
        // surface: full again
        Vec3 land = h.absoluteVec(new Vec3(12.5, 1, 12.5));
        diver.moveTo(land.x, land.y, land.z, 0f, 0f);
        diver.doTick();
        air = diver.getEffect(MobEffects.WATER_BREATHING);
        h.assertTrue(air != null && air.getDuration() == TurtleShell.AIR_TICKS, "back in the air it is topped up again");
        diver.setItemSlot(EquipmentSlot.HEAD, ItemStack.EMPTY);
        diver.removeEffect(MobEffects.WATER_BREATHING);
        diver.doTick();
        h.assertFalse(diver.hasEffect(MobEffects.WATER_BREATHING), "and taking it off stops it");
        leave(diver, vanilla, bare);
        h.succeed();
    }

    /** Round 3: the set really swims faster: one stroke of the same swimmer, with and without the four pieces. */
    @GameTest(template = ARENA, timeoutTicks = 60, batch = "oceangear_diving")
    public void divingSetStrokesFurther(GameTestHelper h) {
        water(h, 2, 1, 8, 6, 5, 12);
        ServerPlayer p = player(h, new Vec3(4.5, 2, 10.5), 0f);
        p.doTick();   // notices the water
        h.assertTrue(p.isInWater(), "in the water");
        double plain = stroke(p), diving;
        wearDivingSet(p);
        diving = stroke(p);
        h.assertTrue(plain > 0, "a stroke moves you");
        h.assertTrue(Math.abs(diving / plain - 1.4) < 0.02, String.format("the set's stroke is 40%% stronger: %.4f vs %.4f", diving, plain));
        leave(p);
        h.succeed();
    }

    /** The speed one swim stroke (LivingEntity.travel, the water branch) gives from rest, facing +z. */
    private static double stroke(ServerPlayer p) {
        p.setDeltaMovement(Vec3.ZERO);
        p.setSprinting(false);
        Vec3 before = p.position();
        p.travel(new Vec3(0, 0, 1));
        double d = p.getDeltaMovement().horizontalDistance();
        p.moveTo(before.x, before.y, before.z, 0f, 0f);
        p.setDeltaMovement(Vec3.ZERO);
        return d;
    }

    // ------------------------------------------------------------------------------------------- guardian scales

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 60, batch = "oceangear_shell")
    public void guardiansDropScales(GameTestHelper h) {
        List<Guardian> gs = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            Guardian g = h.spawn(EntityType.GUARDIAN, new Vec3(1.5 + i * 1.8, 2, 4));
            g.setNoAi(true);
            gs.add(g);
        }
        for (Guardian g : gs) {
            g.kill();
        }
        h.runAfterDelay(2, () -> {
            int scales = 0;
            for (ItemEntity it : h.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(h.absolutePos(BlockPos.ZERO)).inflate(12))) {
                if (it.getItem().is(OceanItems.GUARDIAN_SCALE)) {
                    scales += it.getItem().getCount();
                }
            }
            h.assertTrue(scales >= 4 && scales <= 12, "4 guardians drop 1-3 scales each: " + scales);
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------- the Elder Guardian boss

    @GameTest(template = ARENA, timeoutTicks = 160, batch = "oceangear_boss_bubbles")
    public void bossBubblesTrapDragAndHurt(GameTestHelper h) {
        water(h, 8, 1, 4, 24, 8, 26);
        ElderGuardian eg = boss(h, new Vec3(16, 3, 8), 0f, false);
        h.assertTrue(eg.getMaxHealth() == ElderBoss.MAX_HEALTH && eg.getHealth() == ElderBoss.MAX_HEALTH, "the boss has 300 health");
        ServerPlayer p = player(h, new Vec3(16, 3, 15.5), 180f);
        double before = p.distanceTo(eg);
        ElderBoss.start(eg, ElderBoss.BUBBLE, p);
        h.runAfterDelay(ElderBoss.BUBBLE_SHOTS[2] + 2, () -> {
            h.assertTrue(ElderBoss.state(eg).bubblesFired == 3, "three bubbles in the barrage (" + ElderBoss.state(eg).bubblesFired + ")");
            h.assertTrue(ElderBoss.state(eg).bar() != null && ElderBoss.state(eg).bar().getPlayers().contains(p), "a boss bar for those near");
        });
        h.succeedWhen(() -> {
            ElderBubble held = null;
            for (ElderBubble b : h.getLevel().getEntitiesOfClass(ElderBubble.class, p.getBoundingBox().inflate(3))) {
                if (b.trappedId() == p.getId()) {
                    held = b;
                }
            }
            h.assertTrue(held != null, "a bubble caught the player");
            h.assertTrue(held.trapTicks() > 12, "and holds them");
            h.assertTrue(p.getHealth() < 20f, "hurting them");
            h.assertTrue(p.distanceTo(eg) < before - 0.6, "dragging them toward the boss");
            leave(p);
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 320, batch = "oceangear_boss_stare")
    public void bossStareHurtsInTheOpenButNotBehindAPillar(GameTestHelper h) {
        water(h, 8, 1, 2, 24, 9, 28);
        ElderGuardian eg = boss(h, new Vec3(16, 3, 6), 0f, false);
        ServerPlayer p = player(h, new Vec3(13.5, 2, 20.5), 180f);
        ElderBoss.start(eg, ElderBoss.STARE, p);
        h.runAfterDelay(ElderBoss.STARE_TELEGRAPH - 2, () -> {
            h.assertTrue(p.getHealth() == 20f, "the 2 s telegraph does no harm");
            h.assertTrue(ElderBoss.attack(eg) == ElderBoss.STARE, "still staring");
        });
        h.runAfterDelay(ElderBoss.STARE_TICKS + 4, () -> {
            h.assertTrue(p.getHealth() < 20f, "in the open the beam burns (" + p.getHealth() + ")");
            h.assertTrue(ElderBoss.state(eg).beamHits > 0, "the beam hit");
            h.assertTrue(ElderBoss.attack(eg) == ElderBoss.IDLE, "and ends");
            // now a pillar between them
            for (int y = 1; y <= 9; y++) {
                for (int x = 12; x <= 16; x++) {
                    h.setBlock(new BlockPos(x, y, 14), Blocks.PRISMARINE_BRICKS);
                }
            }
            p.setHealth(20f);
            p.invulnerableTime = 0;
            ElderBoss.state(eg).beamHits = 0;
            ElderBoss.start(eg, ElderBoss.STARE, p);
        });
        h.runAfterDelay(2L * (ElderBoss.STARE_TICKS + 4), () -> {
            h.assertTrue(p.getHealth() == 20f, "behind a pillar the stare can't reach you (" + p.getHealth() + ")");
            h.assertTrue(ElderBoss.state(eg).beamHits == 0, "no hits through stone");
            leave(p);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 120, batch = "oceangear_boss_whip")
    public void bossTailWhipHitsAndThrowsBackWhatsClose(GameTestHelper h) {
        water(h, 8, 1, 8, 24, 8, 26);
        ElderGuardian eg = boss(h, new Vec3(16, 3, 14), 0f, false);
        ServerPlayer near = player(h, new Vec3(16, 3, 17.5), 180f), far = player(h, new Vec3(16, 3, 24), 180f);
        near.setDeltaMovement(Vec3.ZERO);
        ElderBoss.start(eg, ElderBoss.TAIL_WHIP, near);
        h.runAfterDelay(ElderBoss.WHIP_FROM - 2, () -> h.assertTrue(near.getHealth() == 20f, "the wind-up warns first"));
        h.runAfterDelay(ElderBoss.WHIP_TO + 2, () -> {
            h.assertTrue(near.getHealth() < 20f, "the whip hits what's close");
            Vec3 away = near.position().subtract(eg.position()).multiply(1, 0, 1).normalize();
            Vec3 v = near.getDeltaMovement();
            h.assertTrue(v.x * away.x + v.z * away.z > 0.5, "and throws it back: " + v);
            h.assertTrue(far.getHealth() == 20f, "but not what's 10 blocks off");
            leave(near, far);
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 200, batch = "oceangear_boss_summon")
    public void bossSummonsGuardiansOnceAtHalfHealth(GameTestHelper h) {
        water(h, 6, 1, 6, 26, 9, 26);
        ElderGuardian eg = boss(h, new Vec3(16, 4, 16), 0f, true);
        h.assertTrue(eg.getMaxHealth() == ElderBoss.MAX_HEALTH, "a new elder is the boss: 300 health");
        // an elder from an old save (vanilla's 80 health) is raised to the boss's 300 once
        ElderGuardian old = boss(h, new Vec3(10, 4, 10), 0f, false);
        ElderBoss.state(old).upgraded = false;
        old.getAttribute(Attributes.MAX_HEALTH).setBaseValue(80);
        old.setHealth(80);
        h.runAfterDelay(2, () -> h.assertTrue(old.getMaxHealth() == ElderBoss.MAX_HEALTH && old.getHealth() == ElderBoss.MAX_HEALTH,
                "an old elder grows into the boss"));
        AABB area = new AABB(h.absolutePos(BlockPos.ZERO)).expandTowards(32, 20, 32);
        h.runAfterDelay(5, () -> {
            h.assertFalse(ElderBoss.enraged(eg), "not enraged at full health");
            h.assertTrue(h.getLevel().getEntitiesOfClass(Guardian.class, area, g -> !(g instanceof ElderGuardian)).isEmpty(), "no guardians yet");
            eg.setHealth(ElderBoss.MAX_HEALTH * 0.45f);
        });
        h.runAfterDelay(5 + ElderBoss.ROAR_SUMMON + 4, () -> {
            h.assertTrue(ElderBoss.enraged(eg), "enraged under half health");
            h.assertTrue(ElderBoss.state(eg).summoned, "it called for help");
            int n = h.getLevel().getEntitiesOfClass(Guardian.class, area, g -> !(g instanceof ElderGuardian)).size();
            h.assertTrue(n == ElderBoss.SUMMONS, "three guardians came (" + n + ")");
        });
        h.runAfterDelay(5 + ElderBoss.ROAR_TICKS + 6, () -> eg.setHealth(ElderBoss.MAX_HEALTH * 0.2f));
        h.runAfterDelay(5 + ElderBoss.ROAR_TICKS + 60, () -> {
            int n = h.getLevel().getEntitiesOfClass(Guardian.class, area, g -> !(g instanceof ElderGuardian)).size();
            h.assertTrue(n == ElderBoss.SUMMONS, "only once (" + n + ")");
            h.succeed();
        });
    }

    @GameTest(template = ARENA, timeoutTicks = 120, batch = "oceangear_boss_eye")
    public void bossDiesSlowlyAndDropsItsEye(GameTestHelper h) {
        water(h, 10, 1, 10, 22, 7, 22);
        ElderGuardian eg = boss(h, new Vec3(16, 3, 16), 0f, false);
        ServerPlayer p = player(h, new Vec3(16, 3, 22), 180f);
        eg.hurt(h.getLevel().damageSources().playerAttack(p), 1000f);
        h.assertTrue(eg.isDeadOrDying(), "dead");
        AABB area = new AABB(h.absolutePos(BlockPos.ZERO)).expandTowards(32, 20, 32);
        h.runAfterDelay(3, () -> {
            boolean eye = h.getLevel().getEntitiesOfClass(ItemEntity.class, area, it -> it.getItem().is(OceanItems.ELDER_GUARDIAN_EYE)).size() == 1;
            h.assertTrue(eye, "it drops the Elder Guardian Eye");
        });
        h.runAfterDelay(28, () -> h.assertFalse(eg.isRemoved(), "the 2 s death clip plays out (vanilla's would be gone)"));
        h.runAfterDelay(48, () -> {
            h.assertTrue(eg.isRemoved(), "then it's gone");
            leave(p);
            h.succeed();
        });
    }

    // ------------------------------------------------------------------------------------------- the Eye of the Ocean and trust

    private static ItemStack craft(GameTestHelper h, List<ItemStack> grid) {
        return h.getLevel().getRecipeManager().getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(3, 3, grid), h.getLevel())
                .map(r -> r.value().assemble(CraftingInput.of(3, 3, grid), h.getLevel().registryAccess())).orElse(ItemStack.EMPTY);
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 120, batch = "oceangear_eye")
    public void eyeOfTheOceanCraftsGuardsAndEmpowers(GameTestHelper h) {
        ItemStack scale = new ItemStack(OceanItems.GUARDIAN_SCALE), eyeItem = new ItemStack(OceanItems.ELDER_GUARDIAN_EYE);
        List<ItemStack> grid = new ArrayList<>(List.of(scale, scale, scale, scale, eyeItem, scale, scale, scale, scale));
        h.assertTrue(craft(h, grid).is(OceanBlocks.EYE_OF_THE_OCEAN.asItem()), "8 guardian scales round the eye make the Eye of the Ocean");
        grid.set(0, ItemStack.EMPTY);
        h.assertTrue(craft(h, grid).isEmpty(), "it takes all eight");
        ServerPlayer owner = player(h, new Vec3(1.5, 2, 1.5), 0f), friend = player(h, new Vec3(6.5, 2, 6.5), 0f);
        ServerPlayer stranger = player(h, new Vec3(1.5, 2, 6.5), 0f);
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                h.setBlock(new BlockPos(x, 1, z), Blocks.STONE);
            }
        }
        BlockPos at = new BlockPos(4, 2, 4);
        h.setBlock(at, OceanBlocks.EYE_OF_THE_OCEAN.defaultBlockState().setValue(EyeOfTheOceanBlock.WATERLOGGED, false));
        BlockPos abs = h.absolutePos(at);
        BlockState state = h.getLevel().getBlockState(abs);
        state.getBlock().setPlacedBy(h.getLevel(), abs, state, owner, new ItemStack(OceanBlocks.EYE_OF_THE_OCEAN));
        EyeOfTheOceanBlockEntity eye = (EyeOfTheOceanBlockEntity) h.getLevel().getBlockEntity(abs);
        h.assertTrue(eye != null && owner.getUUID().equals(eye.owner()), "placing it makes you its owner");
        TrustData.get(h.getLevel().getServer()).trust(owner.getUUID(), friend.getUUID(), friend.getGameProfile().getName());
        h.runAfterDelay(EyeOfTheOceanBlockEntity.PULSE + 3, () -> {
            h.assertTrue(owner.hasEffect(MobEffects.CONDUIT_POWER), "Conduit Power for its owner (on land too)");
            h.assertTrue(friend.hasEffect(MobEffects.CONDUIT_POWER), "and for players they trust");
            h.assertFalse(stranger.hasEffect(MobEffects.CONDUIT_POWER), "but not for strangers");
            ServerLevel level = h.getLevel();
            BlockPos dig = h.absolutePos(new BlockPos(2, 1, 6));
            AttackBlockCallback.EVENT.invoker().interact(stranger, level, InteractionHand.MAIN_HAND, dig, Direction.UP);
            MobEffectInstance fatigue = stranger.getEffect(MobEffects.DIG_SLOWDOWN);
            h.assertTrue(fatigue != null && fatigue.getAmplifier() == 2, "a stranger who starts digging there gets Mining Fatigue III");
            AttackBlockCallback.EVENT.invoker().interact(friend, level, InteractionHand.MAIN_HAND, dig, Direction.UP);
            AttackBlockCallback.EVENT.invoker().interact(owner, level, InteractionHand.MAIN_HAND, dig, Direction.UP);
            h.assertFalse(friend.hasEffect(MobEffects.DIG_SLOWDOWN), "the trusted dig freely");
            h.assertFalse(owner.hasEffect(MobEffects.DIG_SLOWDOWN), "and so does the owner");
            TrustData.get(level.getServer()).untrust(owner.getUUID(), friend.getUUID());
            leave(owner, friend, stranger);
            h.succeed();
        });
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "oceangear_eye")
    public void turtleShellRecipes(GameTestHelper h) {
        ItemStack s = new ItemStack(OceanItems.TURTLE_SHELL_SHARD), p = new ItemStack(Items.PRISMARINE_SHARD), e = ItemStack.EMPTY;
        h.assertTrue(craft(h, List.of(s, e, s, p, new ItemStack(Items.TURTLE_HELMET), p, s, s, s)).is(OceanItems.TURTLE_SHELL_CHESTPLATE),
                "a Turtle Shell bound with shards and prismarine: the chestplate");
        h.assertTrue(craft(h, List.of(s, p, s, s, e, s, p, e, p)).is(OceanItems.TURTLE_SHELL_LEGGINGS), "the leggings");
        h.assertTrue(craft(h, List.of(s, e, s, p, e, p, e, e, e)).is(OceanItems.TURTLE_SHELL_BOOTS), "the boots");
        ItemStack g = new ItemStack(Items.GLASS_PANE);
        h.assertTrue(craft(h, List.of(s, s, s, p, g, p, e, e, e)).is(OceanItems.TURTLE_SHELL_HELMET),
                "a shell cap over a glass porthole set in prismarine: the diving helmet");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "oceangear_eye")
    public void trustCommandsNeedNoOp(GameTestHelper h) throws Exception {
        ServerPlayer a = player(h, new Vec3(2, 2, 2), 0f), b = player(h, new Vec3(5, 2, 5), 0f);
        var server = h.getLevel().getServer();
        CommandSourceStack src = a.createCommandSourceStack().withPermission(0);   // a plain player
        var dispatcher = server.getCommands().getDispatcher();
        CommandNode<CommandSourceStack> root = dispatcher.getRoot().getChild("winterworks");
        h.assertTrue(root.canUse(src) && root.getChild("trust").canUse(src) && root.getChild("untrust").canUse(src),
                "anyone can use /winterworks trust and untrust");
        for (CommandNode<CommandSourceStack> child : root.getChildren()) {
            if (!child.getName().equals("trust") && !child.getName().equals("untrust")) {
                h.assertFalse(child.canUse(src), "the rest of /winterworks still needs op: " + child.getName());
            }
        }
        h.assertFalse(Trust.isTrusted(a.getUUID(), b), "nobody is trusted at first");
        h.assertTrue(Trust.isTrusted(a.getUUID(), a), "but you trust yourself");
        String name = b.getGameProfile().getName();
        h.assertTrue(dispatcher.execute("winterworks trust " + name, src) == 1, "trust");
        h.assertTrue(Trust.isTrusted(a.getUUID(), b), name + " is trusted");
        h.assertFalse(Trust.isTrusted(b.getUUID(), a), "one way only: each player has their own list");
        h.assertTrue(dispatcher.execute("winterworks trust", src) == 1, "the list");
        // saved with the world
        HolderLookup.Provider reg = server.registryAccess();
        TrustData back = TrustData.load(TrustData.get(server).save(new CompoundTag(), reg), reg);
        h.assertTrue(back.trusts(a.getUUID(), b.getUUID()) && back.names(a.getUUID()).contains(name), "the lists save and load");
        h.assertTrue(dispatcher.execute("winterworks untrust " + name, src) == 1, "untrust");
        h.assertFalse(Trust.isTrusted(a.getUUID(), b), name + " is no longer trusted");
        h.assertTrue(dispatcher.execute("winterworks untrust " + name, src) == 0, "untrusting twice does nothing");
        leave(a, b);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------- Calm Seas

    /** The last Calm Seas event the tests saw (target, source, splash). */
    private static volatile Object[] lastCalm;
    private static boolean calmListening;

    private static void listenCalm() {
        if (!calmListening) {
            calmListening = true;
            CalmSeas.CALMED.register((target, source, splash) -> lastCalm = new Object[]{target, source, splash});
        }
    }

    private static boolean isCalmSeas(ItemStack stack, Item form, net.minecraft.core.Holder<net.minecraft.world.item.alchemy.Potion> potion) {
        var c = stack.get(net.minecraft.core.component.DataComponents.POTION_CONTENTS);
        return stack.is(form) && c != null && c.is(potion);
    }

    /** Awkward potion + ambergris brews Calm Seas; redstone, glowstone, gunpowder, dragon's breath and arrows make every form. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 20, batch = "oceangear_calm")
    public void calmSeasBrewsInEveryForm(GameTestHelper h) {
        var brewing = h.getLevel().potionBrewing();
        ItemStack awkward = net.minecraft.world.item.alchemy.PotionContents.createItemStack(Items.POTION, net.minecraft.world.item.alchemy.Potions.AWKWARD);
        ItemStack amber = new ItemStack(OceanItems.AMBERGRIS);
        h.assertTrue(brewing.isIngredient(amber) && brewing.hasMix(awkward, amber), "ambergris brews into an awkward potion");
        ItemStack calm = brewing.mix(amber, awkward);
        h.assertTrue(isCalmSeas(calm, Items.POTION, OceanEffects.CALM_SEAS_POTION), "a Potion of Calm Seas");
        ItemStack lng = brewing.mix(new ItemStack(Items.REDSTONE), calm);
        h.assertTrue(isCalmSeas(lng, Items.POTION, OceanEffects.LONG_CALM_SEAS_POTION), "redstone: longer");
        ItemStack strong = brewing.mix(new ItemStack(Items.GLOWSTONE_DUST), calm);
        h.assertTrue(isCalmSeas(strong, Items.POTION, OceanEffects.STRONG_CALM_SEAS_POTION), "glowstone: stronger");
        for (var potion : OceanEffects.CALM_SEAS_POTIONS) {
            ItemStack drink = net.minecraft.world.item.alchemy.PotionContents.createItemStack(Items.POTION, potion);
            ItemStack splash = brewing.mix(new ItemStack(Items.GUNPOWDER), drink);
            h.assertTrue(isCalmSeas(splash, Items.SPLASH_POTION, potion), "gunpowder: splash " + potion.getRegisteredName());
            ItemStack lingering = brewing.mix(new ItemStack(Items.DRAGON_BREATH), splash);
            h.assertTrue(isCalmSeas(lingering, Items.LINGERING_POTION, potion), "dragon's breath: lingering " + potion.getRegisteredName());
            java.util.List<ItemStack> grid = new ArrayList<>();
            for (int i = 0; i < 9; i++) {
                grid.add(i == 4 ? lingering.copy() : new ItemStack(Items.ARROW));
            }
            var input = net.minecraft.world.item.crafting.CraftingInput.of(3, 3, grid);
            var arrows = new net.minecraft.world.item.crafting.TippedArrowRecipe(net.minecraft.world.item.crafting.CraftingBookCategory.MISC);
            h.assertTrue(arrows.matches(input, h.getLevel()), "a lingering potion round arrows: tipped arrows");
            ItemStack tipped = arrows.assemble(input, h.getLevel().registryAccess());
            h.assertTrue(isCalmSeas(tipped, Items.TIPPED_ARROW, potion) && tipped.getCount() == 8, "8 Arrows of Calm Seas");
        }
        var strongEffect = strong.get(net.minecraft.core.component.DataComponents.POTION_CONTENTS).getAllEffects().iterator().next();
        h.assertTrue(strongEffect.getAmplifier() == 1 && strongEffect.is(OceanEffects.CALM_SEAS), "Calm Seas II");
        h.assertTrue(OceanEffects.CALM_SEAS.value().getColor() == CalmSeas.COLOR, "sea-foam teal");
        h.succeed();
    }

    /** Drinking it makes you calm (CalmSeas.isCalm, the whale's check); the event says it was no splash. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 40, batch = "oceangear_calm")
    public void calmSeasDrunk(GameTestHelper h) {
        listenCalm();
        ServerPlayer p = player(h, new Vec3(2, 2, 2), 0f);
        h.assertFalse(CalmSeas.isCalm(p), "not calm yet");
        lastCalm = null;
        ItemStack drink = net.minecraft.world.item.alchemy.PotionContents.createItemStack(Items.POTION, OceanEffects.CALM_SEAS_POTION);
        drink.getItem().finishUsingItem(drink, h.getLevel(), p);
        h.assertTrue(CalmSeas.isCalm(p), "drunk: calm");
        h.assertTrue(p.getEffect(OceanEffects.CALM_SEAS).getDuration() >= CalmSeas.DURATION - 1, "for 3 minutes");
        Object[] ev = lastCalm;
        h.assertTrue(ev != null && ev[0] == p && Boolean.FALSE.equals(ev[2]), "the calm event fires, no splash");
        leave(p);
        h.succeed();
    }

    /** A splash of it hitting a mob calms it, and tells the mob (CalmSeas.Calmable) and the event that it was a splash. */
    @GameTest(template = EMPTY_STRUCTURE, timeoutTicks = 100, batch = "oceangear_calm")
    public void calmSeasSplashCalmsWhatItHits(GameTestHelper h) {
        listenCalm();
        ServerLevel level = h.getLevel();
        Zombie z = h.spawn(EntityType.ZOMBIE, new Vec3(4.5, 2, 4.5));
        z.setNoAi(true);
        lastCalm = null;
        Vec3 above = h.absoluteVec(new Vec3(4.5, 5.5, 4.5));
        var thrown = new net.minecraft.world.entity.projectile.ThrownPotion(level, above.x, above.y, above.z);
        thrown.setItem(net.minecraft.world.item.alchemy.PotionContents.createItemStack(Items.SPLASH_POTION, OceanEffects.CALM_SEAS_POTION));
        thrown.setDeltaMovement(0, -0.6, 0);
        level.addFreshEntity(thrown);
        h.succeedWhen(() -> {
            h.assertTrue(CalmSeas.isCalm(z), "the splash calms the zombie");
            Object[] ev = lastCalm;
            h.assertTrue(ev != null && ev[0] == z && Boolean.TRUE.equals(ev[2]), "the event says: a splash hit");
            z.discard();
        });
    }
}
