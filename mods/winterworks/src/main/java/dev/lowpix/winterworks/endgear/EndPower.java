package dev.lowpix.winterworks.endgear;

import dev.lowpix.winterworks.end.Eclipse;
import dev.lowpix.winterworks.registry.EndEffects;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ClickAction;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/**
 * End Power (docs/END_UPDATE.md section 19): the charge every End gear item ({@link EndPowered}) runs on instead of
 * durability, grown from the End Glider's charge. Component {@code winterworks:end_power}, 0..{@link #MAX} (absent:
 * full). Using the item drains it; at 0 the item <b>breaks</b>: it becomes <i>Depleted</i> ({@code end_depleted}), stays
 * in your inventory, and does nothing (a dim bar, a dark tooltip, a dull slot) until it is repaired with its own
 * material, in an anvil or by clicking the material onto it ({@link #repair}). Charge comes back on its own only in the
 * End: slowly ({@link #PASSIVE} a tick, empty to full in 30 minutes) and fast under an End Eclipse ({@link #ECLIPSE}, full
 * in 2 minutes), while it sits in a player's inventory and isn't being used; an End Bulb eaten anywhere adds a quarter.
 * A Depleted item takes no recharge: it needs at least one repair unit first.
 * <p>
 * Old saves: an item from before End Power reads its old durability (or the glider's old {@code glider_charge}) as the
 * same share of power, and is rewritten on its next inventory tick ({@link #normalize}).
 */
public final class EndPower {
    /** Full power: one unit per tick of the End's 30-minute recharge (the glider's old charge scale). */
    public static final int MAX = 36000;
    /** Recharge per tick in the End, and under an eclipse (full in 2400 ticks = 2 minutes). */
    public static final int PASSIVE = 1, ECLIPSE = MAX / 2400;
    /** An End Bulb's top-up (a share of full). */
    public static final float BULB = 0.25f;
    /** Below this share the bar pulses faster and dimmer. */
    public static final float LOW = 0.15f;
    /** The server updates power every this many ticks (the items' inventory ticks). */
    public static final int STEP = 4;
    /** The Depleted bar: a dull, dead violet-grey. */
    public static final int DEPLETED_BAR = 0x3E3848;

    private EndPower() {}

    public static boolean is(ItemStack stack) {
        return stack.getItem() instanceof EndPowered;
    }

    // ------------------------------------------------------------------------------------------------ state

    public static int get(ItemStack stack) {
        Integer v = stack.get(EndEffects.END_POWER);
        if (v != null) {
            return v;
        }
        if (depleted(stack)) {
            return 0;
        }
        Integer old = stack.get(EndEffects.GLIDER_CHARGE);   // a glider from before End Power
        if (old != null) {
            return Mth.clamp(old, 0, MAX);
        }
        Integer damage = stack.get(DataComponents.DAMAGE);   // a shield, Bulwark or wand from before: in proportion
        int legacy = stack.getItem() instanceof EndPowered e ? e.legacyMaxDamage() : 0;
        if (damage != null && legacy > 0) {
            return Mth.clamp(Math.round(MAX * (1f - damage / (float) legacy)), 1, MAX);
        }
        return MAX;
    }

    public static float fraction(ItemStack stack) {
        return get(stack) / (float) MAX;
    }

    /** Broken: power ran out, and it does nothing until it is repaired. */
    public static boolean depleted(ItemStack stack) {
        return stack.getOrDefault(EndEffects.END_DEPLETED, false);
    }

    /** An End item that works (not Depleted). */
    public static boolean usable(ItemStack stack) {
        return is(stack) && !depleted(stack) && get(stack) > 0;
    }

