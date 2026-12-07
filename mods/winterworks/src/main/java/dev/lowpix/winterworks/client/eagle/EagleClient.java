package dev.lowpix.winterworks.client.eagle;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.eagle.EagleEntity;
import dev.lowpix.winterworks.eagle.Eagles;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

/**
 * Client side of the eagles (docs/feathers/EAGLES.md): the eagle and chick models (lowpix exports), the renderer, the
 * nest's and eggs' cut-out render layer, and the Falconer's Glove: a 16 x 16 icon in slots and the blocky leather
 * gauntlet on the arm in first and third person (FalconersGloveRenderer; mixin.client.eagle raises the arm an eagle
 * perches on and draws the first-person gauntlet). EagleShots is the dev-only screenshot harness.
 */
public final class EagleClient {
    public static final ModelLayerLocation EAGLE = new ModelLayerLocation(Winterworks.id("eagle"), "main");
    public static final ModelLayerLocation EAGLE_CHICK = new ModelLayerLocation(Winterworks.id("eagle_chick"), "main");
    /** The glove's slot icon and the worn gauntlet (right arm, left arm): tools/data_eagle.py, winterworks_eagle_art.py. */
    public static final ResourceLocation GLOVE_ICON = Winterworks.id("item/falconers_glove_icon");
    public static final ResourceLocation GAUNTLET = Winterworks.id("item/falconers_glove_gauntlet");
    public static final ResourceLocation GAUNTLET_LEFT = Winterworks.id("item/falconers_glove_gauntlet_left");

    private EagleClient() {}

    public static void init() {
        layer(EAGLE, "eagle");
        layer(EAGLE_CHICK, "eagle_chick");
        EntityRendererRegistry.register(Eagles.EAGLE, EagleRenderer::new);
        BlockRenderLayerMap.INSTANCE.putBlocks(RenderType.cutout(), Eagles.EAGLE_NEST, Eagles.EAGLE_EGG_BLOCK);
        BuiltinItemRendererRegistry.INSTANCE.register(Eagles.FALCONERS_GLOVE, new FalconersGloveRenderer());
        ModelLoadingPlugin.register(ctx -> ctx.addModels(GLOVE_ICON, GAUNTLET, GAUNTLET_LEFT));
        EagleShots.init();
    }

    private static void layer(ModelLayerLocation loc, String model) {
        EntityModelLayerRegistry.registerModelLayer(loc, () -> {
            try {
                return LowpixGeometry.layer(Winterworks.MOD_ID, model);
            } catch (RuntimeException e) {   // a missing export must not crash the game: draw nothing instead
                Winterworks.LOG.error("model {} is missing: {}", model, e.getMessage());
                return LayerDefinition.create(new MeshDefinition(), 16, 16);
            }
        });
    }

    /** The eagle perched on `e` (a player), or null. */
    @Nullable
    public static EagleEntity perched(Entity e) {
        if (!(e instanceof Player p) || !p.isVehicle()) {
            return null;
        }
        for (Entity passenger : p.getPassengers()) {
            if (passenger instanceof EagleEntity eagle && eagle.isPerched() && eagle.perchArm() != null) {
                return eagle;
            }
        }
        return null;
    }

    /** The arm an eagle perches on, for raising it (null: none). */
    @Nullable
    public static HumanoidArm perchArm(LivingEntity e) {
        EagleEntity eagle = perched(e);
        return eagle == null ? null : eagle.perchArm();
    }
}
