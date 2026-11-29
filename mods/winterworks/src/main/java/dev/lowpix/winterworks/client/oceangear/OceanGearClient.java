package dev.lowpix.winterworks.client.oceangear;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.WWParticles;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ArmorRenderer;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.renderer.entity.ElderGuardianRenderer;
import net.minecraft.world.entity.EntityType;

/**
 * Client side of Tides & Treasures' gear and boss (docs/OCEAN_UPDATE.md sections 4-6, 11-12): the Elder Guardian boss's
 * effects layer on vanilla's own Elder Guardian renderer (ElderFxLayer; the elder looks exactly like vanilla's), its
 * bubbles and their particle, its prismarine shards, the Turtle Shell diving set, the Eye of the Ocean, and the
 * dev-only screenshot harness (OceanGearShots). Lionfish darts in flight are the 3D weapon model
 * (client.weapons.LionfishDartRenderer).
 */
public final class OceanGearClient {
    public static final ModelLayerLocation EYE_OF_THE_OCEAN = new ModelLayerLocation(Winterworks.id("eye_of_the_ocean"), "main");
    public static final ModelLayerLocation TURTLE_SHELL_ARMOR = new ModelLayerLocation(Winterworks.id("turtle_shell_armor"), "main");

    private OceanGearClient() {}

    public static void init() {
        layer(EYE_OF_THE_OCEAN, "eye_of_the_ocean");
        layer(TURTLE_SHELL_ARMOR, "turtle_shell_armor");
        LivingEntityFeatureRendererRegistrationCallback.EVENT.register((type, renderer, helper, ctx) -> {
            if (type == EntityType.ELDER_GUARDIAN && renderer instanceof ElderGuardianRenderer elder) {
                helper.register(new ElderFxLayer(elder));
            }
        });
        EntityRendererRegistry.register(OceanEntities.ELDER_BUBBLE, ElderBubbleRenderer::new);
        EntityRendererRegistry.register(OceanEntities.ELDER_SHARD, ElderShardRenderer::new);
        EntityRendererRegistry.register(OceanEntities.LIONFISH_DART,   // the 3D dart (docs/ROUND_2.md section 2)
                dev.lowpix.winterworks.client.weapons.LionfishDartRenderer.Projectile::new);
        BlockEntityRenderers.register(OceanBlocks.EYE_OF_THE_OCEAN_BE, EyeOfTheOceanRenderer::new);
        BuiltinItemRendererRegistry.INSTANCE.register(OceanBlocks.EYE_OF_THE_OCEAN.asItem(), new EyeOfTheOceanRenderer.Item());
        ArmorRenderer.register(new TurtleShellRenderers.Helmet(), OceanItems.TURTLE_SHELL_HELMET);
        ArmorRenderer.register(new TurtleShellRenderers.Chestplate(), OceanItems.TURTLE_SHELL_CHESTPLATE);
        ArmorRenderer.register(new TurtleShellRenderers.Leggings(), OceanItems.TURTLE_SHELL_LEGGINGS);
        ArmorRenderer.register(new TurtleShellRenderers.Boots(), OceanItems.TURTLE_SHELL_BOOTS);
        ParticleFactoryRegistry.getInstance().register(WWParticles.ELDER_BUBBLE, ElderBubbleParticle.Provider::new);
        OceanGearShots.init();
    }

    /** A model layer straight from its lowpix export (assets/winterworks/lowpix/<name>.geo.json), so re-exports just work. */
    private static void layer(ModelLayerLocation loc, String name) {
        EntityModelLayerRegistry.registerModelLayer(loc, () -> {
            try {
                return LowpixGeometry.layer(Winterworks.MOD_ID, name);
            } catch (RuntimeException e) {   // a missing export must not crash the game: draw nothing instead
                Winterworks.LOG.error("model {} is missing: {}", name, e.getMessage());
                return LayerDefinition.create(new MeshDefinition(), 16, 16);
            }
        });
    }
}
