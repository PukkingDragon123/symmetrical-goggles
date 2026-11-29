package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.registry.EndEffects;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ElytraItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The End Glider (docs/END_UPDATE.md section 12, remade as the asteroid glider in docs/ROUND_2.md section 3.3): wings
 * of floating meteorite fragments held together by violet energy, held overhead in both hands. It runs on momentum
 * and skill, not on an engine:
 * <ul>
 * <li><b>Alone</b>: hold it while falling and hold use to hang-glide. Pitch trades height for speed like an Elytra, only
 * slower and draggier: level flight settles near 0.32 blocks/tick sinking 0.064, a dive builds speed (at most 0.75),
 * pulling up zooms you a few blocks higher on that speed, and flying too slowly stalls the wings. Steady glides take no
 * fall damage; a steep dive into the ground does.
 * <li><b>With an Elytra</b> (fall-flying with it in hand): ordinary Elytra physics plus a <b>wing beat</b> on each press of
 * use: a push of 0.32 blocks/tick along your look (never past 1.2 total), then 1.4 s to recover (the item cooldown).
 * Timed beats on a gentle climb hold your height; diving and zooming up between beats is how you gain it.
 * </ul>
 * The movement replaces the vanilla physics in {@code LivingEntity.travel} (mixin.endgear.EndGearLivingEntityMixin) on
 * whichever side moves the player: the local client player (player movement is client-side, as with vanilla elytra and
 * firework boosting) and the server's copy, which keeps the server's idea of the velocity right for its movement checks.
 * Both sides decide from the same synced state (fall-flying flag, held items and their glider components, chest slot,
 * using-item flag, on-ground), so the client never waits for the server.
 * <p>
 * <b>Charge, not durability</b> (component {@code glider_charge}, 0..{@link #MAX_CHARGE}): flight drains it and at 0 the
 * wings won't hold you. It refills only in the End, slowly ({@link #RECHARGE} a tick while in your inventory: empty to
 * full in 30 minutes), and an End Bulb eaten anywhere tops up every glider you carry by a quarter ({@link #restore}).
 * <b>Heat</b> ({@code glider_heat}, thousandths) builds while it carries you fast (above {@link #HOT_ALONE} blocks/tick
 * alone, {@link #HOT_ELYTRA} on an Elytra; faster builds more) and cools when you slow down or land. At 100% it
 * <b>overheats</b> ({@code glider_overheated}): you catch fire for 4 s, the glider cuts out, and it can't be used until
 * it has cooled to {@link #COOLED}. The server alone keeps both (EndGliderItem.inventoryTick -> {@link #update}).
 */
public final class EndGlider {
    /** Wing beats on an Elytra: the push, the speed it can't push past, and the recovery (ticks) between beats. */
    public static final double BEAT = 0.32, BEAT_CAP = 1.2;
    public static final int BEAT_COOLDOWN = 28;
    /** How long (ticks) a beat shows as {@link #boosting}: the flare of the vents and the hard wing stroke. */
    public static final int BEAT_SHOW = 10;
    /** Hang-gliding alone: gravity, lift, how much of a fall the wings turn into speed, how much speed pulls you up. */
    public static final double GRAVITY = 0.05, LIFT = 0.8, DIVE = 0.1, CLIMB = 4.0;
    /** Drag per tick (horizontal, vertical), how fast the heading follows the look, the stall speed and the top speed. */
    public static final double DRAG_H = 0.98, DRAG_V = 0.96, TURN = 0.1, STALL = 0.18, MAX_GLIDE = 0.75;
    /** Sinking faster than this is a dive, not a glide: fall damage counts again. */
    public static final double SAFE_SINK = 0.5;

    /** Full charge: one unit per tick of the End's 30-minute recharge. */
    public static final int MAX_CHARGE = 36000;
    /** Recharge per tick in the End; drain per tick hang-gliding (7.5 min from full) and flying on an Elytra; per beat. */
    public static final int RECHARGE = 1, HANG_DRAIN = 4, FLIGHT_DRAIN = 2, BEAT_COST = 80;
    /** Below this share of charge the wings flicker. */
    public static final float LOW = 0.15f;
    /** Speeds (blocks/tick) above which flying heats the glider: alone and on an Elytra. */
    public static final double HOT_ALONE = 0.45, HOT_ELYTRA = 1.0;
    /** Heat per tick: a base while too fast plus this much per block/tick over the line; cooling in the air and landed. */
    public static final float HEAT_BASE = 0.004f, HEAT_PER_SPEED = 0.02f, COOL_AIR = 0.003f, COOL_GROUND = 0.006f;
    /** An overheated glider is usable again once it cools to this. */
    public static final float COOLED = 0.4f;
    /** Overheating sets you on fire for this many seconds. */
    public static final int BURN_SECONDS = 4;
    /** The server updates charge and heat every this many ticks. */
    public static final int STEP = 4;

    private static final Map<UUID, Vec3> LAST_POS = new HashMap<>();
    private static final Map<UUID, Double> SPEED = new HashMap<>();

    private EndGlider() {}

    // ------------------------------------------------------------------------------------------------ the item's state

    public static int charge(ItemStack stack) {
        return stack.getOrDefault(EndEffects.GLIDER_CHARGE, MAX_CHARGE);
    }

    public static float chargeFraction(ItemStack stack) {
        return charge(stack) / (float) MAX_CHARGE;
    }

    public static void setCharge(ItemStack stack, int charge) {
        int c = Mth.clamp(charge, 0, MAX_CHARGE);
        if (c != charge(stack)) {
            stack.set(EndEffects.GLIDER_CHARGE, c);
        }
    }

    /** 0..1. */
    public static float heat(ItemStack stack) {
        return stack.getOrDefault(EndEffects.GLIDER_HEAT, 0) / 1000f;
    }

    public static void setHeat(ItemStack stack, float heat) {
        int h = Math.round(Mth.clamp(heat, 0f, 1f) * 1000f);
        if (h != stack.getOrDefault(EndEffects.GLIDER_HEAT, 0)) {
            if (h == 0) {
                stack.remove(EndEffects.GLIDER_HEAT);
            } else {
                stack.set(EndEffects.GLIDER_HEAT, h);
            }
        }
    }

    public static boolean overheated(ItemStack stack) {
        return stack.getOrDefault(EndEffects.GLIDER_OVERHEATED, false);
    }

    /** Charged and not cooling off an overheat: it can carry you. */
    public static boolean ready(ItemStack stack) {
        return stack.is(EndItems.END_GLIDER) && charge(stack) > 0 && !overheated(stack);
    }

    // ------------------------------------------------------------------------------------------------ flying

    /** Gliding on an Elytra with the glider in either hand: free flight. */
    public static boolean freeFlight(Player p) {
        return p.isFallFlying() && hasElytra(p) && hand(p) != null && free(p);
    }

    /** In the air with the glider in hand, not on an Elytra: holding use now would glide. */
    public static boolean canHangGlide(Player p) {
        return !p.onGround() && !p.isFallFlying() && hand(p) != null && free(p) && !p.isInWater() && !p.isInLava()
                && !p.onClimbable();
    }

    /** Hang-gliding alone: in the air holding use on the glider. */
    public static boolean hangGliding(Player p) {
        return canHangGlide(p) && using(p);
    }

    /** The glider is carrying the player, either way: held overhead, draining and warming. */
    public static boolean inUse(Player p) {
        return freeFlight(p) || hangGliding(p);
    }

    /** Just beat the wings in free flight (the beat shows for {@link #BEAT_SHOW} ticks of use). */
    public static boolean boosting(Player p) {
        return freeFlight(p) && using(p);
    }

    /** The glider the player holds (the one {@link #hand} names), or EMPTY. */
    public static ItemStack held(LivingEntity e) {
        InteractionHand h = hand(e);
        return h == null ? ItemStack.EMPTY : e.getItemInHand(h);
    }

    private static boolean free(Player p) {
        return !p.isPassenger() && !p.getAbilities().flying && !p.isSpectator() && !Petrify.isFrozen(p) && ready(held(p));
    }

    private static boolean using(LivingEntity e) {
        return e.isUsingItem() && e.getUseItem().is(EndItems.END_GLIDER);
    }

    public static boolean hasElytra(LivingEntity e) {
        ItemStack chest = e.getItemBySlot(EquipmentSlot.CHEST);
        return chest.getItem() instanceof ElytraItem && ElytraItem.isFlyEnabled(chest);
    }

    /** The hand holding the glider (main hand first), or null. */
    @Nullable
    public static InteractionHand hand(LivingEntity e) {
        if (e.getMainHandItem().is(EndItems.END_GLIDER)) {
            return InteractionHand.MAIN_HAND;
        }
        return e.getOffhandItem().is(EndItems.END_GLIDER) ? InteractionHand.OFF_HAND : null;
    }

    /**
     * A wing beat on an Elytra: a push of {@link #BEAT} along the look, which can't take you past {@link #BEAT_CAP}
     * (but never slows a faster dive).
     */
    public static Vec3 beat(Vec3 velocity, Vec3 look) {
        Vec3 aim = look.lengthSqr() < 1e-8 ? new Vec3(0, 0, 1) : look.normalize();
        Vec3 v = velocity.add(aim.scale(BEAT));
        double before = velocity.length(), after = v.length();
        return after > BEAT_CAP && after > before ? v.scale(Math.max(BEAT_CAP, before) / after) : v;
    }

    /**
     * One tick of hang-gliding: Elytra-like physics, slower and draggier. Looking down turns height into speed, looking
     * up turns speed into height; below {@link #STALL} the wings lose their lift until you dive to pick up speed again.
     */
    public static Vec3 glide(Vec3 velocity, Vec3 look) {
        Vec3 aim = look.lengthSqr() < 1e-8 ? new Vec3(0, 0, 1) : look.normalize();
        double pitch = -Math.asin(Math.max(-1, Math.min(1, aim.y)));   // positive looking down, as Entity.getXRot
        double horiz = Math.sqrt(aim.x * aim.x + aim.z * aim.z);
        double hs = velocity.horizontalDistance();
        double cos2 = Math.cos(pitch) * Math.cos(pitch);
        double lift = cos2 * Math.min(1.0, hs / STALL);
        double vx = velocity.x, vy = velocity.y, vz = velocity.z;
        vy += GRAVITY * (-1 + lift * LIFT);
        if (vy < 0 && horiz > 1e-4) {   // the wings turn a fall into forward speed
            double k = vy * -DIVE * cos2;
            vx += aim.x * k / horiz;
            vy += k;
            vz += aim.z * k / horiz;
        }
        if (pitch < 0 && horiz > 1e-4) {   // pulling up spends speed on height
            double k = hs * -Math.sin(pitch) * 0.04;
            vx -= aim.x * k / horiz;
            vy += k * CLIMB;
            vz -= aim.z * k / horiz;
        }
        if (horiz > 1e-4) {   // the heading swings toward the look, keeping its speed
            vx += (aim.x / horiz * hs - vx) * TURN;
            vz += (aim.z / horiz * hs - vz) * TURN;
        }
        vx *= DRAG_H;
        vy *= DRAG_V;
        vz *= DRAG_H;
        double h = Math.sqrt(vx * vx + vz * vz);
        if (h > MAX_GLIDE) {
            vx *= MAX_GLIDE / h;
            vz *= MAX_GLIDE / h;
        }
        return new Vec3(vx, vy, vz);
    }

    /**
     * Moves a player the glider is carrying (called from LivingEntity.travel on the side that moves them). Returns false
     * if the glider isn't carrying them, so the vanilla physics run instead.
     */
    public static boolean travel(Player p) {
        if (!p.isControlledByLocalInstance() || !hangGliding(p)) {
            return false;   // free flight on an Elytra is the Elytra's own physics; beats push it (EndGliderItem.use)
        }
        Vec3 v = glide(p.getDeltaMovement(), p.getLookAngle());
        if (v.y > -SAFE_SINK) {
            p.resetFallDistance();   // a steady glide: no fall damage (a steep dive into the ground still hurts)
        }
        p.setDeltaMovement(v);
        p.move(MoverType.SELF, v);
        if (v.y > -SAFE_SINK) {
            p.resetFallDistance();
        }
        p.calculateEntityAnimation(false);
        return true;
    }

    // ------------------------------------------------------------------------------------------------ charge and heat

    /**
     * One tick of heat: while the glider carries you faster than its line ({@link #HOT_ALONE}, or {@link #HOT_ELYTRA} on
     * an Elytra) it warms by {@link #HEAT_BASE} plus {@link #HEAT_PER_SPEED} per block/tick over; otherwise it cools,
     * twice as fast on the ground.
     */
    public static float heatStep(float heat, double speed, boolean carrying, boolean elytra, boolean grounded) {
        double line = elytra ? HOT_ELYTRA : HOT_ALONE;
        if (carrying && speed > line) {
            return Math.min(1f, heat + HEAT_BASE + HEAT_PER_SPEED * (float) (speed - line));
        }
        return Math.max(0f, heat - (grounded ? COOL_GROUND : COOL_AIR));
    }

    /**
     * Server: `ticks` ticks' worth of the glider `stack` in `p`'s inventory, `speed` (blocks/tick) being how fast they
     * are going. Drains it while it carries them, refills it in the End otherwise, builds or sheds heat, and overheats it.
     */
    public static void update(Player p, ItemStack stack, int ticks, double speed) {
        update(p, stack, p.level(), ticks, speed);
    }

    /** {@link #update(Player, ItemStack, int, double)} with the level the inventory is in (its dimension decides the recharge). */
    public static void update(Player p, ItemStack stack, Level level, int ticks, double speed) {
        boolean carrying = inUse(p) && held(p) == stack;
        boolean elytra = carrying && freeFlight(p);
        int before = charge(stack), charge = before;
        if (carrying) {
            if (!p.getAbilities().instabuild) {
                charge -= ticks * (elytra ? FLIGHT_DRAIN : HANG_DRAIN);
            }
        } else if (level.dimension() == Level.END) {
            charge += ticks * RECHARGE;
        }
        setCharge(stack, charge);
        if (before > 0 && charge(stack) == 0) {
            p.level().playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_EMPTY, SoundSource.PLAYERS, 0.8f, 0.9f);
        } else if (before < MAX_CHARGE && charge(stack) == MAX_CHARGE) {
            p.level().playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_RECHARGE, SoundSource.PLAYERS, 0.6f, 1.2f);
        }
        float heat = heat(stack);
        if (heat <= 0f && !carrying) {
            return;
        }
        for (int i = 0; i < ticks; i++) {
            heat = heatStep(heat, speed, carrying, elytra, p.onGround());
        }
        setHeat(stack, heat);
        if (heat >= 1f && !overheated(stack)) {
            overheat(p, stack);
        } else if (overheated(stack) && heat <= COOLED) {
            stack.remove(EndEffects.GLIDER_OVERHEATED);
            p.level().playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_COOLED, SoundSource.PLAYERS, 0.7f, 1.0f);
        }
    }

    /** 100% heat: the glider cuts out and you catch fire. */
    public static void overheat(Player p, ItemStack stack) {
        stack.set(EndEffects.GLIDER_OVERHEATED, true);
        if (p.isUsingItem() && p.getUseItem().is(EndItems.END_GLIDER)) {
            p.stopUsingItem();
        }
        p.igniteForSeconds(BURN_SECONDS);
        p.level().playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_OVERHEAT, SoundSource.PLAYERS, 1.0f, 1.0f);
        if (p.level() instanceof ServerLevel sl) {
            double y = p.getY() + p.getBbHeight() + 0.3;
            sl.sendParticles(ParticleTypes.LARGE_SMOKE, p.getX(), y, p.getZ(), 12, 0.6, 0.2, 0.6, 0.02);
            sl.sendParticles(ParticleTypes.FLAME, p.getX(), y, p.getZ(), 16, 0.7, 0.2, 0.7, 0.04);
        }
    }

    /** One wing beat's charge (EndGliderItem.use, server). */
    public static void spendBeat(Player p, ItemStack stack) {
        if (!p.getAbilities().instabuild) {
            setCharge(stack, charge(stack) - BEAT_COST);
        }
    }

    /** Adds `fraction` of a full charge to every End Glider in the player's inventory (an End Bulb: a quarter). */
    public static int restore(Player p, float fraction) {
        int n = 0;
        Inventory inv = p.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (s.is(EndItems.END_GLIDER)) {
                setCharge(s, charge(s) + Math.round(fraction * MAX_CHARGE));
                n++;
            }
        }
        return n;
    }

    /** How fast (blocks/tick) the server last saw this player moving (smoothed over a few ticks), 0 if unknown. */
    public static double speed(Player p) {
        return SPEED.getOrDefault(p.getUUID(), 0.0);
    }

    /** Server tick: track every player's speed from how far they moved since the last tick (their client moves them). */
    public static void serverTick(MinecraftServer server) {
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            Vec3 now = p.position(), last = LAST_POS.put(p.getUUID(), now);
            double d = last == null ? 0 : now.distanceTo(last);
            if (d > 8.0) {
                d = 0;   // a teleport, not flight
            }
            SPEED.merge(p.getUUID(), d, (old, cur) -> old * 0.5 + cur * 0.5);
        }
    }

    public static void forget(Player p) {
        LAST_POS.remove(p.getUUID());
        SPEED.remove(p.getUUID());
    }
}
