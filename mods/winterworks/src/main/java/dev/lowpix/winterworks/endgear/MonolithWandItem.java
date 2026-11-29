package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.end.FallingMeteorite;
import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.List;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.SlotAccess;
import net.minecraft.world.inventory.ClickAction;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The Monolith Wand (docs/END_UPDATE.md sections 11, 16 and 17).
 *
 * <p><b>Use</b> it on a living entity within 24 blocks (in sight) to petrify it for 8 s in an invulnerable obsidian
 * shell (end.Petrify): a crackling beam from the eye, violet turning to meteor fire, the crown's serpents lunging
 * (client.endgear.GearEffects, MonolithWandRenderer). 3 s cooldown, {@link #PETRIFY_COST} End Power per petrification;
 * bosses (winterworks:petrify_immune) shrug it off (the beam fizzles grey: cooldown, no cost).
 *
 * <p><b>Sneak and hold use</b> to charge it with the Monolith's violet energy ({@link #CHARGE_TICKS}, 3 s): energy streams
 * spiral in from all round into the crystal, the serpents rear back and hiss, the eye blazes, a hum rises and a ring
 * round the crosshair fills (client.endgear.WandFx). Let go at full charge to <b>summon a meteorite</b> onto the block
 * you look at, up to {@link #METEOR_RANGE} blocks away: a ring of violet runes lights up there, and a burning meteorite
 * (end.FallingMeteorite, the wand kind) streaks down onto it and blasts everything near but you
 * (end.MeteorImpact.wandImpact). {@link #METEOR_COOLDOWN} ticks of cooldown and {@link #METEOR_COST} End Power. Let go
 * early, or with nothing in reach, and the charge fizzles (no cooldown; only the charging's trickle is spent).
 *
 * <p><b>End Power</b> (docs/END_UPDATE.md section 19, endgear.EndPower), not durability: charging drains
 * {@link #CHARGE_DRAIN} a tick, a petrification {@link #PETRIFY_COST}, a meteorite {@link #METEOR_COST}. Depleted, it
 * does nothing until repaired with a Monolith Eye (a full charge).
 */
public class MonolithWandItem extends Item implements EndPowered {
    public static final double RANGE = 24.0;
    public static final int PETRIFY_TICKS = 160, COOLDOWN = 60;
    /** Ticks of charging to summon a meteorite. */
    public static final int CHARGE_TICKS = 60;
    /** How far the meteorite can be called (blocks), its cooldown (ticks) and what it costs the wand. */
    public static final double METEOR_RANGE = 48.0;
    public static final int METEOR_COOLDOWN = 320;
    /** End Power: per petrification, per meteorite, per tick of charging (up to a full charge). */
    public static final int PETRIFY_COST = 300, METEOR_COST = 1200, CHARGE_DRAIN = 4;
    private static final int USE_DURATION = 72000;

    public MonolithWandItem(Properties p) {
        super(p);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!EndPower.usable(stack)) {   // Depleted: the eye stays dark
            if (!level.isClientSide) {
                level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_FIZZLE, SoundSource.PLAYERS, 0.5f, 0.6f);
                player.getCooldowns().addCooldown(this, 10);
            }
            return InteractionResultHolder.fail(stack);
        }
        if (player.isShiftKeyDown()) {   // the charge
            player.startUsingItem(hand);
            if (!level.isClientSide) {
                level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_HISS, SoundSource.PLAYERS, 0.55f,
                        1.15f + level.random.nextFloat() * 0.1f);
            }
            return InteractionResultHolder.consume(stack);
        }
        LivingEntity target = target(player);
        if (target == null) {
            return InteractionResultHolder.pass(stack);
        }
        if (level instanceof ServerLevel server) {
            fire(server, player, hand, target);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return USE_DURATION;
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.NONE;   // the arms and the first-person staff are posed by client.endgear (WandPoses, MonolithWandRenderer)
    }

    /** While charging: the serpents hiss as the charge builds, a chime at full charge, and the wand lights its holder. */
    @Override
    public void onUseTick(Level level, LivingEntity entity, ItemStack stack, int remaining) {
        if (!(level instanceof ServerLevel sl)) {
            return;
        }
        int t = USE_DURATION - remaining;
        if (t <= CHARGE_TICKS && EndPower.drain(entity, stack, CHARGE_DRAIN)) {
            return;   // ran flat while charging: Depleted, the charge dies
        }
        double x = entity.getX(), y = entity.getEyeY(), z = entity.getZ();
        if (t == 14 || t == 36) {
            level.playSound(null, x, y, z, EndSounds.WAND_HISS, SoundSource.PLAYERS, 0.5f + t / 120f, 0.95f + level.random.nextFloat() * 0.15f);
        }
        if (t == CHARGE_TICKS) {
            level.playSound(null, x, y, z, EndSounds.WAND_CHARGED, SoundSource.PLAYERS, 1.0f, 1.0f);
            level.playSound(null, x, y, z, EndSounds.WAND_HISS, SoundSource.PLAYERS, 0.8f, 0.85f);
        }
        if (t >= CHARGE_TICKS / 2 && t % 4 == 0) {   // the crystal's glow lights the holder (a flash that fades by itself)
            ImpactLightBlock.flash(sl, BlockPos.containing(x, y + 0.3, z), 6 + Math.min(8, (t - CHARGE_TICKS / 2) / 4));
        }
    }

    @Override
    public void releaseUsing(ItemStack stack, Level level, LivingEntity entity, int timeLeft) {
        if (!(level instanceof ServerLevel sl) || !(entity instanceof Player player)) {
            return;
        }
        int t = USE_DURATION - timeLeft;
        InteractionHand hand = entity.getUsedItemHand();
        if (t < CHARGE_TICKS || !summon(sl, player, hand)) {
            fizzle(sl, player);
        }
    }

    /** How long `e` has been charging a Monolith Wand (ticks), or 0. Both sides. */
    public static int chargeTicks(LivingEntity e) {
        return e.isUsingItem() && e.getUseItem().getItem() instanceof MonolithWandItem ? e.getTicksUsingItem() : 0;
    }

    /** The charge, 0..1 (1 = ready to summon). */
    public static float charge(LivingEntity e, float partial) {
        int t = chargeTicks(e);
        return t <= 0 ? 0f : Math.min(1f, (t + partial) / CHARGE_TICKS);
    }

    // ------------------------------------------------------------------------------------------------ the meteorite

    /**
     * Calls a meteorite down where `player` is looking (within METEOR_RANGE): the ring of runes, the meteor, sounds,
     * cooldown and wear. False (and nothing happens) if there is nothing in reach to strike.
     */
    public static boolean summon(ServerLevel level, Player player, InteractionHand hand) {
        BlockHitResult hit = aim(player);
        if (hit.getType() == HitResult.Type.MISS) {
            return false;
        }
        Vec3 target = landing(level, hit);
        FallingMeteorite m = FallingMeteorite.summon(level, player, target, level.random.nextLong());
        int eta = FallingMeteorite.flightTicks(m.position(), target);
        send(player, new EndGearPayloads.WandSummon(player.getId(), target, eta));
        level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_SUMMON, SoundSource.PLAYERS, 1.2f, 1.0f);
        level.playSound(null, target.x, target.y, target.z, EndSounds.WAND_RUNES, SoundSource.PLAYERS, 1.5f, 1.0f);
        ItemStack stack = player.getItemInHand(hand);
        player.getCooldowns().addCooldown(stack.getItem(), METEOR_COOLDOWN);
        player.awardStat(Stats.ITEM_USED.get(stack.getItem()));
        EndPower.drain(player, stack, METEOR_COST);
        player.swing(hand, true);
        return true;
    }

    /** The charge comes to nothing: a sputter and a fizzle (no cooldown, no wear). */
    public static void fizzle(ServerLevel level, Player player) {
        level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_FIZZLE, SoundSource.PLAYERS, 0.9f,
                0.95f + level.random.nextFloat() * 0.1f);
        send(player, new EndGearPayloads.WandFizzle(player.getId()));
    }

    /** What `player` is aiming the meteorite at: the first block (or fluid surface) along their view, within range. */
    public static BlockHitResult aim(Player player) {
        Vec3 eye = player.getEyePosition();
        Vec3 end = eye.add(player.getViewVector(1f).scale(METEOR_RANGE));
        return player.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, player));
    }

    /**
     * Where the meteorite lands for an aim that hit something: on the top it hit, or, for the side of a wall or the
     * underside of a ledge, on the ground in front of it (up to 16 blocks below).
     */
    public static Vec3 landing(Level level, BlockHitResult hit) {
        if (hit.getDirection() == Direction.UP) {
            return hit.getLocation();
        }
        BlockPos air = hit.getBlockPos().relative(hit.getDirection());
        for (int dy = 0; dy > -16; dy--) {
            BlockPos p = air.offset(0, dy, 0), below = p.below();
            VoxelShape shape = level.getBlockState(below).getCollisionShape(level, below);
            if (!shape.isEmpty()) {
                return new Vec3(p.getX() + 0.5, below.getY() + shape.max(Direction.Axis.Y), p.getZ() + 0.5);
            }
            if (!level.getFluidState(below).isEmpty()) {
                return new Vec3(p.getX() + 0.5, below.getY() + level.getFluidState(below).getHeight(level, below), p.getZ() + 0.5);
            }
        }
        return hit.getLocation();
    }

    /** Sends a wand effect to everyone who sees `player`, and to them. */
    private static void send(Player player, CustomPacketPayload payload) {
        for (ServerPlayer p : PlayerLookup.tracking(player)) {
            ServerPlayNetworking.send(p, payload);
        }
        if (player instanceof ServerPlayer self && !PlayerLookup.tracking(player).contains(self)) {
            ServerPlayNetworking.send(self, payload);
        }
    }

    // ------------------------------------------------------------------------------------------------ petrification

    /** Petrifies `target` (unless it's a boss), with beam, sound, cooldown and wear. Returns true if it was petrified. */
    public static boolean fire(ServerLevel level, Player player, InteractionHand hand, LivingEntity target) {
        ItemStack stack = player.getItemInHand(hand);
        boolean resisted = Petrify.isImmune(target);
        if (!resisted) {
            Petrify.freeze(target, PETRIFY_TICKS, true);
        }
        Vec3 from = player.getEyePosition().add(player.getViewVector(1f).scale(1.1)).add(0, -0.3, 0);   // the wand's tip
        Vec3 to = target.getBoundingBox().getCenter();
        send(player, new EndGearPayloads.WandBeam(player.getId(), from, to, resisted));
        level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_PETRIFY, SoundSource.PLAYERS, 1.0f,
                resisted ? 0.6f : 0.95f + level.random.nextFloat() * 0.1f);
        level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), EndSounds.WAND_HISS, SoundSource.PLAYERS, 0.6f,
                1.3f + level.random.nextFloat() * 0.1f);
        if (resisted) {
            level.playSound(null, target.getX(), target.getEyeY(), target.getZ(), SoundEvents.FIRE_EXTINGUISH, SoundSource.PLAYERS, 0.8f, 0.6f);
        } else {   // the hot strike: a crack of meteor fire
            level.playSound(null, to.x, to.y, to.z, EndSounds.METEOR_IMPACT, SoundSource.PLAYERS, 0.45f, 1.9f);
            level.playSound(null, to.x, to.y, to.z, SoundEvents.FIRECHARGE_USE, SoundSource.PLAYERS, 0.6f, 1.3f);
        }
        player.getCooldowns().addCooldown(stack.getItem(), COOLDOWN);
        player.awardStat(Stats.ITEM_USED.get(stack.getItem()));
        if (!resisted) {
            EndPower.drain(player, stack, PETRIFY_COST);
        }
        return !resisted;
    }

    /** The living entity `player` is aiming at within 24 blocks, in sight (not through walls), or null. */
    @Nullable
    public static LivingEntity target(Player player) {
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getViewVector(1f);
        Vec3 end = eye.add(look.scale(RANGE));
        HitResult block = player.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        double reach = block.getType() == HitResult.Type.MISS ? RANGE * RANGE : block.getLocation().distanceToSqr(eye);
        AABB box = player.getBoundingBox().expandTowards(look.scale(RANGE)).inflate(1.0);
        EntityHitResult hit = ProjectileUtil.getEntityHitResult(player, eye, end, box, MonolithWandItem::targetable, reach);
        return hit != null && hit.getEntity() instanceof LivingEntity living ? living : null;
    }

    private static boolean targetable(Entity e) {
        return e instanceof LivingEntity && e.isAlive() && !e.isSpectator() && e.isPickable();
    }

    // ------------------------------------------------------------------------------------------------ End Power

    /** A Monolith Eye recharges it fully. */
    @Override
    public float repairFraction(ItemStack material) {
        return material.is(EndItems.MONOLITH_EYE) ? 1f : 0f;
    }

    @Override
    public int legacyMaxDamage() {
        return 128;
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (!level.isClientSide && entity instanceof Player p && level.getGameTime() % EndPower.STEP == 0) {
            EndPower.tick(p, stack, level, EndPower.STEP, p.isUsingItem() && p.getUseItem() == stack);
        }
    }

    @Override
    public boolean overrideOtherStackedOnMe(ItemStack stack, ItemStack other, Slot slot, ClickAction action, Player player,
                                            SlotAccess access) {
        return EndPower.clickRepair(stack, other, action, player);
    }

    @Override
    public boolean isBarVisible(ItemStack stack) {
        return true;
    }

    @Override
    public int getBarWidth(ItemStack stack) {
        return EndPower.barWidth(stack);
    }

    @Override
    public int getBarColor(ItemStack stack) {
        return EndPower.barColor(stack);
    }

    /** Power changes while it charges: no re-equip bob in hand when the server sends the new number. */
    @Override
    public boolean allowComponentsUpdateAnimation(Player player, InteractionHand hand, ItemStack oldStack, ItemStack newStack) {
        return !(oldStack.is(this) && newStack.is(this));
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        EndPower.tooltip(stack, lines);
        lines.add(Component.translatable("item.winterworks.monolith_wand.tip").withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.monolith_wand.tip2").withStyle(ChatFormatting.GRAY));
    }
}
