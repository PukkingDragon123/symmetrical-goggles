package dev.lowpix.winterworks.parrot;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Parrot;

/**
 * A parrot's own stats, like a horse's (docs/feathers/PARROTS.md "Breeding and stats"):
 * <ul>
 *   <li>{@code speed}: cruising speed on a delivery, blocks per tick (also scales vanilla's flying speed);</li>
 *   <li>{@code range}: stamina, the farthest it will carry a bundle (blocks, one way);</li>
 *   <li>{@code health}: its maximum health.</li>
 * </ul>
 * Wild parrots roll them low to middling; a baby takes the mean of its parents, spread a little by chance (a wider spread
 * when the parents differ), so careful breeding raises them over generations.
 */
public record ParrotStats(double speed, double range, double health) {
    public static final double SPEED_MIN = 0.55, SPEED_MAX = 1.15;
    public static final double RANGE_MIN = 400, RANGE_MAX = 3000;
    public static final double HEALTH_MIN = 6, HEALTH_MAX = 12;
    /** Vanilla's parrot flying speed belongs to a cruising speed of 0.8. */
    private static final double VANILLA_FLY = 0.4, VANILLA_CRUISE = 0.8;

    public static ParrotStats wild(RandomSource r) {
        return new ParrotStats(roll(r, SPEED_MIN, SPEED_MAX), Math.round(roll(r, RANGE_MIN, RANGE_MAX)), Math.round(roll(r, HEALTH_MIN, HEALTH_MAX)));
    }

    /** Wild stats: between 15 % and 70 % of the span, most often near 40 %. */
    private static double roll(RandomSource r, double min, double max) {
        double t = (r.nextDouble() + r.nextDouble() + r.nextDouble()) / 3.0;
        return min + (max - min) * (0.15 + 0.55 * t);
    }

    public static ParrotStats inherit(ParrotStats a, ParrotStats b, RandomSource r) {
        return new ParrotStats(mix(a.speed, b.speed, SPEED_MIN, SPEED_MAX, r),
                Math.round(mix(a.range, b.range, RANGE_MIN, RANGE_MAX, r)),
                Math.round(mix(a.health, b.health, HEALTH_MIN, HEALTH_MAX, r)));
    }

    /** The parents' mean, moved by up to half of (their difference + 30 % of the span); kept inside by reflecting. */
    static double mix(double a, double b, double min, double max, RandomSource r) {
        double spread = Math.abs(a - b) + 0.3 * (max - min);
        double t = (r.nextDouble() + r.nextDouble() + r.nextDouble()) / 3.0 - 0.5;
        double v = (a + b) / 2.0 + spread * t;
        if (v > max) {
            v = max - (v - max);
        } else if (v < min) {
            v = min + (min - v);
        }
        return Mth.clamp(v, min, max);
    }

    /** Sets the parrot's attributes to these stats (keeps it no healthier than its new maximum). */
    public void apply(Parrot p) {
        AttributeInstance hp = p.getAttribute(Attributes.MAX_HEALTH);
        if (hp != null && hp.getBaseValue() != health) {
            boolean full = p.getHealth() >= p.getMaxHealth();
            hp.setBaseValue(health);
            if (full || p.getHealth() > p.getMaxHealth()) {
                p.setHealth(p.getMaxHealth());
            }
        }
        AttributeInstance fly = p.getAttribute(Attributes.FLYING_SPEED);
        if (fly != null) {
            fly.setBaseValue(VANILLA_FLY * speed / VANILLA_CRUISE);
        }
        AttributeInstance follow = p.getAttribute(Attributes.FOLLOW_RANGE);
        if (follow != null && follow.getBaseValue() < 32) {
            follow.setBaseValue(32);   // room for the last few blocks of a delivery to be pathfound (ParrotPost.follow)
        }
    }

    /** Blocks per second, for people. */
    public double blocksPerSecond() {
        return speed * 20.0;
    }

    public CompoundTag save() {
        CompoundTag t = new CompoundTag();
        t.putDouble("Speed", speed);
        t.putDouble("Range", range);
        t.putDouble("Health", health);
        return t;
    }

    public static ParrotStats load(CompoundTag t) {
        return new ParrotStats(Mth.clamp(t.getDouble("Speed"), SPEED_MIN, SPEED_MAX), Mth.clamp(t.getDouble("Range"), RANGE_MIN, RANGE_MAX),
                Mth.clamp(t.getDouble("Health"), HEALTH_MIN, HEALTH_MAX));
    }
}
