package dev.lowpix.winterworks.client.express;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.client.render.WWModel;
import dev.lowpix.winterworks.express.RailSparks;
import java.util.Set;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.TntMinecartRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.vehicle.AbstractMinecart;
import net.minecraft.world.entity.vehicle.MinecartTNT;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.Vec3;

/**
 * Draws a vanilla minecart (any of the seven kinds) with its Winterworks model (examples/src/winterworks_minecarts.py):
 * on the track like vanilla's renderer, but its spoked wheels turn with the distance rolled, the tub bounces on the
 * rail joints, sways gently and rolls out through curves on its springs (CartMotion), and the wheels throw sparks when
 * it brakes hard. The cargo is part of the model: a lit furnace shows its fire (and smokes from its stack), a primed
 * TNT cart's fuse glows and the cart flashes and swells like vanilla's, the command block's lamp blinks and the
 * spawner's soul core turns. A cart given a custom display block (commands) shows that block in its tub instead.
 */
public class VanillaCartRenderer<T extends AbstractMinecart> extends EntityRenderer<T> {
    /** The parts every kind shares; everything else on the body is cargo. */
    private static final Set<String> BASE = Set.of("cart", "body", "hull", "floor");
    private static final String[] BASE_PREFIX = {"sole_", "axle_", "wheel_", "beam_", "buffer_", "hook_", "wall_", "lip_",
            "band_", "end_", "bandend_", "post_", "plaque_"};
    private static final String[] WHEELS = {"wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"};
    private static final float RIDE_LIFT = 1f / 16f;   // the 3D track's rail tops are 2 px up, vanilla's plane 1 px

    private final WWModel<T> model;
    private final String kind;
    private final BlockRenderDispatcher blocks;

    public VanillaCartRenderer(EntityRendererProvider.Context ctx, String kind) {
        super(ctx);
        this.kind = kind;
        this.model = new WWModel<>(ctx.bakeLayer(MinecartModels.layer(kind)), kind);
        this.blocks = ctx.getBlockRenderDispatcher();
        this.shadowRadius = 0.7f;
    }

    static boolean isBase(String part) {
        if (BASE.contains(part)) {
            return true;
        }
        for (String p : BASE_PREFIX) {
            if (part.startsWith(p)) {
                return true;
            }
        }
        return false;
    }

    @Override
    public ResourceLocation getTextureLocation(T cart) {
        return model.texture;
    }

