package dev.lowpix.winterworks.client.endmob;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.client.endboss.DragonLightBeamRenderer;
import dev.lowpix.winterworks.endmob.MonolithBrute;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.core.BlockPos;
import net.minecraft.util.FastColor;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The Monolith Brute (lowpix model `monolith_brute`, examples/src/monolith_brute.py: the first Monolith restored, a
 * hovering slab with two floating gauntlets, density 2): `idle` always (or its heavy hovering `walk`), and over it the
 * clip of what it is doing: `guard` (the gauntlets locked before it as a shield wall), `block` when a blow rings off
 * the wall, `stagger` when an axe knocks it open, `punch`, `bash` (from the wall), `slam`, `grab`, `hold`, `throw`;
 * `death` alone (the gauntlets drop, the slab keels over). Its gem eyes follow the viewer; while it fights its debris
 * ring and the debris round its wrists whirl faster.
 *
 * <p>It runs on violet energy ({@link Energy}, model space): its core beats in its chest, the veins, eyes and crown
 * crystals glow and flicker over the base glow pass, and on every wind-up the core and veins surge; arcs of energy run
 * from its flanks to the gauntlets' glowing stumps; in its guard an energy barrier spans the gauntlets (a flash ripples
 * across it when a blow lands, it shatters when an axe breaks the guard); hurt, the energy sputters; dying, the core
 * overloads in a growing flare. In the world (after the model): each slam's glowing cracks over the floor, its flash and
 * its shockwave ring. Its wrists' and debris ring's particles are spawned by endmob.MonolithBrute (client).
 */
public class MonolithBruteRenderer extends EndMobRenderer<MonolithBrute> {
    /** Violet energy, the Monolith's and the wand's. */
    static final int ER = 200, EG = 120, EB = 255;

