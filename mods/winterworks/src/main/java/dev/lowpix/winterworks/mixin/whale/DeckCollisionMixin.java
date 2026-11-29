package dev.lowpix.winterworks.mixin.whale;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.sugar.Local;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhalePart;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/**
 * Whale decks are solid: Entity.collide's list of entity collision shapes gets the plate and the deck blocks of every
 * whale whose reach meets the move (whale.WhaleDeck#collect, only the few cells round the mover). Whales themselves
 * ignore decks, and so do server-side players (their clients collide with the deck themselves, so the server never
 * rubber-bands them off a moving one). Costs one empty-list check when no whale is loaded.
 */
@Mixin(Entity.class)
public abstract class DeckCollisionMixin {
    @ModifyExpressionValue(method = "collide", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/Level;getEntityCollisions(Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/AABB;)Ljava/util/List;"))
    private List<VoxelShape> winterworks$deck(List<VoxelShape> shapes, @Local(argsOnly = true) Vec3 move) {
        if (WhalePart.LIVE.isEmpty()) {
            return shapes;
        }
        Entity self = (Entity) (Object) this;
        if (self instanceof Whale || self instanceof WhalePart || self instanceof ServerPlayer || self.noPhysics) {
            return shapes;
        }
        AABB area = self.getBoundingBox().expandTowards(move);
        List<VoxelShape> out = null;
        for (Whale w : WhalePart.LIVE) {
            if (w.level() != self.level() || w.isRemoved() || w.isCalf() || !w.reach().intersects(area)) {
                continue;
            }
            if (out == null) {
                out = new ArrayList<>(shapes);
            }
            w.deckCollisions(area, out);
        }
        return out == null ? shapes : out;
    }
}
