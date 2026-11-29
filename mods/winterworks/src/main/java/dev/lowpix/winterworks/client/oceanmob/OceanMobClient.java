package dev.lowpix.winterworks.client.oceanmob;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.registry.OceanEntities;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;

/**
 * Client side of the Tides & Treasures creatures (docs/OCEAN_UPDATE.md sections 3, 4, 12): the anglerfish and lionfish
 * renderers and the dev-only screenshot harness. Turtles keep vanilla's renderer, model and texture; hidden in their
 * shells they tuck in head and flippers (mixin.oceanmob.client.TurtleModelMixin).
 */
public final class OceanMobClient {
    public static final ModelLayerLocation ANGLERFISH = layer("anglerfish");
    public static final ModelLayerLocation ANGLERFISH_MALE = layer("anglerfish_male");
    public static final ModelLayerLocation LIONFISH = layer("lionfish");

    private OceanMobClient() {}

    public static void init() {
        EntityRendererRegistry.register(OceanEntities.ANGLERFISH, AnglerfishRenderer::new);
        EntityRendererRegistry.register(OceanEntities.LIONFISH, LionfishRenderer::new);
        OceanMobShots.init();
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
