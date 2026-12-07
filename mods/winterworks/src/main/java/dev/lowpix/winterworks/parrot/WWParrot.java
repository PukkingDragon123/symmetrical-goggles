package dev.lowpix.winterworks.parrot;

import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.item.ItemStack;

/**
 * What mixin.parrot.ParrotMixin adds to every vanilla parrot: its breed (synced), the bundle it carries (synced, drawn
 * in its feet), its server-side memory and stats (ParrotData), and the client's head-shake and nod timers.
 */
public interface WWParrot {
    /** Entity events (Level.broadcastEntityEvent): shake the head (can't / won't), nod along to a song. */
    byte EVENT_SHAKE = 101, EVENT_NOD = 102;

    ParrotBreed ww$breed();

    void ww$setBreed(ParrotBreed breed);

    ItemStack ww$carried();

    void ww$setCarried(ItemStack stack);

    ParrotData ww$data();

    /** Client: the tick count at which the head shake / nod started (or Integer.MIN_VALUE). */
    int ww$shakeStart();

    int ww$nodStart();

    static WWParrot of(Parrot p) {
        return (WWParrot) p;
    }

    static ParrotBreed breed(Parrot p) {
        return of(p).ww$breed();
    }

    static ParrotData data(Parrot p) {
        return of(p).ww$data();
    }
}
