package dev.lowpix.winterworks.client.parrot;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;

/**
 * The golden parrot's twinkle (`parrot_glint`): a speck that flares into a four-pointed star and fades back, drifting
 * up off the plumage (its 4 frames played up and back down over its life). Fully lit.
 */
public class ParrotGlintParticle extends TextureSheetParticle {
    private final SpriteSet sprites;

    protected ParrotGlintParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz, SpriteSet sprites) {
        super(level, x, y, z, 0, 0, 0);
        this.sprites = sprites;
        this.xd = dx;
        this.yd = dy;
        this.zd = dz;
        this.gravity = 0;
        this.friction = 0.9f;
        this.lifetime = 12 + random.nextInt(6);
        this.quadSize = 0.07f + random.nextFloat() * 0.03f;
        this.hasPhysics = false;
        frame();
    }

    private void frame() {
        // 0 1 2 3 2 1: up to the full star at mid-life and back
        int n = 6;
        int i = Math.min(n - 1, age * n / Math.max(1, lifetime));
        int f = i < 4 ? i : 6 - i;
        setSprite(sprites.get(f, 3));
    }

    @Override
    public void tick() {
        super.tick();
        if (!removed) {
            frame();
        }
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
            return new ParrotGlintParticle(level, x, y, z, dx, dy, dz, sprites);
        }
    }
}
