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
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * A whale's body shape, read at runtime from its lowpix export ({@code lowpix/<model>.geo.json}), so the gameplay boxes
 * follow the art whenever it is re-exported: the body (flippers left out: thin, not solid) is cut into slices along
 * its length and each slice's width and height become a WhalePart; the locators the game uses (deck, spout, mouth,
 * fluke, tail, the body's pivot) come from ocean.ModelPoints. All in whale-local blocks (x left, y up from the feet,
 * z forward). One per species and age ({@link #of}); a species whose calf has no export of its own borrows its adult's
 * at a calf's size ({@link #scale}), a species with no export at all borrows the blue whale's, and with no export at
 * all a plain tapering body stands in (and a log line), never a crash.
 */
public final class WhaleShape {
    private static final Map<String, WhaleShape> CACHE = new ConcurrentHashMap<>();
    /** A calf's size against its mother when its species has no calf export of its own. */
    static final double CALF_SIZE = 0.33;

    /** The export drawn and measured (the species' own, or the one it borrows). */
    public final String model;
    /** The scale that export is drawn and measured at (1, or a calf's size for a borrowed adult). */
    public final double scale;
    /** Slices: centre z, half length, half width, bottom, top. */
    public final double[][] slices;
    public final double minZ, maxZ, maxY, halfWidth;
    public final Vec3 pivot, spout, mouth, fluke, tail, deck;

    public static WhaleShape of(WhaleSpecies s, boolean calf) {
        String key = s.id + (calf ? "_calf" : "");
        WhaleShape have = CACHE.get(key);
        if (have == null) {
            have = build(s, calf);   // (not computeIfAbsent: a species may borrow another's, which fills the map too)
            WhaleShape raced = CACHE.putIfAbsent(key, have);
            have = raced != null ? raced : have;
        }
        return have;
    }

    private static WhaleShape build(WhaleSpecies s, boolean calf) {
        String own = calf ? s.calfModel : s.model;
        if (exists(own)) {
            return new WhaleShape(own, 1.0, calf ? 4 : 7);
        }
        if (calf && exists(s.model)) {
            return new WhaleShape(s.model, CALF_SIZE, 4);
        }
        if (s != WhaleSpecies.BLUE) {
            Winterworks.LOG.warn("whale shape: no {} export yet: using the blue whale's", own);
            return of(WhaleSpecies.BLUE, calf);
        }
        return new WhaleShape(own, 1.0, calf ? 4 : 7);   // the plain stand-in
    }

    static boolean exists(String model) {
        return WhaleShape.class.getResource("/assets/" + Winterworks.MOD_ID + "/lowpix/" + model + ".geo.json") != null;
    }

    private WhaleShape(String model, double scale, int count) {
        this.model = model;
        this.scale = scale;
        boolean calf = model.endsWith("_calf") || scale < 1;
        double length = calf ? 12.3 : 37, height = calf ? 2.4 : 6.4, width = calf ? 3.4 : 10;
        Vec3 pivotPx = calf ? new Vec3(0, 19, 6.8) : new Vec3(0, 48.83, 20);
        pivot = pt(model, "body", pivotPx);
        spout = pt(model, "spout", new Vec3(pivotPx.x, pivotPx.y * 1.9, pivotPx.z + length * 5));
        mouth = pt(model, "mouth", new Vec3(0, pivotPx.y * 0.4, pivotPx.z + length * 4));
        fluke = pt(model, "fluke", new Vec3(0, pivotPx.y * 1.3, -length * 7));
        tail = pt(model, "tail_1", new Vec3(0, pivotPx.y * 1.3, -length * 5));
        deck = pt(model, "deck", new Vec3(0, 96, 20));
        double[] ext = new double[]{Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
        double[][] sl = slice(model, count, ext, scale);
        if (sl == null) {
            sl = new double[count][];
            ext[0] = -length * 0.62;
            ext[1] = length * 0.38;
            ext[2] = height;
            for (int i = 0; i < count; i++) {
                double z0 = ext[0] + length * i / count, z1 = z0 + length / count;
                double taper = i < count / 2 ? 0.35 + 0.65 * i / (count / 2.0) : 1.0;
                sl[i] = new double[]{(z0 + z1) / 2, (z1 - z0) / 2, width / 2 * taper, height * (1 - taper) * 0.4, height};
            }
        }
        slices = sl;
        minZ = ext[0];
        maxZ = ext[1];
        maxY = ext[2];
        double hw = 0;
        for (double[] s : sl) {
            hw = Math.max(hw, s[2]);
        }
        halfWidth = hw;
    }

    private Vec3 pt(String model, String part, Vec3 fallbackPx) {
        return ModelPoints.get(model, part, fallbackPx).scale(scale / 16.0);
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
    private static double[][] slice(String model, int count, double[] ext, double scale) {
        String path = "/assets/" + Winterworks.MOD_ID + "/lowpix/" + model + ".geo.json";
        try (InputStream in = WhaleShape.class.getResourceAsStream(path)) {
            if (in == null) {
                Winterworks.LOG.warn("whale shape: {} is missing", path);
                return null;
            }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            Map<String, Matrix4f> frames = new HashMap<>();
            Map<String, String> parents = new HashMap<>();
            List<float[]> pts = new ArrayList<>();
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
                            float s = (float) (scale / 16.0);
                            pts.add(new float[]{v.x * s, (24f - v.y) * s, -v.z * s});   // MC model space -> lowpix blocks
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
            if (n.equals("fin_l") || n.equals("fin_r")) {
                return true;
            }
        }
        return false;
    }
}
