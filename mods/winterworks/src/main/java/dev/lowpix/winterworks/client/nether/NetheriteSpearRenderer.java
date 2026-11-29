package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.nether.NetheriteSpearItem;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The Netherite Spear: the lowpix model {@code netherite_spear} in 3D in the hands, on the ground and in item frames, its
 * grip at the item origin and the blade up, posed by the item model's display transforms (held like the vanilla trident:
 * tools/data_weapons.py), and its 16 x 16 icon in slots (client.weapons.WeaponIcons, docs/ROUND_2.md section 2). The
 * pennant flutters (its {@code idle} clip).
 *
 * <p>In first person: drawn back (vanilla's trident pose while the use key is held), the spear trembles once the thrust
 * is charged and the pennant streams; the thrust (the start of its cooldown) drives it forward along its length and
 * draws it back.
 */
public class NetheriteSpearRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** Ticks of the thrust: out in the first third, back over the rest. */
    private static final float THRUST = 7f;
    private WWModel<Entity> model;

    private WWModel<Entity> model() {
        if (model == null) {
            model = new WWModel<>(Minecraft.getInstance().getEntityModels().bakeLayer(NetherClient.NETHERITE_SPEAR), "netherite_spear");
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 16 x 16 icon in slots (docs/ROUND_2.md section 2)
            WeaponIcons.draw(WeaponIcons.NETHERITE_SPEAR, stack, mode, pose, buffers, light, overlay);
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        WWModel<Entity> m = model();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float time = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        LocalPlayer player = mc.player;
        float thrust = 0f, tremble = 0f;
        boolean charged = false;
        if (mode.firstPerson() && player != null) {
            charged = player.isUsingItem() && player.getUseItem() == stack && player.getTicksUsingItem() >= NetheriteSpearItem.CHARGE_TICKS;
            float cooldown = player.getCooldowns().getCooldownPercent(stack.getItem(), partial);
            float since = (1f - cooldown) * NetheriteSpearItem.COOLDOWN;
            if (cooldown > 0f && since < THRUST) {
                float u = since / THRUST;
                thrust = u < 0.3f ? Mth.sin(u / 0.3f * Mth.HALF_PI) : 1f - (u - 0.3f) / 0.7f * ((u - 0.3f) / 0.7f) * (3f - 2f * (u - 0.3f) / 0.7f);
            }
            if (charged) {
                tremble = 1f;
            }
        }
        m.reset();
        m.clip("idle", (time / 20f * (charged ? 2.5f : 1f)) % 2f);
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);
        if (thrust > 0f) {   // along the shaft, toward the blade
            pose.translate(0f, 0.55f * thrust, 0f);
        }
        if (tremble > 0f) {   // charged: a fine shiver, ready to strike
            pose.translate(0.008f * Mth.sin(time * 4.1f), 0.006f * Mth.sin(time * 5.3f + 1f), 0.008f * Mth.cos(time * 3.7f));
        }
        pose.scale(1f, -1f, -1f);
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        m.renderToBuffer(pose, ItemRenderer.getFoilBufferDirect(buffers, base, false, stack.hasFoil()), light, overlay, 0xFFFFFFFF);
        pose.popPose();
    }
}
