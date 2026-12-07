package dev.lowpix.winterworks.client.hex;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The elixirs in 3D (the Elixir Bottle, Soul Elixir, Elixir of Greed and Cursed Elixir; docs/HEXES_UPDATE.md section 1):
 * the lowpix models of the same names (examples/src/elixir_flasks.py), the first version's round gold-banded flask, in
 * the hands, on the ground, in item frames and on the head, and in slots too (three-quarters from above, client.weapons.WeaponIcons#gui; the flat
 * 16 x 16 item/{@code <name>_icon} only while a model is missing).
 *
 * <p>Passes: the gold, cork, wax, label and the motifs inside (cutout); the liquid ({@code liquid*}, {@code bubble*}),
 * translucent and emissive, so it glows in the dark and the motifs show through it; their glow layer (the soul gems,
 * the soul, the vein) on top; last the glass ({@code glass*}), translucent, front faces only. The {@code idle} clip always plays (the liquid
 * rocks, bubbles rise, the motif drifts).
 *
 * <p>Drinking, in first person: the flask (already raised by vanilla's drink motion) tips up a further 35 degrees in
 * the first quarter of the drink,
 * gulps (small nods) while it drains, and comes back down at the end; the liquid's level ({@code liquid}, scaled from its
 * floor) falls as it is drunk and the belly's liquid ({@code liquid_mid}) lags a little behind the tilt.
 */
public class ElixirFlaskRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** The flask's height in model pixels (foot to finial): it stands centred in the 16 px item cell. */
    private static final float HEIGHT = 13.6f;
    /** Where it tips about when drunk: the middle of the belly, model pixels above the foot. */
    private static final float TIP_PIVOT = 4.0f;
    private final String name;
    private final ModelLayerLocation layer;
    private final ResourceLocation icon;
    private HexModel model;

    public ElixirFlaskRenderer(String name, ModelLayerLocation layer) {
        this.name = name;
        this.layer = layer;
        this.icon = Winterworks.id("item/" + name + "_icon");
    }

    public ResourceLocation icon() {
        return icon;
    }

    private HexModel model() {
        if (model == null) {
            model = new HexModel(layer, name);
        }
        return model;
    }

    static boolean isLiquid(String part) {
        return part.startsWith("liquid") || part.startsWith("bubble");
    }

    /** How far through a drink of this stack the player is (0..1), or -1 if it isn't being drunk from this hand. */
    static float drinking(ItemStack stack, ItemDisplayContext mode) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        if (p == null || !mode.firstPerson() || !p.isUsingItem() || !ItemStack.isSameItem(p.getUseItem(), stack)) {
            return -1f;
        }
        HumanoidArm arm = p.getUsedItemHand() == InteractionHand.MAIN_HAND ? p.getMainArm() : p.getMainArm().getOpposite();
        if ((arm == HumanoidArm.RIGHT) != (mode == ItemDisplayContext.FIRST_PERSON_RIGHT_HAND)) {
            return -1f;
        }
        int duration = stack.getUseDuration(p);
        float left = p.getUseItemRemainingTicks() - mc.getTimer().getGameTimeDeltaPartialTick(false) + 1f;
        return Mth.clamp(1f - left / duration, 0f, 1f);
    }

    private static float smooth(float a, float b, float x) {
        float t = Mth.clamp((x - a) / (b - a), 0f, 1f);
        return t * t * (3f - 2f * t);
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        HexModel m = model();
        if (mode == ItemDisplayContext.GUI) {   // the 3D flask in slots too, three-quarters from above
            if (m.missing() || !WeaponIcons.gui(name, WeaponIcons.BOTTLE, 0.94f, pose, buffers,
                    (p, b) -> render(stack, ItemDisplayContext.NONE, p, b, light, overlay))) {
                HexRender.icon(icon, stack, mode, pose, buffers, light, overlay);
            }
            return;
        }
        if (m.missing()) {
            HexRender.icon(icon, stack, mode, pose, buffers, light, overlay);
            return;
        }
        float time = HexRender.clientTime();
        m.reset();
        m.loop("idle", time / 20f);
        // ------------------------------------------------------------------ drinking: tip it up, gulp, drain it
        float drink = drinking(stack, mode);
        float tilt = 0f;
        ModelPart liquid = m.get("liquid").orElse(null);
        if (drink >= 0f) {
            float up = smooth(0f, 0.22f, drink) * (1f - smooth(0.86f, 1f, drink));
            float gulp = Mth.sin(drink * 26f) * 5f * smooth(0.2f, 0.3f, drink) * (1f - smooth(0.8f, 0.86f, drink));
            tilt = up * 35f + gulp;
            if (liquid != null) {
                liquid.yScale *= 1f - 0.8f * smooth(0.18f, 0.9f, drink);
            }
            float back = tilt * 0.2f;   // the surface lags behind as the flask tips
            m.get("liquid_mid").ifPresent(p -> p.zRot += back * Mth.DEG_TO_RAD);
        }
        pose.pushPose();
        pose.translate(0.5f, (16f - HEIGHT) / 32f, 0.5f);   // stood centred in the item cell, on its foot
        if (tilt != 0f) {
            pose.translate(0f, TIP_PIVOT / 16f, 0f);
            pose.mulPose(Axis.ZP.rotationDegrees(tilt));
            pose.translate(0f, -TIP_PIVOT / 16f, 0f);
        }
        pose.mulPose(Axis.YP.rotationDegrees(180f));   // its front (the label) toward +Z, like a flat item's face
        pose.translate(0f, 1.5f, 0f);                   // Minecraft model space: the foot at y = 24 px, y down
        pose.scale(-1f, -1f, 1f);
        boolean full = liquid != null;
        // cutout: the gold, the cork, the wax, the label, the motifs (the enchantment glint, if any, on these)
        m.mask(n -> !HexRender.isGlass(n) && !isLiquid(n));
        m.renderToBuffer(pose, ItemRenderer.getFoilBufferDirect(buffers, RenderType.entityCutoutNoCull(m.texture), false, stack.hasFoil()),
                light, overlay, 0xFFFFFFFF);
        if (full) {   // the liquid: translucent and emissive, gently pulsing
            float pulse = 0.88f + 0.12f * Mth.sin(time * 0.15f);
            m.mask(ElixirFlaskRenderer::isLiquid);
            m.renderToBuffer(pose, buffers.getBuffer(RenderType.entityTranslucentEmissive(m.texture)), light, OverlayTexture.NO_OVERLAY,
                    HexRender.argb(255, HexRender.scale(0xFFFFFF, pulse)));
        }
        if (m.hasGlow) {   // the soul gems, the soul, the vein: glowing, seen through the liquid
            m.mask(n -> !HexRender.isGlass(n) && !isLiquid(n));
            m.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.glowTexture)), 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFFFFFFFF);
        }
        // the glass: front faces only (the liquid writes no depth, so the far wall must not draw over it), thin
        m.mask(HexRender::isGlass);
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.entityTranslucentCull(m.texture)), light, overlay, 0xB0FFFFFF);
        m.unmask();
        pose.popPose();
    }
}
