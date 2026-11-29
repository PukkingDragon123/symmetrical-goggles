package dev.lowpix.winterworks.mixin.whale;

import dev.lowpix.winterworks.whale.WhalePart;
import java.util.List;
import java.util.function.Predicate;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * A whale's body boxes (whale.WhalePart) join Level.getEntities(Entity, AABB, Predicate) the way the Ender Dragon's
 * parts do, so the whole whale collides, can be stood on, picked, shot and hit. One empty-list check when no whale is
 * loaded.
 */
@Mixin(Level.class)
public abstract class WhalePartsMixin {
    @Inject(method = "getEntities(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/AABB;Ljava/util/function/Predicate;)Ljava/util/List;",
            at = @At("RETURN"))
    private void winterworks$whaleParts(Entity asker, AABB area, Predicate<? super Entity> filter, CallbackInfoReturnable<List<Entity>> cir) {
        if (!WhalePart.LIVE.isEmpty()) {
            WhalePart.addParts((Level) (Object) this, asker, area, filter, cir.getReturnValue());
        }
    }
}
