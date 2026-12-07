package dev.lowpix.winterworks.mixin.parrot;

import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

/** Lets a played note make parrots hop off their players' shoulders to listen (parrot.ParrotPost). */
@Mixin(Player.class)
public interface PlayerShoulderInvoker {
    @Invoker("removeEntitiesOnShoulder")
    void ww$dropShoulderParrots();
}
