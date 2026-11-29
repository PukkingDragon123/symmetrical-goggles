package dev.lowpix.winterworks.client.endmob;

import dev.lowpix.winterworks.endmob.MonolithBrute;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.util.FastColor;
import net.minecraft.util.Mth;

/**
 * The Monolith Brute (lowpix model `monolith_brute`, examples/src/monolith_brute.py: a giant golem built from the first
 * Monolith, density 2): `idle` always (or its lumbering `walk`), and over it the clip of what it is doing: `guard` (the
 * tower shield raised before it), `block` when a blow rings off the shield, `stagger` when an axe knocks it open,
 * `punch`, `bash`, `slam`, `grab`, `hold`, `throw`; `death` alone (it sinks to its knees and crashes down). Its gem eyes, seams, runes,
 * claw tips and crystal hearts glow; staggered, the glow gutters.
 */
public class MonolithBruteRenderer extends EndMobRenderer<MonolithBrute> {
    public MonolithBruteRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new Model(ctx.bakeLayer(EndMobClient.MONOLITH_BRUTE)), 1.6f);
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
            v = Math.max(0f, 1f - e.deathTime / 40f);
        } else if (e.act() == MonolithBrute.Act.STAGGER) {
            v = 0.45f + 0.35f * Mth.abs(Mth.sin(age * 0.9f));
        } else {
            v = 0.85f + 0.15f * Mth.sin(age * 0.12f);
        }
        int k = (int) (Mth.clamp(v, 0f, 1f) * 255);
        return FastColor.ARGB32.color(255, k, k, k);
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
            String c = clip(a);
            if (c != null) {
                play(e.actState, c, age, 1f);
            }
            if (a == MonolithBrute.Act.GUARD) {
                play(e.blockState, "block", age, 1f);
            }
            float yaw = Mth.clamp(headYaw, -25f, 25f) * Mth.DEG_TO_RAD;
            get("eye_0").ifPresent(p -> p.yRot += yaw * 0.4f);   // the top gem tracks you a little
        }
    }
}
