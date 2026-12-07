package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.nether.WitheredCommander;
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
 * The Withered Commander's model, built the way Mojang built the Piglin Brute on the piglin: the vanilla skeleton
 * (HumanoidModel#createMesh with the skeleton's 2 x 12 x 2 limbs, so it walks, swings, raises its arms when aggressive
 * and sits a mount like any skeleton) plus nine cubes of its own: a gold-trimmed netherite cuirass over the ribcage,
 * pauldrons and vambraces, a garnet on its circlet (the gold circlet itself is painted on the hat layer), and a torn
 * crimson cape and tabard. Texture 64 x 64 (tools/withered_commander.py, which also writes the Blockbench file).
 *
 * <p>Its moves (the old lowpix clips) are poses over the vanilla ones: the lunge (wind up, thrust the spear level),
 * the spin (arms out; the renderer turns it round), the war cry (spear and fist raised, head back) and the death
 * (it slumps; vanilla tips it over). The spear is the held item (ItemInHandLayer); {@link #translateToHand} tilts it
 * about the fist so it stays level in a thrust or upright at rest.
 */
public class WitheredCommanderModel extends SkeletonModel<WitheredCommander> {
    private final ModelPart cape, tabard;
    /** The spear's extra pitch about the right fist (radians; + toward the arm's length). */
    private float spearTilt;

    public WitheredCommanderModel(ModelPart root) {
        super(root);
        cape = body.getChild("cape");
        tabard = body.getChild("tabard");
    }

    public static LayerDefinition createBodyLayer() {
        MeshDefinition mesh = net.minecraft.client.model.HumanoidModel.createMesh(CubeDeformation.NONE, 0f);
        PartDefinition root = mesh.getRoot();
        createDefaultSkeletonMesh(root);
        PartDefinition head = root.getChild("head");
        PartDefinition body = root.getChild("body");
        PartDefinition rightArm = root.getChild("right_arm");
        PartDefinition leftArm = root.getChild("left_arm");
        head.addOrReplaceChild("crest", CubeListBuilder.create().texOffs(52, 32).addBox(-1f, -7f, -5f, 2, 2, 1), PartPose.ZERO);
        body.addOrReplaceChild("cuirass", CubeListBuilder.create().texOffs(0, 32).addBox(-4f, 0f, -2f, 8, 9, 4, new CubeDeformation(0.45f)),
                PartPose.ZERO);
        body.addOrReplaceChild("tabard", CubeListBuilder.create().texOffs(20, 45).addBox(-2.5f, 0f, -1f, 5, 9, 1),
                PartPose.offset(0f, 8.5f, -2.5f));
        body.addOrReplaceChild("cape", CubeListBuilder.create().texOffs(0, 45).addBox(-4.5f, 0f, 0f, 9, 17, 1),
                PartPose.offsetAndRotation(0f, 0f, 2.45f, 0.08f, 0f, 0f));
        rightArm.addOrReplaceChild("right_pauldron", CubeListBuilder.create().texOffs(24, 32).addBox(-3f, -3f, -2.5f, 5, 4, 5), PartPose.ZERO);
        leftArm.addOrReplaceChild("left_pauldron", CubeListBuilder.create().texOffs(24, 32).mirror().addBox(-2f, -3f, -2.5f, 5, 4, 5),
                PartPose.ZERO);
        rightArm.addOrReplaceChild("right_vambrace", CubeListBuilder.create().texOffs(44, 32)
                .addBox(-1f, 4f, -1f, 2, 5, 2, new CubeDeformation(0.3f)), PartPose.ZERO);
        leftArm.addOrReplaceChild("left_vambrace", CubeListBuilder.create().texOffs(44, 32).mirror()
                .addBox(-1f, 4f, -1f, 2, 5, 2, new CubeDeformation(0.3f)), PartPose.ZERO);
        return LayerDefinition.create(mesh, 64, 64);
    }

    @Override
    public void setupAnim(WitheredCommander e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
        super.setupAnim(e, limbSwing, limbAmount, age, headYaw, headPitch);   // walk, swing, arms up, riding, bob
        boolean riding = this.riding;
        // the spear at rest: upright beside it on foot, a lance on its bull; level in the arms-up (aggressive) pose
        spearTilt = e.isAggressive() ? 1.45f : riding ? -0.55f : -1.3f;
        cape.xRot = riding ? 1.0f : 0.08f + limbAmount * 0.55f + 0.03f * Mth.sin(age * 0.07f);
        tabard.xRot = riding ? -1.15f : Math.min(0f, Math.min(rightLeg.xRot, leftLeg.xRot));

        float lunge = seconds(e.lungeState, age), spin = seconds(e.spinState, age), cry = seconds(e.warCryState, age);
        if (lunge >= 0f) {
            lunge(lunge, riding);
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
            head.xRot = Mth.lerp(d, head.xRot, 0.6f);
            spearTilt = Mth.lerp(d, spearTilt, 0.4f);
        }
        hat.copyFrom(head);
    }

    /** Wind up (the spear drawn back, the right shoulder turned away), thrust (level, the body turned in), recover. */
    private void lunge(float t, boolean riding) {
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
        if (!riding) {
            rightLeg.xRot = Mth.lerp(thrust, rightLeg.xRot, 0.5f);
            leftLeg.xRot = Mth.lerp(thrust, leftLeg.xRot, -0.55f);
            tabard.xRot = Math.min(tabard.xRot, leftLeg.xRot);
        }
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
        cape.xRot = Mth.lerp(u, cape.xRot, 1.1f);
    }

    /** Spear and fist raised high, head thrown back, a shudder at the cry itself. */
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
        head.xRot = Mth.lerp(w, head.xRot, -0.45f) + shake;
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
}
