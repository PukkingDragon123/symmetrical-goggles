package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.endgear.EndGlider;
import dev.lowpix.winterworks.registry.EndItems;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

/**
 * The End Glider, the asteroid glider: the lowpix model {@code end_glider} (bones frame, handle, wing_l/r, jet_l/r,
 * jet_flame_l/r, fragments frag_*, hfrag_*; clips
 * flap and boost), in 3D everywhere, the GUI included, drawn as its charge and heat say ({@link #drawGlider}: drifting
 * fragments, fading and flickering membranes, the red-hot overlay).
 * <ul>
 * <li>Gliding or flying with it (endgear.EndGlider): held overhead in both hands, the arms raised (poseArms), the
 * wings beating ({@code flap}), {@code boost} while boosting on an Elytra. Hang-gliding the player is upright and the
 * glider sits above their head; flying on an Elytra the body lies along the flight and the glider stays level above
 * the outstretched arms. In first person it hangs above the view.
 * <li>Otherwise: carried by its handle in one hand, in a three-quarter view in slots, upright on the ground and in
 * item frames.
 * </ul>
 * The item model's display transforms are identity: everything is placed here.
 */
public class EndGliderRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** Wingspan in blocks: overhead in flight, carried in a hand, in first person. */
    private static final float SPAN_OVERHEAD = 2.6f, SPAN_CARRIED = 1.3f, SPAN_FIRST_PERSON = 1.15f;
    @Nullable private static GearModel model;

    static GearModel model() {
        if (model == null) {
            model = new GearModel(GearLayers.END_GLIDER, "end_glider", GearModel.vanilla("textures/block/purpur_block.png"));
            model.translucent = true;   // the luminous membranes are see-through
            dev.lowpix.winterworks.Winterworks.LOG.info("end glider model: {}", model);
        }
        return model;
    }

    private static float now() {
        Minecraft mc = Minecraft.getInstance();
        return (mc.level == null ? 0 : mc.level.getGameTime()) + mc.getTimer().getGameTimeDeltaPartialTick(false);
    }

    /** The handle (what the hands hold), lowpix space. */
    private static Vector3f grip(GearModel m) {
        Vector3f h = m.centerOf(n -> n.startsWith("handle") || n.equals("bar") || n.startsWith("grip_"));
        return h != null ? h : new Vector3f(m.center().x, m.min.y, m.center().z);
    }

    private static float span(GearModel m) {
        Vector3f s = m.size();
        return Math.max(1e-3f, s.x);   // wingtip to wingtip
    }

    /** Flap (or boost) for a glider in use; still otherwise. */
    private static void animate(GearModel m, boolean flying, boolean boosting, float t) {
        m.model.reset();
        if (flying) {
            m.loop(boosting ? "boost" : "flap", t / 20f);
        }
    }

    // ------------------------------------------------------------------------------------------------ charge and heat

    private static final ResourceLocation HEAT = Winterworks.id("textures/entity/end_glider_heat.png");
    @Nullable private static Boolean hasHeat;

    private static boolean membrane(String part) {
        return part.startsWith("fore_") || part.startsWith("hind_") && part.endsWith("_m");
    }

    /** 0..1 flicker of failing wings below {@link EndGlider#LOW} charge (1 = steady). */
    static float flicker(float charge, float t, int seed) {
        if (charge >= EndGlider.LOW) {
            return 1f;
        }
        float k = 1f - charge / EndGlider.LOW;                                   // 0 at 15%, 1 when flat
        int tick = (int) (t * 0.5f) + seed * 31;
        boolean drop = Math.floorMod(tick * 1103515245 + 12345 >> 7, 7) < Math.round(1 + 3 * k);
        return drop ? 0.25f + 0.25f * (1 - k) : 0.85f + 0.15f * Mth.sin(t * 1.7f + seed);
    }

    /**
     * Draws the glider (pose in lowpix space, already animated) as its charge and heat say (docs/ROUND_2.md 3.3): the
     * fragments drift apart as the charge runs down, the membranes turn dim and see-through (and flicker below 15%), the
     * violet glow fades with them, and the red-hot overlay rises with the heat.
     */
    static void drawGlider(GearModel m, PoseStack pose, MultiBufferSource buffers, int light, int overlay, ItemStack stack, float t,
                           int seed) {
        if (m.standIn) {
            m.draw(pose, buffers, light, overlay, stack.hasFoil(), 0xFFB08CD8);
            return;
        }
        float charge = stack.is(EndItems.END_GLIDER) ? EndGlider.chargeFraction(stack) : 1f;
        float heat = stack.is(EndItems.END_GLIDER) ? EndGlider.heat(stack) : 0f;
        float flick = flicker(charge, t, seed);
        drift(m, 1f - charge, t);
        float alpha = Mth.clamp((0.18f + 0.82f * charge) * flick, 0.08f, 1f);
        float glow = Mth.clamp((0.15f + 0.85f * charge) * flick, 0f, 1f);
        pose.pushPose();
        pose.translate(0f, 1.5f, 0f);   // lowpix space -> Minecraft model space (Y down, ground at 24 px)
        pose.scale(1f, -1f, -1f);
        GearModel.Model model = m.model;
        RenderType solid = RenderType.entityCutoutNoCull(m.texture);
        model.mask(n -> !membrane(n));
        model.renderToBuffer(pose, stack.hasFoil() ? ItemRenderer.getFoilBufferDirect(buffers, solid, false, true) : buffers.getBuffer(solid),
                light, overlay, 0xFFFFFFFF);
        model.mask(EndGliderRenderer::membrane);
        model.renderToBuffer(pose, buffers.getBuffer(RenderType.entityTranslucent(m.texture)), light, overlay,
                ((int) (alpha * 255f) << 24) | 0xFFFFFF);
        model.unmask();
        if (m.glow != null && glow > 0.01f) {
            int g = (int) (glow * 255f);
            model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.glow)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFF000000 | g << 16 | g << 8 | g);
        }
        if (heat > 0.02f && heatTexture()) {
            float h = (float) Math.pow(heat, 1.4) * (0.9f + 0.1f * Mth.sin(t * 0.6f + seed));
            if (EndGlider.overheated(stack)) {
                h = Math.max(h, 0.5f + 0.2f * Mth.sin(t * 0.9f));   // still smouldering while it cools
            }
            int r = (int) (Mth.clamp(h, 0f, 1f) * 255f), gg = (int) (Mth.clamp(h, 0f, 1f) * 200f), b = (int) (Mth.clamp(h, 0f, 1f) * 160f);
            model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(HEAT)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFF000000 | r << 16 | gg << 8 | b);
        }
        pose.popPose();
    }

    private static boolean heatTexture() {
        if (hasHeat == null) {
            hasHeat = Minecraft.getInstance().getResourceManager().getResource(HEAT).isPresent();
        }
        return hasHeat;
    }

    /**
     * Moves every wing fragment (frag_*, hfrag_*: pivots at their centres) away from its wing joint by `loose` (0 bound
     * tight .. 1 flat): out along the wing, a little up or down, slowly turning, as the energy holding them gives out.
     */
    private static void drift(GearModel m, float loose, float t) {
        if (loose <= 0.01f) {
            return;
        }
        float k = (float) Math.pow(loose, 1.3);
        for (int side = 0; side < 2; side++) {
            for (int i = 0; i < 11; i++) {
                String name = (i < 8 ? "frag_" : "hfrag_") + (side == 0 ? "l_" : "r_") + (i < 8 ? i : i - 8);
                int idx = i;
                m.model.get(name).ifPresent(p -> {
                    float hx = p.x, hz = p.z;
                    float len = Math.max(0.5f, Mth.sqrt(hx * hx + hz * hz));
                    float reach = k * (1.6f + 0.9f * (idx % 3)) * (1f + 0.12f * Mth.sin(t * 0.05f + idx * 1.7f));
                    p.x += hx / len * reach;
                    p.z += hz / len * reach * 0.6f;
                    p.y += k * ((idx & 1) == 0 ? -1.2f : 1.0f) * (1f + 0.3f * Mth.sin(t * 0.07f + idx));
                    p.xRot += k * 0.5f * Mth.sin(t * 0.03f + idx * 2.1f);
                    p.zRot += k * 0.4f * Mth.cos(t * 0.025f + idx * 1.3f);
                });
            }
        }
    }

    // ------------------------------------------------------------------------------------------------ item renderer

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        GearModel m = model();
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        float t = now();
        Vector3f c = m.center(), grip = grip(m), size = m.size();
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);   // undo the item renderer's corner offset: the origin is the item's centre
        switch (mode) {
            case GUI -> {   // three-quarter view, filling the slot
                float s = 1.04f / Math.max(size.x, Math.max(size.y, size.z) * 1.15f);   // the wingtips may touch the slot's edge
                pose.mulPose(Axis.XP.rotationDegrees(38f));
                pose.mulPose(Axis.YP.rotationDegrees(22f));
                pose.scale(s, s, s);
                pose.translate(-c.x, -c.y, -c.z);
                animate(m, false, false, t);
            }
            case GROUND, FIXED -> {
                float s = (mode == ItemDisplayContext.GROUND ? 0.55f : 0.9f) / Math.max(size.x, size.y);
                if (mode == ItemDisplayContext.FIXED) {
                    pose.mulPose(Axis.YP.rotationDegrees(180f));
                }
                pose.scale(s, s, s);
                pose.translate(-c.x, -c.y, -c.z);
                animate(m, false, false, t);
            }
            case FIRST_PERSON_RIGHT_HAND, FIRST_PERSON_LEFT_HAND -> {
                // back to view space: undo the arm offset ItemInHandRenderer applied (side * 0.56, -0.52, -0.72)
                float side = mode == ItemDisplayContext.FIRST_PERSON_RIGHT_HAND ? 1f : -1f;
                pose.translate(-side * 0.56f, 0.52f, 0.72f);
                boolean flying = player != null && EndGlider.inUse(player) && heldHere(player, stack);
                boolean boosting = flying && EndGlider.boosting(player);
                if (flying) {   // overhead, seen from below and behind: wings out, front away from the camera
                    float s = SPAN_FIRST_PERSON / span(m);
                    float bob = Mth.sin(t * 0.25f) * 0.015f;
                    pose.translate(0f, 0.28f + bob, -1.35f);
                    pose.mulPose(Axis.YP.rotationDegrees(180f));
                    pose.mulPose(Axis.XP.rotationDegrees(-12f));
                    pose.scale(s, s, s);
                    pose.translate(-grip.x, -grip.y, -grip.z);
                } else {        // carried low at the side by its handle
                    float s = SPAN_CARRIED * 0.62f / span(m);
                    pose.translate(side * 0.5f, -0.52f, -0.95f);
                    pose.mulPose(Axis.YP.rotationDegrees(180f + side * 25f));
                    pose.mulPose(Axis.XP.rotationDegrees(-8f));
                    pose.scale(s, s, s);
                    pose.translate(-grip.x, -grip.y, -grip.z);
                }
                animate(m, flying, boosting, t);
            }
            case THIRD_PERSON_RIGHT_HAND, THIRD_PERSON_LEFT_HAND -> {
                // back to the arm's frame (ItemInHandLayer: translateToHand, rotX -90, rotY 180, offset), then to the hand
                boolean left = mode == ItemDisplayContext.THIRD_PERSON_LEFT_HAND;
                pose.translate(left ? 1f / 16f : -1f / 16f, -0.125f, 0.625f);
                pose.mulPose(Axis.YP.rotationDegrees(-180f));
                pose.mulPose(Axis.XP.rotationDegrees(90f));
                pose.translate(left ? 1f / 16f : -1f / 16f, 10f / 16f, -1f / 16f);
                // lowpix up -> up the arm (-Y); turned edge-on to the body, so the wings sweep fore and aft beside it
                // instead of through it
                float s = SPAN_CARRIED / span(m);
                pose.mulPose(Axis.YP.rotationDegrees(left ? -90f : 90f));
                pose.mulPose(Axis.XP.rotationDegrees(180f));
                pose.scale(s, s, s);
                pose.translate(-grip.x, -grip.y, -grip.z);
                animate(m, false, false, t);
            }
            default -> {
                float s = 1f / Math.max(size.x, size.y);
                pose.scale(s, s, s);
                pose.translate(-c.x, -c.y, -c.z);
                animate(m, false, false, t);
            }
        }
        drawGlider(m, pose, buffers, light, overlay, stack, t, 0);
        pose.popPose();
    }

    private static boolean heldHere(Player p, ItemStack stack) {
        InteractionHand hand = EndGlider.hand(p);
        return hand != null && p.getItemInHand(hand) == stack;
    }

    // ------------------------------------------------------------------------------------------------ overhead, gliding or flying

    /** Gliding or flying with the glider: both arms raised overhead, a little apart. */
    public static void poseArms(HumanoidModel<?> model, LivingEntity entity, float age) {
        if (!(entity instanceof Player p) || !EndGlider.inUse(p)) {
            return;
        }
        boolean boost = EndGlider.boosting(p);
        float sway = Mth.sin(age * (boost ? 0.9f : 0.35f)) * (boost ? 0.03f : 0.05f);
        model.rightArm.xRot = (float) -Math.PI + 0.12f + sway;
        model.leftArm.xRot = (float) -Math.PI + 0.12f - sway;
        model.rightArm.yRot = 0f;
        model.leftArm.yRot = 0f;
        model.rightArm.zRot = 0.16f;
        model.leftArm.zRot = -0.16f;
    }

    /**
     * Called for each hand's item in ItemInHandLayer: while gliding, the glider is drawn once, overhead between the
     * raised hands, and not in the hand. True if it took over this hand's item.
     */
    public static boolean renderOverhead(LivingEntity entity, ItemStack stack, EntityModel<?> parent, PoseStack pose,
                                         MultiBufferSource buffers, int light) {
        if (!stack.is(EndItems.END_GLIDER) || !(entity instanceof Player p) || !EndGlider.inUse(p)
                || !(parent instanceof HumanoidModel<?> hm)) {
            return false;
        }
        if (p.getItemInHand(EndGlider.hand(p)) != stack) {
            return true;   // a second glider in the other hand: just the one overhead
        }
        GearModel m = model();
        float t = now();
        // the hands, in the model's root frame (pixels / 16): the end of each raised arm
        Vector3f right = hand(hm, HumanoidArm.RIGHT), left = hand(hm, HumanoidArm.LEFT);
        Vector3f mid = right.add(left).mul(0.5f);
        Vector3f grip = grip(m);
        float s = SPAN_OVERHEAD / span(m);
        pose.pushPose();
        pose.translate(mid.x, mid.y, mid.z);
        if (EndGlider.freeFlight(p)) {
            // the body lies along the flight: lowpix front (+Z) -> toward the head (-Y), lowpix up (+Y) -> the back (+Z)
            pose.mulPose(Axis.XP.rotationDegrees(90f));
        } else {
            // hang-gliding upright: lowpix up (+Y) -> up the body (-Y), lowpix front (+Z) -> where the body faces (-Z)
            pose.mulPose(Axis.XP.rotationDegrees(180f));
        }
        pose.scale(s, s, s);
        pose.translate(-grip.x, -grip.y, -grip.z);
        animate(m, true, EndGlider.boosting(p), t + p.getId() * 7);
        drawGlider(m, pose, buffers, light, OverlayTexture.NO_OVERLAY, stack, t, p.getId());
        pose.popPose();
        return true;
    }

    /** Where a hand is in the model's root frame (blocks): the tip of the arm, through its current pose. */
    private static Vector3f hand(HumanoidModel<?> hm, HumanoidArm arm) {
        PoseStack ps = new PoseStack();
        (arm == HumanoidArm.RIGHT ? hm.rightArm : hm.leftArm).translateAndRotate(ps);
        org.joml.Vector4f v = ps.last().pose().transform(new org.joml.Vector4f(arm == HumanoidArm.RIGHT ? -1f / 16f : 1f / 16f,
                10f / 16f, 0f, 1f));
        return new Vector3f(v.x(), v.y(), v.z());
    }
}
