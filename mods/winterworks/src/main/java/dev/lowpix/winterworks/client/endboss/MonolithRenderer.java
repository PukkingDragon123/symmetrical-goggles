package dev.lowpix.winterworks.client.endboss;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.endboss.Monolith;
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
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Draws the Monolith from its lowpix model {@code monolith} (client/lowpix/MonolithModel): the stack of masses, the
 * spires, the drifting chunks and the four flat eyes (eye_0..3, each with its iris card). It never turns: eye_0 looks
 * south, eye_1 east, eye_2 north, eye_3 west.
 *
 * <p>Clips: sleep (eyes narrowed to slits) or idle under everything, wake / shudder / summon as overlays when the server
 * says so, stare_k on the eye that stares, death alone. Each eye opens and shuts smoothly with the server's resting
 * eyes (the ones that lost you, or that you hit), and its iris slides towards whoever it stares at (or the player
 * watching). The {@code _glow} texture is a breathing emissive pass; the staring eye flares on its own, brighter as its
 * prey nears petrification, and a gaze streams from it to them. The quake's shockwave is a glowing ring running out
 * along the floor (jump it).
 */
public class MonolithRenderer extends EntityRenderer<Monolith> {
    @Nullable
    private final WWModel<Monolith> model;
    private boolean warned;

