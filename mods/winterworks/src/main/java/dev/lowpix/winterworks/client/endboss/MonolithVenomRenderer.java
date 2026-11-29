package dev.lowpix.winterworks.client.endboss;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.lowpix.winterworks.endboss.MonolithVenom;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * A glob of the Monolith's cobra venom (endboss.MonolithVenom): a wobbling sickly-green core of light in a violet haze,
 * trailing drops (the entity's particles).
 */
public class MonolithVenomRenderer extends EntityRenderer<MonolithVenom> {
    public MonolithVenomRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
    }

    @Override
    public void render(MonolithVenom e, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        float age = e.tickCount + partial;
        VertexConsumer g = buffers.getBuffer(RenderType.dragonRays());
        Matrix4f m = pose.last().pose();
        Vec3 camv = entityRenderDispatcher.camera.getPosition().subtract(e.getPosition(partial));
        Vector3f cam = new Vector3f((float) camv.x, (float) camv.y, (float) camv.z);
        Vector3f c = new Vector3f(0f, 0.2f, 0f);
        float wob = 1f + 0.12f * Mth.sin(age * 0.9f);
        DragonLightBeamRenderer.flare(g, m, c, cam, 0.65f * wob, 170, 70, 230, 120);
        DragonLightBeamRenderer.flare(g, m, c, cam, 0.38f * wob, 150, 245, 90, 230);
        DragonLightBeamRenderer.flare(g, m, c, cam, 0.16f, 235, 255, 190, 255);
        super.render(e, yaw, partial, pose, buffers, light);
    }

    @Override
    public ResourceLocation getTextureLocation(MonolithVenom e) {
        return TextureAtlas.LOCATION_BLOCKS;
    }
}
