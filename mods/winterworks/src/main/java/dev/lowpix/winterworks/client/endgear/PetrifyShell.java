package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.registry.EndEffects;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FastColor;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import org.joml.Matrix4f;
import org.jetbrains.annotations.Nullable;

/**
 * The obsidian crust over a petrified entity (end.Petrify; mobs and players, in third person): not a retexture but a
 * second, slightly inflated copy of the entity's own model (every face pushed out along its normal and its corners out
 * along its edges, like a cube deformation), drawn with an obsidian texture through vanilla's dissolve shader
 * ({@code entity_alpha}, the dragon's death: a texel shows where its noise alpha beats the vertex's threshold). The
 * threshold falls from the feet up as the effect's blend factor (PetrifiedEffect: 1 s) rises, so the crust spreads up
 * the body in a ragged, noisy front and the mob's own texture shows through the gaps until it closes. Over it, glowing
 * violet cracks (an additive {@code eyes} pass on the same faces) breathe, and a few small crystal shards jut out of
 * it as the front passes them. In its last second the cracks flare and flicker; then the server shatters it (chips,
 * glass). Cheap: textures are generated once, the vertex filters are reused, nothing is allocated per frame.
 * A petrified player in first person sees the crust over the edges of their screen ({@link #hud}).
 */
public final class PetrifyShell {
    public static final ResourceLocation SHELL = Winterworks.id("textures/entity/obsidian_shell.png");
    private static final ResourceLocation STAND_IN = ResourceLocation.withDefaultNamespace("textures/block/crying_obsidian.png");
    /** The generated textures: the crust (colour + noise alpha), its glowing cracks, the crystal shards. */
    private static final ResourceLocation CRUST = Winterworks.id("dynamic/petrify_crust"),
            CRACKS = Winterworks.id("dynamic/petrify_cracks"), CRYSTAL = Winterworks.id("dynamic/petrify_crystal");
    private static final int SIZE = 64;
    /** How far (blocks) the crust stands off the body. */
    private static final float INFLATE = 0.032f;
    private static Boolean hasArt;
    private static boolean made;

    /** The entity being drawn, if petrified (and visible), with its growth and its feet and up axis in the pose's space. */
    @Nullable private static LivingEntity drawing;
    private static float grow, crackGlow, feetX, feetY, feetZ, upX, upY, upZ, upLen2, height;

    private static final Filter CRUST_PASS = new Filter(false), GLOW_PASS = new Filter(true);

    private PetrifyShell() {}

    static ResourceLocation texture() {
        if (hasArt == null) {
            hasArt = Minecraft.getInstance().getResourceManager().getResource(SHELL).isPresent();
        }
        return hasArt ? SHELL : STAND_IN;
    }

    static void reload() {
        hasArt = null;
    }

    // ------------------------------------------------------------------------------------------------ the hooks

    /** LivingEntityRenderer.render begins (the pose at the entity's feet): note a petrified entity and how far it's crusted. */
    public static void begin(LivingEntity e, float partial, PoseStack pose) {
        drawing = null;
        if (!Petrify.isFrozen(e) || e.isInvisible()) {
            return;
        }
        MobEffectInstance fx = e.getEffect(EndEffects.PETRIFIED);
        if (fx == null) {
            return;
        }
        int blend = EndEffects.PETRIFIED.value().getBlendDurationTicks();
        float left = fx.getDuration() - partial;
        // the blend factor rises over the first second (and would fall over the last: the crust stays, then shatters)
        grow = left > blend ? Mth.clamp(fx.getBlendFactor(e, partial), 0f, 1f) : 1f;
        float t = (e.tickCount + partial) * 0.12f + e.getId();
        crackGlow = 0.62f + 0.14f * Mth.sin(t);
        if (left < 20f) {   // about to shatter: the cracks flare and flicker
            crackGlow = Math.min(1f, 0.75f + 0.25f * (1f - left / 20f) + 0.2f * Mth.abs(Mth.sin(left * 1.7f)));
        }
        Matrix4f m = pose.last().pose();
        feetX = m.m30();
        feetY = m.m31();
        feetZ = m.m32();
        upX = m.m10();
        upY = m.m11();
        upZ = m.m12();
        upLen2 = Math.max(1e-6f, upX * upX + upY * upY + upZ * upZ);
        height = Math.max(0.2f, e.getBbHeight());
        drawing = e;
    }

