package dev.lowpix.winterworks.client.oceangear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.client.rendering.v1.ArmorRenderer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidArmorModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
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
 * The Turtle Shell diving set on the client (docs/OCEAN_UPDATE.md sections 5 and 11). One lowpix model
 * ({@code turtle_shell_armor}, read from its export at runtime, so a re-export just works) holds every 3D piece as a
 * root bone built at the vanilla part it rides on; each Fabric ArmorRenderer copies the wearer's part pose (walking,
 * crouching, looking about, riding) onto those bones and draws them:
 * <ul>
 *   <li>helmet: {@code helmet} on the head; its porthole glass ({@code glass}) in a translucent pass, so the face
 *   shows through it;</li>
 *   <li>chestplate: the diving suit (armour layer 1: body and sleeves) under {@code carapace}, {@code plastron},
 *   {@code harness} on the body and {@code pauldron_r}/{@code _l} on the arms;</li>
 *   <li>leggings: armour layer 2 with {@code knee_r}/{@code _l} (knee guards, hip plates) on the legs;</li>
 *   <li>boots: {@code boot_r}/{@code _l} on the legs.</li>
 * </ul>
 * Enchanted pieces get the glint on everything but the glass. Baby humanoids get vanilla's baby scaling.
 */
public final class TurtleShellRenderers {
    public static final ResourceLocation ARMOR_TEXTURE = Winterworks.id("textures/entity/turtle_shell_armor.png");
    public static final ResourceLocation LAYER_1 = Winterworks.id("textures/models/armor/turtle_shell_layer_1.png");
    public static final ResourceLocation LAYER_2 = Winterworks.id("textures/models/armor/turtle_shell_layer_2.png");
    private static ModelPart model;
    private static HumanoidArmorModel<LivingEntity> inner, outer;

    private TurtleShellRenderers() {}

    private static ModelPart model() {
        if (model == null) {
            model = Minecraft.getInstance().getEntityModels().bakeLayer(OceanGearClient.TURTLE_SHELL_ARMOR);
        }
        return model;
    }

    private static HumanoidArmorModel<LivingEntity> layerModel(boolean innerLayer) {
        if (inner == null) {
            var models = Minecraft.getInstance().getEntityModels();
            inner = new HumanoidArmorModel<>(models.bakeLayer(ModelLayers.PLAYER_INNER_ARMOR));
            outer = new HumanoidArmorModel<>(models.bakeLayer(ModelLayers.PLAYER_OUTER_ARMOR));
        }
        return innerLayer ? inner : outer;
    }

    private static VertexConsumer solid(MultiBufferSource buffers, ItemStack stack) {
        return ItemRenderer.getArmorFoilBuffer(buffers, RenderType.armorCutoutNoCull(ARMOR_TEXTURE), stack.hasFoil());
    }

    /** Draws root bone `name` where the wearer's part `on` is, posed like it. */
    private static void bone(String name, ModelPart on, HumanoidModel<LivingEntity> ctx, boolean head, PoseStack pose,
                             VertexConsumer vc, int light) {
        ModelPart b = model().getChild(name);
        b.copyFrom(on);
        pose.pushPose();
        baby(ctx, head, pose);
        b.render(pose, vc, light, OverlayTexture.NO_OVERLAY);
        pose.popPose();
    }

    /** Vanilla's baby humanoid scaling (AgeableListModel with HumanoidModel's numbers). */
    private static void baby(HumanoidModel<LivingEntity> ctx, boolean head, PoseStack pose) {
        if (!ctx.young) {
            return;
        }
        if (head) {
            pose.scale(0.75f, 0.75f, 0.75f);
            pose.translate(0f, 1f, 0f);
        } else {
            pose.scale(0.5f, 0.5f, 0.5f);
            pose.translate(0f, 1.5f, 0f);
        }
    }

    /** The material's flat armour layer on the vanilla armour model, only the given parts. */
    private static void layer(PoseStack pose, MultiBufferSource buffers, int light, ItemStack stack, HumanoidModel<LivingEntity> ctx,
                              boolean innerLayer, ResourceLocation texture, boolean body, boolean arms, boolean legs) {
        HumanoidArmorModel<LivingEntity> m = layerModel(innerLayer);
        ctx.copyPropertiesTo(m);
        m.setAllVisible(false);
        m.body.visible = body;
        m.rightArm.visible = arms;
        m.leftArm.visible = arms;
        m.rightLeg.visible = legs;
        m.leftLeg.visible = legs;
        ArmorRenderer.renderPart(pose, buffers, light, stack, m, texture);
    }

    /** The diving helmet; the porthole glass after the rest, translucent. */
    public static final class Helmet implements ArmorRenderer {
        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                           HumanoidModel<LivingEntity> ctx) {
            ModelPart helmet = model().getChild("helmet");
            ModelPart glass = helmet.getChild("glass");
            glass.visible = false;
            bone("helmet", ctx.head, ctx, true, pose, solid(buffers, stack), light);
            glass.visible = true;
            pose.pushPose();
            baby(ctx, true, pose);
            helmet.translateAndRotate(pose);
            glass.render(pose, buffers.getBuffer(RenderType.entityTranslucent(ARMOR_TEXTURE)), light, OverlayTexture.NO_OVERLAY);
            pose.popPose();
        }
    }

    /** The suit, the carapace dive tank harness and plastron, and the shoulder plates. */
    public static final class Chestplate implements ArmorRenderer {
        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                           HumanoidModel<LivingEntity> ctx) {
            layer(pose, buffers, light, stack, ctx, false, LAYER_1, true, true, false);
            VertexConsumer vc = solid(buffers, stack);
            for (String b : new String[]{"carapace", "plastron", "harness"}) {
                bone(b, ctx.body, ctx, false, pose, vc, light);
            }
            bone("pauldron_r", ctx.rightArm, ctx, false, pose, vc, light);
            bone("pauldron_l", ctx.leftArm, ctx, false, pose, vc, light);
        }
    }

    /** Shell-plated leggings (layer 2) with prismarine knee guards and hip plates. */
    public static final class Leggings implements ArmorRenderer {
        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                           HumanoidModel<LivingEntity> ctx) {
            layer(pose, buffers, light, stack, ctx, true, LAYER_2, true, false, true);
            VertexConsumer vc = solid(buffers, stack);
            bone("knee_r", ctx.rightLeg, ctx, false, pose, vc, light);
            bone("knee_l", ctx.leftLeg, ctx, false, pose, vc, light);
        }
    }

    /** The weighted diving boots. */
    public static final class Boots implements ArmorRenderer {
        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, ItemStack stack, LivingEntity entity, EquipmentSlot slot, int light,
                           HumanoidModel<LivingEntity> ctx) {
            VertexConsumer vc = solid(buffers, stack);
            bone("boot_r", ctx.rightLeg, ctx, false, pose, vc, light);
            bone("boot_l", ctx.leftLeg, ctx, false, pose, vc, light);
        }
    }
}
