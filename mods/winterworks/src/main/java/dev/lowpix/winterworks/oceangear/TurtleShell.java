package dev.lowpix.winterworks.oceangear;

import dev.lowpix.winterworks.registry.OceanItems;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * Turtle Shell armour (docs/OCEAN_UPDATE.md section 5): a diving set, +10% swim speed per piece. Either helmet counts:
 * our Turtle Shell Helmet (the diving helmet) or vanilla's Turtle Shell. Round 2 removed the retreat (sneaking into the
 * shell); the armour is just good armour for swimmers. Hooks: mixin.oceangear.ShellLivingEntityMixin (the swim stroke)
 * and mixin.oceangear.ShellPlayerMixin (the helmet's air, like vanilla's Turtle Shell).
 */
public final class TurtleShell {
    public static final float SWIM_PER_PIECE = 0.1f;
    /** Water Breathing topped up while the wearer's head is out of water, so a dive starts with 10 s of air (vanilla's). */
    public static final int AIR_TICKS = 200;

    private TurtleShell() {}

    /** Either helmet of the set: ours or vanilla's Turtle Shell. */
    public static boolean isHelmet(ItemStack stack) {
        return stack.is(OceanItems.TURTLE_SHELL_HELMET) || stack.is(Items.TURTLE_HELMET);
    }

    public static int pieces(LivingEntity e) {
        int n = 0;
        if (isHelmet(e.getItemBySlot(EquipmentSlot.HEAD))) {
            n++;
        }
        if (e.getItemBySlot(EquipmentSlot.CHEST).is(OceanItems.TURTLE_SHELL_CHESTPLATE)) {
            n++;
        }
        if (e.getItemBySlot(EquipmentSlot.LEGS).is(OceanItems.TURTLE_SHELL_LEGGINGS)) {
            n++;
        }
        if (e.getItemBySlot(EquipmentSlot.FEET).is(OceanItems.TURTLE_SHELL_BOOTS)) {
            n++;
        }
        return n;
    }

    /** The swim speed multiplier (water only; the mixin applies it to the swim stroke). */
    public static float swimFactor(LivingEntity e) {
        return 1f + SWIM_PER_PIECE * pieces(e);
    }

    /**
     * Each player tick (after vanilla's own Turtle Shell check): the diving helmet tops up Water Breathing while the
     * head is out of water, exactly like vanilla's Turtle Shell (10 s, no particles, an icon).
     */
    public static void helmetTick(Player p) {
        if (p.getItemBySlot(EquipmentSlot.HEAD).is(OceanItems.TURTLE_SHELL_HELMET) && !p.isEyeInFluid(FluidTags.WATER)) {
            p.addEffect(new MobEffectInstance(MobEffects.WATER_BREATHING, AIR_TICKS, 0, false, false, true));
        }
    }
}
