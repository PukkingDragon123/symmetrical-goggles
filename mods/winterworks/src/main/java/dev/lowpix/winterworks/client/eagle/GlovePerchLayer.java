package dev.lowpix.winterworks.client.eagle;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.eagle.EagleEntity;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.world.entity.HumanoidArm;
import org.joml.Vector3f;

/**
 * A perched eagle, in third person: standing on the gauntlet's pad of the arm it is on, found through that arm's own
 * pose (held out by GloveArmPoseMixin; walking, sneaking or in the inventory preview alike), upright and facing the way
 * the player faces. In first person FalconersGloveRenderer draws it; its own renderer never draws it while it rides.
 */
public class GlovePerchLayer extends RenderLayer<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> {
    /** The player renderer's model scale (PlayerRenderer.scale). */
    private static final float PLAYER_SCALE = 0.9375f;

    public GlovePerchLayer(RenderLayerParent<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, AbstractClientPlayer player, float limbSwing,
                       float limbAmount, float partial, float age, float headYaw, float headPitch) {
        EagleEntity eagle = EagleClient.onArm(player);
        if (eagle == null) {
            return;
        }
        HumanoidArm arm = EagleClient.armOf(eagle, player);
        PoseStack onArm = new PoseStack();
        getParentModel().translateToHand(arm, onArm);   // where the item layer puts the gauntlet: the same arm frame
        Vector3f pad = onArm.last().pose().transformPosition(padOnArm(arm), new Vector3f());
        pose.pushPose();
        pose.translate(pad.x, pad.y, pad.z);
        // undo the player renderer's flip and scale: upright, turned with the player's body (forward is -Z)
        pose.scale(-1f / PLAYER_SCALE, -1f / PLAYER_SCALE, 1f / PLAYER_SCALE);
        EagleRenderer.drawOnArm(eagle, partial, pose, buffers, light);
        pose.popPose();
    }

    /** The pad's top centre in the arm's frame (blocks), mirrored for the left arm. */
    static Vector3f padOnArm(HumanoidArm arm) {
        float s = arm == HumanoidArm.RIGHT ? 1f : -1f;
        return new Vector3f(s * EagleEntity.PAD_X / 16f, EagleEntity.PAD_Y / 16f, EagleEntity.PAD_Z / 16f);
    }
}
