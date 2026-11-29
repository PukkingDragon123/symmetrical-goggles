package dev.lowpix.winterworks.client.oceangear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.oceangear.ElderShard;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * The Elder Guardian's prismarine shard: vanilla's prismarine shard item, its point along its flight, spinning about it
 * as it flies; stuck in a wall it stops and flickers bright before it bursts.
 */
public class ElderShardRenderer extends EntityRenderer<ElderShard> {
    private static final ItemStack SHARD = new ItemStack(Items.PRISMARINE_SHARD);
    private final ItemRenderer items;

    public ElderShardRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        items = ctx.getItemRenderer();
        shadowRadius = 0f;
    }

    @Override
    public ResourceLocation getTextureLocation(ElderShard e) {
        return TextureAtlas.LOCATION_BLOCKS;
    }

    @Override
    public void render(ElderShard e, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        pose.pushPose();
        pose.translate(0, e.getBbHeight() * 0.5, 0);
        // as arrows do: +X along the flight
        pose.mulPose(Axis.YP.rotationDegrees(Mth.lerp(partial, e.yRotO, e.getYRot()) - 90f));
        pose.mulPose(Axis.ZP.rotationDegrees(Mth.lerp(partial, e.xRotO, e.getXRot())));
        boolean stuck = e.stuck();
        if (!stuck) {
            pose.mulPose(Axis.XP.rotationDegrees((e.tickCount + partial) * 45f));
        }
        pose.mulPose(Axis.ZP.rotationDegrees(-135f));   // the item's point (its top right corner) leads
        float s = 0.75f;
        int lit = light;
        if (stuck && ((e.tickCount / 2) & 1) == 0) {   // it flickers before it bursts
            lit = 0xF000F0;
            s = 0.82f;
        }
        pose.scale(s, s, s);
        items.renderStatic(SHARD, ItemDisplayContext.FIXED, lit, OverlayTexture.NO_OVERLAY, pose, buffers, e.level(), e.getId());
        pose.popPose();
        super.render(e, yaw, partial, pose, buffers, light);
    }
}
