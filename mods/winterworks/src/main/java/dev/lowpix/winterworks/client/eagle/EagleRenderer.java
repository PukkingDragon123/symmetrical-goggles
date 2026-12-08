package dev.lowpix.winterworks.client.eagle;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.eagle.EagleEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.animation.AnimationDefinition;
import net.minecraft.client.animation.KeyframeAnimations;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Vector3f;

/**
 * The eagle (lowpix `eagle`, a bald-eagle-like raptor) and its chick (lowpix `eagle_chick`), one renderer swapping the
 * two models. The adult's rest pose is the bird in flight; in the air it blends soar (wings held, fingers spread) and
 * flap by how hard it is working (climbing, slow or loaded), stoops in a dive with its wings tucked, carries its catch
 * in its feet (drawn at the `grip` bone), and tilts with its flight: nose down when it descends, banked into turns.
 * Perched it plays idle, sit (in the nest), perch_arm (on a glove) and the one-off clips (strike, mantle over a kill,
 * screech, feed, preen).
 * On a player's glove it is drawn on the arm by GlovePerchLayer (third person) and FalconersGloveRenderer (first person).
 */
public class EagleRenderer extends MobRenderer<EagleEntity, EagleRenderer.Model> {
    private final Model adult, chick;

    public EagleRenderer(EntityRendererProvider.Context ctx) {
        this(ctx, new Model(ctx.bakeLayer(EagleClient.EAGLE), "eagle"));
    }

    private EagleRenderer(EntityRendererProvider.Context ctx, Model adult) {
        super(ctx, adult, 0.45f);
        this.adult = adult;
        this.chick = new Model(ctx.bakeLayer(EagleClient.EAGLE_CHICK), "eagle_chick");
        addLayer(new CarryLayer(this));
    }

    /** Riding a player it stands on the glove, and is drawn there instead (drawOnArm). */
    @Override
    public boolean shouldRender(EagleEntity e, Frustum frustum, double x, double y, double z) {
        return !(e.getVehicle() instanceof Player) && super.shouldRender(e, frustum, x, y, z);
    }

    /** How much more upright than its perch clip it stands on a glove (degrees), its tail clear of the falconer's face. */
    private static final float ARM_UPRIGHT = 18f;
    /** Where its toes are in the perch_arm clip (model px above and ahead of its origin): curled to grip a perch. */
    private static final float FEET_UP = 3.4f, FEET_FORWARD = 3.9f;
    /** True while drawOnArm draws: the caller's pose has already placed and turned the bird. */
    private static boolean onArm;

    /**
     * Draws `e` with its feet at the origin of `pose`, upright and facing that frame's -Z, at the glove's scale
     * (GlovePerchLayer in third person, FalconersGloveRenderer in first person).
     */
    static void drawOnArm(EagleEntity e, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        onArm = true;
        try {
            Minecraft.getInstance().getEntityRenderDispatcher().render(e, 0, 0, 0, 0f, partial, pose, buffers, light);
        } finally {
            onArm = false;
        }
    }

    @Override
    public void render(EagleEntity e, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        model = e.isBaby() ? chick : adult;
        shadowRadius = e.isBaby() ? 0.25f : e.isPassenger() ? 0f : e.isFlying() ? 0.5f : 0.55f;
        flight(e);
        super.render(e, yaw, partial, pose, buffers, light);
    }

    @Override
    public ResourceLocation getTextureLocation(EagleEntity e) {
        return (e.isBaby() ? chick : adult).texture;
    }

    @Override
    protected void scale(EagleEntity e, PoseStack pose, float partial) {
        float k = e.isBaby() ? 0.6f : onArm ? EagleEntity.ARM_SCALE : EagleEntity.WORLD_SCALE;
        pose.scale(k, k, k);
    }

    /** Flight pitch and bank, about the body's centre. */
    @Override
    protected void setupRotations(EagleEntity e, PoseStack pose, float bob, float bodyYaw, float partial, float scale) {
        if (onArm) {   // standing on the glove: the pose is already turned the way it faces
            float k = EagleEntity.ARM_SCALE / 16f;
            pose.mulPose(Axis.XP.rotationDegrees(ARM_UPRIGHT));   // a little more upright, about its feet (forward is -Z)
            pose.translate(0f, -FEET_UP * k, FEET_FORWARD * k);     // its toes, not its origin, on the pad
            return;
        }
        super.setupRotations(e, pose, bob, bodyYaw, partial, scale);
        if (!e.isBaby() && (Math.abs(e.renderPitch) > 0.5f || Math.abs(e.renderBank) > 0.5f)) {
            pose.translate(0f, 0.5f, 0f);
            pose.mulPose(Axis.XP.rotationDegrees(-e.renderPitch));   // forward is -Z here: nose down is a negative turn
            pose.mulPose(Axis.ZP.rotationDegrees(-e.renderBank));    // right (+X) wing down into a right turn
            pose.translate(0f, -0.5f, 0f);
        }
    }

