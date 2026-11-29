package dev.lowpix.winterworks.nether;

import dev.lowpix.winterworks.RegistryAliases;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.curse.Curses;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.LootPool;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.entries.LootItem;
import net.minecraft.world.level.storage.loot.predicates.LootItemRandomChanceCondition;
import net.minecraft.world.level.storage.loot.providers.number.ConstantValue;
import net.minecraft.world.phys.Vec3;

/**
 * The Withered Javelin's play (docs/FIXES_0_4.md "The Withered Javelin"): not a trident, not a spear, a javelin with
 * its own combo and ability, like the mace.
 * <ul>
 * <li><b>Throw</b>: hold use to charge, let go to throw ({@link #throwJavelin}); it flies fast and flat and sticks.</li>
 * <li><b>Soul Heat</b>: hits (a strong jab or a thrown hit) within {@link #HEAT_WINDOW} ticks of the last build up to
 * three stacks on the javelin ({@link SoulHeat}); a full-charge throw spends them all: 1 ignites (soul fire), 2 also
 * pierces through to a second target, 3 also detonates a soul-fire burst where it stops ({@link #burst}).</li>
 * <li><b>Plunge</b>: thrown straight down while falling, it pulls you down after it and you land in a shockwave scaled
 * by the fall ({@link #shockwave}); that landing takes no fall damage.</li>
 * <li><b>Recall</b>: sneak-use with an empty hand pulls your javelins home along chains of soul fire that hurt the
 * mobs in their path ({@link #recall}).</li>
 * <li>Enchantments (data/winterworks/enchantment, javelin-only): Tether (a faster, harder recall; at III it comes home
 * by itself after a hit), Skewer (pierces more, pins the last target), Pyre (bigger bursts, longer Soul Heat) and Vault
 * (sneak-jump dashes you to the stuck javelin; not with Tether).</li>
 * </ul>
 * Getting one: the Withered Commander drops the Withered Spearhead, bastion chests hold Gilded Bindings
 * ({@link #TREASURE_CHANCE}, {@link #BASTION_CHANCE}); spearhead over binding over blaze rod. Old Netherite Spears load
 * as javelins (a registry alias).
 */
public final class Javelin {
    public static final ResourceKey<Enchantment> TETHER = enchantment("tether"), SKEWER = enchantment("skewer"),
            PYRE = enchantment("pyre"), VAULT = enchantment("vault");
    public static final DataComponentType<SoulHeat> SOUL_HEAT = Registry.register(BuiltInRegistries.DATA_COMPONENT_TYPE,
            Winterworks.id("soul_heat"), DataComponentType.<SoulHeat>builder().persistent(SoulHeat.CODEC)
                    .networkSynchronized(SoulHeat.STREAM_CODEC).build());
    @SuppressWarnings("UnstableApiUsage")
    public static final AttachmentType<JavelinPose> POSE = AttachmentRegistry.<JavelinPose>builder()
            .syncWith(JavelinPose.STREAM_CODEC, net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate.all())
            .buildAndRegister(Winterworks.id("javelin_pose"));

    /** Soul Heat: stacks, the window (ticks; Pyre adds per level), soul fire from a spent stack. */
    public static final int MAX_HEAT = 3, HEAT_WINDOW = 80, HEAT_PYRE = 40, IGNITE_TICKS = 100;
    /** The throw: speed at half and full charge (blocks per tick); the plunge's straight-down speed and least pitch. */
    public static final float SPEED_MIN = 1.8f, SPEED_MAX = 3.2f, PLUNGE_SPEED = 3.0f, PLUNGE_PITCH = 55f;
    /** The 3-stack burst: radius and damage at its heart (Pyre adds per level); soul fire it lights. */
    public static final double BURST_RADIUS = 3.0, BURST_PYRE_RADIUS = 1.0;
    public static final float BURST_DAMAGE = 6.8f, BURST_PYRE_DAMAGE = 1.7f;
    public static final int BURST_FIRE = 80;
    /** Vault: how far the stuck javelin may be and how fast you go (per level I, II). */
    public static final double[] VAULT_RANGE = {0, 24, 40}, VAULT_SPEED = {0, 1.5, 2.1};
    /** Gilded Binding in bastion chests: the treasure room, and the others (bridge, hoglin stable, other). */
    public static final float TREASURE_CHANCE = 0.25f, BASTION_CHANCE = 0.10f;
    private static final ResourceLocation PIN_SPEED = Winterworks.id("javelin_pin_speed"), PIN_JUMP = Winterworks.id("javelin_pin_jump");