    public MonolithRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        shadowRadius = 2.8f;
        shadowStrength = 0.6f;
        WWModel<Monolith> m = null;
        try {
            m = new WWModel<>(ctx.bakeLayer(EndBossClient.MONOLITH_LAYER), "monolith");
        } catch (RuntimeException ex) {
            Winterworks.LOG.error("monolith model: {}", ex.getMessage());
        }
        model = m;
    }

    @Override
    public ResourceLocation getTextureLocation(Monolith e) {
        return Winterworks.id("textures/entity/monolith.png");
    }

    @Override
    public boolean shouldRender(Monolith e, net.minecraft.client.renderer.culling.Frustum frustum, double x, double y, double z) {
        return super.shouldRender(e, frustum, x, y, z) || e.ringStart > e.tickCount - 40;
    }

    @Override
    public void render(Monolith e, float entityYaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        if (model == null || model.get("body").isEmpty()) {
            if (!warned) {
                warned = true;
                Winterworks.LOG.error("the monolith model is missing: nothing to draw");
            }
            return;
        }
        float age = e.tickCount + partial;
        boolean dying = e.isDeadOrDying();
        int overlay = OverlayTexture.pack(0f, e.hurtTime > 0 && !dying);
        pose.pushPose();
        pose.mulPose(Axis.YP.rotationDegrees(180f));
        pose.scale(-1f, -1f, 1f);
        pose.translate(0f, -1.501f, 0f);
        setupAnim(e, model, age, partial);
        model.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(model.texture)), light, overlay, 0xFFFFFFFF);
        if (model.hasGlow) {
            float glow = glowLevel(e, age);
            int c = (int) (Mth.clamp(glow, 0f, 1f) * 255);
            model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(model.glowTexture)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFF000000 | c << 16 | c << 8 | c);
            int k = e.stareEye();
            if (k >= 0 && !dying) {   // the staring eye flares on its own
                float p = e.stareProgress();
                int x = (int) (Mth.clamp(0.55f + 0.45f * p + 0.1f * Mth.sin(age * (0.8f + p)), 0f, 1f) * 255);
                model.mask(n -> n.equals("eye_" + k) || n.equals("iris_" + k));
                model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(model.glowTexture)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                        0xFF000000 | x << 16 | x << 8 | x);
                model.unmask();
            }
        }
        pose.popPose();
        if (!dying) {
            gaze(e, pose, buffers, age, partial);
        }
        ring(e, pose, buffers, age);
        super.render(e, entityYaw, partial, pose, buffers, light);
    }

    /** How bright the eyes and cracks are: dim asleep, awake and breathing, guttering out as it dies. */
    static float glowLevel(Monolith e, float age) {
        if (e.isDeadOrDying()) {
            return Math.max(0f, 1f - e.deathTime / 40f) * (0.6f + 0.4f * Mth.sin(age * 1.3f));
        }
        if (!e.isAwake()) {
            return 0.45f + 0.08f * Mth.sin(age * 0.05f);
        }
        return 0.78f + 0.12f * Mth.sin(age * 0.11f) + 0.05f * (e.phase() - 1);
    }

    /** Per entity: how open each eye is (0 shut .. 1), eased towards what the server says. */
    private static final java.util.WeakHashMap<Monolith, float[]> OPEN = new java.util.WeakHashMap<>();

    private static void setupAnim(Monolith e, WWModel<Monolith> m, float age, float partial) {
        m.reset();
        if (e.isDeadOrDying()) {
            m.clip("death", (e.deathTime + partial) / 20f);
            return;
        }
        boolean awake = e.isAwake();
        m.clip(awake ? "idle" : "sleep", age / 20f);
        m.play(e.wakeState, "wake", age, 1f);
        m.play(e.shudderState, "shudder", age, 1f);
        m.play(e.summonState, "summon", age, 1f);
        int stare = e.stareEye();
        if (stare >= 0) {
            m.clip("stare_" + stare, age / 20f);
        }
        float[] open = OPEN.computeIfAbsent(e, x -> new float[]{1, 1, 1, 1});
        Entity look = e.stareTarget() >= 0 ? e.level().getEntity(e.stareTarget()) : awake ? Minecraft.getInstance().getCameraEntity() : null;
        for (int k = 0; k < 4; k++) {
            float want = !awake || e.eyeShut(k) ? 0f : 1f;
            if (age - e.eyeHitAt[k] < 6) {
                want = 0f;
            }
            open[k] += (want - open[k]) * 0.25f;
            int kk = k;
            if (awake) {   // the sleep clip already narrows them
                m.get("eye_" + k).ifPresent(p -> p.yScale *= Mth.lerp(open[kk], 0.12f, 1f));
            }
            if (look != null && awake && look.distanceToSqr(e) < 48 * 48) {
                Vec3 eye = e.getPosition(partial).add(Monolith.EYE_X[k] * Monolith.EYE_OUT, Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * Monolith.EYE_OUT);
                Vec3 d = look.getEyePosition(partial).subtract(eye).normalize();
                double lat = d.x * LAT_X[k] + d.z * LAT_Z[k];
                double out = d.x * Monolith.EYE_X[k] + d.z * Monolith.EYE_Z[k];
                if (out > 0) {
                    m.get("iris_" + k).ifPresent(p -> {
                        p.x += (float) Mth.clamp(lat * 1.4, -1, 1) * 9f;
                        p.y -= (float) Mth.clamp(d.y * 1.4, -1, 1) * 2.5f;
                    });
                }
            }
        }
    }

    /** Each eye's sideways axis (its iris card's +x), in world x / z. */
    private static final int[] LAT_X = {1, 0, -1, 0}, LAT_Z = {0, -1, 0, 1};

    /** While it stares: a gaze from the staring eye to its prey, flickering, brighter as they near petrification. */
    private void gaze(Monolith e, PoseStack pose, MultiBufferSource buffers, float age, float partial) {
        int id = e.stareTarget(), k = e.stareEye();
        if (id < 0 || k < 0) {
            return;
        }
        Entity t = e.level().getEntity(id);
        if (t == null) {
            return;
        }
        Vec3 origin = e.getPosition(partial);
        Vector3f eye = new Vector3f(Monolith.EYE_X[k] * 2.62f, Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * 2.62f);
        Vec3 to = t.getPosition(partial).add(0, t.getBbHeight() * 0.85, 0).subtract(origin);
        Vec3 cam = entityRenderDispatcher.camera.getPosition().subtract(origin);
        Vector3f c = new Vector3f((float) cam.x, (float) cam.y, (float) cam.z);
        Vector3f b = new Vector3f((float) to.x, (float) to.y, (float) to.z);
        float p = e.stareProgress();
        float flicker = 0.7f + 0.3f * Mth.sin(age * (1.1f + 2f * p));
        VertexConsumer glow = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        DragonLightBeamRenderer.ribbon(glow, m, eye, b, c, 0.1f + 0.12f * p, 235, 160, 255, (int) ((90 + 150 * p) * flicker));
        DragonLightBeamRenderer.flare(glow, m, eye, c, 0.9f + 1.1f * p, 230, 140, 255, (int) ((70 + 120 * p) * flicker));
        if (p > 0.05f) {
            DragonLightBeamRenderer.flare(glow, m, b, c, 0.5f + 0.9f * p, 220, 120, 255, (int) (120 * p * flicker));
        }
    }

    /** The quake's shockwave: a bright band low along the floor, running out; a faint wall shows how high to jump. */
    private void ring(Monolith e, PoseStack pose, MultiBufferSource buffers, float age) {
        float t = age - e.ringStart;
        float r = (float) (Monolith.RING_START + Monolith.RING_SPEED * t);
        if (t < 0 || r > Monolith.RING_MAX) {
            return;
        }
        Vec3 off = e.ringCentreOffset();
        Vector3f c = new Vector3f((float) off.x, (float) off.y, (float) off.z);
        float fade = 1f - r / (float) Monolith.RING_MAX;
        Matrix4f m = pose.last().pose();
        VertexConsumer glow = buffers.getBuffer(RenderType.dragonRays());
        float w = (float) Monolith.RING_WIDTH;
        DragonLightBeamRenderer.ring(glow, m, c, Math.max(0f, r - w), w * 2f, 255, 200, 255, (int) (230 * fade));
        DragonLightBeamRenderer.ring(glow, m, c, Math.max(0f, r - w * 2.5f), w * 5f, 170, 70, 255, (int) (90 * fade));
        int n = 72;   // the wall
        float h = (float) Monolith.RING_JUMP;
        int a = (int) (150 * fade);
        for (int i = 0; i < n; i++) {
            float a0 = Mth.TWO_PI * i / n, a1 = Mth.TWO_PI * (i + 1) / n;
            float x0 = c.x + Mth.cos(a0) * r, z0 = c.z + Mth.sin(a0) * r, x1 = c.x + Mth.cos(a1) * r, z1 = c.z + Mth.sin(a1) * r;
            for (int side = 0; side < 2; side++) {   // both windings
                float xa = side == 0 ? x0 : x1, za = side == 0 ? z0 : z1, xb = side == 0 ? x1 : x0, zb = side == 0 ? z1 : z0;
                glow.addVertex(m, xa, c.y, za).setColor(230, 160, 255, a);
                glow.addVertex(m, xb, c.y, zb).setColor(230, 160, 255, a);
                glow.addVertex(m, xb, c.y + h, zb).setColor(200, 120, 255, 0);
                glow.addVertex(m, xa, c.y, za).setColor(230, 160, 255, a);
                glow.addVertex(m, xb, c.y + h, zb).setColor(200, 120, 255, 0);
                glow.addVertex(m, xa, c.y + h, za).setColor(200, 120, 255, 0);
            }
        }
    }
}
