package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;

/**
 * Sound events of the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13). Re-pitched vanilla sounds,
 * written into sounds.json by tools/data_ocean_farm.py.
 */
public final class OceanFarmSounds {
    public static final SoundEvent OYSTER_OPEN = reg("block.oyster_cluster.open");
    public static final SoundEvent OYSTER_RIPEN = reg("block.oyster_cluster.ripen");
    public static final SoundEvent OYSTER_DEPOSIT = reg("block.oyster_cluster.deposit");
    public static final SoundEvent SPRINKLER_MIST = reg("block.pearl_sprinkler.mist");
    public static final SoundEvent SPRINKLER_DRIP = reg("block.pearl_sprinkler.drip");
    public static final SoundEvent SHELL_GRIT_USE = reg("item.shell_grit.use");
    public static final SoundEvent CRAB_AMBIENT = reg("entity.hermit_crab.ambient");
    public static final SoundEvent CRAB_HURT = reg("entity.hermit_crab.hurt");
    public static final SoundEvent CRAB_DEATH = reg("entity.hermit_crab.death");
    public static final SoundEvent CRAB_STEP = reg("entity.hermit_crab.step");
    public static final SoundEvent CRAB_SWAP = reg("entity.hermit_crab.swap");
    public static final SoundEvent CRAB_HIDE = reg("entity.hermit_crab.hide");
    public static final SoundEvent CRAB_PICK_UP = reg("entity.hermit_crab.pick_up");
    public static final SoundEvent CRAB_DROP_OFF = reg("entity.hermit_crab.drop_off");
    public static final SoundEvent CRAB_EAT = reg("entity.hermit_crab.eat");

    private OceanFarmSounds() {}

    private static SoundEvent reg(String name) {
        ResourceLocation id = Winterworks.id(name);
        return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
    }

    public static void init() {}
}
