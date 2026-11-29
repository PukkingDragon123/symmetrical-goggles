package dev.lowpix.winterworks.client.weapons;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.resource.ResourceManagerHelper;
import net.fabricmc.fabric.api.resource.SimpleSynchronousResourceReloadListener;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Quaternionf;

import java.util.HashMap;
import java.util.Map;

/**
 * The weapons in slots (the user: "Weapons etc. use 3D models", in the inventory too). Every weapon, shield, launcher
 * and elixir draws its own 3D lowpix model in the GUI, turned three-quarters like a vanilla block or shield and sized to
 * fill the slot: {@link #gui} measures the model once in that view (its vertices, as the renderer's own layout
 * places them) and scales and centres it so its larger on-screen side spans {@code fill} of the 16 px slot.
 *
 * <p>The flat 16 x 16 texture of each one is only its particle, and the slot's fallback while a 3D export is missing
 * (the item model {@code <name>_icon}, drawn by {@link #draw}).
 */
public final class WeaponIcons {
    public static final ResourceLocation FANG_DAGGER = icon("fang_dagger");
    public static final ResourceLocation WITHERED_JAVELIN = icon("withered_javelin");
    public static final ResourceLocation MONOLITH_WAND = icon("monolith_wand");
    public static final ResourceLocation OBSIDIAN_SHIELD = icon("obsidian_shield");
    public static final ResourceLocation MONOLITH_BULWARK = icon("monolith_bulwark");
    public static final ResourceLocation SNOWBALL_LAUNCHER = icon("snowball_launcher");
    public static final ResourceLocation LIONFISH_DART = icon("lionfish_dart");

    // ------------------------------------------------------------------ the slot views (applied to item space)
    /** A blade laid along the sprite diagonal (grip low left, point up right), turned to show its depth. */
    public static final Quaternionf BLADE = view(14f, -30f, 0f, 0f);
    /** A spear stood upright (grip at the bottom): laid on the diagonal first, then turned like a blade. */
    public static final Quaternionf SPEAR = view(14f, -30f, 0f, -45f);
    /** Vanilla's shield in the GUI (item/shield.json: 15, -25, -5). */
    public static final Quaternionf SHIELD = view(15f, -25f, -5f, 0f);
    /** A gun with its muzzle toward -Z (first-person forward): side on, muzzle to the right and a little up. */
    public static final Quaternionf GUN = new Quaternionf().rotateZ(14f * Mth.DEG_TO_RAD).rotateX(18f * Mth.DEG_TO_RAD)
            .rotateY(-62f * Mth.DEG_TO_RAD);
    /** A bottle stood upright, its label toward +Z: three-quarters from above, label first. */
    public static final Quaternionf BOTTLE = view(22f, -32f, 0f, 0f);

    private static final Map<String, Fit> FITS = new HashMap<>();

    private record Fit(float scale, float cx, float cy, float cz) {}

    /** Draws a layout (item space, 0..1) on the pose. */
    @FunctionalInterface
    public interface Layout {
        void draw(PoseStack pose, MultiBufferSource buffers);
    }

    private WeaponIcons() {}

    private static ResourceLocation icon(String weapon) {
        return Winterworks.id("item/" + weapon + "_icon");
    }

    /** rotationXYZ(x, y, z) as an item display transform does, applied after a turn of `roll` degrees about Z. */
    private static Quaternionf view(float x, float y, float z, float roll) {
        return new Quaternionf().rotationXYZ(x * Mth.DEG_TO_RAD, y * Mth.DEG_TO_RAD, z * Mth.DEG_TO_RAD)
                .rotateZ(roll * Mth.DEG_TO_RAD);
    }

    static void init() {
        ModelLoadingPlugin.register(ctx -> ctx.addModels(FANG_DAGGER, WITHERED_JAVELIN, MONOLITH_WAND, OBSIDIAN_SHIELD,
                MONOLITH_BULWARK, SNOWBALL_LAUNCHER, LIONFISH_DART));
        ResourceManagerHelper.get(PackType.CLIENT_RESOURCES).registerReloadListener(new SimpleSynchronousResourceReloadListener() {
            @Override
            public ResourceLocation getFabricId() {
                return Winterworks.id("gui_model_fits");
            }

            @Override
            public void onResourceManagerReload(ResourceManager manager) {
                synchronized (FITS) {
                    FITS.clear();   // the models are baked again: measure them again
                }
            }
        });
    }

    /**
     * Draws `layout` in a slot as a 3D model: `view` turns it about the item's centre, then it is scaled and centred so
     * its larger on-screen side spans `fill` of the slot (1 = the full 16 px). `key` names the measurement (one per
     * item and view). Returns false, drawing nothing, while the layout draws nothing (its model is missing).
     */
    public static boolean gui(String key, Quaternionf view, float fill, PoseStack pose, MultiBufferSource buffers, Layout layout) {
        Fit fit;
        synchronized (FITS) {
            fit = FITS.get(key);
        }
        if (fit == null) {
            fit = measure(view, fill, layout);
            if (fit == null) {
                return false;
            }
            synchronized (FITS) {
                FITS.put(key, fit);
            }
        }
        pose.pushPose();
        pose.translate(0.5f, 0.5f, 0.5f);
        pose.scale(fit.scale, fit.scale, fit.scale);
        pose.translate(-fit.cx, -fit.cy, -fit.cz);
        pose.mulPose(view);
        pose.translate(-0.5f, -0.5f, -0.5f);
        layout.draw(pose, buffers);
        pose.popPose();
        return true;
    }

    /** The view's bounds of every vertex the layout draws; null if it draws none. */
    private static Fit measure(Quaternionf view, float fill, Layout layout) {
        Bounds b = new Bounds();
        PoseStack p = new PoseStack();
        p.mulPose(view);
        p.translate(-0.5f, -0.5f, -0.5f);
        layout.draw(p, type -> b);
        if (b.count == 0) {
            return null;
        }
        float w = b.max[0] - b.min[0], h = b.max[1] - b.min[1];
        float scale = fill / Math.max(1e-4f, Math.max(w, h));
        return new Fit(scale, (b.min[0] + b.max[0]) / 2f, (b.min[1] + b.max[1]) / 2f, (b.min[2] + b.max[2]) / 2f);
    }

    /** A vertex sink that only keeps the bounds of the positions it is given. */
    private static final class Bounds implements VertexConsumer {
        final float[] min = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE};
        final float[] max = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
        int count;

        @Override
        public VertexConsumer addVertex(float x, float y, float z) {
            float[] v = {x, y, z};
            for (int i = 0; i < 3; i++) {
                min[i] = Math.min(min[i], v[i]);
                max[i] = Math.max(max[i], v[i]);
            }
            count++;
            return this;
        }

        @Override
        public VertexConsumer setColor(int r, int g, int b, int a) {
            return this;
        }

        @Override
        public VertexConsumer setUv(float u, float v) {
            return this;
        }

        @Override
        public VertexConsumer setUv1(int u, int v) {
            return this;
        }

        @Override
        public VertexConsumer setUv2(int u, int v) {
            return this;
        }

        @Override
        public VertexConsumer setNormal(float x, float y, float z) {
            return this;
        }
    }

    /**
     * The fallback while a weapon's 3D model is missing: its flat icon. The pose is the item's own 0..1 space, as a
     * BuiltinItemRenderer gets it; in a slot the icon fills it like a vanilla item, elsewhere it stands where the 3D
     * model would.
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
