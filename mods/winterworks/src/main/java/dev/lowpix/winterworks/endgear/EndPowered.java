package dev.lowpix.winterworks.endgear;

import net.minecraft.world.item.ItemStack;

/**
 * An End gear item that runs on End Power ({@link EndPower}) instead of durability: the End Glider, the Monolith Wand,
 * the Obsidian Shield and the Monolith Bulwark. Each names the materials that repair it.
 */
public interface EndPowered {
    /** The share of a full charge one unit of `material` restores when repairing (0: it doesn't repair this item). */
    float repairFraction(ItemStack material);

    /** The durability the item had before End Power (old saves convert in proportion), 0 if it never had any. */
    default int legacyMaxDamage() {
        return 0;
    }
}
