package dev.lowpix.winterworks.mixin.oceangear;

import dev.lowpix.winterworks.oceangear.TurtleShell;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/** Turtle Shell armour (oceangear.TurtleShell): the swim stroke +10% a piece. */
@Mixin(LivingEntity.class)
public abstract class ShellLivingEntityMixin {
    /** The water branch's stroke (the first moveRelative in travel). */
    @ModifyArg(method = "travel", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;moveRelative(FLnet/minecraft/world/phys/Vec3;)V", ordinal = 0), index = 0)
    private float ww$shellSwim(float speed) {
        return speed * TurtleShell.swimFactor((LivingEntity) (Object) this);
    }
}