    public static void end() {
        drawing = null;
    }

    /** The crust front (share of the height, from the feet) for a growth of `g`: it starts a little below and ends above. */
    private static float front(float g) {
        return g * 1.3f - 0.1f;
    }

    /**
     * After the body and its layers are drawn, with the pose still in model space: the crust and its cracks, as two
     * more passes of the entity's own (posed) model.
     */
    public static void crust(LivingEntity e, EntityModel<?> model, PoseStack pose, MultiBufferSource buffers, int light) {
        if (drawing != e) {
            return;
        }
        make();
        CRUST_PASS.begin(buffers.getBuffer(RenderType.dragonExplosionAlpha(CRUST)), light);
        model.renderToBuffer(pose, CRUST_PASS, light, OverlayTexture.NO_OVERLAY, -1);
        CRUST_PASS.out = null;
        GLOW_PASS.begin(buffers.getBuffer(RenderType.eyes(CRACKS)), LightTexture.FULL_BRIGHT);
        model.renderToBuffer(pose, GLOW_PASS, LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, -1);
        GLOW_PASS.out = null;
    }

    /** Called after every living entity is drawn, with the pose at its feet: the crystal shards. */
    public static void render(LivingEntity e, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        if (drawing != e) {
            return;
        }
        drawing = null;
        make();
        VertexConsumer vc = buffers.getBuffer(RenderType.entityCutoutNoCull(CRYSTAL));
        PoseStack.Pose p = pose.last();
        float f = front(grow), w = e.getBbWidth() * 0.5f + INFLATE, h = e.getBbHeight();
        float yaw = -Mth.lerp(partial, e.yBodyRotO, e.yBodyRot) * Mth.DEG_TO_RAD;
        float size = Mth.clamp(Math.min(h / 1.8f, e.getBbWidth() / 0.6f), 0.45f, 2.2f);
        int n = e.getBbWidth() * h > 2f ? 7 : 5;
        int seed = e.getId() * 0x9E3779B1;
        for (int i = 0; i < n; i++) {
            float r0 = hash(seed, i * 4), r1 = hash(seed, i * 4 + 1), r2 = hash(seed, i * 4 + 2), r3 = hash(seed, i * 4 + 3);
            float at = 0.18f + 0.68f * r1;   // its height on the body
            float s = Mth.clamp((f - at - 0.05f) / 0.18f, 0f, 1f);
            if (s <= 0f) {
                continue;
            }
            s = s * s * (3f - 2f * s);
            float a = yaw + (i + r0 * 0.8f) * Mth.TWO_PI / n;
            float ca = Mth.cos(a), sa = Mth.sin(a);
            float bx = ca * w * 0.92f, by = at * h, bz = sa * w * 0.92f;
            float tilt = (20f + 40f * r2) * Mth.DEG_TO_RAD;
            float dx = ca * Mth.cos(tilt), dy = Mth.sin(tilt), dz = sa * Mth.cos(tilt);
            float len = (0.11f + 0.1f * r3) * size * s, half = len * 0.26f;
            shard(p, vc, bx, by, bz, dx, dy, dz, len, half);
        }
    }

