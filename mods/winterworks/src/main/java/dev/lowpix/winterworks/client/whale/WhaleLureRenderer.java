package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixEntityModel;
import dev.lowpix.winterworks.whale.WhaleLureBlockEntity;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FastColor;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The Whale Lure (lowpix {@code whale_lure}: {@code frame} -> {@code stalk} -> {@code bulb} (glow); {@code idle} 3 s
 * loop): the stalk sways, and the bulb blinks and pulses full-bright, a slow breath of light with now and then an
 * irregular double flicker, seen far off in dark water.
 */
public class WhaleLureRenderer implements BlockEntityRenderer<WhaleLureBlockEntity> {
    public static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/whale_lure.png");
    public static final ResourceLocation GLOW = Winterworks.id("textures/entity/whale_lure_glow.png");
    private static LureModel shared;

    public WhaleLureRenderer(BlockEntityRendererProvider.Context ctx) {
        shared = new LureModel(ctx.bakeLayer(WhaleClient.WHALE_LURE));
    }

    static LureModel model() {
        if (shared == null) {
            shared = new LureModel(Minecraft.getInstance().getEntityModels().bakeLayer(WhaleClient.WHALE_LURE));
        }
        return shared;
    }

    static final class LureModel extends LowpixEntityModel<Entity> {
        LureModel(ModelPart root) {
            super(root, Winterworks.MOD_ID, "whale_lure");
        }

        @Override
        public void setupAnim(Entity e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {}
    }

    /** 0.35..1: a breath every 3 s and an irregular flicker (seeded by `seed`) a few times a minute. */
    static float pulse(float seconds, long seed) {
        float breath = 0.65f + 0.35f * Mth.sin(seconds * Mth.TWO_PI / 3f);
        float k = (seconds + (seed & 15)) % 17f;
        if (k < 0.45f) {
            breath *= k < 0.12f || k > 0.25f && k < 0.33f ? 0.35f : 1.25f;
        }
        return Mth.clamp(breath, 0.3f, 1f);
    }

    static void draw(PoseStack pose, MultiBufferSource buffers, int light, float seconds, long seed) {
        LureModel m = model();
        m.resetPose();
        m.poseAt("idle", seconds % 3f);
        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(180f));
        pose.translate(0, 1.5, 0);
        pose.scale(-1f, -1f, 1f);
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE)), light, OverlayTexture.NO_OVERLAY, -1);
        int g = (int) (255 * pulse(seconds, seed));
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(GLOW)), 0xF000F0, OverlayTexture.NO_OVERLAY, FastColor.ARGB32.color(255, g, g, g));
        pose.popPose();
    }

    @Override
    public void render(WhaleLureBlockEntity be, float partial, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        float seconds = be.getLevel() == null ? 0 : (be.getLevel().getGameTime() % 72000L + partial) / 20f;
        draw(pose, buffers, light, seconds, be.getBlockPos().asLong());
    }

    public static final class Item implements BuiltinItemRendererRegistry.DynamicItemRenderer {
        @Override
        public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
            Minecraft mc = Minecraft.getInstance();
            float seconds = mc.level == null ? 0 : (mc.level.getGameTime() % 72000L + mc.getTimer().getGameTimeDeltaPartialTick(false)) / 20f;
            draw(pose, buffers, light, seconds, 7);
        }
    }
}
