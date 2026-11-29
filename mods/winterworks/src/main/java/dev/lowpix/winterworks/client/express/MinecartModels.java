package dev.lowpix.winterworks.client.express;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.express.RailSparks;
import java.util.LinkedHashMap;
import java.util.Map;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.AbstractMinecart;

/**
 * Round 2 (docs/ROUND_2.md section 4): every vanilla minecart gets a Winterworks model and VanillaCartRenderer in place
 * of vanilla's renderer. The models are lowpix exports (examples/src/winterworks_minecarts.py, density 2).
 */
public final class MinecartModels {
    private static final Map<String, ModelLayerLocation> LAYERS = new LinkedHashMap<>();

    private MinecartModels() {}

    static ModelLayerLocation layer(String kind) {
        return LAYERS.get(kind);
    }

    public static void init() {
        cart(EntityType.MINECART, "minecart");
        cart(EntityType.CHEST_MINECART, "chest_minecart");
        cart(EntityType.FURNACE_MINECART, "furnace_minecart");
        cart(EntityType.HOPPER_MINECART, "hopper_minecart");
        cart(EntityType.TNT_MINECART, "tnt_minecart");
        cart(EntityType.COMMAND_BLOCK_MINECART, "command_block_minecart");
        cart(EntityType.SPAWNER_MINECART, "spawner_minecart");
        ParticleFactoryRegistry.getInstance().register(RailSparks.RAIL_SPARK, RailSparkParticle.Provider::new);
    }

    private static <T extends AbstractMinecart> void cart(EntityType<T> type, String kind) {
        ModelLayerLocation layer = new ModelLayerLocation(Winterworks.id(kind), "main");
        LAYERS.put(kind, layer);
        EntityModelLayerRegistry.registerModelLayer(layer, () -> {
            try {
                return LowpixGeometry.layer(Winterworks.MOD_ID, kind);
            } catch (RuntimeException e) {   // a missing export must not crash the game
                Winterworks.LOG.error("minecart model {} is missing: {}", kind, e.getMessage());
                return LayerDefinition.create(new MeshDefinition(), 16, 16);
            }
        });
        EntityRendererRegistry.register(type, ctx -> new VanillaCartRenderer<>(ctx, kind));
    }
}
