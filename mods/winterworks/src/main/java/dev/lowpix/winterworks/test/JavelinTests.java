package dev.lowpix.winterworks.test;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.curse.Curses;
import dev.lowpix.winterworks.nether.Javelin;
import dev.lowpix.winterworks.nether.SoulHeat;
import dev.lowpix.winterworks.nether.ThrownJavelin;
import dev.lowpix.winterworks.registry.WWItems;
import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.EnchantmentTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

/**
 * GameTests for the Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): bastion loot, the recipe, the throw
 * and stick, Soul Heat (built by jabs, each spend: ignite, pierce, burst), the plunge (no fall damage, a shockwave),
 * the recall, each enchantment (Tether, Skewer, Pyre, Vault and the enchanting table) and the old id's alias. The
 * Commander's spearhead drop is checked in NetherFixTests#commanderDropsAncientDebrisAndXp. Each test is its own batch,
 * so no javelin flies into a neighbour. Targets are AI-less iron golems (no knockback, plenty of health).
 */
public class JavelinTests implements FabricGameTest {
    private static final String BATCH = "winterworks_javelin_";
    /** A 20 x 10 x 20 empty structure: its chunks are loaded and entity-ticking all the way to the wall. */
    private static final String YARD = "winterworks:harvester_field";

    // ------------------------------------------------------------------------------------------ helpers

    /** A stone floor (y 0) and a stone wall across z = `wall` (0 for none), air above. */
    private static void yard(GameTestHelper h, int wall) {
        for (int x = -3; x <= 11; x++) {
            for (int z = -3; z <= 14; z++) {
                h.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
                for (int y = 1; y <= 12; y++) {
                    h.setBlock(new BlockPos(x, y, z), wall > 0 && z == wall && y <= 6 ? Blocks.STONE : Blocks.AIR);
                }
            }
        }
    }

    @SuppressWarnings("removal")
    private static ServerPlayer thrower(GameTestHelper h, double x, double y, double z, float pitch) {
        ServerPlayer p = h.makeMockServerPlayerInLevel();
        p.setGameMode(GameType.SURVIVAL);
        Vec3 at = h.absoluteVec(new Vec3(x, y, z));
        p.moveTo(at.x, at.y, at.z, 0f, pitch);   // yaw 0: facing +Z
        p.setYHeadRot(0f);
        p.getInventory().clearContent();
        return p;
    }

    private static Holder<Enchantment> holder(GameTestHelper h, ResourceKey<Enchantment> key) {
        return h.getLevel().registryAccess().registryOrThrow(Registries.ENCHANTMENT).getHolderOrThrow(key);
    }

    private static ItemStack javelin(GameTestHelper h, int heat, Object... enchantments) {
        ItemStack s = new ItemStack(WWItems.WITHERED_JAVELIN);
        if (heat > 0) {
            s.set(Javelin.SOUL_HEAT, new SoulHeat(heat, h.getLevel().getGameTime() + 400));
        }
        for (int i = 0; i < enchantments.length; i += 2) {
            @SuppressWarnings("unchecked")
            ResourceKey<Enchantment> key = (ResourceKey<Enchantment>) enchantments[i];
            s.enchant(holder(h, key), (Integer) enchantments[i + 1]);
        }
        return s;
    }

    /** `p` throws `stack` (a full charge, so Soul Heat is spent) straight ahead. */
    private static ThrownJavelin fullThrow(GameTestHelper h, ServerPlayer p, ItemStack stack) {
        p.setItemInHand(InteractionHand.MAIN_HAND, stack);
        ThrownJavelin j = Javelin.throwJavelin(h.getLevel(), p, p.getMainHandItem(), 1f, true);
        h.assertTrue(j != null, "the javelin flies");
        return j;
    }

    private static IronGolem golem(GameTestHelper h, double x, double z) {
        IronGolem g = EntityType.IRON_GOLEM.create(h.getLevel());
        Vec3 at = h.absoluteVec(new Vec3(x, 1, z));
        g.moveTo(at.x, at.y, at.z, 180f, 0f);
        g.setNoAi(true);
        h.getLevel().addFreshEntity(g);
        return g;
    }