    /** Eases the pitch, bank and flap blend toward what the eagle's motion asks for, frame-rate independent. */
    private static void flight(EagleEntity e) {
        float dt = Math.min(3f, Minecraft.getInstance().getTimer().getRealtimeDeltaTicks());
        float pitch = 0f, bank = 0f, flap = 0f;
        if (!e.isBaby() && e.isFlying()) {
            double dx = e.getX() - e.xo, dy = e.getY() - e.yo, dz = e.getZ() - e.zo;
            double h = Math.sqrt(dx * dx + dz * dz);
            boolean stoop = e.mode() == EagleEntity.STOOP;
            if (h + Math.abs(dy) > 0.02) {
                pitch = (float) (Mth.atan2(-dy, h) * Mth.RAD_TO_DEG);
                pitch = Mth.clamp(pitch * (stoop ? 1f : 0.6f), stoop ? -20f : -35f, stoop ? 75f : 40f);
            }
            bank = Mth.clamp(Mth.wrapDegrees(e.getYRot() - e.yRotO) * 3.5f, -40f, 40f);
            flap = dy > 0.03 || h < 0.18 || !e.carried().isEmpty() ? 1f : 0f;
        }
        e.renderPitch += (pitch - e.renderPitch) * (1f - (float) Math.pow(e.mode() == EagleEntity.STOOP ? 0.5 : 0.8, dt));   // a stoop tips over fast
        e.renderBank += (bank - e.renderBank) * (1f - (float) Math.pow(0.85, dt));
        e.flapBlend += (flap - e.flapBlend) * (1f - (float) Math.pow(0.9, dt));
    }

    public static class Model extends WWModel<EagleEntity> {
        private final Vector3f cache = new Vector3f();

        Model(ModelPart root, String name) {
            super(root, name);
        }

        /** Applies `clip` at `seconds` with `weight` (clips add: weights summing to 1 blend two poses). */
        private void blend(String clip, float seconds, float weight) {
            AnimationDefinition d = clips.get(clip);
            if (d != null && weight > 0.001f) {
                KeyframeAnimations.animate(this, d, (long) (seconds * 1000f), weight, cache);
            }
        }

        /** Whether a one-off clip on `s` is still running (its state started less than the clip's length ago). */
        private boolean running(AnimationState s, String clip, float age) {
            AnimationDefinition d = clips.get(clip);
            if (d == null || !s.isStarted()) {
                return false;
            }
            s.updateTime(age, 1f);
            return s.getAccumulatedTime() < (long) (d.lengthInSeconds() * 1000f);
        }

        @Override
        public void setupAnim(EagleEntity e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
            reset();
            float sec = age / 20f;
            float walking = Math.min(1f, limbAmount * 2.5f);
            if (e.isBaby()) {
                if (running(e.eatState, "eat", age)) {
                    play(e.eatState, "eat", age, 1f);
                } else if (e.isCrying()) {
                    blend("cry", sec, 1f);
                } else if (e.sleepState.isStarted()) {
                    blend("sleep", sec, 1f);
                } else {
                    blend("idle", sec, 1f - walking);
                    blend("walk", limbSwing * 0.25f, walking);
                }
                look(headYaw, headPitch, 0.5f);
                return;
            }
            byte m = e.mode();
            if (running(e.strikeState, "strike", age)) {
                play(e.strikeState, "strike", age, 1f);
                return;
            }
            if (m == EagleEntity.FLY || m == EagleEntity.STOOP) {
                if (m == EagleEntity.STOOP) {
                    blend("stoop", sec, 1f);
                } else if (!e.carried().isEmpty()) {
                    blend("carry", sec, 1f);
                } else {
                    blend("soar", sec, 1f - e.flapBlend);
                    blend("flap", sec, e.flapBlend);
                }
                return;
            }
            if (running(e.mantleState, "mantle", age)) {
                play(e.mantleState, "mantle", age, 1f);
            } else if (running(e.screechState, "screech", age)) {
                play(e.screechState, "screech", age, 1f);
            } else if (running(e.feedState, "feed", age)) {
                play(e.feedState, "feed", age, 1f);
            } else if (running(e.preenState, "preen", age)) {
                play(e.preenState, "preen", age, 1f);
            } else if (m == EagleEntity.SIT) {
                blend("sit", sec, 1f);
                look(headYaw, headPitch, 0.6f);
            } else if (m == EagleEntity.PERCH) {
                blend("perch_arm", sec, 1f);
                look(headYaw, headPitch, 0.6f);
            } else {
                blend("idle", sec, 1f - walking);
                blend("walk", limbSwing * 0.3f, walking);
                look(headYaw, headPitch, 0.6f);
            }
        }

        private void look(float headYaw, float headPitch, float k) {
            float yaw = Mth.clamp(headYaw, -70f, 70f) * Mth.DEG_TO_RAD * k, pitch = Mth.clamp(headPitch, -40f, 40f) * Mth.DEG_TO_RAD * k;
            get("head").ifPresent(p -> {
                p.yRot += yaw;
                p.xRot += pitch;
            });
        }
    }

    /** The catch (raw rabbit or chicken) or a fetched item, held in the feet at the `grip` bone. */
    static class CarryLayer extends RenderLayer<EagleEntity, Model> {
        CarryLayer(RenderLayerParent<EagleEntity, Model> parent) {
            super(parent);
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, EagleEntity e, float limbSwing, float limbAmount,
                           float partial, float age, float headYaw, float headPitch) {
            ItemStack s = e.carried();
            if (s.isEmpty() || e.isBaby()) {
                return;
            }
            Model m = getParentModel();
            pose.pushPose();
            m.root().translateAndRotate(pose);
            for (String n : new String[]{"body", "torso", "grip"}) {
                m.maybePart(n).ifPresent(p -> p.translateAndRotate(pose));
            }
            pose.mulPose(Axis.XP.rotationDegrees(90f));
            pose.scale(0.6f, 0.6f, 0.6f);
            Minecraft.getInstance().getItemRenderer().renderStatic(e, s, ItemDisplayContext.GROUND, false, pose, buffers, e.level(), light,
                    OverlayTexture.NO_OVERLAY, e.getId());
            pose.popPose();
        }
    }
}
