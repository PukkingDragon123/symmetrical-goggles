package dev.lowpix.winterworks.client.endboss;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;

/**
 * The Monolith's aura (docs/END_UPDATE.md section 11), spawned on the client near players (endboss.Monolith):
 * <ul>
 * <li>{@link Mote} ({@code monolith_mote}): a violet mote of crying-obsidian light that rises off the stone, swaying,
 *     twinkling through its frames, at full brightness.</li>
 * <li>{@link Haze} ({@code monolith_haze}): a big soft puff of dark violet haze that pools at its foot, creeping
 *     outward and turning slowly, fading in and out (one shape per puff).</li>
 * </ul>
 * The velocity passed in is the drift; for the haze its y is the puff's size (blocks) when above 0.5.
 */
public final class MonolithAuraParticle {
    private MonolithAuraParticle() {}

    public static class Mote extends TextureSheetParticle {
        private final SpriteSet sprites;
        private final float phase;

        Mote(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(level, x, y, z, 0, 0, 0);
            this.sprites = sprites;
            xd = vx + (random.nextDouble() - 0.5) * 0.008;
            yd = vy;
            zd = vz + (random.nextDouble() - 0.5) * 0.008;
            lifetime = 40 + random.nextInt(50);
            quadSize = 0.16f + random.nextFloat() * 0.14f;
            hasPhysics = false;
            friction = 0.985f;
            gravity = 0f;
            phase = random.nextFloat() * Mth.TWO_PI;
            rCol = 1f;
            gCol = 0.92f + random.nextFloat() * 0.08f;
            bCol = 1f;
            setSpriteFromAge(sprites);
        }

        @Override
        public void tick() {
            super.tick();
            if (removed) {
                return;
            }
            xd += Mth.sin(age * 0.13f + phase) * 0.0012;
            zd += Mth.cos(age * 0.11f + phase) * 0.0012;
            yd = Math.max(yd, 0.012);
            setSpriteFromAge(sprites);
            float in = Math.min(1f, age / 6f), out = Math.min(1f, (lifetime - age) / 12f);
            alpha = in * out * (0.8f + 0.2f * Mth.sin(age * 0.7f + phase));
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        @Override
        protected int getLightColor(float partial) {
            return 0xF000F0;
        }
    }

    public static class Haze extends TextureSheetParticle {
        private final float maxAlpha, spin;

        Haze(ClientLevel level, double x, double y, double z, double vx, double vy, double vz, SpriteSet sprites) {
            super(level, x, y, z, 0, 0, 0);
            pickSprite(sprites);
            xd = vx;
            zd = vz;
            yd = 0.002 + random.nextDouble() * 0.004;
            lifetime = 70 + random.nextInt(60);
            quadSize = (float) (vy > 0.5 ? vy : 1.2 + random.nextDouble() * 0.8);
            hasPhysics = false;
            friction = 0.975f;
            gravity = 0f;
            maxAlpha = 0.3f + random.nextFloat() * 0.15f;
            spin = (random.nextFloat() - 0.5f) * 0.02f;
            roll = random.nextFloat() * Mth.TWO_PI;
            oRoll = roll;
            float v = 0.85f + random.nextFloat() * 0.15f;
            rCol = v;
            gCol = v * 0.9f;
            bCol = 1f;
            alpha = 0f;
        }

        @Override
        public void tick() {
            super.tick();
            if (removed) {
                return;
            }
            oRoll = roll;
            roll += spin;
            quadSize *= 1.004f;
            float in = Math.min(1f, age / 25f), out = Math.min(1f, (lifetime - age) / 35f);
            alpha = maxAlpha * in * out;
        }

        @Override
        public ParticleRenderType getRenderType() {
            return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
        }

        @Override
        protected int getLightColor(float partial) {
            return 0xF000F0;
        }
    }

    public record MoteProvider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double vx, double vy, double vz) {
            return new Mote(level, x, y, z, vx, vy, vz, sprites);
        }
    }

    public record HazeProvider(SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double vx, double vy, double vz) {
            return new Haze(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
