package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.endgear.MonolithWandItem;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

/**
 * The Monolith Wand, the lowpix model {@code monolith_wand} (examples/src/monolith_wand.py, density 4: a starry
 * void-rod shaft with gold bands and an obsidian pommel, a cage of four obsidian prongs holding one of the Monolith's
 * round eyes amid meteorite-core embers; bones rod, head, eye, embers; {@code idle} loop: the eye throbs and bobs, the
 * embers circle it), in 3D in the hands, on the ground and in item frames, and its 16 x 16 icon in slots
 * (client.weapons.WeaponIcons, docs/ROUND_2.md section 2). The rod's grip is the model's origin and the head points up
 * (-Y), so it is laid along the vanilla sprite diagonal like a sword (grip at item (3, 3, 8) px, head up and to the
 * right) and the item model's display transforms are vanilla item/handheld's: held like a sword or staff in either
 * hand.
 *
 * <p>Firing (the start of the wand's cooldown): in first person the staff kicks up and back and settles, the prong
 * cage flares open and the eye swells, blazing; the eye stays a little swollen while the wand cools down.
 */
public class MonolithWandRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    private static final float SCALE = 0.63f;
    /** Ticks of the recoil after a shot. */
    private static final float KICK = 9f;
    @Nullable private GearModel model;

    private GearModel model() {
        if (model == null) {
            model = new GearModel(GearLayers.MONOLITH_WAND, "monolith_wand", GearModel.vanilla("textures/block/crying_obsidian.png"));
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 16 x 16 icon in slots (docs/ROUND_2.md section 2)
            WeaponIcons.draw(WeaponIcons.MONOLITH_WAND, stack, mode, pose, buffers, light, overlay);
            return;
        }
        GearModel m = model();
        Minecraft mc = Minecraft.getInstance();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float now = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        LocalPlayer player = mc.player;
        float cooldown = player == null ? 0f : player.getCooldowns().getCooldownPercent(stack.getItem(), partial);
        float since = cooldown > 0f ? (1f - cooldown) * MonolithWandItem.COOLDOWN : Float.MAX_VALUE;
        // the blast: 1 at the shot, easing out over the kick
        float blast = since < KICK ? (1f - since / KICK) * (1f - since / KICK) : 0f;
        m.model.reset();
        m.loop("idle", now / 20f);
        if (cooldown > 0f) {   // just fired: the eye is still blazing, the cage flared open
            float s = 1f + 0.3f * cooldown + 0.35f * blast;
            m.model.get("eye").ifPresent(p -> {
                p.xScale *= s;
                p.yScale *= s;
                p.zScale *= s;
            });
            float open = 1f + 0.3f * blast;
            m.model.get("head").ifPresent(p -> {
                p.xScale *= open;
                p.zScale *= open;
            });
        }
        pose.pushPose();
        pose.translate(3f / 16f, 3f / 16f, 8f / 16f);
        float kick = mode.firstPerson() ? blast : 0f;
        if (kick > 0f) {   // the recoil: the staff jerks up toward upright and back toward the player, then settles
            float jolt = Mth.sin(kick * Mth.PI * 0.5f);
            pose.translate(0f, -0.06f * jolt, 0.05f * jolt);
            pose.mulPose(Axis.XP.rotationDegrees(-14f * jolt));
        }
        pose.mulPose(Axis.ZP.rotationDegrees(-45f + 22f * kick));
        pose.scale(SCALE, -SCALE, -SCALE);
        m.drawModelSpace(pose, buffers, light, overlay, stack.hasFoil(), 0xFFFFFFFF);
        pose.popPose();
    }
}
