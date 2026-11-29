package dev.lowpix.winterworks.mixin.oceangear;

import dev.lowpix.winterworks.oceangear.TurtleShell;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The Turtle Shell Helmet breathes like vanilla's Turtle Shell (oceangear.TurtleShell.helmetTick). */
@Mixin(Player.class)
public abstract class ShellPlayerMixin {
    @Inject(method = "turtleHelmetTick", at = @At("TAIL"))
    private void ww$shellHelmet(CallbackInfo ci) {
        TurtleShell.helmetTick((Player) (Object) this);
    }
}
