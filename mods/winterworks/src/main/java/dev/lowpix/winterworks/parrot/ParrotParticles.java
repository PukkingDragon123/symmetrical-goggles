package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;

/** The "!" over a screaming parrot, and the golden parrot's twinkle (client.parrot.ParrotClient draws them). */
public final class ParrotParticles {
    public static final SimpleParticleType ALARM = Registry.register(BuiltInRegistries.PARTICLE_TYPE, Winterworks.id("parrot_alarm"),
            FabricParticleTypes.simple(true));
    public static final SimpleParticleType GLINT = Registry.register(BuiltInRegistries.PARTICLE_TYPE, Winterworks.id("parrot_glint"),
            FabricParticleTypes.simple());

    private ParrotParticles() {}

    static void init() {}
}