    /** Sets the power (clamped); at 0 the item becomes Depleted. Rewrites an old item's durability as power. */
    public static void set(ItemStack stack, int power) {
        int c = Mth.clamp(power, 0, MAX);
        boolean legacy = stack.has(EndEffects.GLIDER_CHARGE) || stack.has(DataComponents.DAMAGE)
                && stack.getItem() instanceof EndPowered e && e.legacyMaxDamage() > 0;
        if (!legacy && c == get(stack)) {
            return;
        }
        if (legacy) {
            stack.remove(EndEffects.GLIDER_CHARGE);
            stack.remove(DataComponents.DAMAGE);
        }
        if (c == 0) {
            stack.set(EndEffects.END_POWER, 0);
            stack.set(EndEffects.END_DEPLETED, true);
        } else if (c == MAX) {
            stack.remove(EndEffects.END_POWER);
        } else {
            stack.set(EndEffects.END_POWER, c);
        }
    }

    /** Rewrites an item from before End Power (old durability or glider charge) in End Power. */
    public static void normalize(ItemStack stack) {
        set(stack, get(stack));
    }

    /**
     * Spends `amount` of `stack`'s power for `user` (nothing in creative). If that empties it, it breaks: Depleted, a
     * crack, and its use stops. Returns true if it just became Depleted.
     */
    public static boolean drain(LivingEntity user, ItemStack stack, int amount) {
        if (amount <= 0 || depleted(stack) || user instanceof Player p && p.getAbilities().instabuild) {
            return false;
        }
        set(stack, get(stack) - amount);
        if (!depleted(stack)) {
            return false;
        }
        if (!user.level().isClientSide) {
            user.level().playSound(null, user.getX(), user.getY(), user.getZ(), SoundEvents.ITEM_BREAK, SoundSource.PLAYERS, 0.8f, 0.6f);
            user.level().playSound(null, user.getX(), user.getY(), user.getZ(), EndSounds.GLIDER_EMPTY, SoundSource.PLAYERS, 0.7f, 0.8f);
        }
        if (user.isUsingItem() && user.getUseItem() == stack) {
            user.stopUsingItem();
        }
        return true;
    }

    /** Adds `amount` of power unless the item is Depleted. Returns true if that filled it. */
    public static boolean charge(ItemStack stack, int amount) {
        if (amount <= 0 || depleted(stack)) {
            return false;
        }
        int before = get(stack);
        set(stack, before + amount);
        return before < MAX && get(stack) == MAX;
    }

    /** Recharge per tick in `level`: none outside the End, slow in it, fast under an eclipse. */
    public static int rate(Level level) {
        if (level.dimension() != Level.END) {
            return 0;
        }
        return Eclipse.isActive(level) ? ECLIPSE : PASSIVE;
    }

    /**
     * Server: `ticks` ticks of `stack` in `p`'s inventory in `level`. Rewrites old items and recharges it in the End
     * (unless `inUse`, or it is Depleted). Returns true if that filled it.
     */
    public static boolean tick(Player p, ItemStack stack, Level level, int ticks, boolean inUse) {
        normalize(stack);
        if (inUse || depleted(stack)) {
            return false;
        }
        boolean full = charge(stack, ticks * rate(level));
        if (full) {
            p.level().playSound(null, p.getX(), p.getY(), p.getZ(), EndSounds.GLIDER_RECHARGE, SoundSource.PLAYERS, 0.6f, 1.2f);
        }
        return full;
    }

