package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Camera;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/**
 * The asteroid glider's trail (docs/ROUND_2.md section 3.3) and the End Bloom's pollen: {@code glider_rock} (a chip of
 * meteorite that tumbles away and falls), {@code glider_spark} (a violet spark that flickers out), {@code glider_ember}
 * (a hot ember drawn as a streak along its flight, for high speed) and {@code end_pollen} (a glowing grain that drifts up
 * and twinkles). Spawned by GearEffects and EndBloomBlock.animateTick; the velocity arguments are used as given.
 */
public class GliderParticle extends TextureSheetParticle {
    public enum Kind { ROCK, SPARK, EMBER, POLLEN }

    private final Kind kind;
    private final SpriteSet sprites;
    private final float baseSize, spin, phase;

    protected GliderParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz, Kind kind, SpriteSet sprites) {
        super(level, x, y, z);
        this.kind = kind;
        this.sprites = sprites;
        this.xd = dx;
        this.yd = dy;
        this.zd = dz;
        this.phase = random.nextFloat() * Mth.TWO_PI;
        this.spin = (random.nextFloat() - 0.5f) * 0.5f;
        switch (kind) {
            case ROCK -> {
                lifetime = 26 + random.nextInt(20);
                baseSize = 0.06f + random.nextFloat() * 0.06f;
                gravity = 0.35f;
                friction = 0.96f;
                hasPhysics = true;
                pickSprite(sprites);
                roll = oRoll = random.nextFloat() * Mth.TWO_PI;
            }
            case SPARK -> {
                lifetime = 8 + random.nextInt(10);
                baseSize = 0.05f + random.nextFloat() * 0.04f;
                gravity = 0.05f;
                friction = 0.9f;
                hasPhysics = false;
                setSpriteFromAge(sprites);
            }
            case EMBER -> {
                lifetime = 6 + random.nextInt(6);
                baseSize = 0.035f + random.nextFloat() * 0.02f;
                gravity = 0.1f;
                friction = 0.92f;
                hasPhysics = false;
                setSpriteFromAge(sprites);
            }
            default -> {
                lifetime = 60 + random.nextInt(60);
                baseSize = 0.03f + random.nextFloat() * 0.025f;
                if (dx == 0 && dy == 0 && dz == 0) {
                    xd = (random.nextFloat() - 0.5f) * 0.01;
                    yd = 0.006 + random.nextFloat() * 0.01;
                    zd = (random.nextFloat() - 0.5f) * 0.01;
                }
                gravity = 0f;
                friction = 0.985f;
                hasPhysics = false;
                setSpriteFromAge(sprites);
            }
        }
        quadSize = baseSize;
    }

    @Override
    public void tick() {
        super.tick();
        float t = age / (float) lifetime;
        switch (kind) {
            case ROCK -> {
                oRoll = roll;
                roll += spin;
                alpha = t > 0.8f ? (1 - t) * 5 : 1f;
            }
            case SPARK -> {
                setSpriteFromAge(sprites);
                alpha = (1 - t * t) * (random.nextInt(4) == 0 ? 0.55f : 1f);
                quadSize = baseSize * (1 - t * 0.5f);
            }
            case EMBER -> {
                setSpriteFromAge(sprites);
                alpha = 1 - t;
            }
            default -> {
                setSpriteFromAge(sprites);
                xd += Mth.sin(age * 0.07f + phase) * 0.0005;
                zd += Mth.cos(age * 0.06f + phase) * 0.0005;
                alpha = Mth.clamp(Math.min(t * 5, (1 - t) * 3), 0, 1) * (0.75f + 0.25f * Mth.sin(age * 0.5f + phase));
            }
        }
    }

    /** Embers are streaks along their velocity; everything else a sprite facing the camera. */
    @Override
    public void render(VertexConsumer vc, Camera camera, float pt) {
        if (kind != Kind.EMBER) {
            super.render(vc, camera, pt);
            return;
        }
        Vec3 cam = camera.getPosition();
        Vector3f a = new Vector3f((float) (Mth.lerp(pt, xo, x) - cam.x), (float) (Mth.lerp(pt, yo, y) - cam.y),
                (float) (Mth.lerp(pt, zo, z) - cam.z));
        Vector3f v = new Vector3f((float) xd, (float) yd, (float) zd);
        float speed = v.length();
        if (speed < 1e-4f) {
            super.render(vc, camera, pt);
            return;
        }
        Vector3f b = new Vector3f(a).sub(new Vector3f(v).mul(Math.min(6f, 2.5f + speed * 3f)));   // the tail
        Vector3f side = new Vector3f(b).sub(a).cross(new Vector3f(a));
        if (side.lengthSquared() < 1e-8f) {
            super.render(vc, camera, pt);
            return;
        }
        side.normalize().mul(quadSize);
        float u0 = getU0(), u1 = getU1(), v0 = getV0(), v1 = getV1();
        int light = getLightColor(pt);
        vc.addVertex(a.x + side.x, a.y + side.y, a.z + side.z).setUv(u1, v0).setColor(rCol, gCol, bCol, alpha).setLight(light);
        vc.addVertex(a.x - side.x, a.y - side.y, a.z - side.z).setUv(u0, v0).setColor(rCol, gCol, bCol, alpha).setLight(light);
        vc.addVertex(b.x - side.x * 0.3f, b.y - side.y * 0.3f, b.z - side.z * 0.3f).setUv(u0, v1).setColor(rCol, gCol, bCol, 0f).setLight(light);
        vc.addVertex(b.x + side.x * 0.3f, b.y + side.y * 0.3f, b.z + side.z * 0.3f).setUv(u1, v1).setColor(rCol, gCol, bCol, 0f).setLight(light);
    }

    @Override
    protected int getLightColor(float pt) {
        return kind == Kind.ROCK ? super.getLightColor(pt) : 0xF000F0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }

    public record Provider(SpriteSet sprites, Kind kind) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double dx, double dy,
                                       double dz) {
            return new GliderParticle(level, x, y, z, dx, dy, dz, kind, sprites);
        }
    }
}
