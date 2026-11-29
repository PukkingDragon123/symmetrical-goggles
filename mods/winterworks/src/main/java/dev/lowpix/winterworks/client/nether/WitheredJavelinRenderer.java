package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.nether.Javelin;
import dev.lowpix.winterworks.nether.WitheredJavelinItem;
import java.util.Set;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;

/**
 * The Withered Javelin in 3D: the Withered Commander's old spear model ({@code netherite_spear}, examples/src/
 * netherite_spear.py: blackened netherite and gold, a leaf blade, a crimson pennant) in the hands, on the ground and in
 * item frames, its grip at the item origin and the blade up, posed by the item model's display transforms
 * (tools/data_weapons.py; while it is charged in third person the `winterworks:throwing` override lays it over the
 * shoulder, point forward). In slots it is vanilla's trident icon recoloured (WeaponIcons, tools/data_weapons.py), and
 * hotter with Soul Heat.
 *
 * <p>Soul Heat glows on the head: soul-fire teal light over the blade, lugs and collar, stronger per stack, pulsing
 * once a charge is full. First person: the charge draws it back (vanilla's trident pose), it trembles and the pennant
 * streams once full; the jab drives it straight forward along its length (no sword arc: mixin.client.JavelinHandMixin);
 * a recalled javelin spins into the hand as it is caught.
 */
public class WitheredJavelinRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** The parts that glow with Soul Heat. */
    static final Set<String> HEAD = Set.of("blade", "midrib", "lug_l", "lug_l_tip", "lug_r", "lug_r_tip", "socket", "collar");
    @Nullable private static WWModel<Entity> model;

    static WWModel<Entity> model() {
        if (model == null) {
            model = new WWModel<>(Minecraft.getInstance().getEntityModels().bakeLayer(NetherClient.NETHERITE_SPEAR), "netherite_spear");
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        Minecraft mc = Minecraft.getInstance();
        int heat = mc.level == null ? 0 : Javelin.heat(stack, mc.level);
        if (mode == ItemDisplayContext.GUI) {
            WeaponIcons.draw(WeaponIcons.javelin(heat), stack, mode, pose, buffers, light, overlay);
            return;
        }
        WWModel<Entity> m = model();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float time = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        LocalPlayer player = mc.player;
        boolean full = false;
        float jab = 0f, caught = 1f;
        if (mode.firstPerson() && player != null) {
            boolean charging = player.isUsingItem() && player.getUseItem() == stack;
            full = charging && player.getTicksUsingItem() >= WitheredJavelinItem.FULL_CHARGE;
            if (!charging && player.getMainHandItem() == stack) {
                jab = player.getAttackAnim(partial);
            }
            caught = JavelinClient.caughtProgress(partial);
        }
        m.reset();
        m.clip("idle", (time / 20f * (full ? 2.6f : 1f)) % 2f);
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);
        if (jab > 0f) {   // the jab: straight out along the shaft and back
            float k = jab < 0.35f ? Mth.sin(jab / 0.35f * Mth.HALF_PI) : 1f - Mth.square((jab - 0.35f) / 0.65f);
            pose.translate(0f, 0.75f * k, 0f);
        }
        if (full) {   // charged: a fine shiver, ready to fly
            pose.translate(0.008f * Mth.sin(time * 4.1f), 0.006f * Mth.sin(time * 5.3f + 1f), 0.008f * Mth.cos(time * 3.7f));
        }
        if (caught < 1f) {   // caught: it spins into the hand about its own length and settles
            float ease = 1f - (1f - caught) * (1f - caught) * (1f - caught);
            pose.translate(0f, 0.6f * (1f - ease), 0f);
            pose.mulPose(Axis.YP.rotationDegrees(540f * (1f - ease)));
        }
        pose.scale(1f, -1f, -1f);
        draw(m, stack, pose, buffers, light, overlay, heat, full ? 1f : 0f, time);
        pose.popPose();
    }

    /**
     * The model in Minecraft model space: base (with the enchantment glint if `stack` has foil), then the head's Soul
     * Heat glow (`heat` stacks; `pulse` 0-1 brightens it).
     */
    static void draw(WWModel<Entity> m, ItemStack stack, PoseStack pose, MultiBufferSource buffers, int light, int overlay, int heat,
                     float pulse, float time) {
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        m.renderToBuffer(pose, ItemRenderer.getFoilBufferDirect(buffers, base, false, stack.hasFoil()), light, overlay, 0xFFFFFFFF);
        glow(m, pose, buffers, heat, pulse, time, false);
    }

    /** Soul-fire light over the head (or the whole javelin when it burns), additive, full bright. */
    static void glow(WWModel<Entity> m, PoseStack pose, MultiBufferSource buffers, int heat, float pulse, float time, boolean whole) {
        if (heat <= 0 && !whole) {
            return;
        }
        float k = Math.min(1f, 0.28f + 0.22f * heat + 0.25f * pulse * (0.6f + 0.4f * Mth.sin(time * 0.9f)));
        k *= 0.9f + 0.1f * Mth.sin(time * 0.37f + 1.3f);
        int r = (int) (40 * k), g = (int) (205 * k), b = (int) (215 * k);
        if (!whole) {
            m.mask(HEAD::contains);
        }
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.texture)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                0xFF000000 | r << 16 | g << 8 | b);
        m.unmask();
    }
}
