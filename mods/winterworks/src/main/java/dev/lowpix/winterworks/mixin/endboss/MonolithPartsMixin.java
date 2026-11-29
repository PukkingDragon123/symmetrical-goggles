package dev.lowpix.winterworks.mixin.endboss;

import dev.lowpix.winterworks.endboss.MonolithPart;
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
 * The Monolith's block masses (endboss.MonolithPart) join Level.getEntities(Entity, AABB, Predicate) the way the
 * Ender Dragon's parts do, so they collide, can be stood on, picked, shot and hit. Costs one empty-list check when no
 * Monolith is loaded.
 */
@Mixin(Level.class)
public abstract class MonolithPartsMixin {
    @Inject(method = "getEntities(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/AABB;Ljava/util/function/Predicate;)Ljava/util/List;",
            at = @At("RETURN"))
    private void winterworks$monolithParts(Entity asker, AABB area, Predicate<? super Entity> filter, CallbackInfoReturnable<List<Entity>> cir) {
        if (!MonolithPart.LIVE.isEmpty()) {
            MonolithPart.addParts((Level) (Object) this, asker, area, filter, cir.getReturnValue());
        }
    }
}
