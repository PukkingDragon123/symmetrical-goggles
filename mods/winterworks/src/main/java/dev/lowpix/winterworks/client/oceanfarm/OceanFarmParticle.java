package dev.lowpix.winterworks.client.oceanfarm;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;

/**
 * Particles of the oysters (docs/OCEAN_UPDATE.md section 13): {@code filtered_water}, clear glints drifting up through the
 * water an oyster filters (4 frames, twinkling; only in water).
 */
public class OceanFarmParticle extends TextureSheetParticle {
    public enum Kind { GLINT }

    private final Kind kind;
    private final SpriteSet sprites;
    private final float baseSize, phase;

    protected OceanFarmParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz, Kind kind, SpriteSet sprites) {
        super(level, x, y, z);
        this.kind = kind;
        this.sprites = sprites;
        this.phase = random.nextFloat() * Mth.TWO_PI;
        xd = dx;
        yd = dy;
        zd = dz;
        lifetime = 40 + random.nextInt(40);
        baseSize = 0.035f + random.nextFloat() * 0.03f;
        friction = 0.96f;
        gravity = 0f;
        hasPhysics = false;
        setSprite(sprites.get(random.nextInt(4), 3));
        if (!level.getFluidState(BlockPos.containing(x, y, z)).is(FluidTags.WATER)) {
            remove();
        }
        quadSize = baseSize;
    }

    @Override
    public void tick() {
        super.tick();
        if (!isAlive()) {
            return;
        }
        float t = age / (float) lifetime;
        setSprite(sprites.get((int) ((age / 5 + phase * 2) % 4), 3));
        xd += Mth.sin(age * 0.07f + phase) * 0.0005;
        zd += Mth.cos(age * 0.06f + phase) * 0.0005;
        alpha = Mth.clamp(Math.min(t * 5, (1 - t) * 3), 0, 1) * (0.55f + 0.45f * Mth.sin(age * 0.3f + phase));
    }

    @Override
    protected int getLightColor(float partialTick) {
        return 0xC000C0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }

    public record Provider(SpriteSet sprites, Kind kind) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double dx, double dy, double dz) {
            return new OceanFarmParticle(level, x, y, z, dx, dy, dz, kind, sprites);
        }
    }
}
