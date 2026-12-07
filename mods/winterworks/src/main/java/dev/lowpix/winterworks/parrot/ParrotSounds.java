package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvent;

/** The parrots' sound events: re-pitched vanilla parrot, chicken and bundle sounds (assets: tools/data_parrots.py). */
public final class ParrotSounds {
    public static final SoundEvent SCREAM = reg("entity.parrot.scream");
    public static final SoundEvent CALL = reg("entity.parrot.call");
    public static final SoundEvent GRUMBLE = reg("entity.parrot.grumble");
    public static final SoundEvent DELIVER = reg("entity.parrot.deliver");
    public static final SoundEvent SHED = reg("entity.parrot.shed");

    private ParrotSounds() {}

    private static SoundEvent reg(String name) {
        return Registry.register(BuiltInRegistries.SOUND_EVENT, Winterworks.id(name), SoundEvent.createVariableRangeEvent(Winterworks.id(name)));
    }

    static void init() {}
}
