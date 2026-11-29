package dev.lowpix.winterworks.client.nether;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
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
 * The Withered Javelin in 3D: its own model ({@code withered_javelin}, examples/src/withered_javelin.py: a glowing
 * blaze-rod haft wrapped in the Gilded Binding, a gold cage round a soul flame with gold-edged crimson ribbons, a
 * wither-skull socket and a wither-black netherite blade with gold trim, soul-fire runes and a soul-fire edge) in the
 * hands, on the ground and in item frames, its grip at the item origin and the blade up, posed by the item model's
 * display transforms (tools/data_weapons.py; while it is charged in third person the `winterworks:throwing` override
 * lays it over the shoulder, point forward). In slots it is the same 3D model laid on the diagonal (WeaponIcons#gui), hotter
 * with Soul Heat; its flat 16 x 16 icon (examples/src/winterworks_icons16.py) is the particle and fallback.
 *
 * <p>Two emissive passes over the model's glow layer: the blaze rod smoulders with a slow uneven flicker, and the soul
 * fire (the blade's edge and runes, the skull's eyes, the caged flame) burns brighter per Soul Heat stack, the caged
 * flame swelling too. Soul Heat also casts soul-fire teal light over the head, stronger per stack, pulsing once a
 * charge is full. First person: the charge draws it back (vanilla's trident pose), it trembles and the ribbons stream
 * once full; the jab drives it straight forward along its length (no sword arc: mixin.client.JavelinHandMixin); a
 * recalled javelin spins into the hand as it is caught.
 */
public class WitheredJavelinRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** The parts whose glow is soul fire (the rest of the glow layer is the blaze rod's). */
    static final Set<String> SOUL = Set.of("blade", "midrib", "skull", "soul_core", "flame_a", "flame_b");
    /** The parts that take Soul Heat's teal light (no gold: teal light over gold reads green). */
    static final Set<String> HEAD = Set.of("blade", "midrib", "soul_core", "flame_a", "flame_b");
    private static final int FULL_BRIGHT = 0xF000F0;
    @Nullable private static WWModel<Entity> model;

    static WWModel<Entity> model() {
        if (model == null) {
            model = new WWModel<>(Minecraft.getInstance().getEntityModels().bakeLayer(NetherClient.WITHERED_JAVELIN), "withered_javelin");
        }
        return model;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        Minecraft mc = Minecraft.getInstance();
        int heat = mc.level == null ? 0 : Javelin.heat(stack, mc.level);
        if (mode == ItemDisplayContext.GUI) {   // the 3D javelin in slots too, laid on the diagonal (its heat shows)
            if (!WeaponIcons.gui("withered_javelin", WeaponIcons.SPEAR, 1.0f, pose, buffers,
                    (p, b) -> render(stack, ItemDisplayContext.NONE, p, b, light, overlay))) {
                WeaponIcons.draw(WeaponIcons.WITHERED_JAVELIN, stack, mode, pose, buffers, light, overlay);
            }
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
        pose(m, (time / 20f * (full ? 2.6f : 1f)) % 2f, heat, full ? 1f : 0f, time);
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
     * Poses the model: the `idle` clip at `seconds` (the ribbons stream, the soul flame flickers), and the caged flame
     * swollen by `heat` Soul Heat stacks (more while `pulse`, 0-1, is up).
     */
    static void pose(WWModel<Entity> m, float seconds, int heat, float pulse, float time) {
        m.reset();
        m.clip("idle", seconds);
        if (heat > 0 || pulse > 0f) {
            float k = 1f + 0.12f * heat + 0.08f * pulse * (0.5f + 0.5f * Mth.sin(time * 0.9f));
            m.get("soul_flame").ifPresent(p -> {
                p.xScale *= k;
                p.yScale *= k;
                p.zScale *= k;
            });
        }
    }

    /**
     * The model in Minecraft model space: base (with the enchantment glint if `stack` has foil), its emissive blaze and
     * soul fire, then the head's Soul Heat light (`heat` stacks; `pulse` 0-1 brightens it).
     */
    static void draw(WWModel<Entity> m, ItemStack stack, PoseStack pose, MultiBufferSource buffers, int light, int overlay, int heat,
                     float pulse, float time) {
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        m.renderToBuffer(pose, ItemRenderer.getFoilBufferDirect(buffers, base, false, stack.hasFoil()), light, overlay, 0xFFFFFFFF);
        emissive(m, pose, buffers, heat, pulse, time);
        glow(m, pose, buffers, heat, pulse, time, false);
    }

    /**
     * The glow layer, full bright and additive: the blaze rod's core, ember bands and specks with a slow, uneven
     * smoulder; the soul fire steady when cold and brighter per Soul Heat stack (a second pass pushes it white-hot).
     */
    static void emissive(WWModel<Entity> m, PoseStack pose, MultiBufferSource buffers, int heat, float pulse, float time) {
        if (!m.hasGlow) {
            return;
        }
        VertexConsumer vc = buffers.getBuffer(RenderType.eyes(m.glowTexture));
        float blaze = 0.7f + 0.15f * Mth.sin(time * 0.29f) + 0.1f * Mth.sin(time * 0.83f + 1.7f);
        m.mask(n -> !SOUL.contains(n));
        m.renderToBuffer(pose, vc, FULL_BRIGHT, OverlayTexture.NO_OVERLAY, grey(blaze));
        float soul = Math.min(1f, 0.62f + 0.13f * heat + 0.15f * pulse) * (0.92f + 0.08f * Mth.sin(time * 0.6f));
        m.mask(SOUL::contains);
        m.renderToBuffer(pose, vc, FULL_BRIGHT, OverlayTexture.NO_OVERLAY, grey(soul));
        if (heat > 0) {
            float hot = Math.min(1f, 0.2f * heat + 0.25f * pulse) * (0.8f + 0.2f * Mth.sin(time * 1.3f + 0.4f));
            m.renderToBuffer(pose, vc, FULL_BRIGHT, OverlayTexture.NO_OVERLAY, grey(hot));
        }
        m.unmask();
    }

    private static int grey(float k) {
        int v = (int) (255 * Mth.clamp(k, 0f, 1f));
        return 0xFF000000 | v << 16 | v << 8 | v;
    }

    /** Soul-fire light over the head (or the whole javelin when it burns), additive, full bright. */
    static void glow(WWModel<Entity> m, PoseStack pose, MultiBufferSource buffers, int heat, float pulse, float time, boolean whole) {
        if (heat <= 0 && !whole) {
            return;
        }
        float k = Math.min(1f, 0.22f + 0.18f * heat + 0.25f * pulse * (0.6f + 0.4f * Mth.sin(time * 0.9f)));
        k *= 0.9f + 0.1f * Mth.sin(time * 0.37f + 1.3f);
        int r = (int) (40 * k), g = (int) (205 * k), b = (int) (215 * k);
        if (!whole) {
            m.mask(HEAD::contains);
        }
        m.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(m.texture)), FULL_BRIGHT, OverlayTexture.NO_OVERLAY,
                0xFF000000 | r << 16 | g << 8 | b);
        m.unmask();
    }
}
