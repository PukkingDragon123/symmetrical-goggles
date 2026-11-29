package dev.lowpix.winterworks.client.oceanfarm;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.oceanmob.OceanModel;
import dev.lowpix.winterworks.oceanfarm.HermitCrab;
import java.util.List;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * The hermit crab (lowpix `hermit_crab`, docs/OCEAN_UPDATE.md section 13): its one shell of three shown, idle blended
 * into the sideways `walk` scuttle as it speeds up (it turns side-on to the way it walks, some to the left, some to the
 * right), `hide` blended in as it pulls into its shell (hiding or asleep), `swap`, `pick` and `drop` on cue, and the
 * item it carries held in its big claw (the `item` locator).
 */
public class HermitCrabRenderer extends MobRenderer<HermitCrab, HermitCrabRenderer.Model> {
    private static final List<String> SHELLS = List.of("shell_nautilus", "shell_conch", "shell_turtle");
    /** From the model root to the claw-tip locator. */
    private static final List<String> TO_ITEM = List.of("crab", "body", "claw_l", "item");

    public HermitCrabRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new Model(ctx.bakeLayer(OceanFarmClient.HERMIT_CRAB)), 0.3f);
        addLayer(new CarriedLayer(this, ctx));
    }

    @Override
    public ResourceLocation getTextureLocation(HermitCrab e) {
        return model.texture;
    }

    @Override
    protected void setupRotations(HermitCrab e, PoseStack pose, float bob, float yaw, float partial, float scale) {
        super.setupRotations(e, pose, bob, yaw, partial, scale);
        float walk = Mth.clamp(e.walkAnimation.speed(partial) * 3.5f, 0f, 1f);
        if (walk > 0.001f) {   // side-on to the way it walks: a crab's scuttle
            pose.mulPose(Axis.YP.rotationDegrees((e.getId() % 2 == 0 ? 80f : -80f) * walk));
        }
    }

    public static class Model extends OceanModel<HermitCrab> {
        Model(ModelPart root) {
            super(root, "hermit_crab");
        }

        @Override
        public void setupAnim(HermitCrab e, float limbSwing, float limbAmount, float age, float headYaw, float headPitch) {
            reset();
            for (int i = 0; i < SHELLS.size(); i++) {
                show(SHELLS.get(i), i == e.shell());
            }
            float partial = age - e.tickCount;
            float walk = Mth.clamp(limbAmount * 3.5f, 0f, 1f);
            blend("idle", age / 20f, 1f - walk);
            blend("walk", limbSwing * 0.12f, walk);
            float in = Mth.lerp(partial, e.shellBlendO, e.shellBlend);
            if (in > 0.01f) {
                blend("hide", lengthOf("hide") * Math.min(1f, in), 1f);
            }
            oneShot(e.swapState, "swap", age);
            oneShot(e.pickState, "pick", age);
            oneShot(e.dropState, "drop", age);
            if (in < 0.5f) {
                get("body").ifPresent(b -> b.yRot += headYaw * Mth.DEG_TO_RAD * 0.3f);
            }
        }
    }

    /** The carried item, held in the big claw. */
    private static final class CarriedLayer extends RenderLayer<HermitCrab, Model> {
        private final net.minecraft.client.renderer.entity.ItemRenderer items;

        CarriedLayer(RenderLayerParent<HermitCrab, Model> parent, EntityRendererProvider.Context ctx) {
            super(parent);
            this.items = ctx.getItemRenderer();
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, HermitCrab e, float limb, float amount, float partial, float age,
                           float yaw, float pitch) {
            ItemStack held = e.carried();
            if (held.isEmpty()) {
                return;
            }
            pose.pushPose();
            ModelPart p = getParentModel().root();
            p.translateAndRotate(pose);
            for (String name : TO_ITEM) {
                if (!p.hasChild(name)) {
                    pose.popPose();
                    return;
                }
                p = p.getChild(name);
                p.translateAndRotate(pose);
            }
            pose.mulPose(Axis.XP.rotationDegrees(90f));
            pose.scale(0.45f, 0.45f, 0.45f);
            items.renderStatic(e, held, ItemDisplayContext.GROUND, false, pose, buffers, e.level(), light, OverlayTexture.NO_OVERLAY, e.getId());
            pose.popPose();
        }
    }
}
