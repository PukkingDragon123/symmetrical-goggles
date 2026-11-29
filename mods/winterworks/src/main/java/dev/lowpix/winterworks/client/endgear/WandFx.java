package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.client.end.MeteorGlow;
import dev.lowpix.winterworks.endgear.EndGearPayloads;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import dev.lowpix.winterworks.registry.EndParticles;
import dev.lowpix.winterworks.registry.EndSounds;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderContext;
import net.minecraft.client.Camera;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;

/**
 * The Monolith Wand's charge and meteor, client side (docs/END_UPDATE.md section 17). Everything here is drawn or
 * spawned on the client from what every client already knows (who is using a wand and for how long) plus three small
 * messages (EndGearPayloads.WandBeam, WandSummon, WandFizzle):
 * <ul>
 * <li><b>Charging</b> (for everyone charging within 64 blocks): violet energy streams spiralling in from all round into
 * the crystal (additive ribbons with pulses running down them), violet motes drawn along the same spirals
 * (WandParticle), sparks and embers off the crystal, rune glyphs rising round the caster's feet, a rising hum
 * ({@link Hum}); at full charge a burst and the crystal blazing. The charge meter: a ring of pixels round the
 * crosshair that fills as it charges, pulsing when ready (grey when nothing is in reach).
 * <li><b>Summoning</b>: a pillar of violet light from the crystal up into the sky and a ring bursting out from the
 * caster's feet; at the target a ring of violet runes that lights up glyph by glyph, turns, pulses faster as the
 * meteor nears and flares out when it lands (the meteor itself: client.end.MeteorClient and FallingMeteoriteRenderer).
 * <li><b>Fizzling</b>: a sputter of grey-violet smoke and dying sparks from the crystal.
 * <li>The third-person arms (the staff held up while charging, thrust at the release) and the timings the wand's
 * renderer poses its serpents by (MonolithWandRenderer).
 * </ul>
 * The crystal's place in the world comes from the renderer each frame ({@link #recordCrystal}), so streams and motes
 * meet the crystal wherever the hand holds it.
 */
public final class WandFx {
    /** The entity whose held item is being drawn right now (set round ItemInHandRenderer.renderItem). */
    @Nullable public static LivingEntity holder;

    /** Per-holder state. */
    static final class State {
        Vec3 crystal = Vec3.ZERO;
        long frame = -100;
        float spin, spinO;
        float eyeYaw, eyePitch;
        boolean eyeInit, charged;
        long strikeAt = -1000, releaseAt = -1000, fizzleAt = -1000, seen;
    }

    private static final Map<Integer, State> STATES = new HashMap<>();
    private static final Map<Integer, Hum> HUMS = new HashMap<>();
    private static final List<Ring> RINGS = new ArrayList<>();
    private static long frames;

    private record Ring(Vec3 at, long born, int eta) {}

    /** Five streams of energy per charging wand. */
    private static final int STREAMS = 5, STREAM_POINTS = 20;
    static final int VIOLET = 0x9A3CF0, LILAC = 0xD397FF, PALE = 0xF4E6FF, DEEP = 0x5A12A0, ROSE = 0xE04A5A;

    /** Rune glyphs (5 x 7, original; the same carved alphabet as the Monolith's): '#' strokes. */
    static final String[][] GLYPHS = {
        {"#.#.#", "#.#.#", "#####", "..#..", "..#..", ".###.", "..#.."},
        {".....", ".###.", "#.#.#", ".###.", "..#..", "..#..", ".###."},
        {"#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"},
        {"..#..", ".#.#.", "#.#.#", ".#.#.", "..#..", "..#..", "#####"},
        {"..#..", "..#..", "#.#.#", "#####", "#.#.#", "..#..", "..#.."},
        {"#####", "#.#.#", "#.#.#", ".....", "..#..", ".###.", "#.#.#"},
        {"..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"},
        {"####.", "...#.", ".#.#.", ".#.#.", ".###.", ".#...", ".#..."},
    };

    private WandFx() {}

    static State state(Entity e) {
        State s = STATES.computeIfAbsent(e.getId(), id -> new State());
        if (e.level() != null) {
            s.seen = e.level().getGameTime();
        }
        return s;
    }

