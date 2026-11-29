package dev.lowpix.winterworks.client.endboss;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.endboss.MonolithHand;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Draws one of the Monolith's giant hands from its lowpix model {@code monolith_hand} (client/lowpix/MonolithHandModel),
 * posed from the hand's state and how long it has been in it (endboss.MonolithHand; the clips are timed to the
 * server's ticks): the spreading cracks of the telegraph, the eruption, the slam's topple, the flat sweep (over the
 * slam's last frame), the grab, the squeezing fist, the throw, and the sink over whatever pose it was in.
 *
 * <p>Telegraphs: the cracks glow and pulse brighter as it comes; before a slam lands, the strip it will cover darkens
 * on the floor, edged in violet; a grab's ring of cracks is ringed in violet at its reach.
 *
 * <p>Like the Monolith it is lit from within (never below block light 11) and its veins pulse; as it bursts out of
 * the floor it flares: a column of violet light, a flash and a ring running out over the floor.
 */
public class MonolithHandRenderer extends EntityRenderer<MonolithHand> {
    @Nullable
    private final WWModel<MonolithHand> model;

    public MonolithHandRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        shadowRadius = 0f;
        WWModel<MonolithHand> m = null;
        try {
            m = new WWModel<>(ctx.bakeLayer(EndBossClient.MONOLITH_HAND_LAYER), "monolith_hand");
        } catch (RuntimeException ex) {
            Winterworks.LOG.error("monolith hand model: {}", ex.getMessage());
        }
        model = m;
    }

    @Override
    public ResourceLocation getTextureLocation(MonolithHand e) {
        return Winterworks.id("textures/entity/monolith_hand.png");
    }

    @Override
    protected int getBlockLightLevel(MonolithHand e, BlockPos pos) {
        return Math.max(super.getBlockLightLevel(e, pos), 11);
    }

    @Override
    public void render(MonolithHand e, float entityYaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        if (model == null || model.get("arm").isEmpty()) {
            return;
        }
        float yaw = Mth.rotLerp(partial, e.yRotO, e.getYRot());
        float age = e.stateAge(partial);
        byte st = e.clientState < 0 ? e.state() : e.clientState;
        pose.pushPose();
        pose.mulPose(Axis.YP.rotationDegrees(180f - yaw));
        pose.scale(-1f, -1f, 1f);
        pose.translate(0f, -1.501f, 0f);
        pose(e, model, st, age);
        model.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(model.texture)), light, OverlayTexture.NO_OVERLAY, 0xFFFFFFFF);
        if (model.hasGlow) {
            float g = st == MonolithHand.S_TELEGRAPH ? 0.5f + 0.5f * Mth.clamp(age / e.telegraphTicks(), 0f, 1f) * (0.75f + 0.25f * Mth.sin(age * 1.2f))
                    : st == MonolithHand.S_SINK ? Math.max(0f, 1f - age / MonolithHand.SINK)
                    : st == MonolithHand.S_RISE ? 1.8f - 0.8f * Mth.clamp(age / MonolithHand.RISE, 0f, 1f)
                    : 0.78f + 0.22f * Mth.sin(age * 0.22f);
            VertexConsumer glow = buffers.getBuffer(RenderType.eyes(model.glowTexture));
            for (float left = g; left > 0.01f; left -= 1f) {   // above 1: drawn again, hotter
                int c = (int) (Mth.clamp(left, 0f, 1f) * 255);
                model.renderToBuffer(pose, glow, 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFF000000 | c << 16 | c << 8 | c);
            }
        }
        pose.popPose();
        telegraph(e, pose, buffers, st, age, yaw);
        float since = e.tickCount + partial - e.riseAt;
        if (since >= 0 && since < ERUPT_FLASH && st != MonolithHand.S_SINK) {
            erupt(e, pose, buffers, since / ERUPT_FLASH, partial);
        }
        super.render(e, entityYaw, partial, pose, buffers, light);
    }

    private static final float ERUPT_FLASH = 20f;

    /** It bursts out of the floor (t 0..1): a column of violet light, a flash over the break and a ring running out. */
    private void erupt(MonolithHand e, PoseStack pose, MultiBufferSource buffers, float t, float partial) {
        VertexConsumer g = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        Vec3 cv = entityRenderDispatcher.camera.getPosition().subtract(e.getPosition(partial));
        Vector3f cam = new Vector3f((float) cv.x, (float) cv.y, (float) cv.z);
        float y = (float) (e.floorY() - e.getY()) + 0.05f, f = 1f - t;
        DragonLightBeamRenderer.ring(g, m, new Vector3f(0, y, 0), 0.5f + 4.5f * t, 1.2f, 225, 150, 255, (int) (230 * f));
        DragonLightBeamRenderer.ring(g, m, new Vector3f(0, y, 0), 0f, 1.8f + 1.5f * t, 190, 90, 255, (int) (160 * f));
        DragonLightBeamRenderer.ribbon(g, m, new Vector3f(0, y, 0), new Vector3f(0, y + 3f + 7f * t, 0), cam, 0.5f + 1.1f * f,
                215, 130, 255, (int) (200 * f));
        DragonLightBeamRenderer.flare(g, m, new Vector3f(0, y + 1f + 2.5f * t, 0), cam, 2.4f + 2.4f * t, 235, 165, 255, (int) (230 * f));
    }

    private static void pose(MonolithHand e, WWModel<MonolithHand> m, byte st, float age) {
        m.reset();
        float s = age / 20f;
        switch (st) {
            case MonolithHand.S_TELEGRAPH -> m.clip("telegraph", Math.min(s, 1f));
            case MonolithHand.S_RISE -> m.clip("rise", Math.min(s, 0.6f));
            case MonolithHand.S_STRIKE -> m.clip("slam", Math.min(s, 1.2f));
            case MonolithHand.S_DOWN -> m.clip("slam", 1.2f);
            case MonolithHand.S_SWEEP -> {
                m.clip("slam", 1.2f);
                m.clip("sweep", s);
            }
            case MonolithHand.S_CLOSE -> m.clip("grab", Math.min(s, 0.5f));
            case MonolithHand.S_HOLD -> m.clip("hold", s);
            case MonolithHand.S_THROW -> m.clip("throw", Math.min(s, 0.6f));
            case MonolithHand.S_IDLE -> m.clip("idle", s);
            case MonolithHand.S_SINK -> {
                switch (e.sinkFrom) {
                    case 1 -> m.clip("slam", 1.2f);
                    case 2 -> m.clip("hold", 0f);
                    default -> {}
                }
                m.clip("sink", Math.min(s, 0.8f));
            }
            default -> {}
        }
    }

    /** The slam's strip on the floor (dark, edged violet) until it lands; the grab's reach as a violet ring. */
    private void telegraph(MonolithHand e, PoseStack pose, MultiBufferSource buffers, byte st, float age, float yaw) {
        VertexConsumer glow = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        float y = (float) (e.floorY() - e.getY()) + 0.04f;
        byte kind = e.kind();
        if (kind == MonolithHand.GRAB && (st == MonolithHand.S_TELEGRAPH)) {
            float k = Mth.clamp(age / e.telegraphTicks(), 0f, 1f);
            float pulse = 0.6f + 0.4f * Mth.sin(age * (0.5f + k * 1.5f));
            DragonLightBeamRenderer.ring(glow, m, new Vector3f(0, y, 0), (float) MonolithHand.GRAB_RADIUS - 0.25f, 0.45f, 220, 110, 255,
                    (int) (200 * pulse * (0.4f + 0.6f * k)));
            return;
        }
        boolean strip = (kind == MonolithHand.SLAM || kind == MonolithHand.QUAKE)
                && (st == MonolithHand.S_TELEGRAPH || st == MonolithHand.S_RISE || st == MonolithHand.S_STRIKE && age < MonolithHand.STRIKE_HIT);
        if (!strip) {
            return;
        }
        float k = st == MonolithHand.S_STRIKE ? 0.5f + 0.5f * age / MonolithHand.STRIKE_HIT : st == MonolithHand.S_RISE ? 0.4f : 0.2f;
        float r = yaw * Mth.DEG_TO_RAD;
        float fx = -Mth.sin(r), fz = Mth.cos(r), lx = Mth.cos(r), lz = Mth.sin(r);
        float n0 = (float) MonolithHand.FLAT_NEAR, n1 = (float) MonolithHand.FLAT_FAR, l0 = (float) MonolithHand.FLAT_RIGHT,
                l1 = (float) MonolithHand.FLAT_LEFT;
        float pulse = 0.6f + 0.4f * Mth.sin(age * (0.4f + k * 1.4f));
        int a = (int) (110 * k), edge = (int) (220 * pulse * k);
        Vector3f p00 = corner(fx, fz, lx, lz, l0, n0, y), p01 = corner(fx, fz, lx, lz, l0, n1, y),
                p11 = corner(fx, fz, lx, lz, l1, n1, y), p10 = corner(fx, fz, lx, lz, l1, n0, y);
        quad(glow, m, p00, p01, p11, p10, 60, 10, 120, a);   // the strip, a deep violet stain
        float w = 0.25f;   // its edges
        edge(glow, m, p00, p01, fx, fz, lx, lz, w, y, edge);
        edge(glow, m, p11, p10, fx, fz, lx, lz, w, y, edge);
        edge(glow, m, p01, p11, fx, fz, lx, lz, w, y, edge);
        edge(glow, m, p10, p00, fx, fz, lx, lz, w, y, edge);
    }

    private static Vector3f corner(float fx, float fz, float lx, float lz, float l, float f, float y) {
        return new Vector3f(lx * l + fx * f, y, lz * l + fz * f);
    }

    private static void quad(VertexConsumer vc, Matrix4f m, Vector3f a, Vector3f b, Vector3f c, Vector3f d, int r, int g, int bl, int al) {
        for (int side = 0; side < 2; side++) {   // both windings (the floor may be seen from either side of the quad)
            Vector3f[] v = side == 0 ? new Vector3f[]{a, b, c, a, c, d} : new Vector3f[]{a, c, b, a, d, c};
            for (Vector3f p : v) {
                vc.addVertex(m, p.x, p.y, p.z).setColor(r, g, bl, al);
            }
        }
    }

    private static void edge(VertexConsumer vc, Matrix4f m, Vector3f a, Vector3f b, float fx, float fz, float lx, float lz, float w, float y, int al) {
        Vector3f d = new Vector3f(b).sub(a);
        Vector3f n = new Vector3f(-d.z, 0, d.x).normalize().mul(w);
        Vector3f a2 = new Vector3f(a).add(n), b2 = new Vector3f(b).add(n), a3 = new Vector3f(a).sub(n), b3 = new Vector3f(b).sub(n);
        a2.y = b2.y = a3.y = b3.y = y + 0.01f;
        quad(vc, m, a3, b3, b2, a2, 225, 140, 255, al);
    }
}