    /** Players plunging: where they started and the longest fall seen. */
    private static final Map<UUID, Plunge> PLUNGES = new HashMap<>();
    /** Players who just landed a plunge or are vaulting: no fall damage until this game tick. */
    private static final Map<UUID, Long> NO_FALL = new HashMap<>();
    /** Mobs pinned by Skewer, until this game tick. */
    private static final Map<LivingEntity, Long> PINS = new WeakHashMap<>();
    /** Was the player's last melee hit with the javelin a strong one (near a full attack charge)? */
    private static final Map<Player, Boolean> STRONG_JAB = new WeakHashMap<>();

    private static final class Plunge {
        final double startY;
        double peak;
        int ticks;

        Plunge(double startY, double peak) {
            this.startY = startY;
            this.peak = peak;
        }
    }

    private Javelin() {}

    private static ResourceKey<Enchantment> enchantment(String name) {
        return ResourceKey.create(Registries.ENCHANTMENT, Winterworks.id(name));
    }

    public static void init() {
        RegistryAliases.add(Registries.ITEM, Winterworks.id("netherite_spear"), Winterworks.id("withered_javelin"));
        PayloadTypeRegistry.playC2S().register(JavelinPayloads.Recall.TYPE, JavelinPayloads.Recall.CODEC);
        PayloadTypeRegistry.playC2S().register(JavelinPayloads.Vault.TYPE, JavelinPayloads.Vault.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(JavelinPayloads.Recall.TYPE, (payload, ctx) -> recall(ctx.player()));
        ServerPlayNetworking.registerGlobalReceiver(JavelinPayloads.Vault.TYPE, (payload, ctx) -> vault(ctx.player(), payload.javelin()));
        ServerTickEvents.END_SERVER_TICK.register(Javelin::tick);
        ServerLivingEntityEvents.ALLOW_DAMAGE.register((entity, source, amount) ->
                !(entity instanceof ServerPlayer p && source.is(DamageTypeTags.IS_FALL) && cancelFall(p)));
        ServerLifecycleEvents.SERVER_STOPPED.register(server -> {
            PLUNGES.clear();
            NO_FALL.clear();
            PINS.clear();
        });
        LootTableEvents.MODIFY.register((key, builder, source, registries) -> {
            if (!source.isBuiltin()) {
                return;
            }
            if (BuiltInLootTables.BASTION_TREASURE.equals(key)) {
                builder.withPool(binding(TREASURE_CHANCE));
            } else if (BuiltInLootTables.BASTION_OTHER.equals(key) || BuiltInLootTables.BASTION_BRIDGE.equals(key)
                    || BuiltInLootTables.BASTION_HOGLIN_STABLE.equals(key)) {
                builder.withPool(binding(BASTION_CHANCE));
            }
        });
    }

    private static LootPool.Builder binding(float chance) {
        return LootPool.lootPool().setRolls(ConstantValue.exactly(1)).add(LootItem.lootTableItem(WWItems.GILDED_BINDING))
                .when(LootItemRandomChanceCondition.randomChance(chance));
    }

    /** The bastion chests that hold a Gilded Binding sometimes (tests). */
    public static List<ResourceKey<LootTable>> bastionChests() {
        return List.of(BuiltInLootTables.BASTION_TREASURE, BuiltInLootTables.BASTION_OTHER, BuiltInLootTables.BASTION_BRIDGE,
                BuiltInLootTables.BASTION_HOGLIN_STABLE);
    }

    // ------------------------------------------------------------------------------------------------ helpers

    /** The level of a javelin enchantment on `stack` (0 if the enchantment or the level's registries lack it). */
    public static int level(Level level, ResourceKey<Enchantment> key, ItemStack stack) {
        if (stack.isEmpty()) {
            return 0;
        }
        return level.registryAccess().registry(Registries.ENCHANTMENT).flatMap(r -> r.getHolder(key))
                .map(h -> EnchantmentHelper.getItemEnchantmentLevel(h, stack)).orElse(0);
    }

    /** `e` is `p`'s own tamed animal (never hit by the burst, the chain or the shockwave). */
    public static boolean ownPet(Player p, Entity e) {
        return e instanceof OwnableEntity o && p.getUUID().equals(o.getOwnerUUID());
    }

    static boolean spares(Player p, LivingEntity e) {
        return e == p || !e.isAlive() || e.isSpectator() || p.isAlliedTo(e) || ownPet(p, e) || e instanceof ArmorStand a && a.isMarker();
    }

    public static void setPose(ServerPlayer p, byte kind, int javelin) {
        p.setAttached(POSE, new JavelinPose(kind, p.level().getGameTime(), javelin));
    }

    public static void clearPose(ServerPlayer p) {
        p.removeAttached(POSE);
    }

    // ------------------------------------------------------------------------------------------------ Soul Heat

    /** Soul Heat stacks burning on `stack` now. */
    public static int heat(ItemStack stack, Level level) {
        SoulHeat h = stack.get(SOUL_HEAT);
        return h == null ? 0 : h.at(level.getGameTime());
    }

    /** How long Soul Heat lasts after a hit on this javelin (Pyre stretches it). */
    public static int heatWindow(Level level, ItemStack stack) {
        return HEAT_WINDOW + HEAT_PYRE * level(level, PYRE, stack);
    }

    /** A hit: one more stack (up to three), and the window opens again. Server side. */
    public static void addHeat(ItemStack stack, Level level, Player p) {
        int stacks = Math.min(MAX_HEAT, heat(stack, level) + 1);
        stack.set(SOUL_HEAT, new SoulHeat(stacks, level.getGameTime() + heatWindow(level, stack)));
        level.playSound(null, p.getX(), p.getY(), p.getZ(), WWSounds.JAVELIN_HEAT, SoundSource.PLAYERS, 0.6f, 0.8f + 0.25f * stacks);
        if (level instanceof ServerLevel sl) {
            Vec3 hand = p.getEyePosition().add(p.getLookAngle().scale(0.6)).add(0, -0.35, 0);
            sl.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, hand.x, hand.y, hand.z, 3 + 2 * stacks, 0.12, 0.12, 0.12, 0.02);
        }
    }