    static long now() {
        Minecraft mc = Minecraft.getInstance();
        return mc.level == null ? 0 : mc.level.getGameTime();
    }

    static float partial() {
        return Minecraft.getInstance().getTimer().getGameTimeDeltaPartialTick(false);
    }

    // ------------------------------------------------------------------------------------------------ where the crystal is

    /** The renderer saw `e`'s wand crystal at `world` this frame. */
    static void recordCrystal(Entity e, Vec3 world) {
        State s = state(e);
        s.crystal = world;
        s.frame = frames;
    }

    /** Where `e`'s wand crystal is: as last drawn (this frame or the last two), else a good guess from the body. */
    public static Vec3 crystal(Entity e, float partial) {
        State s = STATES.get(e.getId());
        if (s != null && frames - s.frame <= 2) {
            return s.crystal;
        }
        Vec3 look = e.getViewVector(partial);
        Vec3 flat = new Vec3(look.x, 0, look.z);
        flat = flat.lengthSqr() < 1e-4 ? new Vec3(0, 0, 1) : flat.normalize();
        Vec3 right = new Vec3(-flat.z, 0, flat.x);
        boolean leftHand = e instanceof LivingEntity l && (l.getMainArm() == HumanoidArm.LEFT) == (l.getUsedItemHand() == InteractionHand.MAIN_HAND);
        float c = e instanceof LivingEntity l ? MonolithWandItem.charge(l, partial) : 0f;
        return e.getEyePosition(partial).add(flat.scale(0.55)).add(right.scale(leftHand ? -0.4 : 0.4)).add(0, 0.25 + 0.45 * c, 0);
    }

    /** The crystal's spin (radians, eased between ticks): slow at rest, racing at full charge. */
    static float spin(Entity e, float partial) {
        State s = STATES.get(e.getId());
        return s == null ? 0f : Mth.lerp(partial, s.spinO, s.spin);
    }

    /** Ticks since `e`'s wand last petrified, summoned or fizzled (large if never). */
    static float sinceStrike(Entity e, float partial) {
        State s = STATES.get(e.getId());
        return s == null ? 1e6f : now() - s.strikeAt + partial;
    }

    static float sinceRelease(Entity e, float partial) {
        State s = STATES.get(e.getId());
        return s == null ? 1e6f : now() - s.releaseAt + partial;
    }

    static float sinceFizzle(Entity e, float partial) {
        State s = STATES.get(e.getId());
        return s == null ? 1e6f : now() - s.fizzleAt + partial;
    }

    /** What a holder is looking at: the block along its view (players, within the meteor's range), else 16 blocks out. */
    static Vec3 lookTarget(LivingEntity e, float partial) {
        Vec3 eye = e.getEyePosition(partial), look = e.getViewVector(partial);
        if (e instanceof Player p) {
            HitResult hit = MonolithWandItem.aim(p);
            if (hit.getType() != HitResult.Type.MISS) {
                return hit.getLocation();
            }
            return eye.add(look.scale(MonolithWandItem.METEOR_RANGE));
        }
        return eye.add(look.scale(16));
    }

    // ------------------------------------------------------------------------------------------------ messages