    private static boolean hurt(IronGolem g) {
        return g.getHealth() < g.getMaxHealth();
    }

    private static void done(GameTestHelper h, ServerPlayer... players) {
        for (Entity e : h.getLevel().getEntities((Entity) null, h.getBounds().inflate(16), e -> !(e instanceof ServerPlayer))) {
            e.discard();
        }
        for (ServerPlayer p : players) {
            h.getLevel().getServer().getPlayerList().remove(p);
        }
        h.succeed();
    }

    private static boolean holds(ServerPlayer p) {
        for (ItemStack s : p.getInventory().items) {
            if (s.is(WWItems.WITHERED_JAVELIN)) {
                return true;
            }
        }
        return false;
    }

    /** A javelin of `p`'s flying into the wall at z = `wall` from just in front of it. */
    private static ThrownJavelin stuckIn(GameTestHelper h, ServerPlayer p, ItemStack stack, int wall) {
        ThrownJavelin j = new ThrownJavelin(h.getLevel(), p, stack);
        Vec3 at = h.absoluteVec(new Vec3(4.5, 2.5, wall - 0.8));
        j.moveTo(at.x, at.y, at.z, 0f, 0f);
        j.setDeltaMovement(0, 0, 1.2);
        h.getLevel().addFreshEntity(j);
        return j;
    }

