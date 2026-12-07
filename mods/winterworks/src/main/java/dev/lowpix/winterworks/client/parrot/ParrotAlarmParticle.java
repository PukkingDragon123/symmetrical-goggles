package dev.lowpix.winterworks.client.parrot;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;

/**
 * The "!" over a screaming parrot (`parrot_alarm`, docs/feathers/PARROTS.md): it pops up with a little overshoot,
 * holds still for a second and shrinks away. Fully lit, so it reads in a dark cave too.
 */
public class ParrotAlarmParticle extends TextureSheetParticle {
    private static final float SIZE = 0.16f;

    protected ParrotAlarmParticle(ClientLevel level, double x, double y, double z, SpriteSet sprites) {
        super(level, x, y, z, 0, 0, 0);
        this.xd = 0;
        this.yd = 0.02;
        this.zd = 0;
        this.gravity = 0;
        this.friction = 0.8f;
        this.lifetime = 26;
        this.hasPhysics = false;
        this.quadSize = 0;
        pickSprite(sprites);
    }

    @Override
    public float getQuadSize(float partial) {
        float t = (age + partial) / lifetime;
        float pop = t < 0.15f ? Mth.sin(t / 0.15f * Mth.HALF_PI) * 1.25f
                : t < 0.25f ? 1.25f - (t - 0.15f) / 0.1f * 0.25f
                : t < 0.8f ? 1f : 1f - (t - 0.8f) / 0.2f;
        return SIZE * Math.max(0f, pop);
    }

    @Override
    protected int getLightColor(float partial) {
        return 0xF000F0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_OPAQUE;
    }

    public static class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double dx, double dy, double dz) {
            return new ParrotAlarmParticle(level, x, y, z, sprites);
        }
    }
}
