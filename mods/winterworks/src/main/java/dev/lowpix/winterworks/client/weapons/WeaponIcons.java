package dev.lowpix.winterworks.client.weapons;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The weapons' 16 x 16 pixel-art GUI icons (docs/ROUND_2.md section 2: the vanilla trident and spyglass approach). Every
 * weapon is a 3D lowpix model in the hands, on the ground and in item frames, and in a slot its renderer draws the flat
 * icon instead: the item model {@code <name>_icon} (tools/data_weapons.py), loaded here as an extra model.
 */
public final class WeaponIcons {
    public static final ResourceLocation FANG_DAGGER = icon("fang_dagger");
    /** The Withered Javelin: vanilla's trident recoloured at atlas build time, hotter per Soul Heat stack (0-3). */
    public static final ResourceLocation[] WITHERED_JAVELIN = {icon("withered_javelin"), Winterworks.id("item/withered_javelin_icon_heat_1"),
            Winterworks.id("item/withered_javelin_icon_heat_2"), Winterworks.id("item/withered_javelin_icon_heat_3")};
    public static final ResourceLocation MONOLITH_WAND = icon("monolith_wand");
    public static final ResourceLocation OBSIDIAN_SHIELD = icon("obsidian_shield");
    public static final ResourceLocation MONOLITH_BULWARK = icon("monolith_bulwark");
    public static final ResourceLocation SNOWBALL_LAUNCHER = icon("snowball_launcher");
    public static final ResourceLocation LIONFISH_DART = icon("lionfish_dart");

    private WeaponIcons() {}

    private static ResourceLocation icon(String weapon) {
        return Winterworks.id("item/" + weapon + "_icon");
    }

    static void init() {
        ModelLoadingPlugin.register(ctx -> {
            ctx.addModels(FANG_DAGGER, MONOLITH_WAND, OBSIDIAN_SHIELD, MONOLITH_BULWARK, SNOWBALL_LAUNCHER, LIONFISH_DART);
            ctx.addModels(WITHERED_JAVELIN);
        });
    }

    /** The javelin's icon for `heat` Soul Heat stacks. */
    public static ResourceLocation javelin(int heat) {
        return WITHERED_JAVELIN[Math.max(0, Math.min(3, heat))];
    }

    /**
     * Draws a weapon's flat icon. The pose is the item's own 0..1 space, as a BuiltinItemRenderer gets it; the weapon's
     * item model has an identity {@code gui} transform, so in a slot the icon fills it exactly like a vanilla item.
     * Elsewhere (only a fallback while a 3D model is missing) the flat icon is drawn untransformed, where the 3D model
     * would be.
     */
    public static void draw(ResourceLocation icon, ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers,
                            int light, int overlay) {
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getModelManager().getModel(icon);
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);
        mc.getItemRenderer().render(stack, mode == ItemDisplayContext.GUI ? mode : ItemDisplayContext.NONE, false, pose, buffers, light,
                overlay, model);
        pose.popPose();
    }
}
