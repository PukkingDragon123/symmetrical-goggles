package dev.lowpix.winterworks.client.endgear;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The Monolith Wand's particles (docs/END_UPDATE.md section 17), full bright:
 * <ul>
 * <li>{@code wand_mote}: a violet mote of the Monolith's energy. Spawned by WandFx with a holder, it is drawn in along a
 * tightening spiral into the wand's crystal (wherever the hand has moved it) and is gone when it gets there; spawned
 * plainly it drifts on its velocity and fades (bursts and sputters).
 * <li>{@code wand_rune}: a rune glyph of violet light that rises slowly from a targeting ring (or round a caster),
 * flickers and fades.
 * </ul>
 */
public class WandParticle extends TextureSheetParticle {
    public enum Kind { MOTE, RUNE }

    /** The sprites, kept by the providers so WandFx can make homing motes directly. */
    @Nullable static SpriteSet moteSprites, runeSprites;

    private final Kind kind;
    private final SpriteSet sprites;
    private final float baseSize, phase;
    /** Homing: the holder whose crystal it is drawn into, the spiral's axis angle, radius and turn rate. */
    @Nullable private final Entity holder;
    private double angle, radius, height;
    private final double turn;

    protected WandParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz, Kind kind, SpriteSet sprites,
                           @Nullable Entity holder) {
        super(level, x, y, z);
        this.kind = kind;
        this.sprites = sprites;
        this.holder = holder;
        this.xd = dx;
        this.yd = dy;
        this.zd = dz;
        this.phase = random.nextFloat() * Mth.TWO_PI;
        this.hasPhysics = false;
        this.gravity = 0f;
        this.turn = (random.nextBoolean() ? 1 : -1) * (0.16 + random.nextDouble() * 0.12);
        if (kind == Kind.MOTE) {
            lifetime = holder != null ? 22 + random.nextInt(10) : 14 + random.nextInt(10);
            baseSize = 0.05f + random.nextFloat() * 0.05f;
            friction = 0.9f;
            setSpriteFromAge(sprites);
            if (holder != null) {   // where it starts, round the crystal: the spiral's angle, radius and height
                Vec3 c = WandFx.crystal(holder, 1f);
                Vec3 off = new Vec3(x, y, z).subtract(c);
                angle = Math.atan2(off.z, off.x);
                radius = Math.sqrt(off.x * off.x + off.z * off.z);
                height = off.y;
            }
        } else {
            lifetime = 26 + random.nextInt(18);
            baseSize = 0.12f + random.nextFloat() * 0.06f;
            friction = 0.96f;
            pickSprite(sprites);
            if (dx == 0 && dy == 0 && dz == 0) {
                yd = 0.02 + random.nextDouble() * 0.02;
            }
        }
        quadSize = baseSize;
        alpha = 0f;
    }

    @Override
    public void tick() {
        float t = (age + 1) / (float) lifetime;
        if (kind == Kind.MOTE && holder != null) {
            xo = x;
            yo = y;
            zo = z;
            if (age++ >= lifetime || holder.isRemoved()) {
                remove();
                return;
            }
            // the spiral tightens: the radius and height fall away faster and faster, the turn quickens
            double k = Math.pow(1.0 - Math.min(1.0, t), 1.6);
            angle += turn * (1.0 + 2.5 * t);
            Vec3 c = WandFx.crystal(holder, 1f);
            setPos(c.x + Math.cos(angle) * radius * k, c.y + height * k, c.z + Math.sin(angle) * radius * k);
            setSpriteFromAge(sprites);
            alpha = Math.min(1f, t * 4f) * (0.85f + 0.15f * Mth.sin(age * 0.9f + phase));
            quadSize = baseSize * (0.6f + 0.6f * t);
            return;
        }
        super.tick();
        if (kind == Kind.MOTE) {
            setSpriteFromAge(sprites);
            alpha = (1f - t * t);
            quadSize = baseSize * (1f - 0.5f * t);
        } else {
            xd += Mth.sin(age * 0.11f + phase) * 0.0015;
            zd += Mth.cos(age * 0.09f + phase) * 0.0015;
            float in = Math.min(1f, t * 6f), out = Math.min(1f, (1f - t) * 3f);
            alpha = in * out * (random.nextInt(9) == 0 ? 0.55f : 1f);
            quadSize = baseSize * (0.9f + 0.1f * Mth.sin(age * 0.3f + phase));
        }
    }

    @Override
    protected int getLightColor(float pt) {
        return 0xF000F0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }

    /** A mote drawn from (x, y, z) into `holder`'s crystal. */
    @Nullable
    static WandParticle homing(ClientLevel level, double x, double y, double z, Entity holder) {
        return moteSprites == null ? null : new WandParticle(level, x, y, z, 0, 0, 0, Kind.MOTE, moteSprites, holder);
    }

    public record Provider(SpriteSet sprites, Kind kind) implements ParticleProvider<SimpleParticleType> {
        public Provider {
            if (kind == Kind.MOTE) {
                moteSprites = sprites;
            } else {
                runeSprites = sprites;
            }
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double dx, double dy,
                                       double dz) {
            return new WandParticle(level, x, y, z, dx, dy, dz, kind, sprites, null);
        }
    }
}