    public MonolithBruteRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new Model(ctx.bakeLayer(EndMobClient.MONOLITH_BRUTE)), 1.3f);
        addLayer(new Energy(this));
    }

    @Override
    protected float getFlipDegrees(MonolithBrute e) {
        return 0f;   // its death clip topples it
    }

    /** Its obsidian is lit from within a little, so it reads in the End's dark. */
    @Override
    protected int getBlockLightLevel(MonolithBrute e, BlockPos pos) {
        return Math.max(super.getBlockLightLevel(e, pos), 7);
    }

    @Override
    protected int glowColor(MonolithBrute e, float partial) {
        float age = e.tickCount + partial;
        float v;
        if (e.isDeadOrDying()) {
            v = Math.max(0f, 1f - e.deathTime / (float) MonolithBrute.DEATH_TICKS);
        } else if (e.act() == MonolithBrute.Act.STAGGER || e.hurtTime > 0) {
            v = sputter(e, age);
        } else {
            v = 0.85f + 0.15f * Mth.sin(age * 0.12f);
        }
        int k = (int) (Mth.clamp(v, 0f, 1f) * 255);
        return FastColor.ARGB32.color(255, k, k, k);
    }

    /** Hurt or staggered, the energy sputters: a stutter of dropouts. */
    static float sputter(MonolithBrute e, float age) {
        RandomSource r = RandomSource.create(e.getId() * 31L + (long) (age * 0.5f));
        return r.nextInt(3) == 0 ? 0.25f + 0.2f * r.nextFloat() : 0.75f + 0.35f * r.nextFloat();
    }

    /** 0..1: its energy surging now: the wind-up of each blow, peaking as it lands, then ebbing. */
    static float surge(MonolithBrute e, float age) {
        int hit = switch (e.act()) {
            case PUNCH -> MonolithBrute.PUNCH_HIT;
            case BASH -> MonolithBrute.BASH_HIT;
            case SLAM -> MonolithBrute.SLAM_HIT;
            case GRAB -> MonolithBrute.GRAB_CATCH;
            case THROW -> MonolithBrute.THROW_RELEASE;
            default -> -1;
        };
        if (hit < 0) {
            return 0f;
        }
        float t = age - e.actStart;
        if (t < hit) {
            float u = Mth.clamp(t / hit, 0f, 1f);
            return u * u * (3 - 2 * u);
        }
        return Math.max(0f, 1f - (t - hit) / 8f);
    }

    @Override
    public void render(MonolithBrute e, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(e, yaw, partial, pose, buffers, light);
        slam(e, partial, pose, buffers);
    }

    /** The slam: glowing cracks running out over the floor (they cool and fade), its flash and its shockwave ring. */
    private void slam(MonolithBrute e, float partial, PoseStack pose, MultiBufferSource buffers) {
        float t = e.tickCount - e.slamTick + partial;
        if (t < 0 || t > 60) {
            return;
        }
        Vec3 o = e.getPosition(partial);
        Vector3f at = new Vector3f((float) (e.slamAt.x - o.x), (float) (e.slamAt.y - o.y), (float) (e.slamAt.z - o.z));
        Vec3 camv = entityRenderDispatcher.camera.getPosition().subtract(o);
        Vector3f cam = new Vector3f((float) camv.x, (float) camv.y, (float) camv.z);
        VertexConsumer g = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        float grow = Math.min(1f, t / 4f), fade = t < 20 ? 1f : 1f - (t - 20) / 40f;
        RandomSource r = RandomSource.create(e.slamTick * 7919L + e.getId());
        float y = at.y + 0.03f;
        for (int k = 0; k < 9; k++) {   // the cracks: jagged, branching once, hot at the heart, cooling outward
            float a = k * Mth.TWO_PI / 9 + (r.nextFloat() - 0.5f) * 0.5f, len = (2.2f + r.nextFloat() * 1.8f) * grow;
            float px = at.x, pz = at.z, dir = a;
            int n = 5;
            for (int i = 0; i < n; i++) {
                dir += (r.nextFloat() - 0.5f) * 0.7f;
                float step = len / n, nx = px + Mth.cos(dir) * step, nz = pz + Mth.sin(dir) * step;
                float u = i / (float) n, w = 0.11f * (1f - 0.75f * u);
                int al = (int) (230 * fade * (1f - 0.5f * u));
                flat(g, m, px, pz, nx, nz, y, w * 2.6f, ER, EG, EB, al / 3);
                flat(g, m, px, pz, nx, nz, y + 0.005f, w, 235 + (int) (20 * (1 - u)), 180 + (int) (60 * (1 - u)), 255, al);
                if (i == 1 && r.nextBoolean()) {   // a branch
                    float b = dir + (r.nextBoolean() ? 0.8f : -0.8f), bx = nx + Mth.cos(b) * step * 0.9f, bz = nz + Mth.sin(b) * step * 0.9f;
                    flat(g, m, nx, nz, bx, bz, y, w * 0.7f, ER, EG, EB, al / 2);
                }
                px = nx;
                pz = nz;
            }
        }
        DragonLightBeamRenderer.ring(g, m, new Vector3f(at.x, at.y - 0.03f, at.z), 0f, 1.6f * grow, ER, EG, EB, (int) (110 * fade));
        if (t < 10) {   // the shockwave running out to its reach
            float s = t / 10f;
            DragonLightBeamRenderer.ring(g, m, at, (float) MonolithBrute.SLAM_RADIUS * s, 0.8f, 225, 150, 255, (int) (200 * (1 - s)));
        }
        if (t < 7) {   // the flash
            float s = t / 7f;
            Vector3f p = new Vector3f(at).add(0, 0.5f, 0);
            DragonLightBeamRenderer.flare(g, m, p, cam, 1.4f + 2.6f * s, ER, EG, EB, (int) (220 * (1 - s)));
            DragonLightBeamRenderer.flare(g, m, p, cam, 0.6f + 1.2f * s, 255, 240, 255, (int) (240 * (1 - s)));
        }
    }

    /** A flat strip on the floor from (x0, z0) to (x1, z1), `w` either side, soft at its edges. */
    private static void flat(VertexConsumer g, Matrix4f m, float x0, float z0, float x1, float z1, float y, float w, int r, int gr, int b, int a) {
        float dx = x1 - x0, dz = z1 - z0, d = Mth.sqrt(dx * dx + dz * dz);
        if (d < 1.0E-4f || a <= 0) {
            return;
        }
        float sx = -dz / d * w, sz = dx / d * w;
        DragonLightBeamRenderer.tri(g, m, x0 - sx, y, z0 - sz, r, gr, b, 0, x0, y, z0, r, gr, b, a, x1, y, z1, r, gr, b, a);
        DragonLightBeamRenderer.tri(g, m, x0 - sx, y, z0 - sz, r, gr, b, 0, x1, y, z1, r, gr, b, a, x1 - sx, y, z1 - sz, r, gr, b, 0);
        DragonLightBeamRenderer.tri(g, m, x0, y, z0, r, gr, b, a, x0 + sx, y, z0 + sz, r, gr, b, 0, x1 + sx, y, z1 + sz, r, gr, b, 0);
        DragonLightBeamRenderer.tri(g, m, x0, y, z0, r, gr, b, a, x1 + sx, y, z1 + sz, r, gr, b, 0, x1, y, z1, r, gr, b, a);
    }

    // ------------------------------------------------------------------------------------------------ its energy

    /** Model space: the beating core, the veins, eyes and crown crystals, the arcs to its hands, the guard's barrier. */
    static final class Energy extends RenderLayer<MonolithBrute, EndMobModel<MonolithBrute>> {
        Energy(MonolithBruteRenderer parent) {
            super(parent);
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, MonolithBrute e, float limbSwing, float limbAmount,
                           float partial, float age, float headYaw, float headPitch) {
            if (e.isInvisible()) {
                return;
            }
            EndMobModel<MonolithBrute> m = getParentModel();
            Matrix4f mat = pose.last().pose();
            Vector3f cam = new Matrix4f(mat).invert().transformPosition(new Vector3f());
            boolean dying = e.isDeadOrDying();
            float dead = dying ? Math.min(1f, (e.deathTime + partial) / MonolithBrute.DEATH_TICKS) : 0f;
            float surge = dying ? 0f : surge(e, age);
            float flick = !dying && (e.hurtTime > 0 || e.act() == MonolithBrute.Act.STAGGER) ? sputter(e, age) : 1f;
            float beat = Mth.sin(age * 0.16f);
            beat = beat > 0 ? beat * beat * beat * beat : 0f;   // a heartbeat: a sharp pulse, a rest
            // ---- the glow over the base pass
            glow(m, pose, buffers, n -> n.equals("core"), (0.45f + 0.55f * beat + 1.2f * surge + 2.5f * dead) * flick);
            glow(m, pose, buffers, n -> n.equals("body") || n.startsWith("flank_"), (0.12f + 0.25f * beat + 0.8f * surge) * flick * (1 - dead));
            glow(m, pose, buffers, n -> n.startsWith("iris_") || (n.startsWith("eye_") && n.contains("_gem")),
                    (0.35f + (e.angry() ? 0.45f : 0.15f) + 0.1f * Mth.sin(age * 0.3f) + 0.6f * surge) * flick * (1 - dead));
            for (int k = 0; k < 9; k++) {   // the crown's crystals flicker, each to its own beat
                float s = Mth.sin(age * (0.45f + 0.07f * k) + k * 1.9f) * Mth.sin(age * 0.19f + k * 3.1f);
                String a = "spire_" + k + "_mid", b = "spire_" + k + "_tip";
                glow(m, pose, buffers, n -> n.equals(a) || n.equals(b), (0.2f + 0.9f * Math.max(0f, s) + 0.5f * surge) * flick * (1 - dead));
            }
            glow(m, pose, buffers, n -> n.startsWith("seam_") || n.startsWith("stump_") || n.endsWith("_claw_tip") || n.startsWith("orbit_"),
                    (0.25f + 0.25f * beat + 0.9f * surge) * flick * (1 - dead));
            // ---- the arcs from its flanks to the gauntlets' stumps; the hands' world positions for their wisps
            VertexConsumer g = buffers.getBuffer(RenderType.dragonRays());
            Vec3 camW = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
            for (int i = 0; i < 2; i++) {
                float s = i == 0 ? 1f : -1f;
                String hand = i == 0 ? "hand_l" : "hand_r";
                Vector3f a = m.locate("body", s * 13.2f, 2.9f, 0f), b = m.locate(hand, 0f, -0.35f, 13.1f), h = m.locate(hand, 0f, 0f, 0f);
                if (a == null || b == null || h == null) {
                    continue;
                }
                Vector3f hw = mat.transformPosition(new Vector3f(h));
                e.handAt[i] = new Vec3(camW.x + hw.x, camW.y + hw.y, camW.z + hw.z);
                float power = (0.55f + 0.45f * beat * 0.5f + 0.9f * surge) * flick * (1 - Math.min(1f, dead * 2.5f));
                if (power > 0.02f) {
                    arc(g, mat, a, b, cam, age, e.getId() * 13 + i, power);
                }
            }
            e.handAtTick = e.tickCount;
            // ---- the guard's barrier, and its shards when the guard is broken
            float guardT = age - e.actStart;
            MonolithBrute.Act act = e.act();
            if (!dying && (act == MonolithBrute.Act.GUARD || act == MonolithBrute.Act.BASH)) {
                barrier(g, mat, m, age, Math.min(1f, guardT / 6f), age - e.blockTick, -1f);
            }
            float broke = age - e.breakTick;
            if (!dying && broke >= 0 && broke < 12) {
                barrier(g, mat, m, age, 1f, 99f, broke / 12f);
            }
            // ---- the core's light through the cracks, and its overload as it dies
            Vector3f c = m.locate("core", 0f, 0f, -0.8f);
            if (c != null) {
                float sz = 0.35f + 0.25f * beat + 0.5f * surge + 2.2f * dead;
                int al = (int) (Mth.clamp((70 + 70 * beat + 120 * surge) * flick + 200 * dead, 0, 255));
                DragonLightBeamRenderer.flare(g, mat, c, cam, sz, ER, EG, EB, al);
                if (dead > 0.75f) {   // the last flare as it overloads
                    float f = (dead - 0.75f) / 0.25f;
                    DragonLightBeamRenderer.flare(g, mat, c, cam, 1.0f + 3.5f * f, 255, 235, 255, (int) (230 * (1 - f)));
                }
            }
        }

        private static void glow(EndMobModel<MonolithBrute> m, PoseStack pose, MultiBufferSource buffers,
                                 java.util.function.Predicate<String> keep, float v) {
            for (float left = Math.min(v, 2.5f); left > 0.02f; left -= 1f) {
                int c = (int) (Mth.clamp(left, 0f, 1f) * 255);
                m.renderGlowParts(pose, buffers, 0xFF000000 | c << 16 | c << 8 | c, keep);
            }
        }

        /** A crackling arc of energy from a to b: a soft wide strand and a hot thin core, re-jagged every 2 ticks. */
        private static void arc(VertexConsumer g, Matrix4f mat, Vector3f a, Vector3f b, Vector3f cam, float age, int seed, float power) {
            RandomSource r = RandomSource.create(seed * 104729L + (long) (age / 2f));
            Vector3f d = new Vector3f(b).sub(a);
            Vector3f side = new Vector3f(d).cross(new Vector3f(cam).sub(a)).normalize();
            Vector3f up = new Vector3f(d).cross(side).normalize();
            int n = 7;
            Vector3f prev = new Vector3f(a);
            for (int i = 1; i <= n; i++) {
                float u = i / (float) n, amp = 0.12f * Mth.sin(u * Mth.PI);
                Vector3f p = new Vector3f(d).mul(u).add(a);
                if (i < n) {
                    p.add(new Vector3f(side).mul((r.nextFloat() - 0.5f) * 2 * amp)).add(new Vector3f(up).mul((r.nextFloat() - 0.5f) * 2 * amp));
                }
                DragonLightBeamRenderer.ribbon(g, mat, prev, p, cam, 0.09f, ER, EG, EB, (int) Mth.clamp(110 * power, 0, 255));
                DragonLightBeamRenderer.ribbon(g, mat, prev, p, cam, 0.03f, 245, 220, 255, (int) Mth.clamp(230 * power, 0, 255));
                prev = p;
            }
        }

        /**
         * The energy barrier spanning the gauntlets (`in` 0..1 as it forms; `struck`: ticks since a blow rang off it, a
         * flash rippling out from the middle; `shatter` 0..1 as it breaks apart: its cells fly out and fade, else -1).
         */
        private static void barrier(VertexConsumer g, Matrix4f mat, EndMobModel<MonolithBrute> m, float age, float in, float struck, float shatter) {
            Vector3f hl = m.locate("hand_l", 0f, 0f, 0f), hr = m.locate("hand_r", 0f, 0f, 0f);
            if (hl == null || hr == null || in <= 0f) {
                return;
            }
            Vector3f c = new Vector3f(hl).add(hr).mul(0.5f);
            c.z -= 0.12f;   // just before the gauntlets' backs (the model faces -Z)
            c.y -= 0.1f;
            Vector3f u = new Vector3f(hl).sub(hr);
            u.y = 0f;
            float span = u.length();
            if (span < 1.0E-3f) {
                u.set(1, 0, 0);
            } else {
                u.div(span);
            }
            float hw = Math.max(0.9f, span * 0.5f + 0.75f), hh = 1.15f;
            Vector3f v = new Vector3f(0, -1, 0);   // model space is y-down
            Vector3f fwd = new Vector3f(u).cross(v).normalize();
            if (fwd.z > 0) {
                fwd.negate();
            }
            int nx = 12, ny = 10;
            float hit = struck >= 0 && struck < 10 ? 1f - struck / 10f : 0f, ring = struck * 0.22f;
            for (int i = 0; i < nx; i++) {
                for (int j = 0; j < ny; j++) {
                    float[][] q = new float[4][];
                    int[] al = new int[4];
                    float cx = ((i + 0.5f) / nx * 2 - 1), cy = ((j + 0.5f) / ny * 2 - 1);
                    for (int k = 0; k < 4; k++) {
                        float x = ((i + (k == 1 || k == 2 ? 1 : 0)) / (float) nx) * 2 - 1, y = ((j + (k >= 2 ? 1 : 0)) / (float) ny) * 2 - 1;
                        float ex = x, ey = y;
                        if (shatter >= 0) {   // each cell shrinks toward its centre and flies outward
                            ex = cx + (x - cx) * (1 - shatter * 0.7f);
                            ey = cy + (y - cy) * (1 - shatter * 0.7f);
                        }
                        float edge = Math.max(Math.abs(x), Math.abs(y)), rr = Mth.sqrt(x * x + y * y);
                        float corner = Math.max(0f, (Math.abs(x) - 0.8f) * 5f) * Math.max(0f, (Math.abs(y) - 0.8f) * 5f);
                        float bow = 0.18f * (1 - x * x);   // it bows outward in the middle
                        float a = 0.16f + 0.55f * Mth.clamp((edge - 0.78f) * 4.5f, 0f, 1f)
                                + 0.12f * Mth.sin(rr * 9f - age * 0.35f) + 0.1f * Mth.sin(x * 5f + age * 0.2f) * Mth.sin(y * 4f - age * 0.15f);
                        if (hit > 0) {
                            a += 1.2f * hit * Math.max(0f, 1f - Math.abs(rr - ring) * 3f) + 0.35f * hit;
                        }
                        a *= in * (1f - corner) * (0.85f + 0.15f * Mth.sin(age * 1.7f));
                        if (edge > 0.999f) {
                            a *= 0.6f;
                        }
                        Vector3f p = new Vector3f(c).add(new Vector3f(u).mul(ex * hw)).add(new Vector3f(v).mul(ey * hh))
                                .add(new Vector3f(fwd).mul(bow));
                        if (shatter >= 0) {
                            p.add(new Vector3f(u).mul(cx * shatter * 1.2f)).add(new Vector3f(v).mul(cy * shatter * 0.9f - 0.4f * shatter * shatter))
                                    .add(new Vector3f(fwd).mul(0.8f * shatter));
                            a *= (1 - shatter) * 1.6f;
                        }
                        q[k] = new float[]{p.x, p.y, p.z};
                        al[k] = (int) Mth.clamp(a * 200f, 0f, 255f);
                    }
                    DragonLightBeamRenderer.tri(g, mat, q[0][0], q[0][1], q[0][2], ER, EG, EB, al[0], q[1][0], q[1][1], q[1][2], ER, EG, EB, al[1],
                            q[2][0], q[2][1], q[2][2], ER, EG, EB, al[2]);
                    DragonLightBeamRenderer.tri(g, mat, q[0][0], q[0][1], q[0][2], ER, EG, EB, al[0], q[2][0], q[2][1], q[2][2], ER, EG, EB, al[2],
                            q[3][0], q[3][1], q[3][2], ER, EG, EB, al[3]);
                }
            }
        }
    }

    static class Model extends EndMobModel<MonolithBrute> {
        Model(ModelPart root) {
            super(root, "monolith_brute");
        }

        private static String clip(MonolithBrute.Act a) {
            return switch (a) {
                case GUARD -> "guard";
                case PUNCH -> "punch";
                case BASH -> "bash";
                case SLAM -> "slam";
                case GRAB -> "grab";
                case HOLD -> "hold";
                case THROW -> "throw";
                case STAGGER -> "stagger";
                default -> null;
            };
        }

        @Override
        public void setupAnim(MonolithBrute e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
            reset();
            if (e.isDeadOrDying()) {
                at("death", (e.deathTime + (age - (int) age)) / (length("death") * 20f));
                return;
            }
            MonolithBrute.Act a = e.act();
            if (limbAmount > 0.08f && (a == MonolithBrute.Act.IDLE || a == MonolithBrute.Act.GUARD)) {
                walk("walk", limbSwing, limbAmount, 1.5f, 2.5f);
            } else {
                poseAt("idle", (age / 20f) % Math.max(0.05f, length("idle")));
            }
            if (a == MonolithBrute.Act.BASH) {
                poseAt("guard", 0f);   // the bash rams the wall forward
            }
            String c = clip(a);
            if (c != null) {
                play(e.actState, c, age, 1f);
            }
            if (e.angry()) {   // fighting, its debris whirls round three times as fast, and the wrists' rings too
                float spin = age * 0.03f;
                get("shards").ifPresent(p -> p.yRot += spin);
                get("orbit_l").ifPresent(p -> p.zRot += age * 0.12f);
                get("orbit_r").ifPresent(p -> p.zRot -= age * 0.12f);
            }
            if (a == MonolithBrute.Act.GUARD) {
                play(e.blockState, "block", age, 1f);
            }
            look(e, age);
        }

        /** The gem eyes follow the viewer (within 32 blocks): the irises slide toward them, the gems turn a little. */
        private void look(MonolithBrute e, float age) {
            Vec3 cam = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
            float partial = age - e.tickCount;
            Vec3 eye = e.getPosition(partial).add(0, 2.9, 0);
            Vec3 d = cam.subtract(eye);
            double len = d.length();
            if (len < 1.0E-3 || len > 32) {
                return;
            }
            float yaw = Mth.rotLerp(partial, e.yBodyRotO, e.yBodyRot) * Mth.DEG_TO_RAD;
            double left = d.x * Mth.cos(yaw) + d.z * Mth.sin(yaw), fwd = -d.x * Mth.sin(yaw) + d.z * Mth.cos(yaw);
            float lx = (float) Mth.clamp(left / Math.max(1.0, Math.abs(fwd) + Math.abs(left)) * 1.6, -1.0, 1.0);
            float ly = (float) Mth.clamp(d.y / len * 1.6, -1.0, 1.0);
            for (int k = 0; k < 3; k++) {
                get("iris_" + k).ifPresent(p -> {
                    p.x += lx * 0.8f;
                    p.y -= ly * 0.6f;
                });
                get("eye_" + k).ifPresent(p -> {
                    p.yRot -= lx * 0.25f;
                    p.xRot -= ly * 0.2f;
                });
            }
        }
    }
}
