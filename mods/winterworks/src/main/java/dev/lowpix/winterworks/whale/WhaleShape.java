package dev.lowpix.winterworks.whale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.ocean.ModelPoints;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The whale's and the calf's body shape, read at runtime from their lowpix exports ({@code lowpix/<model>.geo.json}),
 * so the gameplay boxes follow the art whenever it is re-exported: the body (flippers left out: thin, not solid) is cut
 * into slices along its length and each slice's width and height become a {@link WhalePart}; the locators the game
 * uses (spout, mouth, deck, fluke, pivot) come from ocean.ModelPoints. All in whale-local blocks (x left, y up from the
 * feet, z forward). A missing or unreadable export falls back to a plain capsule-ish layout, never a crash.
 */
public final class WhaleShape {
    public static final WhaleShape ADULT = new WhaleShape("whale", 7, new Vec3(0, 48.83, 20), 37, 6.4, 10);
    public static final WhaleShape CALF = new WhaleShape("whale_calf", 4, new Vec3(0, 19, 6.8), 12.3, 2.4, 3.4);

    public final String model;
    /** Slices: centre z, half length, half width, bottom, top. */
    public final double[][] slices;
    public final double minZ, maxZ, maxY, halfWidth;
    public final Vec3 pivot, spout, mouth, fluke, tail;

    private WhaleShape(String model, int count, Vec3 pivotPx, double length, double height, double width) {
        this.model = model;
        pivot = pt(model, "body", pivotPx);
        spout = pt(model, "spout", new Vec3(pivotPx.x, pivotPx.y * 1.9, pivotPx.z + length * 5));
        mouth = pt(model, "mouth", new Vec3(0, pivotPx.y * 0.4, pivotPx.z + length * 4));
        fluke = pt(model, "fluke", new Vec3(0, pivotPx.y * 1.3, -length * 7));
        tail = pt(model, "tail_1", new Vec3(0, pivotPx.y * 1.3, -length * 5));
        double[] ext = new double[]{Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
        double[][] s = slice(model, count, ext);
        if (s == null) {
            // a plain fallback: a body `width` wide tapering to the tail
            s = new double[count][];
            ext[0] = -length * 0.62;
            ext[1] = length * 0.38;
            ext[2] = height;
            for (int i = 0; i < count; i++) {
                double z0 = ext[0] + length * i / count, z1 = z0 + length / count;
                double taper = i < count / 2 ? 0.35 + 0.65 * i / (count / 2.0) : 1.0;
                s[i] = new double[]{(z0 + z1) / 2, (z1 - z0) / 2, width / 2 * taper, height * (1 - taper) * 0.4, height};
            }
        }
        slices = s;
        minZ = ext[0];
        maxZ = ext[1];
        maxY = ext[2];
        double hw = 0;
        for (double[] sl : s) {
            hw = Math.max(hw, sl[2]);
        }
        halfWidth = hw;
    }

    private static Vec3 pt(String model, String part, Vec3 fallbackPx) {
        return ModelPoints.get(model, part, fallbackPx).scale(1 / 16.0);
    }

    /** The head's front (the point a lunge sucks things toward lies just beyond it). */
    public Vec3 throat() {
        return new Vec3(mouth.x, mouth.y + (maxY * 0.15), Math.max(mouth.z, maxZ - 0.5) + maxY * 0.25);
    }

    /** Where songs and calls seem to come from: over the head. */
    public Vec3 head() {
        return new Vec3(0, spout.y * 0.75, (spout.z + mouth.z) / 2);
    }

    public double length() {
        return maxZ - minZ;
    }

    /** Reads the boxes, samples each on a 4 x 4 x 4 lattice and keeps each slice's extent; null if unreadable. */
    private static double[][] slice(String model, int count, double[] ext) {
        String path = "/assets/" + Winterworks.MOD_ID + "/lowpix/" + model + ".geo.json";
        try (InputStream in = WhaleShape.class.getResourceAsStream(path)) {
            if (in == null) {
                Winterworks.LOG.warn("whale shape: {} is missing", path);
                return null;
            }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            Map<String, Matrix4f> frames = new HashMap<>();
            Map<String, String> parents = new HashMap<>();
            java.util.List<float[]> pts = new java.util.ArrayList<>();
            for (JsonElement e : root.getAsJsonArray("parts")) {
                JsonObject p = e.getAsJsonObject();
                String name = p.get("name").getAsString();
                String parent = p.get("parent").isJsonNull() ? null : p.get("parent").getAsString();
                parents.put(name, parent);
                JsonArray o = p.getAsJsonArray("offset"), r = p.getAsJsonArray("rotation");
                Matrix4f m = parent == null ? new Matrix4f() : new Matrix4f(frames.getOrDefault(parent, new Matrix4f()));
                m.translate(o.get(0).getAsFloat(), o.get(1).getAsFloat(), o.get(2).getAsFloat());
                m.rotateZYX(r.get(2).getAsFloat(), r.get(1).getAsFloat(), r.get(0).getAsFloat());
                frames.put(name, m);
                if (!p.has("box") || underFin(name, parents)) {
                    continue;
                }
                JsonArray b = p.getAsJsonArray("box");
                float bx = b.get(0).getAsFloat(), by = b.get(1).getAsFloat(), bz = b.get(2).getAsFloat();
                float w = b.get(3).getAsFloat(), h = b.get(4).getAsFloat(), d = b.get(5).getAsFloat();
                for (int i = 0; i < 4; i++) {
                    for (int j = 0; j < 4; j++) {
                        for (int k = 0; k < 4; k++) {
                            Vector3f v = m.transformPosition(new Vector3f(bx + w * i / 3f, by + h * j / 3f, bz + d * k / 3f));
                            pts.add(new float[]{v.x / 16f, (24f - v.y) / 16f, -v.z / 16f});   // MC model space -> lowpix blocks
                        }
                    }
                }
            }
            if (pts.isEmpty()) {
                return null;
            }
            double z0 = Double.MAX_VALUE, z1 = -Double.MAX_VALUE, top = 0;
            for (float[] v : pts) {
                z0 = Math.min(z0, v[2]);
                z1 = Math.max(z1, v[2]);
                top = Math.max(top, v[1]);
            }
            double step = (z1 - z0) / count;
            double[][] out = new double[count][];
            for (int i = 0; i < count; i++) {
                double a = z0 + step * i, c = a + step;
                double hw = 0, lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
                for (float[] v : pts) {
                    if (v[2] >= a - 1e-4 && v[2] <= c + 1e-4) {
                        hw = Math.max(hw, Math.abs(v[0]));
                        lo = Math.min(lo, v[1]);
                        hi = Math.max(hi, v[1]);
                    }
                }
                if (lo > hi) {
                    lo = 0;
                    hi = top;
                }
                // a little inside the outermost texels: the box is what you bump into, not the silhouette's corners
                out[i] = new double[]{(a + c) / 2, step / 2, Math.max(0.3, hw * 0.92), Math.max(0, lo + 0.1), hi};
            }
            ext[0] = z0;
            ext[1] = z1;
            ext[2] = top;
            return out;
        } catch (java.io.IOException | RuntimeException ex) {
            Winterworks.LOG.warn("whale shape: {} unreadable: {}", path, ex.toString());
            return null;
        }
    }

    private static boolean underFin(String name, Map<String, String> parents) {
        for (String n = name; n != null; n = parents.get(n)) {
            if (n.startsWith("fin_") || n.equals("fin_l") || n.equals("fin_r")) {
                return true;
            }
        }
        return false;
    }
}
