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
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.SkeletonRenderer;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * The Withered Commander: vanilla's wither skeleton (its model layer and vanilla's own texture, referenced, not copied)
 * drawn by a skeleton renderer (walk, attack swing, the arms-up pose, vanilla riding, armour layers, the held item) at
 * 1.4 x a skeleton (a Wither Skeleton is 1.2), with the spin of its sweep. Over it {@link SoulLayer} draws the
 * Commander's own additions ({@link WitheredCommanderModel.Overlay}). Its spear is the main-hand item.
 */
public class WitheredCommanderRenderer extends SkeletonRenderer<WitheredCommander> {
    public static final float SCALE = 1.4f;
    private static final ResourceLocation WITHER_SKELETON = ResourceLocation.withDefaultNamespace("textures/entity/skeleton/wither_skeleton.png");
    private static final ResourceLocation OVERLAY = Winterworks.id("textures/entity/withered_commander_overlay.png");
    private static final ResourceLocation GLOW = Winterworks.id("textures/entity/withered_commander_overlay_glow.png");

    public WitheredCommanderRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, ModelLayers.WITHER_SKELETON_INNER_ARMOR, ModelLayers.WITHER_SKELETON_OUTER_ARMOR,
                new WitheredCommanderModel(ctx.bakeLayer(ModelLayers.WITHER_SKELETON)));
        shadowRadius = 0.5f * SCALE;
        addLayer(new SoulLayer(this, new WitheredCommanderModel.Overlay(ctx.bakeLayer(NetherClient.WITHERED_COMMANDER))));
    }

    @Override
    public ResourceLocation getTextureLocation(WitheredCommander e) {
        return WITHER_SKELETON;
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

    /**
     * The overlay, posed like the skeleton under it (as vanilla poses armour): the circlet, the soul-wrap and the broken
     * rib lit like the rest of it, then the soul fire (the soul in its ribs, the cracks it shines through, the faint wisp
     * over its skull) full-bright and added over the scene, flickering a little.
     */
    static class SoulLayer extends RenderLayer<WitheredCommander, SkeletonModel<WitheredCommander>> {
        private final WitheredCommanderModel.Overlay overlay;

        SoulLayer(RenderLayerParent<WitheredCommander, SkeletonModel<WitheredCommander>> parent, WitheredCommanderModel.Overlay overlay) {
            super(parent);
            this.overlay = overlay;
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, WitheredCommander e, float limbSwing, float limbAmount,
                           float partial, float age, float headYaw, float headPitch) {
            if (e.isInvisible()) {
                return;
            }
            getParentModel().copyPropertiesTo(overlay);
            overlay.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(OVERLAY)), light,
                    LivingEntityRenderer.getOverlayCoords(e, 0f));
            float flicker = e.isDeadOrDying() ? Math.max(0f, 1f - e.deathTime / 20f) : 0.85f + 0.15f * Mth.sin(age * 0.37f + e.getId());
            int c = (int) (255 * flicker);
            overlay.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(GLOW)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFF000000 | (c << 16) | (c << 8) | c);
        }
    }
}
