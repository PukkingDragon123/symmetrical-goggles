package dev.lowpix.winterworks.oceanmob;

import java.util.EnumSet;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.Turtle;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Turtles hide in their shells (docs/OCEAN_UPDATE.md section 4, round 2), a lot: when hurt, or when a hostile mob or a
 * player sprinting (or swimming fast) at them comes near, they pull in head and flippers for 3-6 s (on vanilla's model:
 * mixin.oceanmob.client.TurtleModelMixin), keep still, and take only {@link #DAMAGE_TAKEN} of every hit (and little
 * knockback), so they are hard to kill. While the danger stays near they stay in; then they peek out (1.8 s, still
 * keeping still, head half out) and carry on. Every turtle
 * checks its surroundings only every {@link #SCAN_EVERY} ticks, in a small box. Driven by mixin.oceanmob.TurtleMixin.
 */
public final class TurtleHiding {
    /** The share of damage a hidden turtle takes (80% less). */
    public static final float DAMAGE_TAKEN = 0.2f;
    /** The share of knockback a hidden turtle takes (a closed shell sits heavy). */
    public static final float KNOCKBACK_TAKEN = 0.15f;
    /** Hidden for 3-6 s; the peek back out takes 1.8 s. */
    public static final int MIN_HIDE = 60, MAX_HIDE = 120, PEEK_TICKS = 36;
    /** While danger is near, a hidden turtle stays in at least this long more. */
    public static final int STAY_IN = 40;
    public static final int SCAN_EVERY = 10;
    /** How near a hostile mob (or a sprinting player) must come. */
    public static final double MOB_RANGE = 5.0, PLAYER_RANGE = 6.0;

    private TurtleHiding() {}

    /** A random time to stay hidden. */
    public static int hideTime(Turtle t) {
        return MIN_HIDE + t.getRandom().nextInt(MAX_HIDE - MIN_HIDE + 1);
    }

    /** What's left of a hit on a hidden turtle (`/kill` and the void still get through). */
    public static float damage(Turtle t, DamageSource src, float amount) {
        if (((SeaTurtle) t).ww$isHidden() && !src.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return amount * DAMAGE_TAKEN;
        }
        return amount;
    }

    /** Is there danger near `t`: a hostile mob, or a player sprinting or swimming at it? */
    public static boolean danger(Turtle t) {
        double r = Math.max(MOB_RANGE, PLAYER_RANGE) * (t.isBaby() ? 0.8 : 1.0);
        AABB box = t.getBoundingBox().inflate(r, r * 0.6, r);
        for (LivingEntity e : t.level().getEntitiesOfClass(LivingEntity.class, box, e -> e != t && e.isAlive())) {
            double d2 = e.distanceToSqr(t);
            if (e instanceof Enemy) {
                if (d2 <= MOB_RANGE * MOB_RANGE) {
                    return true;
                }
            } else if (e instanceof Player p && !p.isSpectator() && (p.isSprinting() || p.isSwimming()) && d2 <= PLAYER_RANGE * PLAYER_RANGE) {
                Vec3 v = p.getDeltaMovement(), to = t.position().subtract(p.position());
                double len = to.length();
                double toward = len < 1.0E-3 ? 1 : (v.x * to.x + v.z * to.z + v.y * to.y) / len;
                if (toward > 0.02 || len < 2.0) {
                    return true;
                }
            }
        }
        return false;
    }

    /** Server: hide `t` (or keep it in) for at least `ticks`. */
    public static void hide(Turtle t, int ticks) {
        SeaTurtle s = (SeaTurtle) t;
        State st = s.ww$hiding();
        st.hideTicks = Math.max(st.hideTicks, ticks);
        st.peekTicks = 0;
        if (!s.ww$isHidden() || s.ww$isPeeking()) {
            s.ww$setHidden(true, false);
            t.getNavigation().stop();
        }
    }

    /** Server, once a tick for every turtle (from its aiStep): the timers, and every so often a look round. */
    public static void tick(Turtle t) {
        SeaTurtle s = (SeaTurtle) t;
        State st = s.ww$hiding();
        boolean scan = (t.tickCount + t.getId()) % SCAN_EVERY == 0;
        if (st.hideTicks > 0) {
            st.hideTicks--;
            if (scan && st.hideTicks < STAY_IN && danger(t)) {
                st.hideTicks = STAY_IN;
            }
            if (st.hideTicks <= 0) {
                st.peekTicks = PEEK_TICKS;
                s.ww$setHidden(false, true);
            }
        } else if (st.peekTicks > 0) {
            st.peekTicks--;
            if (scan && danger(t)) {
                hide(t, hideTime(t));
            } else if (st.peekTicks <= 0) {
                s.ww$setHidden(false, false);
            }
        } else if (scan && !t.isLayingEgg() && t.isAlive() && danger(t)) {
            hide(t, hideTime(t));
        }
    }

    /** A turtle's hiding timers (server). */
    public static final class State {
        public int hideTicks, peekTicks;
    }

    /** Keeps a hidden or peeking turtle still: above every vanilla goal (its panic included), it takes moving and looking. */
    public static final class HideGoal extends Goal {
        private final Turtle turtle;

        public HideGoal(Turtle turtle) {
            this.turtle = turtle;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
        }

        private boolean still() {
            SeaTurtle s = (SeaTurtle) turtle;
            return s.ww$isHidden() || s.ww$isPeeking();
        }

        @Override
        public boolean canUse() {
            return still();
        }

        @Override
        public boolean canContinueToUse() {
            return still();
        }

        @Override
        public void start() {
            turtle.getNavigation().stop();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            turtle.getNavigation().stop();
            turtle.setZza(0f);
            turtle.setXxa(0f);
            turtle.setYya(0f);
            if (turtle.onGround()) {   // on land it sits where it is
                Vec3 v = turtle.getDeltaMovement();
                turtle.setDeltaMovement(v.x * 0.5, v.y, v.z * 0.5);
            }
        }
    }
}
