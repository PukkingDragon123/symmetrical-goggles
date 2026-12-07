package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.nether.WitheredCommander;
import net.minecraft.client.model.SkeletonModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.SkeletonRenderer;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * The Withered Commander: a skeleton renderer (walk, attack swing, the arms-up pose, vanilla riding, armour layers, the
 * held item) at 1.4 x a skeleton (a Wither Skeleton is 1.2), with {@link WitheredCommanderModel} and its texture, the
 * soul fire (its eyes, the soul in its ribs and the cracks it shines through, the wisp over its skull) full-bright with
 * a slow flicker, and the spin of its sweep. Its spear is the main-hand item.
 */
public class WitheredCommanderRenderer extends SkeletonRenderer<WitheredCommander> {
    public static final float SCALE = 1.4f;
    private static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/withered_commander.png");
    private static final ResourceLocation GLOW = Winterworks.id("textures/entity/withered_commander_glow.png");

    public WitheredCommanderRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, ModelLayers.WITHER_SKELETON_INNER_ARMOR, ModelLayers.WITHER_SKELETON_OUTER_ARMOR,
                new WitheredCommanderModel(ctx.bakeLayer(NetherClient.WITHERED_COMMANDER)));
        shadowRadius = 0.5f * SCALE;
        addLayer(new GlowLayer(this));
    }

    @Override
    public ResourceLocation getTextureLocation(WitheredCommander e) {
        return TEXTURE;
    }

    @Override
    protected void scale(WitheredCommander e, PoseStack pose, float partial) {
        pose.scale(SCALE, SCALE, SCALE);
    }

    @Override
    protected void setupRotations(WitheredCommander e, PoseStack pose, float age, float bodyYaw, float partial, float scale) {
        super.setupRotations(e, pose, age, bodyYaw, partial, scale);
        float spin = WitheredCommanderModel.spinAngle(e, age);
        if (spin != 0f) {
            pose.mulPose(Axis.YP.rotation(-spin));
        }
    }

    /** The soul fire, full-bright (added over the scene, so the wisp is faint and see-through), flickering a little. */
    static class GlowLayer extends RenderLayer<WitheredCommander, SkeletonModel<WitheredCommander>> {
        GlowLayer(RenderLayerParent<WitheredCommander, SkeletonModel<WitheredCommander>> parent) {
            super(parent);
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, WitheredCommander e, float limbSwing, float limbAmount,
                           float partial, float age, float headYaw, float headPitch) {
            if (e.isInvisible()) {
                return;
            }
            float flicker = e.isDeadOrDying() ? Math.max(0f, 1f - e.deathTime / 20f) : 0.85f + 0.15f * Mth.sin(age * 0.37f + e.getId());
            int c = (int) (255 * flicker);
            getParentModel().renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(GLOW)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFF000000 | (c << 16) | (c << 8) | c);
        }
    }
}
