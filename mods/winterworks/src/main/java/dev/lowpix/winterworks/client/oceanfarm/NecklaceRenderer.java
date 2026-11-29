package dev.lowpix.winterworks.client.oceanfarm;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.client.rendering.v1.ArmorRenderer;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;

/**
 * The Pearl Necklace worn (docs/OCEAN_UPDATE.md section 13): it sits in the head slot, but it is drawn round the
 * wearer's neck on the body, a string of pearls hanging in a curve across the chest with a little scallop-shell pendant
 * (textures/entity/pearl_necklace.png, 32 x 32). The item's own model hides its "head" view, so only this shows.
 */
public final class NecklaceRenderer implements ArmorRenderer {
    private static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/pearl_necklace.png");
    private final ModelPart necklace = build().bakeRoot().getChild("necklace");

    private static LayerDefinition build() {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        CubeListBuilder b = CubeListBuilder.create();
        // pearls (texture 0,0: a 1 px cube) hanging in a curve across the chest, and back over the shoulders
        for (int i = 0; i <= 8; i++) {
            float x = -4f + i;
            float u = x / 4f;
            float y = 0.4f + 2.6f * (1 - u * u);
            b.texOffs(0, 0).addBox(x - 0.45f, y - 0.45f, -2.95f, 0.9f, 0.9f, 0.9f, new CubeDeformation(0f));
        }
        for (int s = -1; s <= 1; s += 2) {
            for (int k = 0; k < 3; k++) {
                b.texOffs(0, 0).addBox(s * 3.9f - 0.45f, -0.45f, -1.6f + k * 1.3f, 0.9f, 0.9f, 0.9f, new CubeDeformation(0f));
            }
        }
        // the scallop pendant (texture 0,4: 3 x 3 x 1) under the middle pearl
        b.texOffs(0, 4).addBox(-1.5f, 3.4f, -3.0f, 3f, 3f, 1f, new CubeDeformation(-0.25f));
        root.addOrReplaceChild("necklace", b, PartPose.ZERO);
        return LayerDefinition.create(mesh, 32, 32);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                       HumanoidModel<LivingEntity> body) {
        if (slot != EquipmentSlot.HEAD) {
            return;
        }
        pose.pushPose();
        body.body.translateAndRotate(pose);
        necklace.render(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE)), light, OverlayTexture.NO_OVERLAY);
        pose.popPose();
    }
}
