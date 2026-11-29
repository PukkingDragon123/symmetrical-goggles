package dev.lowpix.winterworks.ocean;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.lowpix.winterworks.Winterworks;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Locators and pivots of the lowpix creature models, read at runtime from their exports
 * ({@code assets/winterworks/lowpix/<model>.geo.json}, on the classpath on both sides), so gameplay follows the art
 * when a model is re-exported at another size. Points are in the model's rest pose, in lowpix pixels (x to the
 * model's left, y up from its feet, z forward), at the scale the model is built at. Cached per model and part; a
 * missing model or part gives the caller's fallback (and a log line), never a crash.
 */
public final class ModelPoints {
    private static final Map<String, Map<String, Vec3>> CACHE = new ConcurrentHashMap<>();

    private ModelPoints() {}

    /** Where part (or locator) `part` of `model` sits, in lowpix pixels; `fallback` if it can't be read. */
    public static Vec3 get(String model, String part, Vec3 fallback) {
        Vec3 v = CACHE.computeIfAbsent(model, ModelPoints::load).get(part);
        if (v == null) {
            Winterworks.LOG.warn("lowpix model {} has no part {}: using {}", model, part, fallback);
            CACHE.get(model).put(part, fallback);
            return fallback;
        }
        return v;
    }

    private static Map<String, Vec3> load(String model) {
        Map<String, Vec3> out = new ConcurrentHashMap<>();
        String path = "/assets/" + Winterworks.MOD_ID + "/lowpix/" + model + ".geo.json";
        try (InputStream in = ModelPoints.class.getResourceAsStream(path)) {
            if (in == null) {
                Winterworks.LOG.warn("lowpix model {} is missing", path);
                return out;
            }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            Map<String, Matrix4f> frames = new HashMap<>();
            for (JsonElement e : root.getAsJsonArray("parts")) {   // parents come before their children
                JsonObject p = e.getAsJsonObject();
                JsonArray o = p.getAsJsonArray("offset"), r = p.getAsJsonArray("rotation");
                Matrix4f m = p.get("parent").isJsonNull() ? new Matrix4f() : new Matrix4f(frames.getOrDefault(p.get("parent").getAsString(),
                        new Matrix4f()));
                // as ModelPart.translateAndRotate: translate by the offset, then rotate Z, Y, X
                m.translate(o.get(0).getAsFloat(), o.get(1).getAsFloat(), o.get(2).getAsFloat());
                m.rotateZYX(r.get(2).getAsFloat(), r.get(1).getAsFloat(), r.get(0).getAsFloat());
                frames.put(p.get("name").getAsString(), m);
                Vector3f at = m.transformPosition(new Vector3f());
                out.put(p.get("name").getAsString(), new Vec3(at.x, 24.0 - at.y, -at.z));   // MC model space -> lowpix
            }
        } catch (java.io.IOException | RuntimeException ex) {
            Winterworks.LOG.warn("lowpix model {} unreadable: {}", path, ex.toString());
        }
        return out;
    }
}