    // ------------------------------------------------------------------------------------------ getting it

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH + "loot")
    public void bastionChestsHoldGildedBindings(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        int rolls = 800;
        for (ResourceKey<LootTable> key : Javelin.bastionChests()) {
            LootTable table = level.getServer().reloadableRegistries().getLootTable(key);
            int found = 0;
            for (int i = 0; i < rolls; i++) {
                LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, h.absoluteVec(Vec3.ZERO))
                        .create(LootContextParamSets.CHEST);
                for (ItemStack s : table.getRandomItems(params)) {
                    if (s.is(WWItems.GILDED_BINDING)) {
                        found++;
                        break;
                    }
                }
            }
            double share = found / (double) rolls;
            boolean treasure = key.location().getPath().endsWith("treasure");
            double want = treasure ? Javelin.TREASURE_CHANCE : Javelin.BASTION_CHANCE;
            h.assertTrue(Math.abs(share - want) < (treasure ? 0.07 : 0.045), key.location() + ": a Gilded Binding in " + share + " of chests, about " + want);
        }
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH + "recipe")
    public void spearheadBindingAndBlazeRodMakeTheJavelin(GameTestHelper h) {
        ServerLevel level = h.getLevel();
        for (int column = 0; column < 3; column++) {
            NonNullList<ItemStack> grid = NonNullList.withSize(9, ItemStack.EMPTY);
            grid.set(column, new ItemStack(WWItems.WITHERED_SPEARHEAD));
            grid.set(3 + column, new ItemStack(WWItems.GILDED_BINDING));
            grid.set(6 + column, new ItemStack(Items.BLAZE_ROD));
            CraftingInput input = CraftingInput.of(3, 3, grid);
            var out = level.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, input, level)
                    .map(r -> r.value().assemble(input, level.registryAccess())).orElse(ItemStack.EMPTY);
            h.assertTrue(out.is(WWItems.WITHERED_JAVELIN), "column " + column + " crafts the javelin, got " + out);
        }
        NonNullList<ItemStack> wrong = NonNullList.withSize(9, ItemStack.EMPTY);
        wrong.set(0, new ItemStack(Items.BLAZE_ROD));
        wrong.set(3, new ItemStack(WWItems.GILDED_BINDING));
        wrong.set(6, new ItemStack(WWItems.WITHERED_SPEARHEAD));
        h.assertTrue(level.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(3, 3, wrong), level).isEmpty(),
                "upside down is nothing");
        h.succeed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH + "alias")
    public void oldNetheriteSpearsLoadAsJavelins(GameTestHelper h) {
        ResourceLocation old = Winterworks.id("netherite_spear");
        h.assertTrue(BuiltInRegistries.ITEM.get(old) == WWItems.WITHERED_JAVELIN, "the old id finds the javelin");
        h.assertTrue(BuiltInRegistries.ITEM.containsKey(old), "and is known");
        h.assertTrue(BuiltInRegistries.ITEM.getKey(WWItems.WITHERED_JAVELIN).equals(Winterworks.id("withered_javelin")),
                "the javelin saves under its new id");
        h.assertFalse(BuiltInRegistries.ITEM.keySet().contains(old), "the old id is no entry of its own");
        CompoundTag tag = new CompoundTag();
        tag.putString("id", old.toString());
        tag.putInt("count", 1);
        CompoundTag components = new CompoundTag();
        components.putInt("minecraft:damage", 40);
        tag.put("components", components);
        ItemStack loaded = ItemStack.parseOptional(h.getLevel().registryAccess(), tag);
        h.assertTrue(loaded.is(WWItems.WITHERED_JAVELIN) && loaded.getDamageValue() == 40, "an old save's spear loads as a javelin, " + loaded);
        h.succeed();
    }

    // ------------------------------------------------------------------------------------------ the throw

    @GameTest(template = YARD, batch = BATCH + "throw", timeoutTicks = 100)
    public void thrownJavelinFliesFlatAndSticks(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 0));
        double startY = j.getY();
        h.assertFalse(holds(p), "it left the hand");
        h.assertTrue(j.getDeltaMovement().length() > 2.5, "fast: " + j.getDeltaMovement().length());
        h.succeedWhen(() -> {
            h.assertTrue(j.stuck(), "stuck in the wall");
            h.assertTrue(j.getZ() > h.absoluteVec(new Vec3(0, 0, 11)).z, "at the wall, 10 blocks off");
            h.assertTrue(startY - j.getY() < 0.6, "flat: dropped " + (startY - j.getY()));
            h.assertTrue(j.isThrownBy(p) && j.stack().getDamageValue() == 1, "the thrower's, a little worn");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "heat", timeoutTicks = 200)
    public void jabsBuildSoulHeatThatBurnsOut(GameTestHelper h) {
        yard(h, 0);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        IronGolem g = golem(h, 4.5, 3.0);
        p.setItemInHand(InteractionHand.MAIN_HAND, javelin(h, 0));
        var seq = h.startSequence();
        for (int i = 1; i <= 4; i++) {
            int jab = i;
            seq.thenExecuteAfter(12, () -> {   // past the golem's hurt frames
                for (int k = 0; k < 25; k++) {
                    p.doTick();   // the attack recharges (and the javelin's attributes apply)
                }
                p.attack(g);
                h.assertTrue(Javelin.heat(p.getMainHandItem(), h.getLevel()) == Math.min(3, jab), "jab " + jab + ": "
                        + Javelin.heat(p.getMainHandItem(), h.getLevel()) + " stacks");
            });
        }
        seq.thenExecuteAfter(12, () -> {
            p.attack(g);   // a weak spam jab (no recharge) builds nothing and spends nothing
            h.assertTrue(Javelin.heat(p.getMainHandItem(), h.getLevel()) == 3, "still 3");
            h.assertTrue(Javelin.heatWindow(h.getLevel(), p.getMainHandItem()) == Javelin.HEAT_WINDOW, "4 s");
        }).thenExecuteAfter(Javelin.HEAT_WINDOW + 5, () -> {
            h.assertTrue(Javelin.heat(p.getMainHandItem(), h.getLevel()) == 0, "burnt out after 4 s");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "spend1", timeoutTicks = 100)
    public void oneStackIgnitesWithSoulFire(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        IronGolem g = golem(h, 4.5, 6.5);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 1));
        h.assertTrue(j.spend() == 1, "one stack spent");
        h.assertTrue(Javelin.heat(j.stack(), h.getLevel()) == 0, "the thrown javelin is cool again");
        h.succeedWhen(() -> {
            h.assertTrue(hurt(g) && Curses.soulBurning(g), "hit and burning with soul fire");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "spend2", timeoutTicks = 100)
    public void twoStacksPierceToASecondTarget(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        IronGolem a = golem(h, 4.5, 5.5), b = golem(h, 4.5, 8.5);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 2));
        h.succeedWhen(() -> {
            h.assertTrue(hurt(a) && hurt(b), "through the first and into the second");
            h.assertTrue(Curses.soulBurning(a) && Curses.soulBurning(b), "both alight");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "spend3", timeoutTicks = 100)
    public void threeStacksDetonateASoulFireBurst(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        // three stacks pierce (two do) through the target and burst where the javelin stops: at the wall
        IronGolem target = golem(h, 4.5, 6.5), bystander = golem(h, 6.0, 10.8);
        float hp = p.getHealth();
        ThrownJavelin j = fullThrow(h, p, javelin(h, 3));
        h.succeedWhen(() -> {
            h.assertTrue(hurt(target), "the target is hit");
            h.assertTrue(hurt(bystander) && Curses.soulBurning(bystander), "the burst catches the one beside it");
            h.assertTrue(p.getHealth() == hp, "never the thrower");
            h.assertTrue(h.getLevel().getBlockState(h.absolutePos(new BlockPos(4, 0, 8))).is(Blocks.STONE)
                    && h.getLevel().getBlockState(h.absolutePos(new BlockPos(4, 1, 12))).is(Blocks.STONE), "no block harmed");
            done(h, p);
        });
    }

    // ------------------------------------------------------------------------------------------ the plunge

    @GameTest(template = YARD, batch = BATCH + "plunge", timeoutTicks = 100)
    public void plungeLandsInAShockwaveWithoutFallDamage(GameTestHelper h) {
        yard(h, 0);
        ServerPlayer p = thrower(h, 4.5, 9, 4.5, 90f);   // in the air, looking straight down
        p.setOnGround(false);
        List<IronGolem> ring = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            double a = i * Math.PI / 2;
            ring.add(golem(h, 4.5 + Math.cos(a) * 2.5, 4.5 + Math.sin(a) * 2.5));
        }
        IronGolem far = golem(h, 4.5, 13.5);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 0));
        h.assertTrue(j.plunge() && Javelin.plunging(p), "a plunge");
        h.assertTrue(j.getDeltaMovement().y < -2.5, "straight down");
        h.assertTrue(p.getDeltaMovement().y < -1, "pulled down after it");
        float hp = p.getHealth();
        h.runAfterDelay(3, () -> {
            // it lands: the fall damage the landing brings is cancelled, and the shockwave goes off
            Vec3 floor = h.absoluteVec(new Vec3(4.5, 1, 4.5));
            p.moveTo(floor.x, floor.y, floor.z);
            p.fallDistance = 8f;
            p.setOnGround(true);
            h.assertFalse(p.hurt(p.damageSources().fall(), 6f), "no fall damage on the landing");
        });
        h.runAfterDelay(5, () -> {
            h.assertTrue(p.getHealth() == hp, "unhurt");
            h.assertFalse(Javelin.plunging(p), "landed");
            for (IronGolem g : ring) {
                h.assertTrue(hurt(g), "the shockwave hits all round");
            }
            h.assertFalse(hurt(far), "but not far off");
            h.assertTrue(Javelin.shockDamage(8f) > Javelin.shockDamage(2f) && Javelin.shockRadius(8f) > Javelin.shockRadius(2f),
                    "a longer fall, a bigger shockwave");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "plunge2", timeoutTicks = 100)
    public void plungeLandsWhenTheGroundIsReached(GameTestHelper h) {
        yard(h, 0);
        ServerPlayer p = thrower(h, 4.5, 7, 4.5, 90f);
        p.setOnGround(false);
        IronGolem g = golem(h, 6.5, 4.5);
        fullThrow(h, p, javelin(h, 0));
        h.runAfterDelay(4, () -> {   // a short drop (no fall damage at all): the tick sees the landing
            Vec3 floor = h.absoluteVec(new Vec3(4.5, 1, 4.5));
            p.moveTo(floor.x, floor.y, floor.z);
            p.setOnGround(true);
        });
        h.runAfterDelay(8, () -> {
            h.assertFalse(Javelin.plunging(p), "landed");
            h.assertTrue(hurt(g), "a shockwave even from a short plunge");
            done(h, p);
        });
    }

    // ------------------------------------------------------------------------------------------ the recall

    @GameTest(template = YARD, batch = BATCH + "recall", timeoutTicks = 200)
    public void recallPullsTheJavelinHomeThroughMobs(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        ThrownJavelin j = stuckIn(h, p, javelin(h, 0), 12);
        IronGolem g = golem(h, 4.5, 7.0);
        h.startSequence()
                .thenWaitUntil(() -> h.assertTrue(j.stuck(), "stuck in the wall"))
                .thenExecute(() -> {
                    h.assertTrue(Javelin.recall(p) == 1, "one javelin recalled");
                    h.assertTrue(j.recalling(), "on its way");
                })
                .thenWaitUntil(() -> {
                    h.assertTrue(j.isRemoved() && p.getMainHandItem().is(WWItems.WITHERED_JAVELIN), "back in the hand: removed "
                            + j.isRemoved() + ", mode " + j.mode() + " at " + h.relativeVec(j.position()) + ", hand " + p.getMainHandItem());
                    h.assertTrue(hurt(g), "the chain tore through the golem in its path, " + g.getHealth());
                    h.assertTrue(Curses.soulBurning(g), "and set it alight, fire " + g.getRemainingFireTicks());
                })
                .thenExecute(() -> done(h, p))
                .thenSucceed();
    }

    // ------------------------------------------------------------------------------------------ the enchantments

    @GameTest(template = YARD, batch = BATCH + "tether", timeoutTicks = 200)
    public void tetherThreeComesHomeByItselfAfterAHit(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        IronGolem g = golem(h, 4.5, 7.5);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 0, Javelin.TETHER, 3));
        h.assertTrue(ThrownJavelin.RECALL_START + 3 * ThrownJavelin.RECALL_TETHER > ThrownJavelin.RECALL_START
                && ThrownJavelin.CHAIN_DAMAGE + 3 * ThrownJavelin.CHAIN_TETHER_DAMAGE > ThrownJavelin.CHAIN_DAMAGE, "faster, harder chains");
        h.succeedWhen(() -> {
            h.assertTrue(hurt(g), "it hit");
            h.assertTrue(j.isRemoved() && holds(p), "and came home by itself");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "skewer", timeoutTicks = 100)
    public void skewerPiercesMoreAndPinsTheLast(GameTestHelper h) {
        yard(h, 13);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        IronGolem a = golem(h, 4.5, 4.5), b = golem(h, 4.5, 7.0), c = golem(h, 4.5, 9.5);
        ThrownJavelin j = fullThrow(h, p, javelin(h, 0, Javelin.SKEWER, 2));
        h.succeedWhen(() -> {
            h.assertTrue(hurt(a) && hurt(b) && hurt(c), "through two, into the third");
            h.assertTrue(Javelin.pinned(c) && c.getAttributeValue(Attributes.MOVEMENT_SPEED) == 0, "the last one pinned");
            h.assertTrue(j.mode() == ThrownJavelin.PINNED, "the javelin stays in it");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "pyre", timeoutTicks = 100)
    public void pyreWidensTheBurstAndLengthensSoulHeat(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        ItemStack stack = javelin(h, 3, Javelin.PYRE, 2);
        h.assertTrue(Javelin.heatWindow(h.getLevel(), stack) == Javelin.HEAT_WINDOW + 2 * Javelin.HEAT_PYRE, "Soul Heat lasts 8 s");
        IronGolem wide = golem(h, 8.5, 10.5);   // about 4 blocks from where it strikes the wall: past a plain burst
        ThrownJavelin j = fullThrow(h, p, stack);
        h.succeedWhen(() -> {
            h.assertTrue(j.stuck(), "it struck the wall");
            double d = wide.position().add(0, wide.getBbHeight() / 2, 0).distanceTo(j.position());
            h.assertTrue(d > Javelin.BURST_RADIUS, "past a plain burst's reach, " + d);
            h.assertTrue(hurt(wide) && Curses.soulBurning(wide), "Pyre II's burst reaches it");
            done(h, p);
        });
    }

    @GameTest(template = YARD, batch = BATCH + "vault", timeoutTicks = 100)
    public void vaultDashesToTheStuckJavelin(GameTestHelper h) {
        yard(h, 12);
        ServerPlayer p = thrower(h, 4.5, 1, 1.5, 0f);
        ThrownJavelin plain = stuckIn(h, p, javelin(h, 0), 12);
        ThrownJavelin vaulting = stuckIn(h, p, javelin(h, 0, Javelin.VAULT, 1), 12);
        h.assertFalse(Enchantment.areCompatible(holder(h, Javelin.TETHER), holder(h, Javelin.VAULT)), "Vault and Tether exclude each other");
        h.assertTrue(Enchantment.areCompatible(holder(h, Javelin.SKEWER), holder(h, Javelin.PYRE)), "the others mix");
        h.startSequence()
                .thenWaitUntil(() -> h.assertTrue(plain.stuck() && vaulting.stuck(), "both stuck"))
                .thenExecute(() -> {
                    h.assertFalse(Javelin.vault(p, plain.getId()), "no Vault, no dash");
                    h.assertTrue(Javelin.vault(p, vaulting.getId()), "Vault: a dash");
                    Vec3 to = vaulting.position().subtract(p.position()).normalize();
                    h.assertTrue(p.getDeltaMovement().normalize().dot(to) > 0.95 && p.getDeltaMovement().length() > 1.2,
                            "toward the javelin, fast: " + p.getDeltaMovement());
                    h.assertFalse(p.hurt(p.damageSources().fall(), 6f), "no fall damage on the way");
                })
                .thenExecute(() -> done(h, p))
                .thenSucceed();
    }

    @GameTest(template = EMPTY_STRUCTURE, batch = BATCH + "table")
    public void enchantingTableOffersTheJavelinsEnchantments(GameTestHelper h) {
        var reg = h.getLevel().registryAccess().registryOrThrow(Registries.ENCHANTMENT);
        HolderSet.Named<Enchantment> table = reg.getTag(EnchantmentTags.IN_ENCHANTING_TABLE).orElseThrow();
        List<ResourceKey<Enchantment>> offered = new ArrayList<>();
        for (int power = 1; power <= 30; power++) {
            for (EnchantmentInstance e : EnchantmentHelper.getAvailableEnchantmentResults(power, new ItemStack(WWItems.WITHERED_JAVELIN), table.stream())) {
                e.enchantment.unwrapKey().ifPresent(k -> {
                    if (!offered.contains(k)) {
                        offered.add(k);
                    }
                });
            }
        }
        for (ResourceKey<Enchantment> k : List.of(Javelin.TETHER, Javelin.SKEWER, Javelin.PYRE, Javelin.VAULT, Enchantments.UNBREAKING)) {
            h.assertTrue(offered.contains(k), k.location() + " is offered for the javelin, " + offered);
        }
        h.assertFalse(offered.contains(Enchantments.SHARPNESS) || offered.contains(Enchantments.LOYALTY), "no sword or trident ones");
        h.assertTrue(holder(h, Enchantments.MENDING).value().canEnchant(new ItemStack(WWItems.WITHERED_JAVELIN)), "Mending fits");
        h.assertFalse(holder(h, Javelin.TETHER).value().canEnchant(new ItemStack(Items.TRIDENT)), "Tether is the javelin's alone");
        List<ResourceKey<Enchantment>> books = new ArrayList<>();
        for (EnchantmentInstance e : EnchantmentHelper.getAvailableEnchantmentResults(20, new ItemStack(Items.BOOK), table.stream())) {
            e.enchantment.unwrapKey().ifPresent(books::add);
        }
        h.assertTrue(books.contains(Javelin.SKEWER), "books take them too");
        h.succeed();
    }
}
