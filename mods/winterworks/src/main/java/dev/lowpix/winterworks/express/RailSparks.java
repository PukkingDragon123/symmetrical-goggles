package dev.lowpix.winterworks.express;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.particles.SimpleParticleType;

/**
 * The spark a minecart's wheels throw under hard braking (round 2, client/express/VanillaCartRenderer spawns it;
 * client/express/RailSparkParticle draws it).
 */
public final class RailSparks {
    public static final SimpleParticleType RAIL_SPARK = Registry.register(BuiltInRegistries.PARTICLE_TYPE,
            Winterworks.id("rail_spark"), FabricParticleTypes.simple(true));

    private RailSparks() {}

    public static void init() {
        // class load registers the particle type
    }
}
