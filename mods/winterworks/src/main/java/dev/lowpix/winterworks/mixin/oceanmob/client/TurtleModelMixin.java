package dev.lowpix.winterworks.mixin.oceanmob.client;

import dev.lowpix.winterworks.oceanmob.SeaTurtle;
import net.minecraft.client.model.QuadrupedModel;
import net.minecraft.client.model.TurtleModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.animal.Turtle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * A turtle hiding in its shell (oceanmob.TurtleHiding) on vanilla's model: as {@link SeaTurtle#ww$tuck} eases in, the
 * head slides back under the shell's front rim (only the face shows) and the flippers shrink in under it; peeking, they
 * come half out. Everything is set from the parts' initial poses every frame, so nothing sticks.
 */
@Mixin(TurtleModel.class)
public abstract class TurtleModelMixin<T extends Turtle> extends QuadrupedModel<T> {
    protected TurtleModelMixin(ModelPart root, boolean scaleHead, float babyYHeadOffset, float babyZHeadOffset, float babyHeadScale,
                               float babyBodyScale, int bodyYOffset) {
        super(root, scaleHead, babyYHeadOffset, babyZHeadOffset, babyHeadScale, babyBodyScale, bodyYOffset);
    }

    @Inject(method = "setupAnim(Lnet/minecraft/world/entity/animal/Turtle;FFFFF)V", at = @At("TAIL"))
    private void ww$tuckIn(T turtle, float limbSwing, float limbAmount, float age, float headYaw, float headPitch, CallbackInfo ci) {
        float k = turtle instanceof SeaTurtle st ? Mth.clamp(st.ww$tuck(Mth.clamp(age - turtle.tickCount, 0f, 1f)), 0f, 1f) : 0f;
        // the head: back 4.5 px (its face just at the shell's front rim), a little smaller, looking straight ahead
        ww$place(head, 0f, 0.4f * k, 4.5f * k, 1f - 0.15f * k, 1f - 0.15f * k, 1f - 0.15f * k, k);
        // the front flippers: shortened outward and narrowed, so they sit under the shell's sides
        ww$place(rightFrontLeg, 0f, 0f, 0f, 1f - 0.72f * k, 1f, 1f - 0.4f * k, k);
        ww$place(leftFrontLeg, 0f, 0f, 0f, 1f - 0.72f * k, 1f, 1f - 0.4f * k, k);
        // the hind flippers: shortened backward, under the shell's rear
        ww$place(rightHindLeg, 0f, 0f, 0f, 1f - 0.3f * k, 1f, 1f - 0.78f * k, k);
        ww$place(leftHindLeg, 0f, 0f, 0f, 1f - 0.3f * k, 1f, 1f - 0.78f * k, k);
    }

    /** Puts `p` at its initial position moved by (dx, dy, dz) px, scaled (sx, sy, sz), its rotations damped by `k`. */
    @Unique
    private static void ww$place(ModelPart p, float dx, float dy, float dz, float sx, float sy, float sz, float k) {
        PartPose o = p.getInitialPose();
        p.x = o.x + dx;
        p.y = o.y + dy;
        p.z = o.z + dz;
        p.xScale = sx;
        p.yScale = sy;
        p.zScale = sz;
        p.xRot *= 1f - k;
        p.yRot *= 1f - k;
        p.zRot *= 1f - k;
    }
}