    /** Adds `fraction` of a full charge to every End item in the player's inventory that isn't Depleted (an End Bulb). */
    public static int restoreAll(Player p, float fraction) {
        int n = 0;
        Inventory inv = p.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (is(s) && !depleted(s)) {
                charge(s, Math.round(fraction * MAX));
                n++;
            }
        }
        return n;
    }

    // ------------------------------------------------------------------------------------------------ repair

    /** The share of full power one unit of `material` gives `stack` (0: not its repair material). */
    public static float repairFraction(ItemStack stack, ItemStack material) {
        return stack.getItem() instanceof EndPowered e && !material.isEmpty() ? e.repairFraction(material) : 0f;
    }

    /** Depleted, or short of full. */
    public static boolean needsRepair(ItemStack stack) {
        return is(stack) && (depleted(stack) || get(stack) < MAX);
    }

    /**
     * Repairs `stack` with up to `maxUnits` of `material` (each restores its share and lifts Depleted), stopping when full.
     * Returns how many units it used (0 if `material` doesn't repair it, or it is full).
     */
    public static int repair(ItemStack stack, ItemStack material, int maxUnits) {
        float per = repairFraction(stack, material);
        if (per <= 0f) {
            return 0;
        }
        int units = 0;
        while (units < maxUnits && needsRepair(stack)) {
            int power = get(stack);
            stack.remove(EndEffects.END_DEPLETED);
            set(stack, Math.max(1, power + Math.round(per * MAX)));
            units++;
        }
        return units;
    }

    /**
     * Clicking a repair material onto an End item in an inventory (right click): one unit repairs it. Both sides run it,
     * as vanilla's bundle does. Returns true if it took the material.
     */
    public static boolean clickRepair(ItemStack stack, ItemStack material, ClickAction action, Player player) {
        if (action != ClickAction.SECONDARY || repairFraction(stack, material) <= 0f || !needsRepair(stack)) {
            return false;
        }
        if (repair(stack, material, 1) > 0) {
            if (!player.getAbilities().instabuild) {
                material.shrink(1);
            }
            player.playSound(SoundEvents.AMETHYST_BLOCK_RESONATE, 0.8f, 1.2f);
            player.playSound(EndSounds.GLIDER_RECHARGE, 0.5f, 1.4f);
        }
        return true;
    }

    // ------------------------------------------------------------------------------------------------ bar and tooltip

    /** The bar: the power, or a full dim bar while Depleted. */
    public static int barWidth(ItemStack stack) {
        if (depleted(stack)) {
            return 13;
        }
        float f = fraction(stack);
        return f <= 0f ? 0 : Math.max(1, Math.round(13f * f));
    }

    /** A glowing purple that pulses (quicker and dimmer when low); dull and still while Depleted. */
    public static int barColor(ItemStack stack) {
        if (depleted(stack)) {
            return DEPLETED_BAR;
        }
        float f = fraction(stack);
        double t = Util.getMillis() / 1000.0;
        float pulse = 0.5f + 0.5f * (float) Math.sin(t * (f < LOW ? 9.0 : 3.2));
        int lo = f < LOW ? 0x6A1FB0 : 0x9B3BFF, hi = f < LOW ? 0xC070FF : 0xE6B8FF;
        return mix(lo, hi, pulse);
    }

    public static int mix(int a, int b, float t) {
        int r = (int) Mth.lerp(t, (a >> 16) & 255, (b >> 16) & 255);
        int g = (int) Mth.lerp(t, (a >> 8) & 255, (b >> 8) & 255);
        int bl = (int) Mth.lerp(t, a & 255, b & 255);
        return (r << 16) | (g << 8) | bl;
    }

    /** The power line (or the dark Depleted lines), what repairs it and how it recharges. */
    public static void tooltip(ItemStack stack, List<Component> lines) {
        if (depleted(stack)) {
            lines.add(Component.translatable("item.winterworks.end_power.depleted").withStyle(ChatFormatting.DARK_GRAY,
                    ChatFormatting.BOLD));
            lines.add(Component.translatable("item.winterworks.end_power.depleted2").withStyle(ChatFormatting.DARK_GRAY));
        } else {
            lines.add(Component.translatable("item.winterworks.end_power", Math.round(100f * fraction(stack)))
                    .withStyle(ChatFormatting.LIGHT_PURPLE));
        }
        lines.add(Component.translatable(stack.getItem().getDescriptionId() + ".repair").withStyle(ChatFormatting.DARK_PURPLE));
        lines.add(Component.translatable("item.winterworks.end_power.recharge").withStyle(ChatFormatting.DARK_GRAY));
    }
}
