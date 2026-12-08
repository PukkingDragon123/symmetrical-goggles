package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.nether.WitheredCommander;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.SkeletonModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.HumanoidArm;

/**
 * The Withered Commander's model: vanilla's own wither skeleton, unchanged. It is baked from vanilla's
 * {@code ModelLayers.WITHER_SKELETON} and drawn with vanilla's texture, with the SkeletonModel bones and animation
 * (walk, swing, the arms-up pose, riding). Its moves are rotations of the arms and body only: the lunge (wind up, then
 * thrust the spear level), the spin (arms out; the renderer turns it round), the war cry (spear and fist raised) and
 * the death (the arms fall; vanilla tips it over). The spear is the held item (ItemInHandLayer);
 * {@link #translateToHand} tilts it about the fist so it stays level in a thrust or upright at rest.
 *
 * <p>What makes it the Commander is in {@link Overlay}, drawn over it by WitheredCommanderRenderer.SoulLayer.
 */
public class WitheredCommanderModel extends SkeletonModel<WitheredCommander> {
    /** The spear's extra pitch about the right fist (radians; + toward the arm's length). */
    private float spearTilt;

    public WitheredCommanderModel(ModelPart root) {
        super(root);
    }

    @Override
    public void setupAnim(WitheredCommander e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
        super.setupAnim(e, limbSwing, limbAmount, age, headYaw, headPitch);   // vanilla: walk, swing, arms up, riding, bob
        // the spear at rest: upright beside it on foot, a lance on its bull; level in the arms-up (aggressive) pose
        spearTilt = e.isAggressive() ? 1.45f : riding ? -0.55f : -1.3f;
        float lunge = seconds(e.lungeState, age), spin = seconds(e.spinState, age), cry = seconds(e.warCryState, age);
        if (lunge >= 0f) {
            lunge(lunge);
        } else if (spin >= 0f) {
            spin(spin);
        } else if (cry >= 0f) {
            warCry(cry);
        }
        if (e.deathTime > 0) {
            float d = Math.min(1f, e.deathTime / 12f);
            rightArm.xRot = Mth.lerp(d, rightArm.xRot, -0.25f);
            leftArm.xRot = Mth.lerp(d, leftArm.xRot, -0.15f);
            rightArm.zRot = Mth.lerp(d, rightArm.zRot, 0.3f);
            leftArm.zRot = Mth.lerp(d, leftArm.zRot, -0.3f);
            spearTilt = Mth.lerp(d, spearTilt, 0.4f);
        }
    }

    /** Wind up (the spear drawn back, the right shoulder turned away), thrust (level, the body turned in), recover. */
    private void lunge(float t) {
        float a = ease(phase(t, 0f, 0.3f)), b = ease(phase(t, 0.3f, 0.42f)), c = ease(phase(t, 0.55f, 0.8f));
        float wind = a * (1f - b), thrust = b * (1f - c);
        float twist = 0.45f * wind - 0.4f * thrust;
        rightArm.xRot = Mth.lerp(thrust, Mth.lerp(wind, rightArm.xRot, 0.55f), -1.45f);
        rightArm.yRot = Mth.lerp(thrust, Mth.lerp(wind, rightArm.yRot, 0.2f), -0.1f);
        rightArm.zRot = Mth.lerp(Math.max(wind, thrust), rightArm.zRot, 0f);
        leftArm.xRot = Mth.lerp(thrust, Mth.lerp(wind, leftArm.xRot, -0.85f), -0.35f);
        leftArm.zRot = Mth.lerp(Math.max(wind, thrust), leftArm.zRot, -0.1f);
        spearTilt = Mth.lerp(thrust, Mth.lerp(wind, spearTilt, -0.55f), 1.45f);
        turnBody(twist);
    }

    /** Arms out, the spear along the right arm; the renderer turns the whole Commander round (spinAngle). */
    private void spin(float t) {
        float u = ease(phase(t, 0f, 0.35f)) * (1f - ease(phase(t, 0.95f, 1.2f)));
        rightArm.xRot = Mth.lerp(u, rightArm.xRot, -0.15f);
        rightArm.yRot = Mth.lerp(u, rightArm.yRot, 0f);
        rightArm.zRot = Mth.lerp(u, rightArm.zRot, 1.35f);
        leftArm.xRot = Mth.lerp(u, leftArm.xRot, -0.1f);
        leftArm.zRot = Mth.lerp(u, leftArm.zRot, -1.2f);
        spearTilt = Mth.lerp(u, spearTilt, 1.2f);
    }

    /** Spear and fist raised high, a shudder at the cry itself. */
    private void warCry(float t) {
        float w = ease(phase(t, 0f, 0.45f)) * (1f - ease(phase(t, 1.15f, 1.5f)));
        float shake = t > 0.55f && t < 1.1f ? 0.05f * Mth.sin(t * 60f) : 0f;
        rightArm.xRot = Mth.lerp(w, rightArm.xRot, -2.9f) + shake;
        rightArm.yRot = Mth.lerp(w, rightArm.yRot, 0f);
        rightArm.zRot = Mth.lerp(w, rightArm.zRot, 0.15f);
        leftArm.xRot = Mth.lerp(w, leftArm.xRot, -2.6f) - shake;
        leftArm.yRot = Mth.lerp(w, leftArm.yRot, 0f);
        leftArm.zRot = Mth.lerp(w, leftArm.zRot, -0.35f);
        spearTilt = Mth.lerp(w, spearTilt, 1.33f);
    }

