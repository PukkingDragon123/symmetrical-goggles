package dev.lowpix.winterworks.client.express;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;

/** A brake spark: spits off the wheel, arcs down, bounces once off the rail and burns out (full bright, animated). */
public class RailSparkParticle extends TextureSheetParticle {
    private final SpriteSet sprites;

    protected RailSparkParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz, SpriteSet sprites) {
        super(level, x, y, z, dx, dy, dz);
        this.sprites = sprites;
        this.xd = dx;
        this.yd = dy;
        this.zd = dz;
        this.lifetime = 6 + random.nextInt(9);
        this.gravity = 0.9f;
        this.friction = 0.9f;
        this.hasPhysics = true;
        this.quadSize = 0.06f + random.nextFloat() * 0.06f;
        setSpriteFromAge(sprites);
    }

    @Override
    public void tick() {
        super.tick();
        if (onGround) {
            yd = 0.08 * random.nextFloat();
            xd *= 0.6;
            zd *= 0.6;
        }
        setSpriteFromAge(sprites);
    }

    @Override
    public float getQuadSize(float partial) {
        float t = (age + partial) / lifetime;
        return quadSize * (1f - t * t);
    }

    @Override
    protected int getLightColor(float partial) {
        return 0xF000F0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_OPAQUE;
    }

    public record Provider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double dx, double dy, double dz) {
            return new RailSparkParticle(level, x, y, z, dx, dy, dz, sprites);
        }
    }
}
