package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixEntityModel;
import dev.lowpix.winterworks.whale.Cannonball;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;

/** A cannonball (lowpix {@code cannonball}: {@code ball}, {@code spin} 1 s): translate up 0.2, scale -1,-1,1. */
public class CannonballRenderer extends EntityRenderer<Cannonball> {
    public static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/cannonball.png");
    private final BallModel model;

    public CannonballRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        model = new BallModel(ctx.bakeLayer(WhaleClient.CANNONBALL));
        shadowRadius = 0.2f;
    }

    static final class BallModel extends LowpixEntityModel<Entity> {
        BallModel(ModelPart root) {
            super(root, Winterworks.MOD_ID, "cannonball");
        }

        @Override
        public void setupAnim(Entity e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {}
    }

    @Override
    public void render(Cannonball b, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        model.resetPose();
        model.poseAt("spin", ((b.tickCount + partial) / 20f) % 1f);
        pose.pushPose();
        pose.translate(0, 0.2, 0);
        pose.scale(-1f, -1f, 1f);
        model.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE)), light, OverlayTexture.NO_OVERLAY, -1);
        pose.popPose();
        super.render(b, yaw, partial, pose, buffers, light);
    }

    @Override
    public ResourceLocation getTextureLocation(Cannonball b) {
        return TEXTURE;
    }
}
