package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.oceanmob.OceanModel;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhaleDeck;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.phys.Vec3;
import dev.lowpix.winterworks.whale.WhaleShape;
import dev.lowpix.winterworks.whale.WhaleSpecies;
import java.util.HashMap;
import java.util.Map;

/**
 * The whale and its calf (lowpix {@code whale}, {@code whale_calf}; docs/OCEAN_UPDATE.md section 12): one renderer, two
 * models, four colour textures each ({@code whale_<variant>.png}, {@code whale_calf_<variant>.png}). Idle and swim blend by
 * speed; the one-shots (breathe, lunge, shake, mouth_close) play from entity events, mouth_open holds its last frame
 * while the mouth is open, sing loops while it sings. The body pitches about its pivot as it climbs or dives.
 * <p>
 * The deck's blocks are drawn by {@link DeckLayer} in the model's own pose, attached to the {@code body} bone (the deck
 * locator's frame), from a mesh cached per whale ({@link DeckMesh}); while the deck has blocks the body bone is held at
 * rest so the drawn blocks sit exactly on their collision boxes (no lag, no z-fighting: the blocks' undersides on the
 * deck's plane are culled).
 */
public class WhaleRenderer extends MobRenderer<Whale, WhaleRenderer.Model> {
    private static final String[] VARIANTS = {"slate", "blue", "dusk", "white"};
    /** One model per export that exists (whale, whale_calf, sperm_whale, sperm_whale_calf). */
    private final Map<String, Model> models = new HashMap<>();
    private final Map<String, ResourceLocation> textures = new HashMap<>();

    public WhaleRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new Model(ctx.bakeLayer(WhaleClient.layer("whale")), "whale"), 4.5f);
        models.put("whale", model);
        for (WhaleSpecies s : WhaleSpecies.values()) {
            for (String name : new String[]{s.model, s.calfModel}) {
                if (!models.containsKey(name) && WhaleClient.hasExport(name)) {
                    models.put(name, new Model(ctx.bakeLayer(WhaleClient.layer(name)), name));
                }
            }
        }
        addLayer(new DeckLayer(this));
    }

    /**
     * The blue whale's exports take a colour variant ({@code whale_<variant>.png}); any other export has its own single
     * texture ({@code sperm_whale.png}).
     */
    @Override
    public ResourceLocation getTextureLocation(Whale w) {
        String m = w.shape().model;
        String tex = m.equals(WhaleSpecies.BLUE.model) || m.equals(WhaleSpecies.BLUE.calfModel) ? m + "_" + VARIANTS[w.getVariant()] : m;
        return textures.computeIfAbsent(tex, t -> Winterworks.id("textures/entity/" + t + ".png"));
    }

    @Override
    public void render(Whale w, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        WhaleShape s = w.shape();
        model = models.getOrDefault(s.model, models.get("whale"));
        shadowRadius = (float) Math.max(1.2, s.halfWidth * 0.85);
        super.render(w, yaw, partial, pose, buffers, light);
    }

    @Override
    protected void scale(Whale w, PoseStack pose, float partial) {
        float s = (float) w.shape().scale;   // a calf drawn from its mother's export (no calf export of its own)
        if (s != 1f) {
            pose.scale(s, s, s);
        }
    }

    @Override
    protected void setupRotations(Whale w, PoseStack pose, float bob, float yaw, float partial, float scale) {
        super.setupRotations(w, pose, bob, yaw, partial, scale);
        float pitch = Mth.lerp(partial, w.xRotO, w.getXRot());
        if (pitch != 0f) {
            Vec3 p = w.shape().pivot;
            pose.translate(0, p.y, -p.z);
            pose.mulPose(Axis.XP.rotationDegrees(-pitch));
            pose.translate(0, -p.y, p.z);
        }
    }

    @Override
    protected float getFlipDegrees(Whale w) {
        return 160f;   // a dead whale rolls belly up
    }

    public static class Model extends OceanModel<Whale> {
        final ModelPart body;
        final PartPose bodyRest;

        Model(ModelPart root, String name) {
            super(root, name);
            body = get("body").orElse(root);
            bodyRest = body.getInitialPose();
        }

        @Override
        public void setupAnim(Whale w, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
            reset();
            float t = age / 20f;
            float partial = age - w.tickCount;
            float sw = Mth.lerp(partial, w.swimBlendO, w.swimBlend);
            if (w.isSinging()) {
                blend("sing", t, 1f);
            } else {
                blend("idle", t, 1f - sw);
                blend("swim", t, sw);
            }
            oneShot(w.breatheAnim, "breathe", age);
            oneShot(w.lungeAnim, "lunge", age);
            boolean shaking = oneShot(w.shakeAnim, "shake", age);
            hold(w.mouthOpenAnim, "mouth_open", age);
            oneShot(w.mouthCloseAnim, "mouth_close", age);
            if (w.decked() && !shaking) {
                body.loadPose(bodyRest);   // a built-on back stays put, exactly on its collision boxes
            }
        }

        /** Plays a one-shot and holds its last frame while its state runs. */
        private void hold(AnimationState s, String clip, float age) {
            if (!s.isStarted()) {
                return;
            }
            s.updateTime(age, 1f);
            float end = lengthOf(clip);
            poseAt(clip, Math.min(end - 0.001f, s.getAccumulatedTime() / 1000f));
        }
    }

    /** The deck's blocks, drawn in the body bone's frame (see the class comment). */
    static final class DeckLayer extends RenderLayer<Whale, Model> {
        DeckLayer(RenderLayerParent<Whale, Model> parent) {
            super(parent);
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, Whale w, float limbSwing, float limbAmount, float partial,
                           float age, float headYaw, float headPitch) {
            if (w.isCalf() || w.deck.isEmpty()) {
                return;
            }
            Model m = getParentModel();
            pose.pushPose();
            m.root().translateAndRotate(pose);
            if (m.body != m.root()) {
                m.body.translateAndRotate(pose);
            }
            // from the body bone's space (MC model pixels / 16) into whale-local blocks (x left, y up, z forward)
            pose.translate(-m.bodyRest.x / 16f, (24f - m.bodyRest.y) / 16f, -m.bodyRest.z / 16f);
            pose.scale(1f, -1f, -1f);
            Vec3 lightAt = w.frame(partial).toWorld(0, w.deck.y0 + 1.2, w.deck.z0 + WhaleDeck.L / 2.0);
            int deckLight = LevelRenderer.getLightColor(w.level(), BlockPos.containing(lightAt));
            DeckMesh.of(w).render(w, pose, buffers, deckLight, partial);
            pose.popPose();
        }
    }
}
