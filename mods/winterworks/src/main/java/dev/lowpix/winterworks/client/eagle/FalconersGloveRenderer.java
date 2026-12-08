package dev.lowpix.winterworks.client.eagle;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.eagle.EagleEntity;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderDispatcher;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * The Falconer's Glove: in slots its 16 x 16 icon (vanilla leather style); everywhere else the blocky leather gauntlet
 * (item models falconers_glove_gauntlet and _left, winterworks_eagle_art.py). The gauntlet is modelled in item space
 * where vanilla's third-person item layer puts the lower forearm, and the glove's item model has identity third-person
 * transforms, so held in either hand it wraps that arm. In first person (mixin.client.eagle.GloveHandRendererMixin)
 * the forearm is held out in front, the player's own arm in the gauntlet, with a perched eagle standing on its pad.
 */
public class FalconersGloveRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** Item-space points (blocks): the forearm's axis at the hand end, and the pad's top centre where an eagle stands. */
    private static final Vector3f HAND_END = new Vector3f(0.5f, 6f / 16f, 7.5f / 16f), PAD = new Vector3f(0.5f, 9.5f / 16f, 10.25f / 16f);
    /**
     * Arm-local frame (the vanilla arm cube, in blocks) to item space: px P of the arm is item px Q = (8 - s - P.x,
     * 6 - P.z, 18 - P.y), s = 1 right, -1 left, where the third-person item layer puts it. A half turn about (0, 1, -1).
     */
    private static final Quaternionf ARM_TO_ITEM = new Quaternionf(0f, Mth.SQRT_OF_TWO / 2f, -Mth.SQRT_OF_TWO / 2f, 0f);

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {
            WeaponIcons.draw(EagleClient.GLOVE_ICON, stack, mode, pose, buffers, light, overlay);
            return;
        }
        boolean left = mode == ItemDisplayContext.THIRD_PERSON_LEFT_HAND || mode == ItemDisplayContext.FIRST_PERSON_LEFT_HAND;
        boolean worn = mode.firstPerson() || mode == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
                || mode == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
        pose.pushPose();
        if (!worn) {
            pose.translate(0f, 0f, -3.25f / 16f);   // on the ground or in a frame: centred (worn, it sits on the forearm)
        }
        gauntlet(stack, left, pose, buffers, light, overlay);
        pose.popPose();
    }

    /** The gauntlet model in the item's own 0..1 space. */
    static void gauntlet(ItemStack stack, boolean left, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getModelManager().getModel(left ? EagleClient.GAUNTLET_LEFT : EagleClient.GAUNTLET);
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);
        mc.getItemRenderer().render(stack, ItemDisplayContext.NONE, false, pose, buffers, light, overlay, model);
        pose.popPose();
    }

    /**
     * First person (view space: the camera at the origin looking down -Z): the forearm held out from the lower corner
     * of the view toward the middle, the pad on top, wearing the gauntlet over the player's own arm, which dips while
     * the glove is equipped and with a swing (the whistle). A perched eagle stands upright on the pad.
     */
    public static void firstPerson(AbstractClientPlayer player, HumanoidArm arm, float partial, float equip, float swing, PoseStack pose,
                                   MultiBufferSource buffers, int light, ItemStack stack) {
        EntityRenderDispatcher dispatcher = Minecraft.getInstance().getEntityRenderDispatcher();
        boolean left = arm == HumanoidArm.LEFT;
        pose.pushPose();
        holdOut(pose, left, equip, swing);
        if (dispatcher.getRenderer(player) instanceof PlayerRenderer pr && !player.isInvisible()) {
            bareArm(pr.getModel(), left, player.getSkin().texture(), pose, buffers, light);
        }
        gauntlet(stack, left, pose, buffers, light, OverlayTexture.NO_OVERLAY);
        pose.popPose();
        EagleEntity eagle = EagleClient.onArm(player);
        if (eagle == null || EagleClient.armOf(eagle, player) != arm) {
            return;
        }
        // Standing on the pad, upright in view space (the hand pose: vanilla starts it with the inverse of the camera's
        // turn, so it has to be built on, not on a fresh stack), facing forward and turned a little outward, past the
        // glove arm, its head straight; a little smaller than in the world, it is held close to the eye.
        PoseStack onPad = new PoseStack();
        holdOut(onPad, left, equip, swing);
        Vector3f at = onPad.last().pose().transformPosition(PAD, new Vector3f());
        float body = Mth.rotLerp(partial, player.yBodyRotO, player.yBodyRot);
        float hy = eagle.yHeadRot, hyo = eagle.yHeadRotO, xr = eagle.getXRot(), xro = eagle.xRotO;
        eagle.yHeadRot = eagle.yHeadRotO = body;
        eagle.setXRot(0f);
        eagle.xRotO = 0f;
        pose.pushPose();
        pose.translate(at.x, at.y, at.z);
        pose.mulPose(Axis.YP.rotationDegrees(left ? 50f : -50f));
        pose.scale(0.72f, 0.72f, 0.72f);
        EagleRenderer.drawOnArm(eagle, partial, pose, buffers, light);
        pose.popPose();
        eagle.yHeadRot = hy;
        eagle.yHeadRotO = hyo;
        eagle.setXRot(xr);
        eagle.xRotO = xro;
    }

    /**
     * From the hand's view space to the gauntlet's item space: the forearm held out from the lower corner of the view
     * toward the middle, dipping while the glove is equipped and with a swing (the whistle).
     */
    private static void holdOut(PoseStack pose, boolean left, float equip, float swing) {
        float s = left ? -1f : 1f;
        float sw = Mth.sin(Mth.sqrt(swing) * Mth.PI);
        pose.translate(s * 0.36f, -0.62f - equip * 0.6f - sw * 0.1f, -1.7f);
        pose.mulPose(Axis.XP.rotationDegrees(20f - sw * 12f));
        pose.mulPose(Axis.YP.rotationDegrees(s * 28f));
        pose.translate(-HAND_END.x, -HAND_END.y, -HAND_END.z);   // item space, its hand end at the point above
    }

    /** The player's own arm and sleeve, in item space (the pose), where the third-person item layer has it. */
    private static void bareArm(PlayerModel<AbstractClientPlayer> model, boolean left, ResourceLocation skin, PoseStack pose,
                                MultiBufferSource buffers, int light) {
        ModelPart armPart = left ? model.leftArm : model.rightArm, sleeve = left ? model.leftSleeve : model.rightSleeve;
        PartPose armPose = armPart.storePose(), sleevePose = sleeve.storePose();
        armPart.loadPose(PartPose.ZERO);
        sleeve.loadPose(PartPose.ZERO);
        pose.pushPose();
        pose.translate((8f - (left ? -1f : 1f)) / 16f, 6f / 16f, 18f / 16f);
        pose.mulPose(ARM_TO_ITEM);
        armPart.render(pose, buffers.getBuffer(RenderType.entitySolid(skin)), light, OverlayTexture.NO_OVERLAY);
        sleeve.render(pose, buffers.getBuffer(RenderType.entityTranslucent(skin)), light, OverlayTexture.NO_OVERLAY);
        pose.popPose();
        armPart.loadPose(armPose);
        sleeve.loadPose(sleevePose);
    }
}
