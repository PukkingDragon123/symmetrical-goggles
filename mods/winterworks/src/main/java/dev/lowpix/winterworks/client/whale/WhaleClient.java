package dev.lowpix.winterworks.client.whale;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.lowpix.LowpixGeometry;
import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanEntities;
import dev.lowpix.winterworks.registry.OceanParticles;
import dev.lowpix.winterworks.registry.OceanSounds;
import dev.lowpix.winterworks.whale.WhaleBelly;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundSource;

/**
 * Client side of the whale (docs/OCEAN_UPDATE.md sections 8, 9, 11, 12): the whale and calf renderer with its deck,
 * cannons, cannonballs and the Whale Lure, the whale's particles, deck picking and mining (WhaleDeckClient), the
 * belly's ambient loop, and the dev-only screenshot harness (WhaleShots).
 */
public final class WhaleClient {
    private static final java.util.Map<String, ModelLayerLocation> LAYERS = new java.util.HashMap<>();
    public static final ModelLayerLocation WHALE = layer("whale");
    public static final ModelLayerLocation WHALE_CALF = layer("whale_calf");
    public static final ModelLayerLocation SPERM_WHALE = layer("sperm_whale");
    public static final ModelLayerLocation SPERM_WHALE_CALF = layer("sperm_whale_calf");
    public static final ModelLayerLocation CANNON = layer("cannon");
    public static final ModelLayerLocation CANNONBALL = layer("cannonball");
    public static final ModelLayerLocation WHALE_LURE = layer("whale_lure");
    private static BellyLoop loop;

    private WhaleClient() {}

    public static void init() {
        EntityRendererRegistry.register(OceanEntities.WHALE, WhaleRenderer::new);
        EntityRendererRegistry.register(OceanEntities.CANNONBALL, CannonballRenderer::new);
        BlockEntityRenderers.register(OceanBlocks.CANNON_BE, CannonRenderer::new);
        BlockEntityRenderers.register(OceanBlocks.WHALE_LURE_BE, WhaleLureRenderer::new);
        BuiltinItemRendererRegistry.INSTANCE.register(OceanBlocks.CANNON.asItem(), new CannonRenderer.Item());
        BuiltinItemRendererRegistry.INSTANCE.register(OceanBlocks.WHALE_LURE.asItem(), new WhaleLureRenderer.Item());
        ParticleFactoryRegistry.getInstance().register(OceanParticles.WHALE_SPOUT, WhaleParticles.Spout.Provider::new);
        ParticleFactoryRegistry.getInstance().register(OceanParticles.BELLY_CURRENT, WhaleParticles.Current.Provider::new);
        ParticleFactoryRegistry.getInstance().register(OceanParticles.SONG_NOTE, WhaleParticles.Note.Provider::new);
        ClientTickEvents.END_CLIENT_TICK.register(mc -> {
            WhaleDeckClient.carry(mc);
            bellyLoop(mc);
        });
        WorldRenderEvents.BEFORE_BLOCK_OUTLINE.register((ctx, hit) -> {
            WhaleDeckClient.outline(ctx);
            return true;
        });
        WhaleShots.init();
    }

    /** The belly's 16 s ambient loop while the player is in a whale. */
    private static void bellyLoop(Minecraft mc) {
        boolean in = mc.level != null && mc.player != null && mc.level.dimension() == WhaleBelly.LEVEL;
        if (in && (loop == null || loop.isStopped())) {
            loop = new BellyLoop(mc);
            mc.getSoundManager().play(loop);
        }
    }

    private static final class BellyLoop extends AbstractTickableSoundInstance {
        private final Minecraft mc;

        BellyLoop(Minecraft mc) {
            super(OceanSounds.BELLY_AMBIENT, SoundSource.AMBIENT, SoundInstance.createUnseededRandom());
            this.mc = mc;
            looping = true;
            delay = 0;
            volume = 0.8f;
            relative = true;
        }

        @Override
        public void tick() {
            if (mc.level == null || mc.player == null || mc.level.dimension() != WhaleBelly.LEVEL) {
                stop();
            }
        }
    }

    /** Is there a lowpix export of this model? */
    static boolean hasExport(String name) {
        return WhaleClient.class.getResource("/assets/" + Winterworks.MOD_ID + "/lowpix/" + name + ".geo.json") != null;
    }

    /** A model layer straight from its lowpix export (assets/winterworks/lowpix/<name>.geo.json), so re-exports just work. */
    static ModelLayerLocation layer(String name) {
        ModelLayerLocation have = LAYERS.get(name);
        if (have != null) {
            return have;
        }
        ModelLayerLocation loc = new ModelLayerLocation(Winterworks.id(name), "main");
        LAYERS.put(name, loc);
        if (!hasExport(name)) {
            EntityModelLayerRegistry.registerModelLayer(loc, () -> LayerDefinition.create(new MeshDefinition(), 16, 16));
            return loc;   // not exported (yet): never drawn (WhaleShape borrows another export)
        }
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
