package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;

/**
 * Particles of the pearls and hermit crabs (docs/OCEAN_UPDATE.md section 13): {@code filtered_water} (the clear glints
 * drifting in water an oyster filters), {@code sprinkler_mist} (the Pearl Sprinkler's fine mist) and
 * {@code sprinkler_drop} (its little droplets). Providers: client.oceanfarm.OceanFarmClient.
 */
public final class OceanFarmParticles {
    public static final SimpleParticleType FILTERED_WATER = reg("filtered_water");
    public static final SimpleParticleType SPRINKLER_MIST = reg("sprinkler_mist");
    public static final SimpleParticleType SPRINKLER_DROP = reg("sprinkler_drop");

    private OceanFarmParticles() {}

    private static SimpleParticleType reg(String name) {
        return Registry.register(BuiltInRegistries.PARTICLE_TYPE, Winterworks.id(name), FabricParticleTypes.simple());
    }

    public static void init() {}
}
