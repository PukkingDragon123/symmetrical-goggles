package dev.lowpix.winterworks.client.harvester;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.harvester.HarvesterEntity;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * The Harvester (lowpix `harvester`, client.lowpix.HarvesterModel: a two-legged therizinosaur-like plant eater, density
 * 2: texture 512x512 on 256x256 UVs, drawn entityCutoutNoCull for its feather cards). Clips: idle, walk and run (by
 * speed, in step with its stride), sit, graze (eating), and rake / shove / threat / preen on cue. The saddle and the two
 * chests show when it wears them. Babies are drawn half size.
 */
public class HarvesterRenderer extends MobRenderer<HarvesterEntity, HarvesterRenderer.Model> {
    public HarvesterRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new Model(ctx.bakeLayer(HarvesterClient.HARVESTER)), 1.3f);
    }

    @Override
    public ResourceLocation getTextureLocation(HarvesterEntity e) {
        return model.texture;
    }

    @Override
    protected void scale(HarvesterEntity e, PoseStack pose, float partial) {
        float k = e.getAgeScale();
        pose.scale(k, k, k);
    }

    @Override
    protected float getShadowRadius(HarvesterEntity e) {
        return super.getShadowRadius(e) * e.getAgeScale();
    }

    public static class Model extends WWModel<HarvesterEntity> {
        /**
         * Clip time per unit of limbSwing, so the planted feet keep pace with the ground: limbSwing grows ~4 per block,
         * vanilla's walk time is limbSwing x 50 x scale ms, and a cycle covers the stride / duty (spec: walk 18 px at
         * 0.6 over 1.4 s, run 30 px at 0.42 over 0.8 s).
         */
        private static final float WALK_SCALE = 80f * 1.4f * 0.6f / 18f, RUN_SCALE = 80f * 0.8f * 0.42f / 30f;

        Model(ModelPart root) {
            super(root, "harvester");
        }

        @Override
        public void setupAnim(HarvesterEntity e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
            reset();
            show("saddle", e.isSaddled());
            show("chest_l", e.hasChest());
            show("chest_r", e.hasChest());
            // the two spine feathers under the seat would poke through the saddle
            show("spine_0", !e.isSaddled());
            show("spine_1", !e.isSaddled());
            float size = Math.max(0.25f, e.getAgeScale());   // a baby takes shorter strides
            if (e.isSitting()) {
                play(e.sitState, "sit", age, 1f);
            } else {
                if (limbAmount < 0.15f) {
                    play(e.idleState, "idle", age, 1f);
                }
                if (limbAmount > 0.7f) {
                    walk("run", limbSwing, limbAmount, 2.0f, RUN_SCALE / size);
                } else {
                    walk("walk", limbSwing, limbAmount, 2.6f, WALK_SCALE / size);
                }
                play(e.grazeState, "graze", age, 1f);
                play(e.eatState, "graze", age, 1f);
                play(e.preenState, "preen", age, 1f);
            }
            play(e.rakeState, "rake", age, 1f);
            play(e.shoveState, "shove", age, 1f);
            play(e.threatState, "threat", age, 1f);
            // it looks where it looks, mostly with its long neck. Each neck bone's own Y runs along the bone, so the
            // turn goes where an axis is upright: the neck's base turns about the torso's Y, and the head (on the
            // forward-leaning top segment) about that segment's Z leaned back by its slope (0.91 Z - 0.41 Y). Turning
            // neck_1 or the head about their Y would counter-turn the neck and roll the head over (as it did before).
            float yaw = Mth.clamp(headYaw, -50f, 50f) * Mth.DEG_TO_RAD, pitch = Mth.clamp(headPitch, -30f, 30f) * Mth.DEG_TO_RAD;
            get("neck_0").ifPresent(p -> p.yRot += yaw * 0.45f);
            get("neck_1").ifPresent(p -> p.xRot += pitch * 0.3f);
            get("head").ifPresent(p -> {
                p.zRot += yaw * 0.364f;
                p.yRot -= yaw * 0.164f;
                p.xRot += pitch * 0.5f;
            });
        }
    }
}
