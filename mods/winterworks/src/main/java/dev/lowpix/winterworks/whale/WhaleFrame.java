package dev.lowpix.winterworks.whale;

import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * A whale's body frame: whale-local block coordinates (x to its left, y up from its feet, z forward; the model's
 * lowpix axes divided by 16) to world coordinates and back. The body pitches nose-down by {@code pitch} (the entity's
 * xRot) about its pivot, then turns by the entity's yaw about its feet, exactly as WhaleRenderer draws it, so the deck,
 * the part boxes, the mouth and the spout all follow the art. Immutable; cheap to make (a few trig calls).
 */
public record WhaleFrame(double x, double y, double z, float yawDeg, float pitchDeg, double pivotY, double pivotZ,
                         double cos, double sin, double pc, double ps) {
    public static WhaleFrame of(double x, double y, double z, float yawDeg, float pitchDeg, double pivotY, double pivotZ) {
        double t = yawDeg * Mth.DEG_TO_RAD, p = pitchDeg * Mth.DEG_TO_RAD;
        return new WhaleFrame(x, y, z, yawDeg, pitchDeg, pivotY, pivotZ, Math.cos(t), Math.sin(t), Math.cos(p), Math.sin(p));
    }

    /** True when the frame is level and turned by a multiple of 90 degrees (the deck grid is then axis-aligned). */
    public boolean aligned() {
        return Math.abs(ps) < 1e-6 && (Math.abs(sin) < 1e-6 || Math.abs(cos) < 1e-6);
    }

    public Vec3 toWorld(double lx, double ly, double lz) {
        double py = ly - pivotY, pz = lz - pivotZ;
        double y1 = py * pc - pz * ps + pivotY, z1 = py * ps + pz * pc + pivotZ;
        return new Vec3(x + lx * cos - z1 * sin, y + y1, z + lx * sin + z1 * cos);
    }

    public Vec3 toWorld(Vec3 local) {
        return toWorld(local.x, local.y, local.z);
    }

    public Vec3 toLocal(double wx, double wy, double wz) {
        double dx = wx - x, dz = wz - z;
        double lx = dx * cos + dz * sin, z1 = -dx * sin + dz * cos;
        double py = wy - y - pivotY, pz = z1 - pivotZ;
        return new Vec3(lx, py * pc + pz * ps + pivotY, -py * ps + pz * pc + pivotZ);
    }

    public Vec3 toLocal(Vec3 w) {
        return toLocal(w.x, w.y, w.z);
    }

    /** A direction (no translation) from local to world. */
    public Vec3 dirToWorld(double lx, double ly, double lz) {
        double y1 = ly * pc - lz * ps, z1 = ly * ps + lz * pc;
        return new Vec3(lx * cos - z1 * sin, y1, lx * sin + z1 * cos);
    }

    public Vec3 dirToLocal(Vec3 d) {
        double lx = d.x * cos + d.z * sin, z1 = -d.x * sin + d.z * cos;
        return new Vec3(lx, d.y * pc + z1 * ps, -d.y * ps + z1 * pc);
    }

    /** The world box round a local box (exact when {@link #aligned}, else the box round its eight corners). */
    public AABB toWorld(AABB b) {
        double x0 = Double.MAX_VALUE, y0 = x0, z0 = x0, x1 = -x0, y1 = -x0, z1 = -x0;
        for (int i = 0; i < 8; i++) {
            Vec3 v = toWorld((i & 1) == 0 ? b.minX : b.maxX, (i & 2) == 0 ? b.minY : b.maxY, (i & 4) == 0 ? b.minZ : b.maxZ);
            x0 = Math.min(x0, v.x);
            y0 = Math.min(y0, v.y);
            z0 = Math.min(z0, v.z);
            x1 = Math.max(x1, v.x);
            y1 = Math.max(y1, v.y);
            z1 = Math.max(z1, v.z);
        }
        return new AABB(x0, y0, z0, x1, y1, z1);
    }

    /** The local box round a world box (exact when {@link #aligned}). */
    public AABB toLocal(AABB b) {
        double x0 = Double.MAX_VALUE, y0 = x0, z0 = x0, x1 = -x0, y1 = -x0, z1 = -x0;
        for (int i = 0; i < 8; i++) {
            Vec3 v = toLocal((i & 1) == 0 ? b.minX : b.maxX, (i & 2) == 0 ? b.minY : b.maxY, (i & 4) == 0 ? b.minZ : b.maxZ);
            x0 = Math.min(x0, v.x);
            y0 = Math.min(y0, v.y);
            z0 = Math.min(z0, v.z);
            x1 = Math.max(x1, v.x);
            y1 = Math.max(y1, v.y);
            z1 = Math.max(z1, v.z);
        }
        return new AABB(x0, y0, z0, x1, y1, z1);
    }

    /** A world box of the given half sizes, centred on a local point (the free-turning stand-in for a rotated box). */
    public AABB centred(double lx, double ly, double lz, double hx, double hy, double hz) {
        Vec3 c = toWorld(lx, ly, lz);
        return new AABB(c.x - hx, c.y - hy, c.z - hz, c.x + hx, c.y + hy, c.z + hz);
    }
}