    static void onBeam(EndGearPayloads.WandBeam b) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level != null && level.getEntity(b.shooter()) instanceof Entity e) {
            state(e).strikeAt = level.getGameTime();
        }
    }

    static void onSummon(EndGearPayloads.WandSummon m) {
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        if (level == null) {
            return;
        }
        long t = level.getGameTime();
        RINGS.add(new Ring(m.target().add(0, 0.04, 0), t, Math.max(8, m.eta())));
        Entity e = level.getEntity(m.caster());
        if (e == null) {
            return;
        }
        State s = state(e);
        s.releaseAt = t;
        s.charged = false;
        RandomSource r = level.random;
        Vec3 c = crystal(e, 1f);
        // the release: a burst of motes and sparks from the crystal, a gust of runes round the feet
        for (int i = 0; i < 28; i++) {
            Vec3 v = new Vec3(r.nextGaussian(), r.nextGaussian() + 0.6, r.nextGaussian()).normalize().scale(0.15 + r.nextDouble() * 0.2);
            level.addParticle(EndParticles.WAND_MOTE, true, c.x, c.y, c.z, v.x, v.y, v.z);
        }
        for (int i = 0; i < 16; i++) {
            level.addParticle(EndParticles.GLIDER_SPARK, true, c.x, c.y, c.z, r.nextGaussian() * 0.15, 0.1 + r.nextDouble() * 0.25,
                    r.nextGaussian() * 0.15);
        }
        for (int i = 0; i < 10; i++) {
            double a = i * Math.PI * 2 / 10;
            level.addParticle(EndParticles.WAND_RUNE, true, e.getX() + Math.cos(a) * 1.2, e.getY() + 0.1, e.getZ() + Math.sin(a) * 1.2,
                    Math.cos(a) * 0.05, 0.05, Math.sin(a) * 0.05);
        }
        if (!(e == mc.player && mc.options.getCameraType().isFirstPerson())) {   // not a white-out in your own face
            level.addParticle(ParticleTypes.FLASH, true, c.x, c.y, c.z, 0, 0, 0);
        }
    }

    static void onFizzle(EndGearPayloads.WandFizzle f) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null || !(level.getEntity(f.caster()) instanceof Entity e)) {
            return;
        }
        State s = state(e);
        s.fizzleAt = level.getGameTime();
        s.charged = false;
        RandomSource r = level.random;
        Vec3 c = crystal(e, 1f);
        for (int i = 0; i < 10; i++) {
            level.addParticle(ParticleTypes.SMOKE, true, c.x + r.nextGaussian() * 0.1, c.y, c.z + r.nextGaussian() * 0.1,
                    r.nextGaussian() * 0.02, 0.03 + r.nextDouble() * 0.03, r.nextGaussian() * 0.02);
        }
        for (int i = 0; i < 8; i++) {   // the gathered motes drop away, guttering
            level.addParticle(EndParticles.WAND_MOTE, true, c.x, c.y, c.z, r.nextGaussian() * 0.06, -0.02 - r.nextDouble() * 0.05,
                    r.nextGaussian() * 0.06);
        }
        for (int i = 0; i < 4; i++) {
            level.addParticle(EndParticles.GLIDER_SPARK, true, c.x, c.y, c.z, r.nextGaussian() * 0.05, -0.05, r.nextGaussian() * 0.05);
        }
    }

    // ------------------------------------------------------------------------------------------------ every tick

    static void tick(Minecraft mc) {
        ClientLevel level = mc.level;
        if (level == null || mc.player == null) {
            STATES.clear();
            RINGS.clear();
            return;
        }
        if (mc.isPaused()) {
            return;
        }
        long t = level.getGameTime();
        for (AbstractClientPlayer p : level.players()) {
            if (p.distanceToSqr(mc.player) > 64 * 64) {
                continue;
            }
            float c = MonolithWandItem.charge(p, 0f);
            boolean holding = p.getMainHandItem().getItem() instanceof MonolithWandItem || p.getOffhandItem().getItem() instanceof MonolithWandItem;
            if (!holding && c <= 0f && !STATES.containsKey(p.getId())) {
                continue;
            }
            State s = state(p);
            s.spinO = s.spin;
            s.spin += 0.035f + 0.5f * c * c;
            if (s.spin > 1000f) {
                s.spin -= Mth.TWO_PI * 100;
                s.spinO -= Mth.TWO_PI * 100;
            }
            if (c > 0f) {
                charging(level, p, s, c, t);
            } else {
                s.charged = false;
            }
            hum(mc, p, c);
        }
        // the targeting rings shed rune glyphs
        RandomSource r = level.random;
        for (Iterator<Ring> it = RINGS.iterator(); it.hasNext(); ) {
            Ring ring = it.next();
            long age = t - ring.born();
            if (age > ring.eta() + 14) {
                it.remove();
                continue;
            }
            if (age < ring.eta() && r.nextInt(2) == 0) {
                double a = r.nextDouble() * Math.PI * 2, d = 2.2 + r.nextDouble() * 0.9;
                level.addParticle(EndParticles.WAND_RUNE, true, ring.at().x + Math.cos(a) * d, ring.at().y + 0.15, ring.at().z + Math.sin(a) * d,
                        0, 0.025 + r.nextDouble() * 0.03, 0);
            }
            if (age < ring.eta() && r.nextInt(3) == 0) {
                double a = r.nextDouble() * Math.PI * 2, d = r.nextDouble() * 2.6;
                level.addParticle(EndParticles.GLIDER_SPARK, true, ring.at().x + Math.cos(a) * d, ring.at().y + 0.1, ring.at().z + Math.sin(a) * d,
                        0, 0.05 + r.nextDouble() * 0.08, 0);
            }
        }
        if (t % 100 == 0) {   // forget holders not seen for a while
            STATES.values().removeIf(s -> t - s.seen > 200 && t - s.releaseAt > 200);
        }
    }

    /** The particles of a charging wand: motes spiralling in, sparks and embers off the crystal, runes at the feet. */
    private static void charging(ClientLevel level, AbstractClientPlayer p, State s, float c, long t) {
        RandomSource r = level.random;
        Vec3 crystal = crystal(p, 1f);
        Minecraft mc = Minecraft.getInstance();
        boolean self = p == mc.player && mc.options.getCameraType().isFirstPerson();
        int motes = 1 + (int) (c * 2.5f) + (r.nextFloat() < 0.5f ? 1 : 0);
        for (int i = 0; i < motes; i++) {
            // from a shell round the caster, a little above and below, never from inside the view in first person
            double a = r.nextDouble() * Math.PI * 2, d = 2.2 + r.nextDouble() * 1.8, h = (r.nextDouble() - 0.35) * 2.2;
            Vec3 at = crystal.add(Math.cos(a) * d, h, Math.sin(a) * d);
            WandParticle mote = WandParticle.homing(level, at.x, at.y, at.z, p);
            if (mote != null) {
                mc.particleEngine.add(mote);
            }
        }
        if (r.nextFloat() < 0.25f + 0.6f * c) {   // violet sparks crackling off the crystal
            level.addParticle(EndParticles.GLIDER_SPARK, true, crystal.x, crystal.y, crystal.z, r.nextGaussian() * 0.07,
                    r.nextGaussian() * 0.07 + 0.02, r.nextGaussian() * 0.07);
        }
        if (c > 0.5f && r.nextFloat() < (c - 0.5f) * 0.8f) {   // hot embers rising from the meteorite in it
            level.addParticle(EndParticles.GLIDER_EMBER, true, crystal.x, crystal.y, crystal.z, r.nextGaussian() * 0.03, 0.06 + r.nextDouble() * 0.05,
                    r.nextGaussian() * 0.03);
        }
        if (c > 0.25f && t % 4 == 0 && !self || c > 0.25f && t % 6 == 0) {   // rune glyphs rising round the feet
            double a = r.nextDouble() * Math.PI * 2;
            level.addParticle(EndParticles.WAND_RUNE, true, p.getX() + Math.cos(a) * 1.3, p.getY() + 0.1, p.getZ() + Math.sin(a) * 1.3,
                    0, 0.02 + r.nextDouble() * 0.02, 0);
        }
        if (c >= 1f && !s.charged) {   // full: a burst, the crystal blazes
            s.charged = true;
            for (int i = 0; i < 24; i++) {
                double a = i * Math.PI * 2 / 24;
                level.addParticle(EndParticles.WAND_MOTE, true, crystal.x, crystal.y, crystal.z, Math.cos(a) * 0.22, (r.nextDouble() - 0.5) * 0.06,
                        Math.sin(a) * 0.22);
            }
            for (int i = 0; i < 12; i++) {
                level.addParticle(EndParticles.GLIDER_SPARK, true, crystal.x, crystal.y, crystal.z, r.nextGaussian() * 0.2,
                        r.nextGaussian() * 0.2 + 0.05, r.nextGaussian() * 0.2);
            }
        }
        if (c >= 1f && t % 3 == 0) {
            level.addParticle(ParticleTypes.REVERSE_PORTAL, true, crystal.x, crystal.y, crystal.z, r.nextGaussian() * 0.02, 0.01,
                    r.nextGaussian() * 0.02);
        }
    }

    // ------------------------------------------------------------------------------------------------ the hum

    private static void hum(Minecraft mc, AbstractClientPlayer p, float c) {
        Hum h = HUMS.get(p.getId());
        if (c > 0f && (h == null || h.isStopped())) {
            h = new Hum(p);
            HUMS.put(p.getId(), h);
            mc.getSoundManager().play(h);
        } else if (c <= 0f && h != null && h.isStopped()) {
            HUMS.remove(p.getId());
        }
    }

    /** The rising hum of a charging wand: it follows the caster, swells and climbs in pitch, and wavers when full. */
    static final class Hum extends AbstractTickableSoundInstance {
        private final Player player;
        private int age;

        Hum(Player player) {
            super(EndSounds.WAND_CHARGE, SoundSource.PLAYERS, SoundInstance.createUnseededRandom());
            this.player = player;
            this.looping = true;
            this.delay = 0;
            this.volume = 0.05f;
            this.pitch = 0.6f;
            this.x = player.getX();
            this.y = player.getEyeY();
            this.z = player.getZ();
        }

        @Override
        public void tick() {
            float c = MonolithWandItem.charge(player, 0f);
            if (player.isRemoved() || c <= 0f) {
                stop();
                return;
            }
            age++;
            x = player.getX();
            y = player.getEyeY();
            z = player.getZ();
            volume = Math.min(1f, age / 6f) * (0.35f + 0.65f * c);
            pitch = 0.6f + 0.85f * c * c + (c >= 1f ? 0.04f * Mth.sin(age * 0.6f) : 0f);
        }

        @Override
        public boolean canStartSilent() {
            return true;
        }
    }

    // ------------------------------------------------------------------------------------------------ drawing

    static void frame(WorldRenderContext ctx) {
        frames++;
    }

    /** The energy streams of every charging wand in sight, the targeting rings and the release pillars. */
    static void render(WorldRenderContext ctx) {
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        if (level == null || ctx.consumers() == null) {
            return;
        }
        float partial = ctx.tickCounter().getGameTimeDeltaPartialTick(false);
        float now = level.getGameTime() + partial;
        Camera camera = ctx.camera();
        Vec3 cam = camera.getPosition();
        PoseStack pose = ctx.matrixStack();
        pose.pushPose();
        pose.translate(-cam.x, -cam.y, -cam.z);
        Matrix4f m = pose.last().pose();
        VertexConsumer vc = ctx.consumers().getBuffer(MeteorGlow.ADDITIVE);
        Vec3 right = new Vec3(camera.getLeftVector()).scale(-1), up = new Vec3(camera.getUpVector());
        for (AbstractClientPlayer p : level.players()) {
            if (p.distanceToSqr(cam) > 64 * 64) {
                continue;
            }
            float c = MonolithWandItem.charge(p, partial);
            if (c > 0f) {
                streams(vc, m, cam, p, c, now, partial);
            }
            float since = sinceRelease(p, partial);
            if (since < 14f) {
                boolean own = p == mc.player && mc.options.getCameraType().isFirstPerson();
                pillar(vc, m, cam, crystal(p, partial), p.position(), since, own ? 0.35f : 1f);
            }
        }
        for (Ring ring : RINGS) {
            ring(vc, m, ring, now, right, up);
        }
        pose.popPose();
    }

    /** STREAMS ribbons spiralling in from round the caster to the crystal, pulses running down them, brighter with charge. */
    private static void streams(VertexConsumer vc, Matrix4f m, Vec3 cam, AbstractClientPlayer p, float c, float now, float partial) {
        Vec3 crystal = crystal(p, partial);
        float full = c >= 1f ? 1f : 0f;
        float ease = c * c * (3 - 2 * c);
        for (int k = 0; k < STREAMS; k++) {
            double base = k * Math.PI * 2 / STREAMS + now * 0.045 + p.getId();
            double h0 = Mth.sin(k * 2.1f + p.getId()) * 1.1 + 0.3;
            double r0 = 2.6 + 0.6 * Mth.sin(k * 1.7f + now * 0.03f);
            // a stream grows in from its far end as the charge builds
            float reach = Math.min(1f, 0.25f + 0.9f * ease);
            Vec3[] pts = new Vec3[STREAM_POINTS];
            float[] wGlow = new float[STREAM_POINTS], wCore = new float[STREAM_POINTS], aGlow = new float[STREAM_POINTS], aCore = new float[STREAM_POINTS];
            int[] cGlow = new int[STREAM_POINTS], cCore = new int[STREAM_POINTS];
            for (int i = 0; i < STREAM_POINTS; i++) {
                float s = i / (STREAM_POINTS - 1f);                 // 0 far .. 1 at the crystal
                float u = 1f - reach + reach * s;
                double rad = r0 * Math.pow(1 - u, 1.25);
                double ang = base + 2.6 * u;
                pts[i] = crystal.add(Math.cos(ang) * rad, h0 * Math.pow(1 - u, 1.1), Math.sin(ang) * rad);
                float pulse = 0.55f + 0.45f * Mth.sin(s * 14f - now * 0.75f + k);
                float edge = Math.min(1f, s * 4f);                   // fades in from its far end
                wGlow[i] = (0.1f + 0.14f * c + 0.08f * full) * (0.5f + 0.5f * s);
                wCore[i] = (0.025f + 0.035f * c + 0.02f * full) * (0.6f + 0.4f * s);
                cGlow[i] = MeteorGlow.mix(DEEP, VIOLET, s);
                cCore[i] = MeteorGlow.mix(LILAC, PALE, s);
                aGlow[i] = (0.18f + 0.3f * c) * edge * pulse;
                aCore[i] = (0.35f + 0.55f * c) * edge * pulse;
            }
            MeteorGlow.ribbon(vc, m, cam, pts, wGlow, cGlow, aGlow);
            MeteorGlow.ribbon(vc, m, cam, pts, wCore, cCore, aCore);
        }
    }

    /** The release: a pillar of violet light from the crystal up into the sky, and a ring bursting out round the feet. */
    private static void pillar(VertexConsumer vc, Matrix4f m, Vec3 cam, Vec3 crystal, Vec3 feet, float since, float width) {
        float k = (1f - since / 14f) * width;
        float k2 = k * k;
        Vec3[] pts = {crystal, crystal.add(0, 4, 0), crystal.add(0, 16, 0), crystal.add(0, 60, 0)};
        MeteorGlow.ribbon(vc, m, cam, pts, new float[]{0.9f * k, 1.3f * k, 1.0f * k, 0.4f * k}, new int[]{PALE, LILAC, VIOLET, DEEP},
                new float[]{0.7f * k2, 0.55f * k2, 0.35f * k2, 0f});
        MeteorGlow.ribbon(vc, m, cam, pts, new float[]{0.2f * k, 0.3f * k, 0.22f * k, 0.08f * k}, new int[]{0xFFFFFF, PALE, LILAC, VIOLET},
                new float[]{k, 0.9f * k, 0.6f * k2, 0f});
        float r = 0.5f + 5.5f * (1f - k2 * k);
        Vec3 c = feet.add(0, 0.06, 0);
        MeteorGlow.ring(vc, m, c, Math.max(0f, r - 0.7f), r, VIOLET, 0f, LILAC, 0.7f * k);
        MeteorGlow.ring(vc, m, c, r, r + 0.25f, LILAC, 0.7f * k, VIOLET, 0f);
    }

    /**
     * A targeting ring of violet runes on the ground: two circles grow out, the glyphs between them light one by one
     * and turn slowly, the heart pulses faster as the meteor nears, a faint column marks it from above; when the meteor
     * lands the ring flares out and fades.
     */
    private static void ring(VertexConsumer vc, Matrix4f m, Ring ring, float now, Vec3 right, Vec3 up) {
        float age = now - ring.born();
        float eta = ring.eta();
        Vec3 c = ring.at();
        float grow = Mth.clamp(age / 8f, 0f, 1f);
        grow = 1f - (1f - grow) * (1f - grow);
        float after = Math.max(0f, age - eta) / 14f;                 // 0 until the impact, 1 when gone
        float fade = 1f - after;
        if (fade <= 0f) {
            return;
        }
        float R = 3.1f * grow * (1f + 0.8f * after);
        float near = Mth.clamp(age / eta, 0f, 1f);
        float pulse = 0.65f + 0.35f * Mth.sin(age * (0.25f + 0.9f * near));
        float a = fade * (0.55f + 0.45f * near);
        // the circles: a bright outer rim with a soft glow inside it, a thin inner circle
        MeteorGlow.ring(vc, m, c, Math.max(0f, R - 0.6f), R - 0.12f, VIOLET, 0f, LILAC, 0.45f * a);
        MeteorGlow.ring(vc, m, c, R - 0.12f, R, PALE, 0.9f * a, LILAC, 0.6f * a);
        MeteorGlow.ring(vc, m, c, R, R + 0.3f, LILAC, 0.5f * a, VIOLET, 0f);
        float r2 = R * 0.55f;
        MeteorGlow.ring(vc, m, c, Math.max(0f, r2 - 0.07f), r2, LILAC, 0.75f * a, LILAC, 0.75f * a);
        // the heart: a soft pulsing glow
        MeteorGlow.ring(vc, m, c, 0f, r2 * 0.9f, PALE, 0.35f * a * pulse, VIOLET, 0f);
        // the runes between the circles, lighting one by one and turning
        int n = 10;
        double turn = age * 0.012;
        float px = 0.085f * grow;
        for (int g = 0; g < n; g++) {
            float lit = Mth.clamp((age - 2f - g * 0.9f) / 3f, 0f, 1f);
            if (lit <= 0f) {
                continue;
            }
            double ang = turn + g * Math.PI * 2 / n;
            Vec3 out = new Vec3(Math.cos(ang), 0, Math.sin(ang));
            Vec3 tan = new Vec3(-out.z, 0, out.x);
            Vec3 centre = c.add(out.scale(R * 0.78f)).add(0, 0.01, 0);
            glyph(vc, m, GLYPHS[g % GLYPHS.length], centre, tan, out, px, PALE, lit * a * (0.75f + 0.25f * pulse));
        }
        // a faint column of light over the mark, stronger as the meteor nears
        if (after <= 0f) {
            Vec3[] pts = {c, c.add(0, 6, 0), c.add(0, 24, 0)};
            float w = 0.35f + 0.5f * near;
            MeteorGlow.ribbon(vc, m, Minecraft.getInstance().gameRenderer.getMainCamera().getPosition(), pts, new float[]{w, w * 0.6f, 0.05f},
                    new int[]{LILAC, VIOLET, DEEP}, new float[]{0.35f * near * a, 0.15f * near * a, 0f});
        }
    }

    /** A glyph laid flat on the ground, its strokes quads of `px` blocks; `tan` runs along its rows, `out` up its columns. */
    private static void glyph(VertexConsumer vc, Matrix4f m, String[] g, Vec3 centre, Vec3 tan, Vec3 out, float px, int rgb, float a) {
        int h = g.length, w = g[0].length();
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                if (g[y].charAt(x) != '#') {
                    continue;
                }
                double u = (x - (w - 1) / 2.0) * px, v = ((h - 1) / 2.0 - y) * px;
                Vec3 p = centre.add(tan.scale(u)).add(out.scale(v));
                quad(vc, m, p, tan.scale(px * 0.5), out.scale(px * 0.5), rgb, a);
            }
        }
    }

    private static void quad(VertexConsumer vc, Matrix4f m, Vec3 c, Vec3 du, Vec3 dv, int rgb, float a) {
        int r = (rgb >> 16) & 255, gr = (rgb >> 8) & 255, b = rgb & 255, al = (int) (255 * Mth.clamp(a, 0f, 1f));
        Vec3 p0 = c.subtract(du).subtract(dv), p1 = c.add(du).subtract(dv), p2 = c.add(du).add(dv), p3 = c.subtract(du).add(dv);
        vc.addVertex(m, (float) p0.x, (float) p0.y, (float) p0.z).setColor(r, gr, b, al);
        vc.addVertex(m, (float) p1.x, (float) p1.y, (float) p1.z).setColor(r, gr, b, al);
        vc.addVertex(m, (float) p2.x, (float) p2.y, (float) p2.z).setColor(r, gr, b, al);
        vc.addVertex(m, (float) p3.x, (float) p3.y, (float) p3.z).setColor(r, gr, b, al);
    }

    // ------------------------------------------------------------------------------------------------ the charge meter

    /**
     * A ring of pixels round the crosshair: it fills violet as the wand charges, pulses pale when ready, and is grey
     * while nothing is in reach to strike. It fades out after a release.
     */
    static void hud(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        Player p = mc.player;
        if (p == null || mc.options.hideGui || p.isSpectator()) {
            return;
        }
        float partial = delta.getGameTimeDeltaPartialTick(false);
        float c = MonolithWandItem.charge(p, partial);
        float since = sinceRelease(p, partial);
        if (c <= 0f && since > 10f) {
            return;
        }
        boolean released = c <= 0f;
        boolean reach = released || MonolithWandItem.aim(p).getType() != HitResult.Type.MISS;
        float fade = released ? 1f - since / 10f : 1f;
        int cx = g.guiWidth() / 2, cy = g.guiHeight() / 2;
        int n = 32;
        float now = now() + partial;
        for (int i = 0; i < n; i++) {
            double a = -Math.PI / 2 + i * Math.PI * 2 / n;
            int x = cx + (int) Math.round(Math.cos(a) * 11) - 1, y = cy + (int) Math.round(Math.sin(a) * 11) - 1;
            boolean lit = released || (i + 0.5f) / n <= c;
            int rgb;
            float al;
            if (!lit) {
                rgb = 0x2A1D44;
                al = 0.55f;
            } else if (!reach) {
                rgb = 0x8A8098;
                al = 0.9f;
            } else if (c >= 1f || released) {
                float pulse = 0.5f + 0.5f * Mth.sin(now * 0.5f - i * 0.4f);
                rgb = MeteorGlow.mix(LILAC, PALE, pulse);
                al = 1f;
            } else {
                rgb = MeteorGlow.mix(VIOLET, LILAC, (float) i / n);
                al = 0.95f;
            }
            int alpha = (int) (255 * al * fade);
            g.fill(x, y, x + 2, y + 2, (alpha << 24) | rgb);
        }
        if ((c >= 1f || released) && reach) {   // four diamond marks at the quarters when ready
            int alpha = (int) (255 * fade);
            for (int q = 0; q < 4; q++) {
                double a = q * Math.PI / 2;
                int x = cx + (int) Math.round(Math.cos(a) * 15), y = cy + (int) Math.round(Math.sin(a) * 15);
                g.fill(x - 1, y, x + 1, y + 1, (alpha << 24) | PALE);
                g.fill(x, y - 1, x + 1, y + 2, (alpha << 24) | PALE);
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ third person

    /**
     * Charging: the wand arm holds the staff up before the caster, trembling as the charge peaks, the other hand
     * reaching out toward the target; at the release the staff is thrust up and forward.
     */
    public static void poseArms(HumanoidModel<?> model, LivingEntity e, float age) {
        float partial = partial();
        float c = MonolithWandItem.charge(e, partial);
        float since = sinceRelease(e, partial);
        if (c <= 0f && since > 12f) {
            return;
        }
        boolean rightUses = (e.getMainArm() == HumanoidArm.RIGHT) == (e.getUsedItemHand() == InteractionHand.MAIN_HAND);
        var wand = rightUses ? model.rightArm : model.leftArm;
        var other = rightUses ? model.leftArm : model.rightArm;
        float side = rightUses ? 1f : -1f;
        float ease = c * c * (3 - 2 * c);
        float tremble = c >= 1f ? Mth.sin(age * 2.7f) * 0.025f : Mth.sin(age * 1.9f) * 0.01f * c;
        if (c > 0f) {
            wand.xRot = Mth.lerp(ease, wand.xRot, -Mth.HALF_PI - 0.35f) + tremble;
            wand.yRot = Mth.lerp(ease, wand.yRot, -0.12f * side);
            wand.zRot = Mth.lerp(ease, wand.zRot, 0.05f * side);
            other.xRot = Mth.lerp(ease, other.xRot, -1.25f) - tremble;
            other.yRot = Mth.lerp(ease, other.yRot, 0.4f * side);
            other.zRot = Mth.lerp(ease, other.zRot, 0f);
        } else {   // the release: thrust up and forward, then back to the arm's own pose
            float k = since / 12f;
            float held = -Mth.HALF_PI - 0.35f - 0.6f * Mth.sin(Math.min(1f, k * 2.5f) * Mth.PI) * (1f - k);
            wand.xRot = Mth.lerp(k * k, held, wand.xRot);
            wand.yRot = Mth.lerp(k * k, -0.12f * side, wand.yRot);
            other.xRot = Mth.lerp(k, -1.25f, other.xRot);
        }
    }
}
