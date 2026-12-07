package dev.lowpix.winterworks.client.fletching;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import dev.lowpix.winterworks.fletching.FletchedArrow;
import dev.lowpix.winterworks.fletching.Fletching;
import dev.lowpix.winterworks.fletching.Head;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * Our arrows in flight and stuck in things: the same two crossed planes and rear cap as an arrow, drawn in three
 * passes with their own textures (textures/entity/projectiles/fletched_*.png, from
 * examples/src/winterworks_fletching_art.py): the shaft, the head, the vanes. The passes own separate pixels, so they
 * never fight. Parrot vanes are tinted with the feather's colour; golden arrows glow.
 */
public class FletchedArrowRenderer extends EntityRenderer<FletchedArrow> {
    private static final ResourceLocation SHAFT = tex("shaft"), SHAFT_GILDED = tex("shaft_gilded");
    private static final ResourceLocation[] HEADS = new ResourceLocation[Head.values().length];
    private static final ResourceLocation[] VANES = new ResourceLocation[Fletching.values().length];

    static {
        for (Head h : Head.values()) {
            HEADS[h.ordinal()] = tex("head_" + h.getSerializedName());
        }
        for (Fletching f : Fletching.values()) {
            VANES[f.ordinal()] = tex("vanes_" + f.getSerializedName());
        }
    }

    public FletchedArrowRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    private static ResourceLocation tex(String name) {
        return Winterworks.id("textures/entity/projectiles/fletched_" + name + ".png");
    }

    @Override
    public void render(FletchedArrow arrow, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        ArrowSpec spec = arrow.spec();
        if (spec.fletching() == Fletching.GOLDEN) {
            light = 0xF000F0;
        }
        pose.pushPose();
        pose.mulPose(Axis.YP.rotationDegrees(Mth.lerp(partial, arrow.yRotO, arrow.getYRot()) - 90f));
        pose.mulPose(Axis.ZP.rotationDegrees(Mth.lerp(partial, arrow.xRotO, arrow.getXRot())));
        float shake = arrow.shakeTime - partial;
        if (shake > 0f) {
            pose.mulPose(Axis.ZP.rotationDegrees(-Mth.sin(shake * 3f) * shake));
        }
        pose.mulPose(Axis.XP.rotationDegrees(45f));
        pose.scale(0.05625f, 0.05625f, 0.05625f);
        pose.translate(-4f, 0f, 0f);
        planes(pose, buffers.getBuffer(RenderType.entityCutout(spec.fletching() == Fletching.GOLDEN ? SHAFT_GILDED : SHAFT)), light, -1);
        planes(pose, buffers.getBuffer(RenderType.entityCutout(HEADS[spec.head().ordinal()])), light, -1);
        int tint = spec.fletching() == Fletching.PARROT ? 0xFF000000 | spec.trail() : -1;
        planes(pose, buffers.getBuffer(RenderType.entityCutout(VANES[spec.fletching().ordinal()])), light, tint);
        pose.popPose();
        super.render(arrow, yaw, partial, pose, buffers, light);
    }

    /** The rear cap (u 0-5, v 5-10, both faces) and the side strip (u 0-16, v 0-5) four times round the shaft. */
    private static void planes(PoseStack pose, VertexConsumer out, int light, int color) {
        pose.pushPose();
        float v0 = 5 / 32f, v1 = 10 / 32f, u1 = 5 / 32f;
        PoseStack.Pose p = pose.last();
        vertex(p, out, -7, -2, -2, 0f, v0, -1, 0, 0, light, color);
        vertex(p, out, -7, -2, 2, u1, v0, -1, 0, 0, light, color);
        vertex(p, out, -7, 2, 2, u1, v1, -1, 0, 0, light, color);
        vertex(p, out, -7, 2, -2, 0f, v1, -1, 0, 0, light, color);
        vertex(p, out, -7, 2, -2, 0f, v0, 1, 0, 0, light, color);
        vertex(p, out, -7, 2, 2, u1, v0, 1, 0, 0, light, color);
        vertex(p, out, -7, -2, 2, u1, v1, 1, 0, 0, light, color);
        vertex(p, out, -7, -2, -2, 0f, v1, 1, 0, 0, light, color);
        for (int side = 0; side < 4; side++) {
            pose.mulPose(Axis.XP.rotationDegrees(90f));
            p = pose.last();
            vertex(p, out, -8, -2, 0, 0f, 0f, 0, 1, 0, light, color);
            vertex(p, out, 8, -2, 0, 0.5f, 0f, 0, 1, 0, light, color);
            vertex(p, out, 8, 2, 0, 0.5f, v0, 0, 1, 0, light, color);
            vertex(p, out, -8, 2, 0, 0f, v0, 0, 1, 0, light, color);
        }
        pose.popPose();
    }

    private static void vertex(PoseStack.Pose p, VertexConsumer out, int x, int y, int z, float u, float v, int nx, int nz, int ny,
                               int light, int color) {
        out.addVertex(p, x, y, z).setColor(color).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light)
                .setNormal(p, nx, ny, nz);
    }

    @Override
    public ResourceLocation getTextureLocation(FletchedArrow arrow) {
        return arrow.spec().fletching() == Fletching.GOLDEN ? SHAFT_GILDED : SHAFT;
    }
}
