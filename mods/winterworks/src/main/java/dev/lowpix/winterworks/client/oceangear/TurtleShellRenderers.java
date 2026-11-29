package dev.lowpix.winterworks.client.oceangear;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.client.rendering.v1.ArmorRenderer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;

/**
 * Turtle Shell armour on the client (docs/OCEAN_UPDATE.md sections 5 and 11): the chestplate as the 3D carapace on the
 * back and plastron in front (lowpix {@code turtle_shell_armor}, read from its export at runtime, so a re-export just
 * works), a Fabric ArmorRenderer on the body part. Leggings and boots use the material's armour layers.
 */
public final class TurtleShellRenderers {
    public static final ResourceLocation ARMOR_TEXTURE = Winterworks.id("textures/entity/turtle_shell_armor.png");
    private static ModelPart armor;

    private TurtleShellRenderers() {}

    /** The chestplate. */
    public static final class Chestplate implements ArmorRenderer {
        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                           HumanoidModel<LivingEntity> ctx) {
            if (armor == null) {
                armor = Minecraft.getInstance().getEntityModels().bakeLayer(OceanGearClient.TURTLE_SHELL_ARMOR);
            }
            pose.pushPose();
            ctx.body.translateAndRotate(pose);
            armor.render(pose, ItemRenderer.getArmorFoilBuffer(buffers, RenderType.armorCutoutNoCull(ARMOR_TEXTURE), stack.hasFoil()),
                    light, OverlayTexture.NO_OVERLAY);
            pose.popPose();
        }
    }
}
