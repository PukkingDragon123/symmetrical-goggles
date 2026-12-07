package dev.lowpix.winterworks.client.fletching;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;

/** The arrows' trails: a parrot arrow's tumbling down feathers, a golden arrow's sparks and an eagle arrow's air rings. */
public final class FletchingParticles {
    private FletchingParticles() {}

    /** A wisp of down in the feather's colour that drifts and sways as it falls. */
    static final class Plume extends TextureSheetParticle {
        private final float sway, phase;

        Plume(ClientLevel level, double x, double y, double z, float r, float g, float b, SpriteSet sprites) {
            super(level, x, y, z);
            setColor(r, g, b);
            pickSprite(sprites);
            lifetime = 28 + random.nextInt(22);
            quadSize = 0.07f + random.nextFloat() * 0.05f;
            gravity = 0.012f;
            friction = 0.9f;
            xd = (random.nextDouble() - 0.5) * 0.02;
            yd = 0.01 + random.nextDouble() * 0.02;
            zd = (random.nextDouble() - 0.5) * 0.02;
            sway = 0.012f + random.nextFloat() * 0.01f;
            phase = random.nextFloat() * Mth.TWO_PI;
            roll = oRoll = random.nextFloat() * Mth.TWO_PI;
        }

        @Override
        public void tick() {
            super.tick();
            xd += Mth.cos(age * 0.25f + phase) * sway;
            zd += Mth.sin(age * 0.21f + phase) * sway;
            oRoll = roll;
            roll += Mth.sin(age * 0.3f + phase) * 0.12f;
            alpha = age > lifetime - 8 ? (lifetime - age) / 8f : 1f;
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        record Provider(SpriteSet sprites) implements ParticleProvider<ColorParticleOption> {
            @Override
            public Particle createParticle(ColorParticleOption o, ClientLevel level, double x, double y, double z, double vx, double vy, double vz) {
                return new Plume(level, x, y, z, o.getRed(), o.getGreen(), o.getBlue(), sprites);
            }
        }
    }

    /** A gold spark that twinkles down through its frames, bright in the dark. */
    static final class Spark extends TextureSheetParticle {
        private final SpriteSet sprites;

        Spark(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(level, x, y, z, vx, vy, vz);
            this.sprites = sprites;
            xd = vx;
            yd = vy;
            zd = vz;
            lifetime = 12 + random.nextInt(10);
            quadSize = 0.09f + random.nextFloat() * 0.05f;
            gravity = -0.01f;
            friction = 0.88f;
            hasPhysics = false;
            setSpriteFromAge(sprites);
        }

        @Override
        public void tick() {
            super.tick();
            setSpriteFromAge(sprites);
        }

        @Override
        protected int getLightColor(float partial) {
            return 0xF000F0;
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_OPAQUE;
        }

        record Provider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
            @Override
            public Particle createParticle(SimpleParticleType t, ClientLevel level, double x, double y, double z, double vx, double vy, double vz) {
                return new Spark(level, x, y, z, vx, vy, vz, sprites);
            }
        }
    }

    /** A ring of displaced air behind an eagle-fletched arrow: it widens and fades in a few ticks. */
    static final class AirRing extends TextureSheetParticle {
        private final SpriteSet sprites;

        AirRing(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(level, x, y, z, vx, vy, vz);
            this.sprites = sprites;
            xd = vx;
            yd = vy;
            zd = vz;
            lifetime = 6 + random.nextInt(3);
            quadSize = 0.16f;
            gravity = 0f;
            friction = 0.7f;
            hasPhysics = false;
            setSpriteFromAge(sprites);
        }

        @Override
        public void tick() {
            super.tick();
            setSpriteFromAge(sprites);
            quadSize = 0.16f + age * 0.05f;
            alpha = 0.8f * (1f - age / (float) lifetime);
        }

        @Override
        protected int getLightColor(float partial) {
            return 0xF000F0;
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        record Provider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
            @Override
            public Particle createParticle(SimpleParticleType t, ClientLevel level, double x, double y, double z, double vx, double vy, double vz) {
                return new AirRing(level, x, y, z, vx, vy, vz, sprites);
            }
        }
    }
}