    /** Turns the torso about its spine, carrying the shoulders with it (as vanilla's attack swing does). */
    private void turnBody(float yaw) {
        body.yRot = yaw;
        rightArm.z = Mth.sin(yaw) * 5f;
        rightArm.x = -Mth.cos(yaw) * 5f;
        leftArm.z = -Mth.sin(yaw) * 5f;
        leftArm.x = Mth.cos(yaw) * 5f;
        rightArm.yRot += yaw;
        leftArm.yRot += yaw;
    }

    /** How far round the spin has turned it (radians), for the renderer. */
    static float spinAngle(WitheredCommander e, float age) {
        float t = seconds(e.spinState, age);
        return t < 0f ? 0f : Mth.TWO_PI * ease(phase(t, 0.35f, 0.95f));
    }

    @Override
    public void translateToHand(HumanoidArm arm, PoseStack pose) {
        super.translateToHand(arm, pose);
        if (arm == HumanoidArm.RIGHT && spearTilt != 0f) {   // pitch the spear about the fist
            pose.translate(0f, 0.625f, 0f);
            pose.mulPose(Axis.XP.rotation(spearTilt));
            pose.translate(0f, -0.625f, 0f);
        }
    }

    /** Seconds since a one-shot move started, or -1 when it isn't playing. */
    private static float seconds(AnimationState s, float age) {
        if (!s.isStarted()) {
            return -1f;
        }
        s.updateTime(age, 1f);
        return s.getAccumulatedTime() / 1000f;
    }

    private static float phase(float t, float from, float to) {
        return Mth.clamp((t - from) / (to - from), 0f, 1f);
    }

    private static float ease(float x) {
        return x * x * (3f - 2f * x);
    }

    /**
     * The Commander's own additions, drawn over the vanilla wither skeleton like an armour layer: the same bones
     * (head, body, arms; they copy the skeleton's pose each frame), no bones of their own. On the head a thin gold
     * circlet and the faint soul-flame wisp over the skull (two crossed planes, glow only); in the body the soul in the
     * ribcage (seen between the ribs), the cracks it shines through and a broken rib; on the forearms tattered
     * soul-wrap with a loose end. Texture textures/entity/withered_commander_overlay.png (+ _glow), 64 x 64, drawn by
     * tools/withered_commander.py, which also writes the Blockbench file.
     */
    public static class Overlay extends HumanoidModel<WitheredCommander> {
        public Overlay(ModelPart root) {
            super(root);
        }

        public static LayerDefinition createLayer() {
            MeshDefinition mesh = new MeshDefinition();
            PartDefinition root = mesh.getRoot();
            root.addOrReplaceChild("head", CubeListBuilder.create()
                    .texOffs(0, 0).addBox(-4f, -8f, -4f, 8, 8, 8, new CubeDeformation(0.6f))   // the circlet
                    .texOffs(32, 0).addBox(-3f, -16f, 0f, 6, 8, 0)                             // the wisp
                    .texOffs(44, 0).addBox(0f, -16f, -3f, 0, 8, 6), PartPose.ZERO);
            root.addOrReplaceChild("hat", CubeListBuilder.create(), PartPose.ZERO);
            root.addOrReplaceChild("body", CubeListBuilder.create()
                    .texOffs(0, 16).addBox(-2.5f, 1f, -1.5f, 5, 7, 3)                          // the soul
                    .texOffs(16, 16).addBox(-4f, 0f, -2f, 8, 12, 4, new CubeDeformation(0.05f)) // the cracks it shines through
                    .texOffs(40, 16).addBox(-6f, 4f, -1f, 2, 1, 1), PartPose.ZERO);            // the broken rib
            root.addOrReplaceChild("right_arm", CubeListBuilder.create()
                    .texOffs(0, 32).addBox(-1f, 5f, -1f, 2, 4, 2, new CubeDeformation(0.25f))
                    .texOffs(8, 32).addBox(-1.3f, 7f, -0.5f, 0, 5, 1), PartPose.offset(-5f, 2f, 0f));
            root.addOrReplaceChild("left_arm", CubeListBuilder.create().mirror()
                    .texOffs(0, 32).addBox(-1f, 5f, -1f, 2, 4, 2, new CubeDeformation(0.25f))
                    .texOffs(8, 32).addBox(1.3f, 7f, -0.5f, 0, 5, 1), PartPose.offset(5f, 2f, 0f));
            root.addOrReplaceChild("right_leg", CubeListBuilder.create(), PartPose.offset(-2f, 12f, 0f));
            root.addOrReplaceChild("left_leg", CubeListBuilder.create(), PartPose.offset(2f, 12f, 0f));
            return LayerDefinition.create(mesh, 64, 64);
        }
    }
}
