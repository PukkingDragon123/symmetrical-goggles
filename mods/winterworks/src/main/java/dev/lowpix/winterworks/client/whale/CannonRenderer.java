package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixEntityModel;
import dev.lowpix.winterworks.whale.CannonBlockEntity;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The cannon (lowpix {@code cannon}: {@code base} -> {@code yoke} (yaw) -> {@code barrel} (pitch); clip {@code fire}
 * 0.6 s of recoil): the block entity, its item, and deck cannons on whales ({@link #draw}, called by DeckMesh).
 */
public class CannonRenderer implements BlockEntityRenderer<CannonBlockEntity> {
    public static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/cannon.png");
    private static CannonModel shared;

    public CannonRenderer(BlockEntityRendererProvider.Context ctx) {
        shared = new CannonModel(ctx.bakeLayer(WhaleClient.CANNON));
    }

    static CannonModel model() {
        if (shared == null) {
            shared = new CannonModel(Minecraft.getInstance().getEntityModels().bakeLayer(WhaleClient.CANNON));
        }
        return shared;
    }

    static final class CannonModel extends LowpixEntityModel<Entity> {
        final ModelPart yoke, barrel;

        CannonModel(ModelPart root) {
            super(root, Winterworks.MOD_ID, "cannon");
            yoke = maybePart("yoke").orElse(root);
            barrel = maybePart("barrel").orElse(root);
        }

        @Override
        public void setupAnim(Entity e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {}
    }

    /**
     * Draws a cannon standing at the pose's origin cell corner (0..1), aimed at `yaw` (an entity's yaw, in this pose's
     * frame) and `pitch` up, `sinceFire` seconds after its last shot.
     */
    static void draw(PoseStack pose, MultiBufferSource buffers, int light, float yaw, float pitch, float sinceFire) {
        CannonModel m = model();
        m.resetPose();
        if (sinceFire >= 0 && sinceFire < 0.6f) {
            m.poseAt("fire", sinceFire);
        }
        m.yoke.yRot += yaw * Mth.DEG_TO_RAD;
        m.barrel.xRot += -pitch * Mth.DEG_TO_RAD;
        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(180f));
        pose.translate(0, 1.5, 0);
        pose.scale(-1f, -1f, 1f);
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE)), light, net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY, -1);
        pose.popPose();
    }

    @Override
    public void render(CannonBlockEntity be, float partial, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        long now = be.getLevel() == null ? 0 : be.getLevel().getGameTime();
        draw(pose, buffers, light, be.yaw, be.pitch, (now - be.fired + partial) / 20f);
    }

    /** The item: a cannon at rest, aimed forward. */
    public static final class Item implements BuiltinItemRendererRegistry.DynamicItemRenderer {
        @Override
        public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
            draw(pose, buffers, light, 180f, 10f, 10f);
        }
    }
}