    /** A four-sided crystal: a square base round (x, y, z) across the direction d, rising to a point `len` along it. */
    private static void shard(PoseStack.Pose p, VertexConsumer vc, float x, float y, float z, float dx, float dy, float dz, float len,
                              float half) {
        // t1 = normalize(d x up), t2 = t1 x d
        float t1x = -dz, t1z = dx, l = Mth.sqrt(t1x * t1x + t1z * t1z);
        if (l < 1e-4f) {
            t1x = 1f;
            t1z = 0f;
            l = 1f;
        }
        t1x /= l;
        t1z /= l;
        float t2x = -t1z * dy, t2y = t1z * dx - t1x * dz, t2z = t1x * dy;
        float ax = x + dx * len, ay = y + dy * len, az = z + dz * len;
        int[] shade = SHADES;
        for (int k = 0; k < 4; k++) {
            float s1 = (k == 0 || k == 3) ? 1f : -1f, s2 = k < 2 ? 1f : -1f;
            float n1 = (k == 0 || k == 1) ? 1f : -1f, n2 = (k == 1 || k == 2) ? 1f : -1f;
            float c0x = x + (t1x * s1 + t2x * s2) * half, c0y = y + t2y * s2 * half, c0z = z + (t1z * s1 + t2z * s2) * half;
            int k2 = (k + 1) & 3;
            float q1 = (k2 == 0 || k2 == 3) ? 1f : -1f, q2 = k2 < 2 ? 1f : -1f;
            float c1x = x + (t1x * q1 + t2x * q2) * half, c1y = y + t2y * q2 * half, c1z = z + (t1z * q1 + t2z * q2) * half;
            float nx = (t1x * n1 + t2x * n2) * 0.5f + dx * 0.5f, ny = t2y * n2 * 0.5f + dy * 0.5f, nz = (t1z * n1 + t2z * n2) * 0.5f + dz * 0.5f;
            int c = shade[k];
            crystalVertex(p, vc, c0x, c0y, c0z, 0f, 1f, c, nx, ny, nz);
            crystalVertex(p, vc, c1x, c1y, c1z, 1f, 1f, c, nx, ny, nz);
            crystalVertex(p, vc, ax, ay, az, 0.5f, 0f, c, nx, ny, nz);
            crystalVertex(p, vc, ax, ay, az, 0.5f, 0f, c, nx, ny, nz);
        }
    }

    private static final int[] SHADES = {255, 214, 178, 232};

    private static void crystalVertex(PoseStack.Pose p, VertexConsumer vc, float x, float y, float z, float u, float v, int shade,
                                      float nx, float ny, float nz) {
        vc.addVertex(p, x, y, z).setColor(shade, shade, shade, 255).setUv(u, v).setOverlay(OverlayTexture.NO_OVERLAY)
                .setLight(LightTexture.FULL_BRIGHT).setNormal(p, nx, ny, nz);
    }

    private static float hash(int seed, int i) {
        int h = seed ^ (i * 0x85EBCA6B);
        h ^= h >>> 13;
        h *= 0xC2B2AE35;
        h ^= h >>> 16;
        return (h & 0xFFFF) / 65535f;
    }

    // ------------------------------------------------------------------------------------------------ the crust filter

    /**
     * Takes the model's quads (four vertices at a time, as ModelPart emits them), inflates each face and passes it on with
     * the dissolve threshold (the crust pass: in the vertex alpha) or the crack glow (the glow pass: in the vertex colour)
     * that its height on the body gets from the growing front.
     */
    private static final class Filter implements VertexConsumer {
        private final boolean glow;
        @Nullable VertexConsumer out;
        private int light, n;
        private final float[] x = new float[4], y = new float[4], z = new float[4], u = new float[4], v = new float[4];
        private float nx, ny, nz;

        Filter(boolean glow) {
            this.glow = glow;
        }

        void begin(VertexConsumer out, int light) {
            this.out = out;
            this.light = light;
            this.n = 0;
        }

        @Override
        public void addVertex(float px, float py, float pz, int color, float pu, float pv, int overlay, int packedLight, float nx,
                              float ny, float nz) {
            x[n] = px;
            y[n] = py;
            z[n] = pz;
            u[n] = pu;
            v[n] = pv;
            if (n == 0) {
                float l = Mth.sqrt(nx * nx + ny * ny + nz * nz);
                l = l < 1e-6f ? 1f : l;
                this.nx = nx / l;
                this.ny = ny / l;
                this.nz = nz / l;
            }
            if (++n == 4) {
                n = 0;
                flush();
            }
        }

