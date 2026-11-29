package dev.lowpix.winterworks.client.endboss;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.endboss.Monolith;
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Draws the Monolith from its lowpix model {@code monolith} (client/lowpix/MonolithModel): a temple statue: a serene
 * Medusa in her robe cradling a caged End crystal, ten atlantes round her bearing the crown, the crown with its four gem
 * eyes (eye_0..3) in carved sockets and caged crystals, four cobras rising from it round a great End crystal, the ring
 * of shards round its foot, the halo round its crown and its two rings of runes. It never turns: eye_0 looks south,
 * eye_1 east, eye_2 north, eye_3 west.
 *
 * <p>Clips: sleep (lids shut, serpents sunk down) or idle under everything, wake / shudder / summon as overlays when the
 * server says so, stare_k on the eye that stares, strike (every serpent rears and lunges) as an eye locks on or a hand
 * erupts, death alone. Each eye turns in its socket (yaw and pitch, clamped): the staring eye locks on its prey, an eye
 * with the watching player in front of it follows them, the others dart about; its lids close with the server's
 * resting eyes (the ones that lost you, or that you hit) and narrow as a stare nears petrification. The cobras turn
 * slowly towards its prey (or the player watching). The rings of shards and runes and the crystals' cages turn at their
 * own slow pace, faster as it weakens; the crown-bearers' veins pulse; its scars (scar_0..5) split open with the
 * phases.
 *
 * <p>Its aura: the stone is lit from within (it never drops below a block light of 11 asleep, 15 awake, so it reads
 * in the End's dark), the {@code _glow} texture burns in passes: a pulse of light climbs its veins band by band, the
 * runes shimmer, the scars throb, and the eyes burn with a soft halo; all of it brighter by phase. When an eye locks on
 * it flares, when a hand bursts out of the floor a surge of light climbs the stone and a ring runs out over the floor,
 * and a pool of violet light lies round its foot under the haze (the particles are endboss.Monolith's). A gaze streams
 * from the staring eye to its prey. The quake's shockwave is a glowing ring running out along the floor (jump it).
 */
public class MonolithRenderer extends EntityRenderer<Monolith> {
    /** Glow groups: 0..4 the stone from its foot to its crown (the pulse climbs them), the eyes, runes, scars, crystals. */
    static final int BANDS = 5, EYES = 10, RUNES = 11, SCARS = 12, CRYSTALS = 13, BEARERS = 14;
    /** The bones that turn round it at the game's pace, and the seconds a turn takes in phase 1 (sign: which way). */
    private static final String[] RINGS = {"shards", "halo", "runes_0", "runes_1", "endcrystal_0", "endcrystal_0_outer",
            "endcrystal_1", "endcrystal_2", "endcrystal_3", "endcrystal_4", "endcrystal_5", "endcrystal_6", "endcrystal_7",
            "endcrystal_8", "endcrystal_9"};
    private static final float[] RING_TURN = {34f, -26f, 46f, -38f, 9f, -13f, 7f, -7f, 7f, -7f, 10f, 8f, -8f, 8f, -8f};
    /** How far the lids travel to close (px, model y is down), and how far an eye turns in its socket. */
    private static final float LID_U = 10f, LID_D = 7f, EYE_YAW = 32f * Mth.DEG_TO_RAD, EYE_PITCH = 22f * Mth.DEG_TO_RAD;
    /** How far out of the stone an eye's front is (blocks), for its halo and gaze. */
    static final float EYE_FRONT = 3.3f;
    /** The cobras rising from the crown; how far they turn towards their prey. */
    private static final String[] SNAKES = {"snake_0", "snake_1", "snake_2", "snake_3"};
    private static final float SNAKE_TURN = 35f * Mth.DEG_TO_RAD;
    /** Where each leans out to at rest (world azimuth from +z towards +x, radians; examples/src/monolith.py). */
    private static final float[] SNAKE_REST = {45f * Mth.DEG_TO_RAD, 135f * Mth.DEG_TO_RAD, 225f * Mth.DEG_TO_RAD,
            315f * Mth.DEG_TO_RAD};

    @Nullable
    private final WWModel<Monolith> model;
    private final Map<String, Integer> group = new HashMap<>();
    private boolean warned;

    public MonolithRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        shadowRadius = 2.8f;
        shadowStrength = 0.6f;
        WWModel<Monolith> m = null;
        try {
            m = new WWModel<>(ctx.bakeLayer(EndBossClient.MONOLITH_LAYER), "monolith");
            readGroups();
        } catch (RuntimeException ex) {
            Winterworks.LOG.error("monolith model: {}", ex.getMessage());
        }
        model = m;
    }

    /** Which glow group each part is in: by its name (eyes, runes, scars), else the mass (or ring) it hangs from. */
    private void readGroups() {
        Map<String, String> parent = new HashMap<>();
        for (JsonElement el : LowpixGeometry.read(Winterworks.MOD_ID, "monolith").getAsJsonArray("parts")) {
            JsonObject p = el.getAsJsonObject();
            parent.put(p.get("name").getAsString(), p.get("parent").isJsonNull() ? null : p.get("parent").getAsString());
        }
        for (String name : parent.keySet()) {
            int g;
            if (name.startsWith("eye_") || name.startsWith("iris_")) {
                g = EYES;
            } else if (name.startsWith("rune_") || name.startsWith("arc_")) {
                g = RUNES;
            } else if (name.startsWith("scar_")) {
                g = SCARS;
            } else if (name.startsWith("endcrystal_") && name.endsWith("_core")) {
                g = CRYSTALS;
            } else if (name.startsWith("atlas_")) {
                g = BEARERS;
            } else {
                g = 0;
                for (String n = name; n != null; n = parent.get(n)) {
                    int b = switch (n) {
                        case "lower", "runes_0" -> 1;
                        case "middle" -> 2;
                        case "head" -> 3;
                        case "cap", "halo", "runes_1" -> 4;
                        default -> -1;
                    };
                    if (b >= 0) {
                        g = b;
                        break;
                    }
                }
            }
            group.put(name, g);
        }
    }

    @Override
    public ResourceLocation getTextureLocation(Monolith e) {
        return Winterworks.id("textures/entity/monolith.png");
    }

    /** It is lit from within: never darker than this, so its obsidian reads even in the End's dark. */
    @Override
    protected int getBlockLightLevel(Monolith e, BlockPos pos) {
        return Math.max(super.getBlockLightLevel(e, pos), lightFloor(e));
    }

    static int lightFloor(Monolith e) {
        return e.isDeadOrDying() ? Math.max(6, 15 - e.deathTime / 8) : !e.isAwake() ? 11 : 15;
    }

    @Override
    public boolean shouldRender(Monolith e, Frustum frustum, double x, double y, double z) {
        if (super.shouldRender(e, frustum, x, y, z) || e.ringStart > e.tickCount - 40) {
            return true;
        }
        // the crown, the rings and the shards reach past its box
        return e.shouldRender(x, y, z) && frustum.isVisible(e.getBoundingBox().inflate(2.0, 3.5, 2.0));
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
            glow(e, pose, buffers.getBuffer(RenderType.eyes(model.glowTexture)), age);
        }
        pose.popPose();
        if (!dying) {
            aura(e, pose, buffers, age, partial);
            gaze(e, pose, buffers, age, partial);
        }
        ring(e, pose, buffers, age);
        super.render(e, entityYaw, partial, pose, buffers, light);
    }

    // ------------------------------------------------------------------------------------------------ the glow

    /** How bright its veins burn: guttering as it dies, dim asleep, awake and stronger by phase. */
    static float glowLevel(Monolith e, float age) {
        if (e.isDeadOrDying()) {
            return Math.max(0f, 1f - e.deathTime / 40f) * (0.6f + 0.4f * Mth.sin(age * 1.3f));
        }
        if (!e.isAwake()) {
            return 0.42f + 0.08f * Mth.sin(age * 0.05f);
        }
        return 0.66f + 0.1f * e.phase();
    }

    /** The emissive passes: the veins band by band (a pulse climbing them), the runes, the scars and each eye. */
    private void glow(Monolith e, PoseStack pose, VertexConsumer vc, float age) {
        boolean awake = e.isAwake() && !e.isDeadOrDying();
        int ph = e.phase();
        float base = glowLevel(e, age);
        float surge = age - e.eruptFlareAt;
        float speed = awake ? 0.08f + 0.035f * ph : 0.04f;
        for (int b = 0; b < BANDS; b++) {
            float wave = 0.5f + 0.5f * Mth.sin(age * speed - b * 1.1f);
            float v = base * (0.68f + 0.32f * wave);
            if (awake && surge >= 0 && surge < 30) {   // a bright front climbing the stone after a hand erupts
                float front = surge * 0.3f - b;
                v += (1f - surge / 30f) * (0.25f + 0.9f * Math.max(0f, 1f - Math.abs(front)));
            }
            pass(vc, pose, b, v);
        }
        float shimmer = 0.8f + 0.2f * Mth.sin(age * (0.15f + 0.05f * ph)) * Mth.sin(age * 0.53f);
        pass(vc, pose, RUNES, (awake ? 0.75f + 0.1f * ph : base) * shimmer);
        pass(vc, pose, SCARS, base * (0.75f + 0.25f * Mth.sin(age * 0.3f * ph)) + (awake ? 0.15f : 0f));
        pass(vc, pose, CRYSTALS, (awake ? 0.85f + 0.05f * ph : 0.55f) + 0.15f * Mth.sin(age * 0.09f));
        // the crown-bearers' veins: a slow pulse round the ring, one bearer after another
        pass(vc, pose, BEARERS, base * (0.6f + 0.4f * Mth.sin(age * (0.06f + 0.02f * ph))) + (awake ? 0.1f : 0f));
        int stare = e.stareEye();
        float flare = Math.max(0f, 1f - (age - e.stareFlareAt) / 20f);
        for (int k = 0; k < 4; k++) {
            float v = e.isDeadOrDying() ? base : awake ? 0.86f + 0.14f * Mth.sin(age * (0.2f + 0.08f * ph) + k * 1.7f) : 0.55f;
            if (k == stare && awake) {   // the staring eye flares, brighter as its prey nears petrification
                float p = e.stareProgress();
                v += 0.35f + 0.5f * p + 0.15f * Mth.sin(age * (0.8f + p)) + flare;
            }
            int kk = k;
            model.mask(n -> n.equals("eye_" + kk) || n.equals("iris_" + kk));
            emit(vc, pose, v);
        }
        model.unmask();
    }

    private void pass(VertexConsumer vc, PoseStack pose, int g, float v) {
        model.mask(n -> group.getOrDefault(n, 0) == g);
        emit(vc, pose, v);
        model.unmask();
    }

    /** Draws the masked parts' glow at `v` (additive; above 1 it is drawn again, hotter). */
    private void emit(VertexConsumer vc, PoseStack pose, float v) {
        for (float left = Math.min(v, 2f); left > 0.01f; left -= 1f) {
            int c = (int) (Mth.clamp(left, 0f, 1f) * 255);
            model.renderToBuffer(pose, vc, 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFF000000 | c << 16 | c << 8 | c);
        }
    }

    // ------------------------------------------------------------------------------------------------ posing

    /** Per entity: the eyes' openness, the rings' angles, each eye's look and dart, each serpent's turn. */
    private static final class Pose {
        final float[] open = {1, 1, 1, 1}, ring = new float[RINGS.length], yaw = new float[4], pitch = new float[4],
                dartYaw = new float[4], dartPitch = new float[4], snake = new float[SNAKES.length];
        final int[] dartAt = new int[4];
        float last = Float.NaN;
    }

    private static final WeakHashMap<Monolith, Pose> STATE = new WeakHashMap<>();

    private void setupAnim(Monolith e, WWModel<Monolith> m, float age, float partial) {
        m.reset();
        int ph = e.phase();
        boolean dying = e.isDeadOrDying();
        for (int k = 0; k < 6; k++) {   // its scars split open as it weakens
            boolean open = dying || ph >= (k < 3 ? 2 : 3);
            m.get("scar_" + k).ifPresent(p -> p.visible = open);
        }
        if (dying) {
            m.clip("death", (e.deathTime + partial) / 20f);
            return;
        }
        boolean awake = e.isAwake();
        m.clip(awake ? "idle" : "sleep", age / 20f);
        Pose st = STATE.computeIfAbsent(e, x -> new Pose());
        float[] clipTurn = new float[RINGS.length];
        for (int i = 0; i < RINGS.length; i++) {
            int ii = i;
            m.get(RINGS[i]).ifPresent(p -> clipTurn[ii] = p.yRot);
        }
        m.play(e.wakeState, "wake", age, 1f);
        m.play(e.shudderState, "shudder", age, 1f);
        m.play(e.summonState, "summon", age, 1f);
        int stare = e.stareEye();
        if (stare >= 0) {
            m.clip("stare_" + stare, age / 20f);
        }
        float strike = Math.min(age - e.stareFlareAt, age - e.eruptFlareAt);
        if (awake && strike >= 0 && strike < 24) {   // an eye locks on, a hand erupts: the serpents strike
            m.clip("strike", strike / 20f);
        }
        float dt = Float.isNaN(st.last) ? 0f : Mth.clamp(age - st.last, 0f, 20f);
        st.last = age;
        // the rings and the crystals' cages turn at the game's pace (the idle clip's quick turn is for previews)
        float pace = awake ? 1f + 0.5f * (ph - 1) : 0.3f;
        for (int i = 0; i < RINGS.length; i++) {
            st.ring[i] = (st.ring[i] + dt / 20f * Mth.TWO_PI / RING_TURN[i] * pace) % Mth.TWO_PI;
            float turn = st.ring[i] - clipTurn[i];
            m.get(RINGS[i]).ifPresent(p -> p.yRot += turn);
        }
        Entity prey = e.stareTarget() >= 0 ? e.level().getEntity(e.stareTarget()) : null;
        Entity watcher = Minecraft.getInstance().getCameraEntity();
        Vec3 origin = e.getPosition(partial);
        // the serpents turn slowly towards its prey, else the player watching (when they are near)
        Entity look = prey != null ? prey : watcher != null && watcher.distanceToSqr(e) < 40 * 40 ? watcher : null;
        for (int i = 0; i < SNAKES.length; i++) {
            float want = 0f;
            if (awake && look != null) {
                Vec3 d = look.getPosition(partial).subtract(origin);
                want = Mth.clamp(Mth.wrapDegrees((float) (Math.atan2(d.x, d.z) - SNAKE_REST[i]) * Mth.RAD_TO_DEG) * Mth.DEG_TO_RAD,
                        -SNAKE_TURN, SNAKE_TURN);
            }
            st.snake[i] += (want - st.snake[i]) * Math.min(1f, 0.04f * dt);
            float turn = st.snake[i];
            m.get(SNAKES[i]).ifPresent(p -> p.yRot -= turn);   // model yaw is the world's, mirrored
        }
        for (int k = 0; k < 4; k++) {
            float want = !awake || e.eyeShut(k) ? 0f : 1f;
            if (age - e.eyeHitAt[k] < 6) {
                want = 0f;
            }
            if (k == stare && awake) {   // narrowing as its prey nears petrification
                want = 1f - 0.4f * e.stareProgress();
            }
            st.open[k] += (want - st.open[k]) * 0.25f;
            float open = st.open[k];
            if (awake) {   // the sleep clip already shuts them
                m.get("lid_" + k + "_u").ifPresent(p -> p.y += (1f - open) * LID_U);
                m.get("lid_" + k + "_d").ifPresent(p -> p.y -= (1f - open) * LID_D);
            }
            // the eye turns in its socket: on its prey, on the watching player in front of it, else darting about
            Entity target = k == stare ? prey : watcher;
            float wantYaw = st.dartYaw[k], wantPitch = st.dartPitch[k];
            boolean locked = false;
            if (awake && target != null && target.distanceToSqr(e) < 40 * 40) {
                Vec3 eye = origin.add(Monolith.EYE_X[k] * EYE_FRONT, Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * EYE_FRONT);
                Vec3 d = target.getEyePosition(partial).subtract(eye);
                double out = d.x * Monolith.EYE_X[k] + d.z * Monolith.EYE_Z[k], lat = d.x * LAT_X[k] + d.z * LAT_Z[k];
                if (out > 0.5 && (k == stare || Math.abs(lat) < out * 1.6)) {
                    wantYaw = (float) Math.atan2(lat, out);
                    wantPitch = (float) Math.atan2(d.y, Math.sqrt(out * out + lat * lat));
                    locked = true;
                }
            }
            if (!locked && awake && e.tickCount >= st.dartAt[k]) {   // a dart: a new spot to look at, held a while
                st.dartAt[k] = e.tickCount + 25 + e.getRandom().nextInt(60);
                st.dartYaw[k] = (e.getRandom().nextFloat() * 2f - 1f) * EYE_YAW;
                st.dartPitch[k] = (e.getRandom().nextFloat() * 2f - 1.3f) * EYE_PITCH;
            }
            if (!awake) {
                wantYaw = wantPitch = 0f;
            }
            float ease = Math.min(1f, (locked ? 0.25f : 0.35f) * Math.max(dt, 0.5f));
            st.yaw[k] += (Mth.clamp(wantYaw, -EYE_YAW, EYE_YAW) - st.yaw[k]) * ease;
            st.pitch[k] += (Mth.clamp(wantPitch, -EYE_PITCH, EYE_PITCH) - st.pitch[k]) * ease;
            float yaw = st.yaw[k], pitch = st.pitch[k];
            m.get("eye_" + k).ifPresent(p -> {
                p.yRot -= yaw;     // model yaw and pitch are the eye's, mirrored by the export's flip
                p.xRot -= pitch;
            });
        }
    }

    /** Each eye's sideways axis (the face's +x), in world x / z. */
    private static final int[] LAT_X = {1, 0, -1, 0}, LAT_Z = {0, -1, 0, 1};

    // ------------------------------------------------------------------------------------------------ the aura's light

    /**
     * Additive light round it: a pool of violet light round its foot, a soft halo on each open eye and over the crown,
     * the stare's flare, and after a hand erupts a surge climbing the stone and a ring running out over the floor.
     */
    private void aura(Monolith e, PoseStack pose, MultiBufferSource buffers, float age, float partial) {
        VertexConsumer g = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        Vec3 camv = entityRenderDispatcher.camera.getPosition().subtract(e.getPosition(partial));
        Vector3f cam = new Vector3f((float) camv.x, (float) camv.y, (float) camv.z);
        boolean awake = e.isAwake();
        int ph = e.phase();
        float pulse = 0.75f + 0.25f * Mth.sin(age * 0.07f);
        DragonLightBeamRenderer.ring(g, m, new Vector3f(0, 0.02f, 0), 2.4f, 2.8f, 150, 70, 235, (int) ((awake ? 40 + 22 * ph : 20) * pulse));
        if (!awake) {
            return;
        }
        for (int k = 0; k < 4; k++) {
            if (!e.eyeShut(k)) {
                Vector3f p = new Vector3f(Monolith.EYE_X[k] * EYE_FRONT, Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * EYE_FRONT);
                DragonLightBeamRenderer.flare(g, m, p, cam, 1.5f + 0.2f * ph, 205, 110, 255, (int) ((34 + 14 * ph) * (0.85f + 0.15f * Mth.sin(age * 0.3f + k))));
            }
        }
        DragonLightBeamRenderer.flare(g, m, new Vector3f(0, 17.9f, 0), cam, 3.2f + 0.6f * ph, 205, 110, 255, (int) ((26 + 14 * ph) * pulse));
        int k = e.stareEye();
        float sf = (age - e.stareFlareAt) / 16f;
        if (k >= 0 && sf >= 0 && sf < 1) {   // an eye locks on
            Vector3f p = new Vector3f(Monolith.EYE_X[k] * (EYE_FRONT + 0.1f), Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * (EYE_FRONT + 0.1f));
            float f = (1 - sf) * (1 - sf);
            DragonLightBeamRenderer.flare(g, m, p, cam, 1.4f + 4f * sf, 245, 185, 255, (int) (235 * f));
            DragonLightBeamRenderer.flare(g, m, p, cam, 0.6f + 1.5f * sf, 255, 240, 255, (int) (200 * f));
        }
        float es = (age - e.eruptFlareAt) / 24f;
        if (es >= 0 && es < 1) {   // a hand broke the floor: light surges up the stone, a ring runs out over the floor
            float f = 1 - es;
            DragonLightBeamRenderer.flare(g, m, new Vector3f(0, 1 + 15.5f * Math.min(1f, es * 1.6f), 0), cam, 3.6f, 205, 120, 255, (int) (150 * f));
            DragonLightBeamRenderer.ring(g, m, new Vector3f(0, 0.04f, 0), 2.6f + 7f * es, 1.1f, 215, 140, 255, (int) (170 * f));
        }
    }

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
        Vector3f eye = new Vector3f(Monolith.EYE_X[k] * EYE_FRONT, Monolith.EYE_HEIGHT, Monolith.EYE_Z[k] * EYE_FRONT);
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
