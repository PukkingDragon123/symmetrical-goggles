package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.end.MeteorGlow;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import java.util.Optional;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * The Monolith Wand (docs/END_UPDATE.md section 17): the lowpix model {@code monolith_wand} (examples/src/monolith_wand.py:
 * a staff of obsidian and meteorite wound by two carved serpents, a Medusa crown of six serpents round a caged, turning
 * End crystal holding the Monolith's eye) in 3D in the hands, on the ground, in item frames and in slots (turned
 * three-quarters there: client.weapons.WeaponIcons#gui). The grip is the model's origin and the crown points up (-Y), laid along the vanilla
 * sprite diagonal like a sword (grip at item (3, 3, 8) px); the item model's display transforms are item/handheld's.
 *
 * <p>Posed every frame from what its holder is doing (WandFx keeps the timings):
 * <ul>
 * <li>always: {@code idle} (the serpents sway), the crystal turning (racing as the charge builds), and the eye, a
 * glowing crystal orb, turning to look at whatever its holder aims at (eased, within 70 degrees);
 * <li>charging: {@code charge} by the charge (the serpents rear back, jaws wide, hissing in a shiver), the crystal and
 * eye swelling and blazing (extra glow passes and a halo), and in first person the staff raised toward the middle of
 * the view and tilted at the target, trembling when full;
 * <li>the release: {@code release} (the serpents thrust skyward), and in first person a thrust up and a recoil;
 * <li>a petrifying shot: {@code strike} (the serpents lunge and snap), the eye flaring, and a kick in first person.
 * </ul>
 * Each frame it tells WandFx where the crystal is in the world, so the energy streams and motes meet it in the hand.
 */
public class MonolithWandRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    private static final float SCALE = 0.55f;
    /** A Depleted End item is drawn in this dull grey tint (End Power, docs/END_UPDATE.md section 19). */
    public static final int DULL = 0xFF6A6470;
    /** Ticks of the petrify kick, of the release animation. */
    private static final float KICK = 10f, RELEASE = 18f;
    private static final float EYE_LIMIT = 70f * Mth.DEG_TO_RAD;
    @Nullable private GearModel model;

    private GearModel model() {
        if (model == null) {
            model = new GearModel(GearLayers.MONOLITH_WAND, "monolith_wand", GearModel.vanilla("textures/block/crying_obsidian.png"));
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 3D wand in slots too, turned three-quarters
            if (!WeaponIcons.gui("monolith_wand", WeaponIcons.BLADE, 1.0f, pose, buffers,
                    (p, b) -> render(stack, ItemDisplayContext.NONE, p, b, light, overlay))) {
                WeaponIcons.draw(WeaponIcons.MONOLITH_WAND, stack, mode, pose, buffers, light, overlay);
            }
            return;
        }
        GearModel m = model();
        Minecraft mc = Minecraft.getInstance();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float now = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        boolean inHand = mode.firstPerson() || mode == ItemDisplayContext.THIRD_PERSON_LEFT_HAND || mode == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
        LivingEntity holder = inHand ? WandFx.holder : null;
        if (holder != null && !(holder.getMainHandItem().getItem() instanceof MonolithWandItem)
                && !(holder.getOffhandItem().getItem() instanceof MonolithWandItem)) {
            holder = null;
        }
        float charge = holder == null ? 0f : MonolithWandItem.charge(holder, partial);
        float sinceStrike = holder == null ? 1e6f : WandFx.sinceStrike(holder, partial);
        float sinceRelease = holder == null ? 1e6f : WandFx.sinceRelease(holder, partial);
        float sinceFizzle = holder == null ? 1e6f : WandFx.sinceFizzle(holder, partial);
        float ease = charge * charge * (3 - 2 * charge);
        float strike = sinceStrike < KICK ? (1f - sinceStrike / KICK) : 0f;
        float blast = strike * strike;

        // ---- the pose of the model
        m.model.reset();
        m.loop("idle", now / 20f);
        if (charge > 0f) {
            m.at("charge", ease);
        }
        if (sinceStrike < 12f) {
            m.at("strike", sinceStrike / 12f);
        }
        if (sinceRelease < RELEASE) {
            m.at("release", sinceRelease / RELEASE);
        }
        if (charge > 0.2f) {   // the hiss: the jaws shiver
            for (int k = 0; k < 6; k++) {
                int kk = k;
                m.model.get("snake_" + k + "_jaw").ifPresent(p -> p.xRot += Mth.sin(now * 2.3f + kk * 1.7f) * 0.07f * charge);
            }
        }
        float spin = holder == null ? now * 0.035f : WandFx.spin(holder, partial);
        Optional<ModelPart> crystal = m.model.get("crystal");
        crystal.ifPresent(p -> {
            p.yRot += spin;
            float s = 1f + 0.14f * ease + (charge >= 1f ? 0.04f * Mth.sin(now * 0.9f) : 0f) + 0.18f * blast
                    - (sinceFizzle < 10f ? 0.12f * (1f - sinceFizzle / 10f) : 0f);
            p.xScale *= s;
            p.yScale *= s;
            p.zScale *= s;
        });
        m.model.get("crystal_spin").ifPresent(p -> p.yRot -= spin * 0.7f);
        Optional<ModelPart> eye = m.model.get("eye");
        eye.ifPresent(p -> {
            float s = 1f + 0.18f * ease + 0.3f * blast;
            p.xScale *= s;
            p.yScale *= s;
            p.zScale *= s;
        });

        // ---- the hand: first-person charge, release and kick
        pose.pushPose();
        pose.translate(3f / 16f, 3f / 16f, 8f / 16f);
        float diag = -45f;
        if (mode.firstPerson()) {
            float tremble = charge >= 1f ? 1f : charge * 0.4f;
            pose.translate(-0.16f * ease + Mth.sin(now * 3.1f) * 0.006f * tremble, 0.10f * ease + Mth.sin(now * 3.7f + 1f) * 0.006f * tremble,
                    -0.04f * ease);
            pose.mulPose(Axis.XP.rotationDegrees(-12f * ease));
            diag += 28f * ease;
            if (sinceRelease < RELEASE) {   // the summons: thrust up, then a recoil that settles
                float u = sinceRelease / RELEASE;
                float thrust = Mth.sin(Math.min(1f, u * 3f) * Mth.PI * 0.5f) * (1f - u) * (1f - u);
                float recoil = u > 0.25f ? Mth.sin((u - 0.25f) / 0.75f * Mth.PI) * 0.35f * (1f - u) : 0f;
                pose.translate(-0.05f * thrust, 0.16f * thrust - 0.05f * recoil, -0.08f * thrust + 0.06f * recoil);
                pose.mulPose(Axis.XP.rotationDegrees(-16f * thrust + 10f * recoil));
                diag += 22f * thrust;
            }
            if (blast > 0f) {   // the petrify kick: up and back, then settle
                float jolt = Mth.sin(strike * Mth.PI * 0.5f);
                pose.translate(0f, -0.06f * jolt, 0.05f * jolt);
                pose.mulPose(Axis.XP.rotationDegrees(-14f * jolt));
                diag += 22f * strike;
            }
        }
        pose.mulPose(Axis.ZP.rotationDegrees(diag));
        float s = mode.firstPerson() ? SCALE * 0.86f : SCALE;   // a touch smaller in first person: the crown stays in view
        pose.scale(s, -s, -s);

        // ---- the eye looks where its holder aims; tell WandFx where the crystal is
        Camera camera = mc.gameRenderer.getMainCamera();
        boolean world = inHand || mode == ItemDisplayContext.GROUND || mode == ItemDisplayContext.FIXED;
        Vector3f centre = null;
        if (eye.isPresent() && world) {
            Matrix4f head = headMatrix(m, pose);
            ModelPart e = eye.get();
            centre = head.transformPosition(new Vector3f(e.x / 16f, e.y / 16f, e.z / 16f));
            if (holder != null) {
                Vector3f seen = mode.firstPerson() ? handToWorldView(camera, centre) : centre;
                WandFx.recordCrystal(holder, camera.getPosition().add(seen.x, seen.y, seen.z));
                aimEye(holder, e, head, centre, camera.getPosition(), partial);
            }
        }

        // ---- draw: the model, extra glow on the crystal and eye as it charges, and a halo
        boolean dead = dev.lowpix.winterworks.endgear.EndPower.depleted(stack);   // Depleted: dull, its glow gone
        m.drawModelSpace(pose, buffers, light, overlay, stack.hasFoil(), dead ? DULL : 0xFFFFFFFF);
        int passes = (int) Math.ceil(2.5f * ease + 2f * blast);
        if (passes > 0 && m.glow != null && !dead) {
            m.model.mask(n -> n.startsWith("crystal") || n.startsWith("eye") || n.equals("finial"));
            for (int i = 0; i < passes; i++) {
                m.model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.glow)), 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFFFFFFFF);
            }
            m.model.unmask();
        }
        pose.popPose();
        if (centre != null && holder != null && (charge > 0f || blast > 0f || sinceRelease < RELEASE)) {
            halo(buffers, camera, new Vec3(centre.x, centre.y, centre.z), charge, blast, sinceRelease, now);
        }
    }

    /**
     * The first-person hand is drawn with a fixed 70 degree field of view, the world with the player's own: the point
     * (camera-relative) where the world must put something so it appears just where `p` appears in the hand.
     */
    private static Vector3f handToWorldView(Camera camera, Vector3f p) {
        Quaternionf rot = camera.rotation();
        Vector3f view = new Quaternionf(rot).conjugate().transform(new Vector3f(p));
        float world = Minecraft.getInstance().options.fov().get();
        float k = (float) (Math.tan(Math.toRadians(world) / 2) / Math.tan(Math.toRadians(70.0) / 2));
        view.x *= k;
        view.y *= k;
        return rot.transform(view);
    }

    /** The pose at the eye's parent (the crown), from the current pose through the model's root, rod and head. */
    private static Matrix4f headMatrix(GearModel m, PoseStack pose) {
        pose.pushPose();
        m.model.root().translateAndRotate(pose);
        m.model.get("rod").ifPresent(p -> p.translateAndRotate(pose));
        m.model.get("head").ifPresent(p -> p.translateAndRotate(pose));
        Matrix4f out = new Matrix4f(pose.last().pose());
        pose.popPose();
        return out;
    }

    /** Turns the eye (its front is model -Z) toward what `holder` aims at, eased per holder, within EYE_LIMIT. */
    private static void aimEye(LivingEntity holder, ModelPart eye, Matrix4f head, Vector3f centre, Vec3 cam, float partial) {
        Vec3 target = WandFx.lookTarget(holder, partial);
        Vector3f d = new Vector3f((float) (target.x - cam.x) - centre.x, (float) (target.y - cam.y) - centre.y,
                (float) (target.z - cam.z) - centre.z);
        Matrix3f inv = new Matrix3f(head).invert();
        inv.transform(d);
        if (d.lengthSquared() < 1e-8f) {
            return;
        }
        d.normalize();
        float pitch = (float) Math.asin(Mth.clamp(d.y, -1f, 1f));
        float yaw = (float) Mth.atan2(-d.x, -d.z);
        pitch = Mth.clamp(pitch, -EYE_LIMIT, EYE_LIMIT);
        yaw = Mth.clamp(yaw, -EYE_LIMIT, EYE_LIMIT);
        WandFx.State s = WandFx.state(holder);
        if (!s.eyeInit) {
            s.eyeYaw = yaw;
            s.eyePitch = pitch;
            s.eyeInit = true;
        }
        s.eyeYaw += (yaw - s.eyeYaw) * 0.35f;
        s.eyePitch += (pitch - s.eyePitch) * 0.35f;
        eye.yRot = s.eyeYaw;
        eye.xRot = s.eyePitch;
    }

    /** A soft violet halo round the crystal (camera-relative world space), swelling with the charge and flaring at a shot. */
    private static void halo(MultiBufferSource buffers, Camera camera, Vec3 c, float charge, float blast, float sinceRelease, float now) {
        VertexConsumer vc = buffers.getBuffer(MeteorGlow.ADDITIVE);
        Matrix4f id = new Matrix4f();
        Vec3 right = new Vec3(camera.getLeftVector()).scale(-1), up = new Vec3(camera.getUpVector());
        float full = charge >= 1f ? 0.15f * (0.5f + 0.5f * Mth.sin(now * 0.8f)) : 0f;
        float rel = sinceRelease < RELEASE ? 1f - sinceRelease / RELEASE : 0f;
        float r = 0.18f + 0.3f * charge + 0.25f * blast + 0.5f * rel;
        float a = Math.min(1f, 0.25f + 0.45f * charge + full + 0.6f * blast + 0.7f * rel);
        MeteorGlow.glow(vc, id, c, right, up, r * 2.2f, 0.12f, WandFx.VIOLET, a * 0.35f, WandFx.DEEP);
        MeteorGlow.glow(vc, id, c, right, up, r, 0.35f, WandFx.LILAC, a * 0.6f, WandFx.VIOLET);
        MeteorGlow.glow(vc, id, c, right, up, r * 0.35f, 0.5f, WandFx.PALE, a * 0.8f, WandFx.LILAC);
    }
}
