package dev.lowpix.winterworks.client.whale;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;

/**
 * The whale's particles (docs/OCEAN_UPDATE.md section 11; frame 0 = birth): {@code whale_spout} (5 frames over its
 * ~20 ticks: a mist puff that rises, slows, spreads and falls back as spray), {@code belly_current} (4 frames looping
 * (age/2)%4, streaking with the current), {@code song_note} (4 frames looping (age/3)%4, full-bright, tinted per note:
 * the x speed it is sent with is note / 8).
 */
final class WhaleParticles {
    private WhaleParticles() {}

    static final class Spout extends TextureSheetParticle {
        private final SpriteSet sprites;

        Spout(ClientLevel l, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(l, x, y, z, vx, vy, vz);
            this.sprites = sprites;
            xd = vx;
            yd = vy;
            zd = vz;
            lifetime = 16 + random.nextInt(8);
            quadSize = 0.35f + random.nextFloat() * 0.35f;
            gravity = 0.06f;
            friction = 0.9f;
            hasPhysics = false;
            float w = 0.92f + random.nextFloat() * 0.08f;
            setColor(w, w, Math.min(1f, w + 0.04f));
            setSprite(sprites.get(0, 4));
        }

        @Override
        public void tick() {
            super.tick();
            if (!removed) {
                setSprite(sprites.get(Math.min(4, age * 5 / Math.max(1, lifetime)), 4));
                quadSize *= 1.03f;
                alpha = age > lifetime * 0.6f ? Math.max(0f, 1f - (age - lifetime * 0.6f) / (lifetime * 0.4f)) : 1f;
            }
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        record Provider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
            @Override
            public Particle createParticle(SimpleParticleType t, ClientLevel l, double x, double y, double z, double vx, double vy, double vz) {
                return new Spout(l, x, y, z, vx, vy, vz, sprites);
            }
        }
    }

    static final class Current extends TextureSheetParticle {
        private final SpriteSet sprites;

        Current(ClientLevel l, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(l, x, y, z, vx, vy, vz);
            this.sprites = sprites;
            xd = vx * 0.2 + (random.nextDouble() - 0.5) * 0.02;
            yd = vy * 0.2;
            zd = 0.25 + vz * 0.2;
            lifetime = 24 + random.nextInt(16);
            quadSize = 0.2f + random.nextFloat() * 0.2f;
            gravity = 0f;
            friction = 1f;
            hasPhysics = false;
            setSprite(sprites.get(0, 3));
        }

        @Override
        public void tick() {
            super.tick();
            if (!removed) {
                setSprite(sprites.get((age / 2) % 4, 3));
                alpha = Math.min(1f, (lifetime - age) / 8f);
            }
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        record Provider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
            @Override
            public Particle createParticle(SimpleParticleType t, ClientLevel l, double x, double y, double z, double vx, double vy, double vz) {
                return new Current(l, x, y, z, vx, vy, vz, sprites);
            }
        }
    }

    static final class Note extends TextureSheetParticle {
        private final SpriteSet sprites;

        Note(ClientLevel l, double x, double y, double z, double note, SpriteSet sprites) {
            super(l, x, y, z, 0, 0, 0);
            this.sprites = sprites;
            xd = (random.nextDouble() - 0.5) * 0.02;
            yd = 0.04 + random.nextDouble() * 0.03;
            zd = (random.nextDouble() - 0.5) * 0.02;
            lifetime = 30 + random.nextInt(14);
            quadSize = 0.28f + random.nextFloat() * 0.12f;
            gravity = -0.002f;
            friction = 0.96f;
            hasPhysics = false;
            // eight notes round the colour wheel, from sea-foam teal up through blue and violet
            float h = (float) (0.42 + Mth.clamp(note, 0, 1) * 0.85) % 1f;
            int c = Mth.hsvToRgb(h, 0.55f, 1f);
            setColor((c >> 16 & 255) / 255f, (c >> 8 & 255) / 255f, (c & 255) / 255f);
            setSprite(sprites.get(0, 3));
        }

        @Override
        public void tick() {
            super.tick();
            if (!removed) {
                setSprite(sprites.get((age / 3) % 4, 3));
                alpha = Math.min(1f, (lifetime - age) / 10f);
            }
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
            public Particle createParticle(SimpleParticleType t, ClientLevel l, double x, double y, double z, double vx, double vy, double vz) {
                return new Note(l, x, y, z, vx, sprites);
            }
        }
    }
}