        private void flush() {
            VertexConsumer o = out;
            if (o == null) {
                return;
            }
            float cx = (x[0] + x[1] + x[2] + x[3]) * 0.25f, cy = (y[0] + y[1] + y[2] + y[3]) * 0.25f, cz = (z[0] + z[1] + z[2] + z[3]) * 0.25f;
            // the face's edge directions (v0 -> v1, v0 -> v3), so each corner can be pushed out along both
            float e1x = x[1] - x[0], e1y = y[1] - y[0], e1z = z[1] - z[0];
            float e2x = x[3] - x[0], e2y = y[3] - y[0], e2z = z[3] - z[0];
            float l1 = Mth.sqrt(e1x * e1x + e1y * e1y + e1z * e1z), l2 = Mth.sqrt(e2x * e2x + e2y * e2y + e2z * e2z);
            if (l1 > 1e-5f) {
                e1x /= l1;
                e1y /= l1;
                e1z /= l1;
            } else {
                e1x = e1y = e1z = 0f;
            }
            if (l2 > 1e-5f) {
                e2x /= l2;
                e2y /= l2;
                e2z /= l2;
            } else {
                e2x = e2y = e2z = 0f;
            }
            float f = front(grow);
            for (int i = 0; i < 4; i++) {
                float dx = x[i] - cx, dy = y[i] - cy, dz = z[i] - cz;
                float s1 = Math.signum(dx * e1x + dy * e1y + dz * e1z), s2 = Math.signum(dx * e2x + dy * e2y + dz * e2z);
                float ox = (nx + e1x * s1 + e2x * s2) * INFLATE, oy = (ny + e1y * s1 + e2y * s2) * INFLATE,
                        oz = (nz + e1z * s1 + e2z * s2) * INFLATE;
                float h = ((x[i] - feetX) * upX + (y[i] - feetY) * upY + (z[i] - feetZ) * upZ) / upLen2 / height;
                // the dissolve threshold: 0 well below the front (all crust), 1 well above it (none), noisy between
                float th = Mth.clamp(0.5f + (h - f) * 2.4f, 0f, 1f);
                int color;
                if (glow) {
                    int b = (int) (255f * crackGlow * Mth.clamp((0.42f - th) * 2.6f, 0f, 1f));
                    color = FastColor.ARGB32.color(255, b, b, b);
                } else {
                    color = FastColor.ARGB32.color((int) (th * 255f), 255, 255, 255);
                }
                o.addVertex(x[i] + ox, y[i] + oy, z[i] + oz, color, u[i], v[i], OverlayTexture.NO_OVERLAY, light, nx, ny, nz);
            }
        }

        // (models only use the call above; these keep any other caller working, straight through)
        @Override
        public VertexConsumer addVertex(float px, float py, float pz) {
            if (out != null) {
                out.addVertex(px, py, pz);
            }
            return this;
        }

        @Override
        public VertexConsumer setColor(int r, int g, int b, int a) {
            if (out != null) {
                out.setColor(r, g, b, a);
            }
            return this;
        }

        @Override
        public VertexConsumer setUv(float pu, float pv) {
            if (out != null) {
                out.setUv(pu, pv);
            }
            return this;
        }

        @Override
        public VertexConsumer setUv1(int pu, int pv) {
            if (out != null) {
                out.setUv1(pu, pv);
            }
            return this;
        }

        @Override
        public VertexConsumer setUv2(int pu, int pv) {
            if (out != null) {
                out.setUv2(pu, pv);
            }
            return this;
        }

        @Override
        public VertexConsumer setNormal(float px, float py, float pz) {
            if (out != null) {
                out.setNormal(px, py, pz);
            }
            return this;
        }
    }

    // ------------------------------------------------------------------------------------------------ the textures

