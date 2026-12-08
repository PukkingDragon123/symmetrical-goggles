package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.endboss.DragonLightBeamRenderer;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.endgear.ObsidianShieldItem;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Predicate;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The Obsidian Shield and the Monolith Bulwark in 3D (docs/END_UPDATE.md sections 9 and 18), in slots too at
 * vanilla's shield angle (client.weapons.WeaponIcons#gui). Both are authored on the vanilla ShieldModel's layout and drawn where vanilla's
 * BEWLR draws the shield; the item models' display transforms (vanilla shield.json and shield_blocking.json, the
 * "blocking" override) hold them like a shield.
 *
 * <p>They are alive in the hand, driven by the holder's state (the local player: first and third person):
 * <ul>
 * <li>idle (both): the eye looks about and blinks slowly, the seams breathe violet energy (the Obsidian Shield's
 *     lighter); it surges through them as the shield comes up, when a blow lands and on the shockwave;</li>
 * <li>raised to block (the Bulwark, clip {@code block}): its gauntlets clench round the rim, its eye opens wide and
 *     blazes;</li>
 * <li>taking a hit (the Bulwark, clip {@code flex}): a flash ripples down the seams course by course and the gauntlets
 *     flex. The hit is the holder's hurt time, or a blow its shield stopped (entity event 29, which
 *     mixin.endgear.client.ShieldHitMixin records in {@link #blocked});</li>
 * <li>the sneak-block shockwave (when its cooldown starts): the Obsidian Shield slams forward with its eye wide; the
 *     Bulwark's plates part (clip {@code burst}) and violet energy bursts out of its seams;</li>
 * <li>the Bulwark's crystal studs shimmer.</li>
 * </ul>
 */
public class ObsidianShieldRenderer implements BuiltinItemRendererRegistry.DynamicItemRenderer {
    /** Ticks of the slam and the burst. */
    private static final float SLAM = 10f, BURST = 12f, HIT = 10f;
    /** When each entity's shield last stopped a blow (client ticks; filled by mixin.endgear.client.ShieldHitMixin). */
    public static final Map<LivingEntity, Integer> blocked = new WeakHashMap<>();

    private final ModelLayerLocation layer;
    private final String name, eye;
    private final ResourceLocation icon;
    private final boolean bulwark;
    @Nullable private GearModel model;

    /** The Obsidian Shield. */
    public ObsidianShieldRenderer() {
        this(GearLayers.OBSIDIAN_SHIELD, "obsidian_shield", WeaponIcons.OBSIDIAN_SHIELD, "eye");
    }

    /** A shield on the same layout (the Monolith Bulwark: model monolith_bulwark, its gem eye `eye`). */
    public ObsidianShieldRenderer(ModelLayerLocation layer, String name, ResourceLocation icon, String eye) {
        this.layer = layer;
        this.name = name;
        this.icon = icon;
        this.eye = eye;
        this.bulwark = name.equals("monolith_bulwark");
    }

    /** A shield stopped a blow aimed at `e` (client). */
    public static void onBlocked(LivingEntity e) {
        blocked.put(e, e.tickCount);
    }

    private GearModel model() {
        if (model == null) {
            model = new GearModel(layer, name, GearModel.vanilla("textures/block/obsidian.png"));
        }
        return model;
    }

    /** The local player when it holds this very stack, else null (other holders show only the idle). */
    @Nullable
    private static LocalPlayer holder(ItemStack stack) {
        LocalPlayer p = Minecraft.getInstance().player;
        return p != null && (p.getMainHandItem() == stack || p.getOffhandItem() == stack) ? p : null;
    }

    @Override
    public void render(ItemStack stack, ItemDisplayContext mode, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        if (mode == ItemDisplayContext.GUI) {   // the 3D shield in slots too, at vanilla's shield angle
            if (!WeaponIcons.gui(name, WeaponIcons.SHIELD, 0.98f, pose, buffers,
                    (p, b) -> render(stack, ItemDisplayContext.NONE, p, b, light, overlay))) {
                WeaponIcons.draw(icon, stack, mode, pose, buffers, light, overlay);
            }
            return;
        }
        GearModel m = model();
        Minecraft mc = Minecraft.getInstance();
        float partial = mc.getTimer().getGameTimeDeltaPartialTick(false);
        float now = (mc.level == null ? 0 : mc.level.getGameTime()) + partial;
        LocalPlayer holder = holder(stack);
        // the states: raised, hit, the shockwave (time since its cooldown started)
        float raise = 0f, rise = 0f, hit = -1f, since = -1f;
        if (holder != null) {
            if (holder.isUsingItem() && holder.getUseItem() == stack) {
                float t = holder.getTicksUsingItem() + partial;
                raise = Mth.clamp(t / 5f, 0f, 1f);
                rise = Mth.clamp(1f - t / 12f, 0f, 1f);   // the energy surges through the seams as it comes up
            }
            Integer b = blocked.get(holder);
            float sinceBlock = b == null ? 99f : holder.tickCount - b + partial;
            float sinceHurt = holder.hurtTime > 0 ? 10 - holder.hurtTime + partial : 99f;
            float h = Math.min(sinceBlock, sinceHurt);
            hit = h < HIT ? h : -1f;
            float cooldown = holder.getCooldowns().getCooldownPercent(stack.getItem(), partial);
            if (cooldown > 0f) {
                since = (1f - cooldown) * ObsidianShieldItem.SHOCKWAVE_COOLDOWN;
            }
        }
        float slam = 0f;
        if (mode.firstPerson() && since >= 0 && since < SLAM && !bulwark) {
            float u = since / SLAM;
            slam = u < 0.25f ? u / 0.25f : (1f - u) / 0.75f * Mth.cos((u - 0.25f) * 9f);   // out fast, a springy return
        }
        float burst = bulwark && since >= 0 && since < BURST ? since / BURST : -1f;
        m.model.reset();
        m.loop("idle", now / 20f);
        if (raise > 0f) {
            m.at("block", raise);
        }
        if (hit >= 0f) {
            m.at("flex", hit / HIT);
        }
        if (burst >= 0f) {
            m.at("burst", burst);
        }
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
        if (burst >= 0f) {   // the Bulwark kicks forward as its plates part
            float k = Mth.sin(Mth.clamp(burst * 2.5f, 0f, 1f) * Mth.PI);
            pose.translate(0f, 0f, 0.12f * k);
        }
        // energy bursting out of the seams: drawn in item space, on the face (the plate faces +Z here)
        if (burst >= 0f) {
            energy(pose, buffers, burst, now);
        }
        pose.scale(1f, -1f, -1f);   // the BEWLR shield space: vanilla draws its ShieldModel here
        float surge = 1.3f * rise * raise + 1.6f * Math.abs(slam);
        dead = dev.lowpix.winterworks.endgear.EndPower.depleted(stack);   // Depleted: dull, its glow gone
        draw(m, pose, buffers, light, overlay, stack.hasFoil(), now, raise, hit, burst, surge);
        pose.popPose();
    }

    /** The stack being drawn is Depleted. */
    private boolean dead;

    private void draw(GearModel m, PoseStack pose, MultiBufferSource buffers, int light, int overlay, boolean foil, float now,
                      float raise, float hit, float burst, float surge) {
        RenderType base = RenderType.entityCutoutNoCull(m.texture);
        VertexConsumer vc = foil ? ItemRenderer.getFoilBufferDirect(buffers, base, false, true) : buffers.getBuffer(base);
        m.model.renderToBuffer(pose, vc, light, overlay, dead ? MonolithWandRenderer.DULL : 0xFFFFFFFF);
        if (m.glow == null || dead) {
            return;
        }
        VertexConsumer g = buffers.getBuffer(RenderType.eyes(m.glow));
        float boom = burst >= 0f ? 1.2f * (1f - burst) : 0f;
        float flash = hit >= 0f ? 1f - hit / HIT : 0f;
        if (!bulwark) {   // the Obsidian Shield: its seams breathe, lighter; they surge on the block, a blow, the shockwave
            emit(m, pose, g, n -> true, 0.78f + 0.22f * Mth.sin(now * 0.09f) + 0.3f * raise + surge + 1.2f * flash);
            return;
        }
        boom += surge;
        // the Bulwark: the seams course by course (a breath climbing them; a hit's flash ripples down them)
        for (int k = 0; k < 5; k++) {
            float v = 0.62f + 0.22f * Mth.sin(now * 0.1f - k * 0.7f) + 0.2f * raise + boom;
            if (hit >= 0f) {
                v += 1.6f * Math.max(0f, 1f - Math.abs(hit * 0.9f - k)) * (1f - hit / HIT) + 0.3f * (1f - hit / HIT);
            }
            String seam = "seam_" + k;
            emit(m, pose, g, n -> n.equals(seam), v);
        }
        float gv = 0.7f + 0.2f * Mth.sin(now * 0.13f) + 0.4f * raise + boom + 0.8f * flash;
        emit(m, pose, g, n -> n.startsWith("seam_g_"), gv);
        for (int k = 0; k < 3; k++) {   // the crystal studs shimmer, out of step
            int kk = k;
            float s = Mth.sin(now * 0.37f + k * 2.1f);
            emit(m, pose, g, n -> n.startsWith("stud_") && Integer.parseInt(n.substring(5)) % 3 == kk, 0.55f + 0.6f * s * s + boom);
        }
        emit(m, pose, g, n -> n.equals("eye_iris"), 0.9f + 0.9f * raise + 0.1f * Mth.sin(now * 0.2f) + boom + 0.6f * flash);
        emit(m, pose, g, n -> !n.startsWith("seam_") && !n.startsWith("stud_") && !n.equals("eye_iris"),
                0.85f + 0.15f * Mth.sin(now * 0.07f) + boom * 0.5f + 0.5f * flash);
    }

    /** Draws the parts `keep` picks from the glow texture at brightness `v` (above 1, drawn again, hotter). */
    private static void emit(GearModel m, PoseStack pose, VertexConsumer g, Predicate<String> keep, float v) {
        m.model.mask(keep);
        for (float left = Math.min(v, 2.5f); left > 0.01f; left -= 1f) {
            int c = (int) (Mth.clamp(left, 0f, 1f) * 255);
            m.model.renderToBuffer(pose, g, 0xF000F0, OverlayTexture.NO_OVERLAY, 0xFF000000 | c << 16 | c << 8 | c);
        }
        m.model.unmask();
    }

    /** The shockwave's violet energy pouring out between the parting plates and off the eye (item space). */
    private static void energy(PoseStack pose, MultiBufferSource buffers, float burst, float now) {
        VertexConsumer vc = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        Vector3f cam = new Vector3f(0f, 0f, 10f);   // the face looks along +Z here
        float fade = (1f - burst) * (1f - burst);
        Vector3f eyeAt = new Vector3f(0f, -0.09f, 0.24f);
        DragonLightBeamRenderer.flare(vc, m, eyeAt, cam, 0.25f + 0.9f * burst, 230, 150, 255, (int) (230 * fade));
        DragonLightBeamRenderer.flare(vc, m, eyeAt, cam, 0.12f + 0.3f * burst, 255, 240, 255, (int) (220 * fade));
        Vector3f back = new Vector3f(0f, -0.09f, -0.14f), camBack = new Vector3f(0f, 0f, -10f);   // and behind it, seen in first person
        DragonLightBeamRenderer.flare(vc, m, back, camBack, 0.2f + 0.6f * burst, 230, 150, 255, (int) (200 * fade));
        for (int i = 0; i < 8; i++) {   // shafts of light out along the seams
            float a = i * Mth.TWO_PI / 8 + now * 0.02f, r = 0.15f + 0.55f * burst;
            Vector3f p = new Vector3f(Mth.cos(a) * r * 0.5f, -0.09f + Mth.sin(a) * r, 0.2f);
            DragonLightBeamRenderer.flare(vc, m, p, cam, 0.1f + 0.15f * burst, 200, 110, 255, (int) (170 * fade));
        }
    }
}
