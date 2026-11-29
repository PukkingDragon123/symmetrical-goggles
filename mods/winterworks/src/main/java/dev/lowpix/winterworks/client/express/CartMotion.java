package dev.lowpix.winterworks.client.express;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.vehicle.AbstractMinecart;
import net.minecraft.world.phys.Vec3;

/**
 * Client-side motion memory of one minecart, updated each frame it is drawn (VanillaCartRenderer): how far its
 * wheels have turned, the clatter of rail joints, a gentle sway, the body roll through curves, and the per-tick speed
 * that tells hard braking (sparks). Only carts that are actually rendered have one; entries go with their carts.
 */
final class CartMotion {
    private static final Map<AbstractMinecart, CartMotion> ALL = new WeakHashMap<>();
    static final double WHEEL_RADIUS = 3.5 / 16.0;

    Vec3 lastPos;
    Vec3 forward;          // the model's +Z (lowpix front) in the world, kept continuous (no 180 degree flips)
    float lastT = -1f;
    double spin;           // wheel angle, radians
    double distance;       // rolled distance, blocks
    double speed;          // smoothed, blocks per tick
    double lateral;        // smoothed turn rate x speed (the curve's sideways push)
    double roll;           // body roll (lowpix radians, + = top to the model's right)
    int lastTick = -1;
    double tickSpeed, prevTickSpeed;

    private CartMotion() {}

    static CartMotion of(AbstractMinecart cart) {
        return ALL.computeIfAbsent(cart, c -> new CartMotion());
    }

    /** Keep `d` (a horizontal track direction) pointing the way the model faced last frame. */
    Vec3 continuous(Vec3 d) {
        if (forward != null && d.x * forward.x + d.z * forward.z < 0) {
            return d.scale(-1);
        }
        return d;
    }

    void update(AbstractMinecart cart, float partial, Vec3 pos, Vec3 fwd) {
        float t = cart.tickCount + partial;
        float dt = t - lastT;
        if (lastT < 0 || dt < 0 || dt > 10 || lastPos == null || lastPos.distanceToSqr(pos) > 16) {
            lastT = t;
            lastPos = pos;
            forward = fwd;
            return;
        }
        if (dt <= 0) {
            return;
        }
        Vec3 delta = pos.subtract(lastPos);
        double along = delta.x * fwd.x + delta.z * fwd.z;
        spin += along / WHEEL_RADIUS;
        if (spin > 1000 || spin < -1000) {
            spin %= Mth.TWO_PI;
        }
        distance += Math.abs(along);
        double v = Math.sqrt(delta.x * delta.x + delta.z * delta.z) / dt;
        double k = 1 - Math.exp(-dt / 3.0);
        speed += (v - speed) * k;
        // turning toward the model's left (+X: (f.z, -f.x) in the world) pushes the body out to its right
        double turn = 0;
        if (forward != null) {
            double cross = fwd.x * forward.z - fwd.z * forward.x;
            double dot = fwd.x * forward.x + fwd.z * forward.z;
            turn = Math.atan2(cross, dot);
        }
        double push = turn / dt * Math.min(speed, 1.2);
        lateral += (push - lateral) * (1 - Math.exp(-dt / 6.0));
        double target = Mth.clamp(lateral * 2.6, -0.3, 0.3);
        roll += (target - roll) * (1 - Math.exp(-dt / 2.5));
        lastT = t;
        lastPos = pos;
        forward = fwd;
    }

    /** Body lift in pixels: a small knock at every rail joint, stronger the faster it rolls. */
    float bounce() {
        double f = distance - Math.floor(distance);
        double amp = Math.min(0.75, speed * 2.2);
        return (float) (f < 0.2 ? amp * Math.sin(f / 0.2 * Math.PI) : 0.0);
    }

    /** Side-to-side sway (lowpix radians), slow and gentle, plus the curve roll. */
    float rollTotal(int seed) {
        double sway = Math.sin(distance * 1.7 + seed * 0.37) * Math.min(0.04, speed * 0.12);
        return (float) (roll + sway);
    }

    /** Once per game tick: true if the cart just braked hard (it was rolling fast and lost a lot of speed). */
    double braking(AbstractMinecart cart) {
        if (cart.tickCount == lastTick) {
            return 0;
        }
        lastTick = cart.tickCount;
        prevTickSpeed = tickSpeed;
        double dx = cart.getX() - cart.xOld, dz = cart.getZ() - cart.zOld;
        tickSpeed = Math.sqrt(dx * dx + dz * dz);
        double decel = prevTickSpeed - tickSpeed;
        return prevTickSpeed > 0.12 && decel > 0.012 ? decel : 0;
    }
}