    /** Generates the three textures once (pixel art, made in code: nothing to load). */
    private static void make() {
        if (made) {
            return;
        }
        made = true;
        NativeImage crust = new NativeImage(SIZE, SIZE, true), cracks = new NativeImage(SIZE, SIZE, true);
        int[] palette = {0x120C1C, 0x1A1128, 0x231735, 0x2E2045, 0x3C2B58};
        boolean[] crack = new boolean[SIZE * SIZE];
        // cracks: wandering lines that branch, wrapping round the tile
        java.util.Random r = new java.util.Random(0x0B51D1A4L);
        for (int c = 0; c < 14; c++) {
            int px = r.nextInt(SIZE), py = r.nextInt(SIZE), dir = r.nextInt(8);
            int len = 10 + r.nextInt(22);
            for (int s = 0; s < len; s++) {
                crack[Math.floorMod(py, SIZE) * SIZE + Math.floorMod(px, SIZE)] = true;
                if (r.nextInt(4) == 0) {
                    dir = (dir + (r.nextBoolean() ? 1 : 7)) & 7;
                }
                px += DX[dir];
                py += DY[dir];
            }
        }
        for (int py = 0; py < SIZE; py++) {
            for (int px = 0; px < SIZE; px++) {
                // facets: blocky value noise picks the shade, with a light upper-left edge on each facet
                float facet = noise(px / 6, py / 6, 11) * 0.7f + noise(px / 3, py / 3, 23) * 0.3f;
                int shade = Mth.clamp((int) (facet * palette.length), 0, palette.length - 1);
                boolean edge = (px % 6 == 0 || py % 6 == 0) && noise(px / 6, py / 6, 37) > 0.55f;
                if (edge) {
                    shade = Math.min(palette.length - 1, shade + 1);
                }
                int rgb = palette[shade];
                if (noise(px, py, 51) > 0.965f) {
                    rgb = 0x5E4890;   // a glassy speck
                }
                boolean onCrack = crack[py * SIZE + px];
                boolean nearCrack = !onCrack && (crack[py * SIZE + (px + 1) % SIZE] || crack[py * SIZE + (px + SIZE - 1) % SIZE]
                        || crack[((py + 1) % SIZE) * SIZE + px] || crack[((py + SIZE - 1) % SIZE) * SIZE + px]);
                if (onCrack) {
                    rgb = 0x3A1A66;
                }
                // the dissolve alpha: smooth blotches, so the front advances in ragged islands (kept within 0.08..0.98)
                float a = noise(px / 8, py / 8, 71) * 0.45f + noise(px / 4, py / 4, 83) * 0.35f + noise(px / 2, py / 2, 97) * 0.2f;
                int alpha = (int) (255f * (0.08f + 0.9f * a));
                crust.setPixelRGBA(px, py, FastColor.ABGR32.color(alpha, rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255));
                int glow = onCrack ? 0xC890FF : nearCrack ? 0x4A2280 : 0;
                cracks.setPixelRGBA(px, py, FastColor.ABGR32.color(255, glow & 255, (glow >> 8) & 255, (glow >> 16) & 255));
            }
        }
        NativeImage crystal = new NativeImage(16, 16, true);
        for (int py = 0; py < 16; py++) {
            for (int px = 0; px < 16; px++) {
                float k = 1f - py / 15f;   // paler toward the tip
                int rr = (int) Mth.lerp(k, 0x8A, 0xF0), gg = (int) Mth.lerp(k, 0x4C, 0xD8), bb = (int) Mth.lerp(k, 0xE0, 0xFF);
                if (px == 7 || px == 8) {   // the bright ridge down each face
                    rr = Math.min(255, rr + 30);
                    gg = Math.min(255, gg + 30);
                }
                crystal.setPixelRGBA(px, py, FastColor.ABGR32.color(255, bb, gg, rr));
            }
        }
        var tm = Minecraft.getInstance().getTextureManager();
        tm.register(CRUST, new DynamicTexture(crust));
        tm.register(CRACKS, new DynamicTexture(cracks));
        tm.register(CRYSTAL, new DynamicTexture(crystal));
    }

    private static final int[] DX = {1, 1, 0, -1, -1, -1, 0, 1}, DY = {0, 1, 1, 1, 0, -1, -1, -1};

    /** A smooth, tiling value noise on a lattice of (SIZE / cell)... sampled at integer cells; 0..1. */
    private static float noise(int cx, int cy, int salt) {
        int h = cx * 0x27D4EB2D ^ cy * 0x165667B1 ^ salt * 0x5F356495;
        h ^= h >>> 15;
        h *= 0x2C1B3C6D;
        h ^= h >>> 12;
        return (h & 0xFFFF) / 65535f;
    }

    // ------------------------------------------------------------------------------------------------ first person

    /** A petrified player sees the obsidian crust closing in round the edges of the screen. */
    public static void hud(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !Petrify.isFrozen(mc.player) || !mc.options.getCameraType().isFirstPerson()) {
            return;
        }
        int w = g.guiWidth(), h = g.guiHeight();
        int edge = Math.max(24, Math.min(w, h) / 7);
        ResourceLocation tex = texture();
        RenderSystem.enableBlend();
        RenderSystem.setShaderColor(1f, 1f, 1f, 0.82f);
        int tile = 48;
        g.blit(tex, 0, 0, 0, 0, w, edge, tile, tile);
        g.blit(tex, 0, h - edge, 0, 0, w, edge, tile, tile);
        g.blit(tex, 0, edge, 0, 0, edge, h - 2 * edge, tile, tile);
        g.blit(tex, w - edge, edge, 0, 0, edge, h - 2 * edge, tile, tile);
        RenderSystem.setShaderColor(1f, 1f, 1f, 1f);
        RenderSystem.disableBlend();
    }
}
