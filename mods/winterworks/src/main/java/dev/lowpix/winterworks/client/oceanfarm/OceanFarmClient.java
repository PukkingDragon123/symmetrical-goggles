package dev.lowpix.winterworks.client.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.oceanfarm.PearlCompassItem;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import dev.lowpix.winterworks.registry.OceanFarmParticles;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.item.v1.ItemTooltipCallback;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ArmorRenderer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.ChatFormatting;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.item.CompassItemPropertyFunction;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;

/**
 * Client side of the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13): the crab's renderer, the
 * Pearl Compass's needle (vanilla's compass angle, aimed at its target), the necklace worn, the render layers (cut-out
 * models, translucent frosted glass, the enriched farmland's speckled overlay), the particles, the item tips and the
 * dev screenshot harness (OceanFarmShots).
 */
public final class OceanFarmClient {
    public static final ModelLayerLocation HERMIT_CRAB = layer("hermit_crab");

    private OceanFarmClient() {}

    public static void init() {
        EntityRendererRegistry.register(OceanFarmEntities.HERMIT_CRAB, HermitCrabRenderer::new);
        ItemProperties.register(OceanFarmItems.PEARL_COMPASS, ResourceLocation.withDefaultNamespace("angle"),
                new CompassItemPropertyFunction((level, stack, entity) -> PearlCompassItem.aim(stack)));
        ArmorRenderer.register(new NecklaceRenderer(), OceanFarmItems.PEARL_NECKLACE);
        BlockRenderLayerMap map = BlockRenderLayerMap.INSTANCE;
        for (Block b : new Block[]{OceanFarmBlocks.OYSTER_CLUSTER, OceanFarmBlocks.PEARL_SPRINKLER, OceanFarmBlocks.CRAB_BURROW,
                OceanFarmBlocks.MOON_SHELL, OceanFarmBlocks.CONCH_SHELL, OceanFarmBlocks.TURBAN_SHELL}) {
            map.putBlock(b, RenderType.cutout());
        }
        OceanFarmBlocks.SEA_GLASS.values().forEach(b -> map.putBlock(b, RenderType.cutout()));
        map.putBlock(OceanFarmBlocks.ENRICHED_FARMLAND, RenderType.cutoutMipped());
        OceanFarmBlocks.FROSTED_SEA_GLASS.values().forEach(b -> map.putBlock(b, RenderType.translucent()));
        OceanFarmBlocks.FROSTED_SEA_GLASS_PANE.values().forEach(b -> map.putBlock(b, RenderType.translucent()));
        map.putBlock(OceanFarmBlocks.GREENHOUSE_GLASS, RenderType.translucent());
        map.putBlock(OceanFarmBlocks.GREENHOUSE_GLASS_PANE, RenderType.translucent());
        ParticleFactoryRegistry particles = ParticleFactoryRegistry.getInstance();
        particles.register(OceanFarmParticles.FILTERED_WATER, s -> new OceanFarmParticle.Provider(s, OceanFarmParticle.Kind.GLINT));
        particles.register(OceanFarmParticles.SPRINKLER_MIST, s -> new OceanFarmParticle.Provider(s, OceanFarmParticle.Kind.MIST));
        particles.register(OceanFarmParticles.SPRINKLER_DROP, s -> new OceanFarmParticle.Provider(s, OceanFarmParticle.Kind.DROP));
        // a grey line of what it does under the names of the new things (lang: <item or block key>.tip)
        java.util.Set<net.minecraft.world.item.Item> ours = java.util.Set.copyOf(OceanFarmItems.tabOrder());
        ItemTooltipCallback.EVENT.register((stack, ctx, type, lines) -> {
            if (!ours.contains(stack.getItem())) {
                return;
            }
            String key = stack.getItem().getDescriptionId() + ".tip";
            if (net.minecraft.client.resources.language.I18n.exists(key)) {
                lines.add(Component.translatable(key).withStyle(ChatFormatting.GRAY));
            }
        });
        OceanFarmShots.init();
    }

    private static ModelLayerLocation layer(String name) {
        ModelLayerLocation loc = new ModelLayerLocation(Winterworks.id(name), "main");
        EntityModelLayerRegistry.registerModelLayer(loc, () -> {
            try {
                return LowpixGeometry.layer(Winterworks.MOD_ID, name);
            } catch (RuntimeException e) {   // a missing export must not crash the game: draw nothing instead
                Winterworks.LOG.error("model {} is missing: {}", name, e.getMessage());
                return LayerDefinition.create(new MeshDefinition(), 16, 16);
            }
        });
        return loc;
    }
}
