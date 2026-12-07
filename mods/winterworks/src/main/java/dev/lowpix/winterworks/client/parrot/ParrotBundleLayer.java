package dev.lowpix.winterworks.client.parrot;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.parrot.WWParrot;
import net.minecraft.client.model.ParrotModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The bundle a parrot carries (docs/feathers/PARROTS.md): gripped in its feet and swinging a little while it flies,
 * set down beside it while it perches or waits. Drawn in the parrot model's own space, so a baby's is smaller.
 */
public class ParrotBundleLayer extends RenderLayer<Parrot, ParrotModel> {
    private static final float SIZE = 0.3f;
    private final ItemRenderer items;

    public ParrotBundleLayer(RenderLayerParent<Parrot, ParrotModel> parent, ItemRenderer items) {
        super(parent);
        this.items = items;
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, Parrot parrot, float limbSwing, float limbAmount, float partial,
                       float age, float yaw, float pitch) {
        ItemStack stack = WWParrot.of(parrot).ww$carried();
        if (stack.isEmpty()) {
            return;
        }
        pose.pushPose();
        // model space: y runs down, 1.5 is the ground under the feet, -z is the way the parrot faces
        if (parrot.isFlying()) {
            pose.translate(0.0f, 1.5f + SIZE * 0.42f, 0.01f);
            pose.mulPose(Axis.XP.rotationDegrees(Mth.sin(age * 0.25f) * 8.0f));   // swings under the feet
        } else {
            pose.translate(0.17f, 1.5f - SIZE * 0.5f, -0.03f);
        }
        pose.mulPose(Axis.ZP.rotationDegrees(180.0f));   // upright again
        pose.mulPose(Axis.YP.rotationDegrees(90.0f));    // its face to the side, where the parrot is seen from
        pose.scale(SIZE, SIZE, SIZE);
        items.renderStatic(parrot, stack, ItemDisplayContext.FIXED, false, pose, buffers, parrot.level(), light, OverlayTexture.NO_OVERLAY,
                parrot.getId());
        pose.popPose();
    }
}
