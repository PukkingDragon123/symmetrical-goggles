package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.nether.Javelin;
import dev.lowpix.winterworks.nether.ThrownJavelin;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/**
 * A thrown Withered Javelin: the same 3D model as in the hand (its blaze rod and soul fire glowing, the ribbons
 * streaming), about two blocks long, flying point first (vanilla ArrowRenderer's frame), quivering when it sticks, its
 * point sunk a little into whatever it hit. It burns with soul fire when it carries spent Soul Heat (the whole javelin
 * glows) and its head glows with unspent heat. While it is recalled a chain of soul fire runs from it to the thrower's
 * hand (additive links, flickering), and soul flames drift off it (ThrownJavelin#tick).
 */
public class ThrownJavelinRenderer extends EntityRenderer<ThrownJavelin> {
    private static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/withered_javelin.png");
    /** Blocks per model pixel (the 42 px javelin flies about 1.9 blocks long). */
    private static final float SIZE = 0.72f;
    /** Model pixels from the grip to the point. */
    private static final float POINT = 26.5f;
    private static final float LINK = 0.28f;

    public ThrownJavelinRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
    }

    @Override
    public ResourceLocation getTextureLocation(ThrownJavelin j) {
        return TEXTURE;
    }

    @Override
    public void render(ThrownJavelin j, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        WWModel<Entity> m = WitheredJavelinRenderer.model();
        float time = j.tickCount + partial;
        int heat = Minecraft.getInstance().level == null ? 0 : Javelin.heat(j.syncedStack(), Minecraft.getInstance().level);
        boolean burning = j.spend() > 0 && !j.stuck();
        int hot = Math.max(heat, burning ? j.spend() : 0);
        float pulse = burning ? 1f : 0f;
        WitheredJavelinRenderer.pose(m, (time / 20f * (j.stuck() ? 1f : 3f)) % 2f, hot, pulse, time);
        pose.pushPose();
        pose.mulPose(Axis.YP.rotationDegrees(Mth.lerp(partial, j.yRotO, j.getYRot()) - 90f));
        pose.mulPose(Axis.ZP.rotationDegrees(Mth.lerp(partial, j.xRotO, j.getXRot())));
        float shake = j.shakeTime - partial;
        if (shake > 0f) {
            pose.mulPose(Axis.ZP.rotationDegrees(-Mth.sin(shake * 3f) * shake));
        }
        pose.mulPose(Axis.XP.rotationDegrees(j.getId() * 53f % 360f));   // each one lands with its own turn
        pose.translate(-(POINT * SIZE / 16f - 0.3f), 0f, 0f);   // the point a little ahead, so a stuck javelin sinks in
        pose.mulPose(Axis.ZP.rotationDegrees(90f));   // the model's point (-Y) along +X
        pose.scale(SIZE, SIZE, SIZE);
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        m.renderToBuffer(pose, buffers.getBuffer(base), light, OverlayTexture.NO_OVERLAY, 0xFFFFFFFF);
        WitheredJavelinRenderer.emissive(m, pose, buffers, hot, pulse, time);
        WitheredJavelinRenderer.glow(m, pose, buffers, hot, pulse, time, burning);
        pose.popPose();
        if (j.recalling() && j.getOwner() != null) {
            chain(j, j.getOwner(), partial, pose, buffers);
        }
        super.render(j, yaw, partial, pose, buffers, light);
    }

    /** The soul-fire chain from the javelin to its thrower's hand: links of teal light, the near ones brighter. */
    private static void chain(ThrownJavelin j, Entity owner, float partial, PoseStack pose, MultiBufferSource buffers) {
        Vec3 from = j.getPosition(partial);
        Vec3 hand = owner.getRopeHoldPosition(partial);
        Vec3 d = hand.subtract(from);
        double len = d.length();
        if (len < 0.3) {
            return;
        }
        Vec3 dir = d.scale(1 / len);
        Vec3 side = dir.cross(new Vec3(0, 1, 0));
        side = side.lengthSqr() < 1.0e-4 ? new Vec3(1, 0, 0) : side.normalize();
        Vec3 up = side.cross(dir).normalize();
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        Matrix4f mat = pose.last().pose();
        float time = j.tickCount + partial;
        int links = Math.max(1, (int) (len / LINK));
        for (int i = 0; i < links; i++) {
            double a = i * LINK, b = Math.min(len, a + LINK * 0.8);
            float flick = 0.75f + 0.25f * Mth.sin(time * 1.7f + i * 1.3f);
            boolean even = i % 2 == 0;
            double w = (even ? 0.07 : 0.045) * (0.85 + 0.15 * flick);
            Vec3 axis = even ? side : up;    // links alternate their plane, like a real chain
            int r = (int) ((even ? 120 : 40) * flick), g = (int) ((even ? 242 : 180) * flick), bl = (int) ((even ? 234 : 190) * flick);
            int alpha = (int) (200 * flick);
            quad(vc, mat, from, dir, axis, a, b, w, r, g, bl, alpha);
            quad(vc, mat, from, dir, even ? up : side, a + 0.02, b - 0.02, w * 0.45, 30, 110, 120, alpha / 2);
        }
    }

    private static void quad(VertexConsumer vc, Matrix4f mat, Vec3 origin, Vec3 dir, Vec3 across, double a, double b, double w,
                             int r, int g, int bl, int alpha) {
        Vec3 p0 = dir.scale(a), p1 = dir.scale(b), o = across.scale(w);
        vertex(vc, mat, p0.subtract(o), r, g, bl, alpha);
        vertex(vc, mat, p0.add(o), r, g, bl, alpha);
        vertex(vc, mat, p1.add(o), r, g, bl, alpha);
        vertex(vc, mat, p1.subtract(o), r, g, bl, alpha);
        // and the back face
        vertex(vc, mat, p1.subtract(o), r, g, bl, alpha);
        vertex(vc, mat, p1.add(o), r, g, bl, alpha);
        vertex(vc, mat, p0.add(o), r, g, bl, alpha);
        vertex(vc, mat, p0.subtract(o), r, g, bl, alpha);
    }

    private static void vertex(VertexConsumer vc, Matrix4f mat, Vec3 p, int r, int g, int b, int a) {
        vc.addVertex(mat, (float) p.x, (float) p.y, (float) p.z).setColor(r, g, b, a);
    }
}
