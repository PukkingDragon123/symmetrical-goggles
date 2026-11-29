package dev.lowpix.winterworks.client.endboss;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndParticles;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;

/**
 * Client side of the Living End's bosses (docs/END_UPDATE.md sections 5, 10, 11): the eclipse (sky, light, fog,
 * motes, sounds), the Monolith's renderer and its aura particles, the dragon's light beam and its second pair of wings
 * (mixin.client.endboss.DragonModelMixin), and the dev screenshot harness (EndBossShots).
 */
public final class EndBossClient {
    public static final ModelLayerLocation MONOLITH_LAYER = new ModelLayerLocation(Winterworks.id("monolith"), "main");
    public static final ModelLayerLocation MONOLITH_HAND_LAYER = new ModelLayerLocation(Winterworks.id("monolith_hand"), "main");

    private EndBossClient() {}

    public static void init() {
        for (ModelLayerLocation layer : new ModelLayerLocation[]{MONOLITH_LAYER, MONOLITH_HAND_LAYER}) {
            EntityModelLayerRegistry.registerModelLayer(layer, () -> {
                try {
                    return LowpixGeometry.layer(Winterworks.MOD_ID, layer.getModel().getPath());
                } catch (RuntimeException e) {   // the model isn't exported: the renderers draw nothing (and say so)
                    return LayerDefinition.create(new MeshDefinition(), 16, 16);
                }
            });
        }
        EntityRendererRegistry.register(EndEntities.MONOLITH, MonolithRenderer::new);
        EntityRendererRegistry.register(EndEntities.MONOLITH_HAND, MonolithHandRenderer::new);
        EntityRendererRegistry.register(EndEntities.DRAGON_LIGHT_BEAM, DragonLightBeamRenderer::new);
        EntityRendererRegistry.register(EndEntities.MONOLITH_VENOM, MonolithVenomRenderer::new);
        ParticleFactoryRegistry.getInstance().register(EndParticles.ECLIPSE_MOTE, EclipseMoteParticle.Provider::new);
        ParticleFactoryRegistry.getInstance().register(EndParticles.MONOLITH_MOTE, MonolithAuraParticle.MoteProvider::new);
        ParticleFactoryRegistry.getInstance().register(EndParticles.MONOLITH_HAZE, MonolithAuraParticle.HazeProvider::new);
        EclipseClient.init();
        EndBossShots.init();
        MonolithShots.init();
    }
}