    @Override
    public void render(T cart, float yaw, float partial, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(cart, yaw, partial, pose, buffers, light);
        pose.pushPose();
        long l = cart.getId() * 493286711L;   // vanilla's tiny per-cart offset against z-fighting between carts
        l = l * l * 4392167121L + l * 98761L;
        pose.translate((((l >> 16 & 7L) + 0.5F) / 8.0F - 0.5F) * 0.004F, (((l >> 20 & 7L) + 0.5F) / 8.0F - 0.5F) * 0.004F,
                (((l >> 24 & 7L) + 0.5F) / 8.0F - 0.5F) * 0.004F);
        double x = Mth.lerp(partial, cart.xOld, cart.getX());
        double y = Mth.lerp(partial, cart.yOld, cart.getY());
        double z = Mth.lerp(partial, cart.zOld, cart.getZ());
        CartMotion m = CartMotion.of(cart);
        Vec3 track = cart.getPos(x, y, z);
        Vec3 d = null;
        Vec3 at = new Vec3(x, y, z);
        if (track != null) {
            Vec3 a = cart.getPosOffs(x, y, z, 0.3f);
            Vec3 b = cart.getPosOffs(x, y, z, -0.3f);
            a = a == null ? track : a;
            b = b == null ? track : b;
            pose.translate(track.x - x, (a.y + b.y) / 2.0 - y, track.z - z);
            at = new Vec3(track.x, (a.y + b.y) / 2.0, track.z);
            Vec3 dd = b.subtract(a);
            if (dd.horizontalDistanceSqr() > 1.0e-6) {
                d = dd.normalize();
            }
        }
        if (d == null) {   // off the track: vanilla's yaw and pitch
            float pitch = Mth.lerp(partial, cart.xRotO, cart.getXRot());
            d = new Vec3(Mth.cos(yaw * Mth.DEG_TO_RAD), Math.tan(pitch / 73f), Mth.sin(yaw * Mth.DEG_TO_RAD)).normalize();
        }
        d = m.continuous(d);   // carts never flip end for end on a curve: their cargo isn't symmetric
        Vec3 fwd = new Vec3(d.x, 0, d.z).normalize();
        m.update(cart, partial, at, fwd);
        yaw = (float) (Math.atan2(d.z, d.x) * Mth.RAD_TO_DEG);
        float pitch = (float) (Math.atan(d.y / Math.max(1.0e-4, Math.sqrt(d.x * d.x + d.z * d.z))) * 73.0);
        effects(cart, m, at, fwd);

        pose.translate(0f, RIDE_LIFT, 0f);
        pose.mulPose(Axis.YP.rotationDegrees(180.0f - yaw));
        pose.mulPose(Axis.ZP.rotationDegrees(-pitch));
        float hurt = cart.getHurtTime() - partial;
        float dmg = Math.max(0f, cart.getDamage() - partial);
        if (hurt > 0f) {
            pose.mulPose(Axis.XP.rotationDegrees(Mth.sin(hurt) * hurt * dmg / 10.0f * cart.getHurtDir()));
        }
        pose.mulPose(Axis.YP.rotationDegrees(90f));   // the model runs along its Z; vanilla's frame along X

        // ---- pose the model: wheels, springs, cargo
        model.reset();
        for (String w : WHEELS) {
            model.get(w).ifPresent(p -> p.xRot = (float) m.spin);
        }
        ModelPart body = model.get("body").orElse(null);
        float bounce = m.bounce();
        float roll = m.rollTotal(cart.getId());
        if (body != null) {
            body.y -= bounce;          // model space is Y down
            body.zRot = -roll;         // lowpix +Z roll is model-space -Z
            body.xRot = bounce * 0.012f;
        }
        float age = cart.tickCount + partial;
        boolean custom = cart.hasCustomDisplay();
        BlockState display = cart.getDisplayBlockState();
        boolean lit = display.hasProperty(BlockStateProperties.LIT) && display.getValue(BlockStateProperties.LIT);
        boolean glow = true;
        int overlay = OverlayTexture.NO_OVERLAY;
        switch (kind) {
            case "furnace_minecart" -> {
                model.show("fire", lit);
                model.show("fire_r", lit);
                model.show("grate", !lit);
                model.show("grate_r", !lit);
                glow = lit;
            }
            case "chest_minecart" -> model.get("lid").ifPresent(p -> p.zRot = -bounce * 0.06f);   // rattles on the joints
            case "spawner_minecart" -> model.get("core").ifPresent(p -> {
                p.yRot = age * 0.06f;
                p.y -= Mth.sin(age * 0.1f) * 0.5f;
            });
            case "tnt_minecart" -> {
                int fuse = cart instanceof MinecartTNT tnt ? tnt.getFuse() : -1;
                glow = fuse > -1;
                if (fuse > -1) {
                    if (fuse - partial + 1.0f < 10.0f && body != null) {   // swells before it blows, like vanilla's
                        float g = Mth.clamp(1.0f - (fuse - partial + 1.0f) / 10.0f, 0f, 1f);
                        g *= g;
                        g *= g;
                        float s = 1.0f + g * 0.3f;
                        body.xScale = s;
                        body.yScale = s;
                        body.zScale = s;
                    }
                    if (fuse / 5 % 2 == 0) {
                        overlay = OverlayTexture.pack(OverlayTexture.u(1.0f), 10);
                    }
                }
            }
            default -> {
            }
        }
        pose.pushPose();
        pose.translate(0.0, 1.5, 0.0);
        pose.scale(-1.0f, -1.0f, 1.0f);
        if (custom) {
            model.mask(VanillaCartRenderer::isBase);
        }
        model.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(model.texture)), light, overlay, 0xFFFFFFFF);
        if (model.hasGlow && glow && !custom) {
            boolean lampOn = (cart.tickCount / 10) % 3 != 0;   // the command block's signal lamp blinks
            model.mask(n -> !n.equals("lamp") || lampOn);
            model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(model.glowTexture)), 0xF000F0, OverlayTexture.NO_OVERLAY,
                    0xFFFFFFFF);
        }
        model.unmask();
        pose.popPose();
        if (custom && display.getRenderShape() != RenderShape.INVISIBLE) {
            // a custom display block sits on the tub floor (7 px up), raised by its display offset like vanilla's
            pose.pushPose();
            pose.translate(0.0, (bounce + 7f) / 16f + 0.75f * (cart.getDisplayOffset() - 6) / 16f, 0.0);
            pose.mulPose(Axis.ZP.rotation(-roll));
            pose.scale(0.75f, 0.75f, 0.75f);
            pose.translate(-0.5, 0.0, -0.5);
            if (cart instanceof MinecartTNT tnt) {
                int fuse = tnt.getFuse();
                TntMinecartRenderer.renderWhiteSolidBlock(blocks, display, pose, buffers, light, fuse > -1 && fuse / 5 % 2 == 0);
            } else {
                blocks.renderSingleBlock(display, pose, buffers, light, OverlayTexture.NO_OVERLAY);
            }
            pose.popPose();
        }
        pose.popPose();
    }

    /** Once a tick: brake sparks from the wheels, smoke from a lit furnace's stack, sparks from a lit fuse. */
    private void effects(T cart, CartMotion m, Vec3 at, Vec3 fwd) {
        if (cart.level() == null || net.minecraft.client.Minecraft.getInstance().isPaused()) {
            return;
        }
        boolean newTick = m.lastTick != cart.tickCount;
        double decel = m.braking(cart);
        if (!newTick) {
            return;
        }
        RandomSource r = cart.getRandom();
        Vec3 left = new Vec3(fwd.z, 0, -fwd.x);
        if (decel > 0) {
            int n = Math.min(12, 2 + (int) (decel * 200));
            double dir = Math.signum(m.tickSpeed > 0 ? (cart.getX() - cart.xOld) * fwd.x + (cart.getZ() - cart.zOld) * fwd.z : 1);
            for (int i = 0; i < n; i++) {
                double side = r.nextBoolean() ? 1 : -1, end = r.nextBoolean() ? 1 : -1;
                Vec3 p = at.add(fwd.scale(end * 6 / 16.0)).add(left.scale(side * 4.75 / 16.0)).add(0, 2 / 16.0, 0);
                Vec3 v = fwd.scale(dir * (0.1 + r.nextDouble() * 0.2)).add(left.scale(side * r.nextDouble() * 0.08))
                        .add(0, 0.05 + r.nextDouble() * 0.12, 0);
                cart.level().addParticle(RailSparks.RAIL_SPARK, p.x, p.y, p.z, v.x, v.y, v.z);
            }
        }
        if (kind.equals("furnace_minecart") && cart.getDisplayBlockState().hasProperty(BlockStateProperties.LIT)
                && cart.getDisplayBlockState().getValue(BlockStateProperties.LIT) && r.nextInt(3) == 0) {
            Vec3 p = at.add(fwd.scale(3.5 / 16.0)).add(0, 25 / 16.0, 0);
            cart.level().addParticle(r.nextInt(3) == 0 ? ParticleTypes.LARGE_SMOKE : ParticleTypes.SMOKE, p.x, p.y, p.z,
                    0, 0.04 + r.nextDouble() * 0.03, 0);
        }
        if (cart instanceof MinecartTNT tnt && tnt.getFuse() > -1) {
            Vec3 p = at.add(fwd.scale(-4.5 / 16.0)).add(0, 19 / 16.0, 0);
            cart.level().addParticle(ParticleTypes.SMALL_FLAME, p.x, p.y, p.z, 0, 0.02, 0);
            if (r.nextBoolean()) {
                cart.level().addParticle(RailSparks.RAIL_SPARK, p.x, p.y, p.z, (r.nextDouble() - 0.5) * 0.1, 0.1,
                        (r.nextDouble() - 0.5) * 0.1);
            }
        }
    }
}
