package dev.lowpix.winterworks.oceangear;

import dev.lowpix.winterworks.registry.OceanItems;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Items;

/**
 * Turtle Shell armour (docs/OCEAN_UPDATE.md section 5): +10% swim speed per piece (the vanilla Turtle Shell helmet
 * counts). Round 2 removed the retreat (sneaking into the shell); the armour is just good armour for swimmers now.
 * Hook: mixin.oceangear.ShellLivingEntityMixin (the swim stroke).
 */
public final class TurtleShell {
    public static final float SWIM_PER_PIECE = 0.1f;

    private TurtleShell() {}

    public static int pieces(LivingEntity e) {
        int n = 0;
        if (e.getItemBySlot(EquipmentSlot.HEAD).is(Items.TURTLE_HELMET)) {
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
}
