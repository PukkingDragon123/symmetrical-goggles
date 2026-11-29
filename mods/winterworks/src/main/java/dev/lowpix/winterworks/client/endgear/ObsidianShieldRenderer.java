package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.endgear.ObsidianShieldItem;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

/**
 * The Obsidian Shield, the lowpix model {@code obsidian_shield} (examples/src/obsidian_shield.py, density 4: fitted
 * obsidian plates with glowing seams in a riveted iron rim, a round gold-ringed boss with the Obolisk's eye; bones
 * shield, handle, eye, and the iron crest on top; the {@code idle} clip lets the iris glance about and the lid blink),
 * in 3D in the hands, on the ground and in item frames, and its 32 x 32 icon in slots (client.weapons.WeaponIcons,
 * docs/ROUND_2.md section 2). The model is the size of vanilla's shield and authored on the vanilla ShieldModel's
 * layout (plate front at z -2 px, handle from z -1 to 5), so it is drawn exactly where vanilla's BEWLR draws the
 * shield, and the item model's display transforms, vanilla shield.json's and shield_blocking.json's (the "blocking"
 * override), hold it like a shield: at the side, raised when blocking (covering as much of the view as vanilla's),
 * in either hand.
 *
 * <p>The Monolith Bulwark (docs/END_UPDATE.md section 18) is drawn the same way from its own model and icon.
 *
 * <p>When its cooldown starts (the sneak-use shockwave, or an axe knocking the guard down) the shield in first person
 * slams forward and springs back, the eye wide and blazing, and the crest shudders.
 */
public class ObsidianShieldRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** Ticks of the slam. */
    private static final float SLAM = 10f;
    private final ModelLayerLocation layer;
    private final String name, eye;
    private final ResourceLocation icon;
    @Nullable private GearModel model;

    /** The Obsidian Shield. */
    public ObsidianShieldRenderer() {
        this(GearLayers.OBSIDIAN_SHIELD, "obsidian_shield", WeaponIcons.OBSIDIAN_SHIELD, "eye");
    }

    /** A shield on the same layout (the Monolith Bulwark: model monolith_bulwark, its gem eye `gem`). */
    public ObsidianShieldRenderer(ModelLayerLocation layer, String name, ResourceLocation icon, String eye) {
        this.layer = layer;
        this.name = name;
        this.icon = icon;
        this.eye = eye;
    }

    private GearModel model() {
        if (model == null) {
            model = new GearModel(layer, name, GearModel.vanilla("textures/block/obsidian.png"));
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 32 x 32 icon in slots (docs/ROUND_2.md sections 2 and 8)
            WeaponIcons.draw(icon, stack, mode, pose, buffers, light, overlay);
            return;
        }
        GearModel m = model();
        Minecraft mc = Minecraft.getInstance();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float now = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        LocalPlayer player = mc.player;
        float slam = 0f;
        if (mode.firstPerson() && player != null) {
            float cooldown = player.getCooldowns().getCooldownPercent(stack.getItem(), partial);
            float since = (1f - cooldown) * ObsidianShieldItem.SHOCKWAVE_COOLDOWN;
            if (cooldown > 0f && since < SLAM) {
                float u = since / SLAM;
                slam = u < 0.25f ? u / 0.25f : (1f - u) / 0.75f * Mth.cos((u - 0.25f) * 9f);   // out fast, a springy return
            }
        }
        m.model.reset();
        m.loop("idle", now / 20f);
        if (slam != 0f) {
            float wide = 1f + 0.5f * Math.abs(slam);
            m.model.get(eye).ifPresent(p -> {
                p.xScale *= wide;
                p.yScale *= wide;
            });
            float shudder = 0.12f * Mth.sin(now * 3.1f) * Math.abs(slam);
            m.model.get("crest").ifPresent(p -> p.zRot += shudder);
        }
        pose.pushPose();
        if (slam != 0f) {   // here (item space) the plate faces +Z, away from the player: shove it that way, top first
            pose.translate(0f, -0.05f * slam, 0.35f * slam);
            pose.mulPose(Axis.XP.rotationDegrees(8f * slam));
        }
        pose.scale(1f, -1f, -1f);   // the BEWLR shield space: vanilla draws its ShieldModel here
        m.drawModelSpace(pose, buffers, light, overlay, stack.hasFoil(), 0xFFFFFFFF);
        pose.popPose();
    }
}
