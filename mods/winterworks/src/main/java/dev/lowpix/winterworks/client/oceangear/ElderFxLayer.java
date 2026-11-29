package dev.lowpix.winterworks.client.oceangear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.oceangear.ElderBoss;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.GuardianModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The Elder Guardian boss's drawn effects, added to vanilla's ElderGuardianRenderer (the model, texture and vanilla's
 * own charging laser stay vanilla's). Everything starts at vanilla's eye or body ({@link ElderBoss#eye}, which follows
 * vanilla's GuardianModel at 2.35x) and is drawn additive in camera-relative world space:
 * <ul>
 * <li>the stare's burning beam (after vanilla's laser has charged), turning after you and stopped by the first block;</li>
 * <li>the Abyssal Pulse: a faint ring at your height while it gathers, then the pressure band racing outward;</li>
 * <li>the Riptide Charge's lane while it lines up, and the tail whip's reach while it winds up;</li>
 * <li>the Drowning Mark's air column, and the edge of the Abyss Vortex.</li>
 * </ul>
 */
public class ElderFxLayer extends RenderLayer<Guardian, GuardianModel> {
    private static final Matrix4f IDENTITY = new Matrix4f();

    public ElderFxLayer(RenderLayerParent<Guardian, GuardianModel> parent) {
        super(parent);
    }

    /** Is anything of this layer's on (the renderer keeps the elder drawn while it is: GuardianRendererMixin)? */
    public static boolean active(ElderGuardian eg) {
        byte a = ElderBoss.attack(eg);
        return eg.deathTime == 0 && (a == ElderBoss.STARE || a == ElderBoss.PULSE || a == ElderBoss.CHARGE || a == ElderBoss.TAIL_WHIP
                || ElderBoss.fx(eg) != 0);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, Guardian g, float limbSwing, float limbAmount,
                       float partial, float age, float headYaw, float headPitch) {
        if (!(g instanceof ElderGuardian eg) || !active(eg)) {
            return;
        }
        Vec3 cam = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
        VertexConsumer vc = buffers.getBuffer(RenderType.dragonRays());
        Vector3f c0 = new Vector3f();
        int p = ElderBoss.phase(eg);
        float t = ElderBoss.clientAge(eg, partial);
        Vec3 eye = ElderBoss.eye(eg, partial);
        switch (ElderBoss.attack(eg)) {
            case ElderBoss.STARE -> stare(vc, eg, cam, c0, eye, t - ElderBoss.STARE_TELEGRAPH[p], age);
            case ElderBoss.PULSE -> {
                Vec3 a = ElderBoss.aim(eg);
                Vector3f c = rel(a, cam);
                float wind = ElderBoss.PULSE_WINDUP[p];
                float h = (float) ElderBoss.PULSE_HALF;
                if (t < wind) {   // gathering: a faint ring round it at the height it will strike
                    float k = t / wind;
                    float rad = (float) ElderBoss.PULSE_R0 + 0.3f * Mth.sin(age * 0.8f);
                    BeamFx.band(vc, IDENTITY, c, rad, c.y - h, c.y + h, 70, 190, 220, (int) (60 + 120 * k));
                } else {
                    float rad = (float) (ElderBoss.PULSE_R0 + (t - wind) * ElderBoss.PULSE_SPEED[p]);
                    float fade = Mth.clamp(1f - rad / (float) ElderBoss.PULSE_RADIUS, 0f, 1f);
                    BeamFx.band(vc, IDENTITY, c, rad, c.y - h, c.y + h, 80, 220, 235, (int) (230 * Math.sqrt(fade)));
                    BeamFx.band(vc, IDENTITY, c, Math.max(0.1f, rad - 0.35f), c.y - h * 0.6f, c.y + h * 0.6f, 200, 255, 255,
                            (int) (150 * fade));
                }
            }
            case ElderBoss.CHARGE -> {
                if (t < ElderBoss.CHARGE_WINDUP[p]) {   // the lane it will rush along, flickering hotter as it locks
                    Vec3 to = ElderBoss.aim(eg).subtract(eye);
                    if (to.lengthSqr() > 1.0E-3) {
                        Vec3 far = eye.add(to.normalize().scale(ElderBoss.CHARGE_SPEED[p] * ElderBoss.CHARGE_RUSH));
                        HitResult hit = eg.level().clip(new ClipContext(eye, far, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, eg));
                        Vec3 end = hit.getType() == HitResult.Type.MISS ? far : hit.getLocation();
                        float k = t / ElderBoss.CHARGE_WINDUP[p];
                        float flick = 0.6f + 0.4f * Mth.sin(age * (1.2f + 2f * k));
                        BeamFx.ribbon(vc, IDENTITY, rel(eye, cam), rel(end, cam), c0, 0.9f, 90, 220, 230, (int) (70 * flick * (0.4f + 0.6f * k)));
                        BeamFx.ribbon(vc, IDENTITY, rel(eye, cam), rel(end, cam), c0, 0.12f, 220, 255, 255, (int) (160 * flick * k));
                    }
                }
            }
            case ElderBoss.TAIL_WHIP -> {
                if (t < ElderBoss.WHIP_FROM[p]) {   // its reach
                    Vector3f c = rel(ElderBoss.centre(eg), cam);
                    float k = t / ElderBoss.WHIP_FROM[p];
                    BeamFx.band(vc, IDENTITY, c, (float) ElderBoss.WHIP_RADIUS[p], c.y - 1.3f, c.y + 1.3f, 120, 230, 240, (int) (60 + 110 * k));
                }
            }
            default -> {
            }
        }
        byte fx = ElderBoss.fx(eg);
        if ((fx & ElderBoss.FX_COLUMN) != 0) {   // the Drowning Mark's air column: swim into it
            Vector3f c = rel(ElderBoss.column(eg), cam);
            float shimmer = 0.8f + 0.2f * Mth.sin(age * 0.5f);
            float r = (float) ElderBoss.COLUMN_RADIUS, h = (float) ElderBoss.COLUMN_HEIGHT;
            BeamFx.band(vc, IDENTITY, c, r, c.y - 0.5f, c.y + h, 150, 235, 255, (int) (150 * shimmer));
            BeamFx.band(vc, IDENTITY, c, r * 0.55f, c.y - 0.5f, c.y + h, 230, 255, 255, (int) (110 * shimmer));
        }
        if ((fx & ElderBoss.FX_VORTEX) != 0) {   // the whirlpool's reach
            Vector3f c = rel(ElderBoss.centre(eg), cam);
            float r = (float) ElderBoss.VORTEX_RADIUS;
            BeamFx.band(vc, IDENTITY, c, r, c.y - 2.5f, c.y + 2.5f, 60, 140, 200, (int) (55 + 20 * Mth.sin(age * 0.3f)));
            BeamFx.band(vc, IDENTITY, c, r * 0.5f + 0.6f * Mth.sin(age * 0.4f), c.y - 1.5f, c.y + 1.5f, 90, 200, 230, 60);
        }
    }

    private static Vector3f rel(Vec3 w, Vec3 cam) {
        return new Vector3f((float) (w.x - cam.x), (float) (w.y - cam.y), (float) (w.z - cam.z));
    }

    /** The burning beam, `u` ticks after vanilla's laser finished charging: in vanilla's full-charge gold, gone white-hot. */
    private static void stare(VertexConsumer vc, ElderGuardian eg, Vec3 cam, Vector3f c0, Vec3 eye, float u, float age) {
        if (u < 0) {
            return;   // still charging: that's vanilla's laser
        }
        Vec3 dir = ElderBoss.aim(eg).subtract(eye);
        if (dir.lengthSqr() < 1.0E-4) {
            return;
        }
        ElderBoss.Beam beam = ElderBoss.beam(eg, eye, dir);
        Vec3 endW = beam.end();
        boolean blocked = beam.blocked(), burning = beam.hit() != null;
        Vector3f a = rel(eye, cam), b = rel(endW, cam);
        float env = Math.min(1f, u / 3f) * Mth.clamp((ElderBoss.STARE_BEAM + 2 - u) / 4f, 0f, 1f);
        float k = env * (0.85f + 0.15f * Mth.sin(age * 2.7f));
        BeamFx.ribbon(vc, IDENTITY, a, b, c0, 0.08f, 255, 255, 240, (int) (255 * k));
        BeamFx.ribbon(vc, IDENTITY, a, b, c0, 0.26f + 0.03f * Mth.sin(age * 1.9f), 255, 223, 90, (int) (210 * k));
        BeamFx.ribbon(vc, IDENTITY, a, b, c0, 0.7f, 255, 150, 60, (int) (70 * k));
        BeamFx.flare(vc, IDENTITY, a, c0, 0.6f, 255, 240, 200, (int) (230 * k));
        BeamFx.flare(vc, IDENTITY, b, c0, blocked ? 0.9f : burning ? 1.1f : 0.6f, 255, 230, 150, (int) (240 * k));
        BeamFx.ring(vc, IDENTITY, b, c0, 0.6f + 0.2f * Mth.sin(age * 1.4f), 0.12f, 255, 210, 110, (int) (170 * k));
        if ((blocked || burning) && eg.getRandom().nextInt(3) == 0) {
            eg.level().addParticle(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP, endW.x, endW.y, endW.z,
                    (eg.getRandom().nextFloat() - 0.5f) * 0.1, 0.05, (eg.getRandom().nextFloat() - 0.5f) * 0.1);
        }
    }
}