    public static void noteJab(Player p, boolean strong) {
        STRONG_JAB.put(p, strong);
    }

    /** Was the hit that just landed a strong jab? (Weak spam clicks build nothing.) */
    public static boolean takeJab(Player p) {
        Boolean strong = STRONG_JAB.remove(p);
        return strong == null || strong;
    }

    // ------------------------------------------------------------------------------------------------ the throw

    /** Blocks per tick for a throw of this power (0.5 - 1). */
    public static float speed(float power) {
        return SPEED_MIN + (SPEED_MAX - SPEED_MIN) * Mth.clamp((power - 0.5f) / 0.5f, 0f, 1f);
    }

    /** Could `p` plunge now (in the air, looking steeply down, not flying, gliding, riding or swimming)? */
    public static boolean canPlunge(Player p) {
        return !p.onGround() && !p.isFallFlying() && !p.getAbilities().flying && !p.isPassenger() && !p.isInWater()
                && p.getXRot() >= PLUNGE_PITCH;
    }

    /**
     * Let go of a charged javelin: thrown (or plunged), the Soul Heat of a full charge spent with it. Both sides; the
     * server makes the javelin. Returns the thrown javelin (null on the client or if it broke).
     */
    public static ThrownJavelin throwJavelin(Level level, Player player, ItemStack stack, float power, boolean full) {
        boolean plunge = canPlunge(player);
        if (level.isClientSide) {
            return null;
        }
        int spend = full ? heat(stack, level) : 0;
        stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(player.getUsedItemHand()));
        if (stack.isEmpty()) {
            return null;
        }
        ItemStack thrown = stack.copy();
        thrown.setCount(1);
        thrown.remove(SOUL_HEAT);
        if (spend == 0 && stack.has(SOUL_HEAT)) {
            thrown.set(SOUL_HEAT, stack.get(SOUL_HEAT));   // unspent heat flies with it
        }
        ThrownJavelin j = new ThrownJavelin(level, player, thrown);
        j.arm(power, spend, plunge);
        if (plunge) {
            Vec3 look = player.getLookAngle();
            j.setDeltaMovement(look.x * 0.12, -PLUNGE_SPEED, look.z * 0.12);
            j.setXRot(-90f);
            j.setYRot(player.getYRot());
            j.xRotO = j.getXRot();
            j.yRotO = j.getYRot();
        } else {
            j.shootFromRotation(player, player.getXRot(), player.getYRot(), 0f, speed(power), full ? 0f : 0.8f);
        }
        if (player.hasInfiniteMaterials()) {
            j.pickup = AbstractArrow.Pickup.CREATIVE_ONLY;
        }
        level.addFreshEntity(j);
        level.playSound(null, j, WWSounds.JAVELIN_THROW, SoundSource.PLAYERS, 1f, 0.9f + 0.2f * power);
        if (spend > 0) {
            level.playSound(null, j, WWSounds.JAVELIN_IGNITE, SoundSource.PLAYERS, 0.8f + 0.2f * spend, 1.2f - 0.1f * spend);
            stack.remove(SOUL_HEAT);
        }
        if (!player.hasInfiniteMaterials()) {
            player.getInventory().removeItem(stack);
        }
        player.awardStat(Stats.ITEM_USED.get(stack.getItem()));
        if (player instanceof ServerPlayer sp) {
            if (plunge) {
                startPlunge(sp, j);
            } else {
                setPose(sp, JavelinPose.THROW, j.getId());
            }
        }
        return j;
    }

    // ------------------------------------------------------------------------------------------------ the burst

    /**
     * Three stacks spent: a soul-fire burst at `at`. Everything round it but the thrower (and the thrower's allies and
     * pets) takes up to {@link #BURST_DAMAGE} (less toward the edge), is thrown back and burns with soul fire. No block
     * is harmed.
     */
    public static void burst(ServerLevel level, Vec3 at, Entity javelin, Entity owner, int pyre) {
        double radius = BURST_RADIUS + BURST_PYRE_RADIUS * pyre;
        float damage = BURST_DAMAGE + BURST_PYRE_DAMAGE * pyre;
        var source = level.damageSources().explosion(javelin, owner);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, new net.minecraft.world.phys.AABB(at, at).inflate(radius))) {
            if (owner instanceof Player p ? spares(p, e) : e == owner || !e.isAlive()) {
                continue;
            }
            double d = e.position().add(0, e.getBbHeight() * 0.5, 0).distanceTo(at);
            if (d > radius) {
                continue;
            }
            double k = 1.0 - 0.5 * d / radius;
            if (e.hurt(source, (float) (damage * k))) {
                Curses.soulIgnite(e, BURST_FIRE + 20 * pyre);
                Vec3 push = e.position().subtract(at).multiply(1, 0, 1);
                push = push.lengthSqr() < 1.0e-4 ? Vec3.ZERO : push.normalize().scale(0.7 * k * (1.0 - e.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE)));
                e.push(push.x, 0.35 * k, push.z);
                e.hurtMarked = true;
            }
        }
        level.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y, at.z, 1, 0, 0, 0, 0);
        level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, at.x, at.y + 0.3, at.z, (int) (30 + 10 * pyre), radius * 0.35, 0.4, radius * 0.35, 0.12);
        level.sendParticles(ParticleTypes.SOUL, at.x, at.y + 0.5, at.z, 12 + 4 * pyre, radius * 0.3, 0.4, radius * 0.3, 0.04);
        for (int i = 0; i < 24; i++) {   // a ring of soul fire at the edge
            double a = i * Math.PI * 2 / 24;
            level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, at.x + Math.cos(a) * radius * 0.8, at.y + 0.2, at.z + Math.sin(a) * radius * 0.8,
                    1, 0, 0.05, 0, 0.02);
        }
        level.playSound(null, at.x, at.y, at.z, WWSounds.JAVELIN_BURST, SoundSource.PLAYERS, 1.4f, 1f);
    }

    // ------------------------------------------------------------------------------------------------ pins (Skewer)

    /** Ticks Skewer holds the last target (I: 1 s, II: 1.5 s, III: 2 s). */
    public static int pinTicks(int skewer) {
        return 10 + 10 * skewer;
    }

    /** Hold `e` in place for `ticks`: no walking, no jumping. */
    public static void pin(LivingEntity e, int ticks) {
        modifier(e.getAttribute(Attributes.MOVEMENT_SPEED), PIN_SPEED);
        modifier(e.getAttribute(Attributes.JUMP_STRENGTH), PIN_JUMP);
        PINS.put(e, e.level().getGameTime() + ticks);
        e.setDeltaMovement(0, Math.min(0, e.getDeltaMovement().y), 0);
        e.hurtMarked = true;
    }

    private static void modifier(AttributeInstance a, ResourceLocation id) {
        if (a != null && !a.hasModifier(id)) {
            a.addTransientModifier(new AttributeModifier(id, -1.0, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    public static boolean pinned(LivingEntity e) {
        Long until = PINS.get(e);
        return until != null && e.level().getGameTime() < until;
    }

    private static void unpin(LivingEntity e) {
        AttributeInstance speed = e.getAttribute(Attributes.MOVEMENT_SPEED), jump = e.getAttribute(Attributes.JUMP_STRENGTH);
        if (speed != null) {
            speed.removeModifier(PIN_SPEED);
        }
        if (jump != null) {
            jump.removeModifier(PIN_JUMP);
        }
    }

    // ------------------------------------------------------------------------------------------------ the plunge

    private static void startPlunge(ServerPlayer p, ThrownJavelin j) {
        PLUNGES.put(p.getUUID(), new Plunge(p.getY(), Math.max(0, p.fallDistance)));
        Vec3 m = p.getDeltaMovement();
        p.setDeltaMovement(m.x * 0.3, Math.min(m.y, -1.2), m.z * 0.3);
        p.hurtMarked = true;
        setPose(p, JavelinPose.PLUNGE, j.getId());
    }

    public static boolean plunging(Player p) {
        return PLUNGES.containsKey(p.getUUID());
    }

    /** Fall damage: none on a plunge's landing (which lands it here, if the tick didn't first), nor while vaulting. */
    private static boolean cancelFall(ServerPlayer p) {
        Plunge pl = PLUNGES.get(p.getUUID());
        if (pl != null) {
            land(p, pl);
            return true;
        }
        Long until = NO_FALL.get(p.getUUID());
        return until != null && p.level().getGameTime() <= until;
    }

    private static void land(ServerPlayer p, Plunge pl) {
        PLUNGES.remove(p.getUUID());
        NO_FALL.put(p.getUUID(), p.level().getGameTime() + 10);
        float fall = (float) Math.max(pl.peak, Math.max(p.fallDistance, pl.startY - p.getY()));
        shockwave(p, fall);
        p.resetFallDistance();
        clearPose(p);
    }

    /** Radius (blocks) and heart damage of a plunge's shockwave after falling `fall` blocks. */
    public static double shockRadius(float fall) {
        return Mth.clamp(2.5 + fall * 0.3, 2.5, 8.0);
    }

    /** (Round 4's nerf: 85% of the first release's 4 + 1.5 a block, then 0.5 a block past 8, at most 30.) */
    public static float shockDamage(float fall) {
        return SHOCK_SCALE * Math.min(30f, 4f + (fall <= 8f ? 1.5f * fall : 12f + 0.5f * (fall - 8f)));
    }

    public static final float SHOCK_SCALE = 0.85f;

    /** The plunge lands: a shockwave round `p` (mace-like), scaled by how far it fell. */
    public static void shockwave(ServerPlayer p, float fall) {
        ServerLevel level = p.serverLevel();
        double radius = shockRadius(fall);
        float damage = shockDamage(fall);
        Vec3 at = p.position();
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(radius, 2.0, radius))) {
            if (spares(p, e)) {
                continue;
            }
            double d = Math.sqrt(e.distanceToSqr(at.x, e.getY(), at.z));
            if (d > radius) {
                continue;
            }
            double k = 1.0 - 0.5 * d / radius;
            if (e.hurt(p.damageSources().playerAttack(p), (float) (damage * k))) {
                Vec3 push = e.position().subtract(at).multiply(1, 0, 1);
                double power = (radius - d) * 0.3 * (fall > 5f ? 1.6 : 1.0) * (1.0 - e.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE));
                push = push.lengthSqr() < 1.0e-4 ? Vec3.ZERO : push.normalize().scale(power);
                e.push(push.x, 0.5 + Math.min(0.4, fall * 0.03), push.z);
                if (e instanceof ServerPlayer sp) {
                    sp.connection.send(new ClientboundSetEntityMotionPacket(sp));
                }
                e.hurtMarked = true;
            }
        }
        level.levelEvent(2013, p.getOnPos(), 750);   // the mace's smash dust
        int ring = (int) (radius * 6);
        for (int i = 0; i < ring; i++) {
            double a = i * Math.PI * 2 / ring;
            for (double r = 1.0; r <= radius; r += Math.max(1.0, radius / 3)) {
                level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, at.x + Math.cos(a) * r, at.y + 0.15, at.z + Math.sin(a) * r, 1,
                        Math.cos(a) * 0.1, 0.02, Math.sin(a) * 0.1, 0.06);
            }
        }
        level.sendParticles(ParticleTypes.SOUL, at.x, at.y + 0.3, at.z, 10, radius * 0.3, 0.2, radius * 0.3, 0.05);
        if (fall > 5f) {
            level.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y + 0.2, at.z, 1, 0, 0, 0, 0);
        }
        level.playSound(null, at.x, at.y, at.z, WWSounds.JAVELIN_PLUNGE, SoundSource.PLAYERS, 1.2f, fall > 5f ? 0.8f : 1f);
    }

    // ------------------------------------------------------------------------------------------------ recall, catch

    /** Sneak-use with an empty hand: every javelin of yours within reach of the chain comes home. Returns how many. */
    public static int recall(ServerPlayer p) {
        List<ThrownJavelin> mine = p.serverLevel().getEntitiesOfClass(ThrownJavelin.class, p.getBoundingBox().inflate(ThrownJavelin.RECALL_RANGE),
                j -> j.isThrownBy(p) && !j.recalling());
        for (ThrownJavelin j : mine) {
            j.startRecall();
        }
        if (!mine.isEmpty()) {
            p.swing(net.minecraft.world.InteractionHand.MAIN_HAND, true);
        }
        return mine.size();
    }

    /** The javelin is home: into the hand that threw it if that is free, else anywhere, else at the feet. */
    static void catchJavelin(ThrownJavelin j, Entity owner) {
        if (j.pickup == AbstractArrow.Pickup.ALLOWED && owner instanceof Player p) {
            giveBack(p, j.stack().copy());
        }
        j.level().playSound(null, owner.getX(), owner.getY(), owner.getZ(), WWSounds.JAVELIN_CATCH, SoundSource.PLAYERS, 1f, 1f);
        if (owner instanceof ServerPlayer sp) {
            setPose(sp, JavelinPose.CATCH, -1);
        }
        j.discard();
    }

    public static void giveBack(Player p, ItemStack stack) {
        Inventory inv = p.getInventory();
        if (inv.getSelected().isEmpty()) {
            inv.setItem(inv.selected, stack);
        } else if (!inv.add(stack)) {
            p.drop(stack, false);
        }
    }

    // ------------------------------------------------------------------------------------------------ vault

    /** Sneak-jump toward your stuck javelin (Vault): validated here, the dash itself is the client's. */
    public static boolean vault(ServerPlayer p, int javelin) {
        if (!(p.level().getEntity(javelin) instanceof ThrownJavelin j) || !j.isThrownBy(p) || !j.stuck()) {
            return false;
        }
        int v = Math.min(2, level(p.level(), VAULT, j.stack()));
        if (v <= 0 || p.distanceTo(j) > VAULT_RANGE[v]) {
            return false;
        }
        NO_FALL.put(p.getUUID(), p.level().getGameTime() + 60);
        setPose(p, JavelinPose.VAULT, j.getId());
        Vec3 to = j.position().add(0, 0.6, 0).subtract(p.position());
        p.setDeltaMovement(to.normalize().scale(VAULT_SPEED[v]));
        p.level().playSound(null, p.getX(), p.getY(), p.getZ(), WWSounds.JAVELIN_VAULT, SoundSource.PLAYERS, 1f, 1f);
        return true;
    }

    // ------------------------------------------------------------------------------------------------ tick

    private static void tick(MinecraftServer server) {
        if (!PLUNGES.isEmpty()) {
            List<ServerPlayer> landed = new java.util.ArrayList<>();
            for (Iterator<Map.Entry<UUID, Plunge>> it = PLUNGES.entrySet().iterator(); it.hasNext(); ) {
                Map.Entry<UUID, Plunge> en = it.next();
                ServerPlayer p = server.getPlayerList().getPlayer(en.getKey());
                Plunge pl = en.getValue();
                if (p == null || !p.isAlive() || ++pl.ticks > 200) {
                    it.remove();
                    if (p != null) {
                        clearPose(p);
                    }
                    continue;
                }
                pl.peak = Math.max(pl.peak, Math.max(p.fallDistance, pl.startY - p.getY()));
                if (pl.ticks > 2 && (p.onGround() || p.isInWater() || p.isFallFlying() || p.getAbilities().flying)) {
                    landed.add(p);
                }
            }
            for (ServerPlayer p : landed) {
                Plunge pl = PLUNGES.get(p.getUUID());
                if (pl != null) {
                    land(p, pl);
                }
            }
        }
        if (!NO_FALL.isEmpty()) {
            long now = server.overworld().getGameTime();
            NO_FALL.entrySet().removeIf(en -> {
                if (en.getValue() >= now) {
                    return false;
                }
                ServerPlayer p = server.getPlayerList().getPlayer(en.getKey());
                if (p != null && p.getAttached(POSE) != null && p.getAttached(POSE).kind() == JavelinPose.VAULT) {
                    clearPose(p);
                }
                return true;
            });
        }
        if (!PINS.isEmpty()) {
            for (Iterator<Map.Entry<LivingEntity, Long>> it = PINS.entrySet().iterator(); it.hasNext(); ) {
                Map.Entry<LivingEntity, Long> en = it.next();
                LivingEntity e = en.getKey();
                if (e == null || e.isRemoved() || !e.isAlive() || e.level().getGameTime() >= en.getValue()) {
                    it.remove();
                    if (e != null) {
                        unpin(e);
                    }
                } else {
                    Vec3 m = e.getDeltaMovement();
                    if (m.x != 0 || m.z != 0) {
                        e.setDeltaMovement(0, Math.min(0, m.y), 0);
                    }
                }
            }
        }
    }
}
