package dev.lowpix.winterworks.client.weapons;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.oceangear.LionfishDart;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

/**
 * The Lionfish Dart, the lowpix model {@code lionfish_dart} (bones dart, fins; clip idle: the fins ripple), in 3D in the
 * hands, on the ground, in item frames, in flight and in slots (WeaponIcons#gui).
 *
 * <p>The model's root joint is the grip, the point up (Minecraft model -Y). In the item it is laid along the sprite
 * diagonal like a sword (in third person the grip at item (3.5, 3.5, 8) px, where a sword's handle is; in first person
 * further up, so the whole dart shows; the point up and to the right) and the item model's display transforms are
 * vanilla item/handheld's, so it is held like a throwing spike in either hand; on the ground, in frames and on the head
 * it is centred. In first person a throw (the item's 8-tick cooldown) leaves the hand empty for a moment, then the next
 * dart comes up twirling about its own axis with its fins flared, and settles (vanilla's re-equip lifts the hand).
 */
public class LionfishDartRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    private static final float SCALE = 0.84f;
    /** Model pixels from the grip to the dart's middle (toward the point): the tip is 11.5 px up, the nock 7 px down. */
    private static final float MIDDLE = 2.25f;
    /** The first part of the throw cooldown, with the hand empty (the dart is on its way). */
    private static final float THROWN = 0.3f;
    @Nullable private static WWModel<Entity> model;

    static WWModel<Entity> model() {
        if (model == null) {
            model = new WWModel<>(Minecraft.getInstance().getEntityModels().bakeLayer(WeaponsClient.LIONFISH_DART), "lionfish_dart");
        }
        return model;
    }

    private static float now() {
        Minecraft mc = Minecraft.getInstance();
        return (mc.level == null ? 0 : mc.level.getGameTime()) + mc.getTimer().getGameTimeDeltaPartialTick(false);
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 3D dart in slots too, turned three-quarters
            if (!WeaponIcons.gui("lionfish_dart", WeaponIcons.BLADE, 1.0f, pose, buffers,
                    (p, b) -> render(stack, ItemDisplayContext.NONE, p, b, light, overlay))) {
                WeaponIcons.draw(WeaponIcons.LIONFISH_DART, stack, mode, pose, buffers, light, overlay);
            }
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        WWModel<Entity> m = model();
        m.reset();
        m.clip("idle", (now() / 20f) % 2f);
        float twirl = 0f, flare = 0f;
        LocalPlayer player = mc.player;
        if (mode.firstPerson() && player != null) {
            float cool = player.getCooldowns().getCooldownPercent(stack.getItem(), mc.getTimer().getGameTimeDeltaPartialTick(false));
            if (cool > 0f) {   // just thrown: the hand is empty for a moment, then the next dart twirls up into it
                float p = (1f - cool - THROWN) / (1f - THROWN);
                if (p < 0f) {
                    return;
                }
                float ease = 1f - (1f - p) * (1f - p) * (1f - p);
                twirl = (1f - ease) * 270f;
                flare = 1f - ease;
            }
        }
        if (flare > 0f) {
            float s = 1f + 0.25f * flare;
            m.get("fins").ifPresent(f -> {
                f.xScale *= s;
                f.zScale *= s;
            });
        }
        pose.pushPose();
        if (mode.firstPerson()) {   // held nearer its middle, so the whole dart shows
            pose.translate(5.5f / 16f, 5.5f / 16f, 0.5f);
        } else if (mode == ItemDisplayContext.THIRD_PERSON_LEFT_HAND || mode == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND) {
            pose.translate(3.5f / 16f, 3.5f / 16f, 0.5f);   // the grip where a sword's handle is
        } else {      // the middle of the dart in the middle of the item
            float back = MIDDLE * SCALE / 16f * Mth.SQRT_OF_TWO / 2f;
            pose.translate(0.5f - back, 0.5f - back, 0.5f);
        }
        pose.mulPose(Axis.ZP.rotationDegrees(-45f));
        if (twirl != 0f) {
            pose.mulPose(Axis.YP.rotationDegrees(twirl));   // about the dart's own long axis
        }
        pose.scale(SCALE, -SCALE, -SCALE);   // Minecraft model space: the point (-Y) up the diagonal, the front (-Z) to us
        draw(m, pose, buffers, light, overlay, stack.hasFoil());
        pose.popPose();
    }

    /** The model in Minecraft model space: base (with the enchantment glint if `foil`), then the glowing venom. */
    static void draw(WWModel<Entity> m, PoseStack pose, MultiBufferSource buffers, int light, int overlay, boolean foil) {
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        m.renderToBuffer(pose, ItemRenderer.getFoilBufferDirect(buffers, base, false, foil), light, overlay, 0xFFFFFFFF);
        if (m.hasGlow) {
            m.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.glowTexture)), 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFFFFFFFF);
        }
    }

    /**
     * A dart in flight or stuck in something: the same 3D model, about as long as a vanilla arrow, flying point first
     * with a slow spin about its axis (still once it has stuck), and the vanilla arrow's quiver when it hits.
     */
    public static final class Projectile extends EntityRenderer<LionfishDart> {
        private static final ResourceLocation TEXTURE = Winterworks.id("textures/entity/lionfish_dart.png");
        /** Blocks per model pixel: the 18.5 px dart comes out 0.9 blocks long, like an arrow. */
        private static final float SIZE = 0.78f;

        public Projectile(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(LionfishDart d) {
            return TEXTURE;
        }

        @Override
        public void render(LionfishDart d, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
            WWModel<Entity> m = model();
            m.reset();
            m.clip("idle", ((d.tickCount + partial) / 20f) % 2f);
            pose.pushPose();
            // vanilla ArrowRenderer's frame: +X along the flight
            pose.mulPose(Axis.YP.rotationDegrees(Mth.lerp(partial, d.yRotO, d.getYRot()) - 90f));
            pose.mulPose(Axis.ZP.rotationDegrees(Mth.lerp(partial, d.xRotO, d.getXRot())));
            float shake = d.shakeTime - partial;
            if (shake > 0f) {
                pose.mulPose(Axis.ZP.rotationDegrees(-Mth.sin(shake * 3f) * shake));
            }
            boolean stuck = d.getX() == d.xo && d.getY() == d.yo && d.getZ() == d.zo;
            pose.mulPose(Axis.XP.rotationDegrees(stuck ? d.getId() * 47f % 360f : (d.tickCount + partial) * 24f + d.getId() * 47f));
            pose.translate(-0.3f, 0f, 0f);   // the point a little ahead of the dart's position, so a stuck dart sinks in
            pose.mulPose(Axis.ZP.rotationDegrees(90f));   // the model's point (-Y) along +X
            pose.scale(SIZE, SIZE, SIZE);
            draw(m, pose, buffers, light, OverlayTexture.NO_OVERLAY, false);
            pose.popPose();
            super.render(d, yaw, partial, pose, buffers, light);
        }
    }
}
