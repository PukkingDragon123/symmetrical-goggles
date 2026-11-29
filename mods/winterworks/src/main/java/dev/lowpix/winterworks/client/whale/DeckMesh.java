package dev.lowpix.winterworks.client.whale;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.SheetedDecalTextureGenerator;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.lowpix.winterworks.whale.Whale;
import dev.lowpix.winterworks.whale.WhaleDeck;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.color.block.BlockColors;
import net.minecraft.client.renderer.ItemBlockRenderTypes;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelBakery;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A whale deck's blocks as a cached list of baked quads (faces between deck blocks and the undersides on the deck's
 * plane culled), rebuilt only when the deck changes (its version). Drawn each frame into the entity buffers in the
 * whale's pose with one light value (sampled over the deck) and vanilla's per-face shading; chests (drawn by their
 * item renderer, turned to their facing) and cannons (their aim) are drawn individually. A cell being mined gets the
 * crack overlay.
 */
final class DeckMesh {
    private static final Map<Whale, DeckMesh> CACHE = new WeakHashMap<>();
    private static final float[] SHADE = {0.5f, 1.0f, 0.8f, 0.8f, 0.6f, 0.6f};   // down, up, north, south, west, east

    /** One baked face: its cell (whale-local block corner), its quad, colour and shade, and its layer. */
    private record Face(float x, float y, float z, BakedQuad quad, float r, float g, float b, RenderType type) {}

    private final List<Face> faces = new ArrayList<>();
    private final List<int[]> chests = new ArrayList<>(), cannons = new ArrayList<>();
    private int version = Integer.MIN_VALUE;

    static DeckMesh of(Whale w) {
        return CACHE.computeIfAbsent(w, k -> new DeckMesh());
    }

    private void rebuild(WhaleDeck deck) {
        faces.clear();
        chests.clear();
        cannons.clear();
        Minecraft mc = Minecraft.getInstance();
        BlockRenderDispatcher br = mc.getBlockRenderer();
        BlockColors colors = mc.getBlockColors();
        BlockGetter view = deck.view();
        RandomSource rand = RandomSource.create();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int i : deck.filled()) {
            BlockState s = deck.get(i);
            if (s == null) {
                continue;
            }
            int x = WhaleDeck.ix(i), y = WhaleDeck.iy(i), z = WhaleDeck.iz(i);
            if (WhaleDeck.kind(s) == 2) {
                cannons.add(new int[]{i});
                continue;
            }
            if (s.getRenderShape() == RenderShape.ENTITYBLOCK_ANIMATED) {
                chests.add(new int[]{i});
                continue;
            }
            if (s.getRenderShape() != RenderShape.MODEL) {
                continue;
            }
            pos.set(x, y, z);
            BakedModel model = br.getBlockModel(s);
            RenderType type = ItemBlockRenderTypes.getRenderType(s, true);
            float fx = (float) (WhaleDeck.X0 + x), fy = (float) (WhaleDeck.Y0 + y), fz = (float) (WhaleDeck.Z0 + z);
            for (Direction d : Direction.values()) {
                if (!Block.shouldRenderFace(s, view, pos, d, pos.relative(d))) {
                    continue;
                }
                rand.setSeed(42L);
                for (BakedQuad q : model.getQuads(s, d, rand)) {
                    add(fx, fy, fz, q, s, colors, type);
                }
            }
            rand.setSeed(42L);
            for (BakedQuad q : model.getQuads(s, null, rand)) {
                add(fx, fy, fz, q, s, colors, type);
            }
        }
        version = deck.version;
    }

    private void add(float x, float y, float z, BakedQuad q, BlockState s, BlockColors colors, RenderType type) {
        float r = 1f, g = 1f, b = 1f;
        if (q.isTinted()) {
            int c = colors.getColor(s, null, null, q.getTintIndex());
            r = (c >> 16 & 255) / 255f;
            g = (c >> 8 & 255) / 255f;
            b = (c & 255) / 255f;
        }
        float shade = q.isShade() ? SHADE[q.getDirection().get3DDataValue()] : 1f;
        faces.add(new Face(x, y, z, q, r * shade, g * shade, b * shade, type));
    }

    void render(Whale w, PoseStack pose, MultiBufferSource buffers, int light, float partial) {
        WhaleDeck deck = w.deck;
        if (version != deck.version) {
            rebuild(deck);
        }
        RenderType last = null;
        VertexConsumer vc = null;
        for (Face f : faces) {
            if (f.type != last) {
                last = f.type;
                vc = buffers.getBuffer(last);
            }
            pose.pushPose();
            pose.translate(f.x, f.y, f.z);
            vc.putBulkData(pose.last(), f.quad, f.r, f.g, f.b, 1f, light, OverlayTexture.NO_OVERLAY);
            pose.popPose();
        }
        BlockRenderDispatcher br = Minecraft.getInstance().getBlockRenderer();
        for (int[] c : chests) {
            BlockState s = deck.get(c[0]);
            if (s == null) {
                continue;
            }
            pose.pushPose();
            corner(pose, c[0]);
            float rot = s.hasProperty(ChestBlock.FACING) ? 180f - s.getValue(ChestBlock.FACING).toYRot() : 0f;
            pose.translate(0.5, 0, 0.5);
            pose.mulPose(Axis.YP.rotationDegrees(rot));
            pose.translate(-0.5, 0, -0.5);
            br.renderSingleBlock(s.getBlock().defaultBlockState(), pose, buffers, light, OverlayTexture.NO_OVERLAY);
            pose.popPose();
        }
        long now = w.level().getGameTime();
        for (int[] c : cannons) {
            if (deck.data(c[0]) instanceof WhaleDeck.Cannon cn) {
                pose.pushPose();
                corner(pose, c[0]);
                CannonRenderer.draw(pose, buffers, light, cn.yaw, cn.pitch, (now - cn.fired + partial) / 20f);
                pose.popPose();
            }
        }
        WhaleDeckClient.Mining m = WhaleDeckClient.mining(w);
        if (m != null) {
            BlockState s = deck.get(m.x(), m.y(), m.z());
            if (s != null && s.getRenderShape() == RenderShape.MODEL) {
                pose.pushPose();
                pose.translate(WhaleDeck.X0 + m.x(), WhaleDeck.Y0 + m.y(), WhaleDeck.Z0 + m.z());
                VertexConsumer crack = new SheetedDecalTextureGenerator(buffers.getBuffer(ModelBakery.DESTROY_TYPES.get(m.stage())), pose.last(), 1f);
                BakedModel model = br.getBlockModel(s);
                RandomSource rand = RandomSource.create();
                for (Direction d : new Direction[]{Direction.DOWN, Direction.UP, Direction.NORTH, Direction.SOUTH, Direction.WEST, Direction.EAST, null}) {
                    rand.setSeed(42L);
                    for (BakedQuad q : model.getQuads(s, d, rand)) {
                        crack.putBulkData(pose.last(), q, 1f, 1f, 1f, 1f, light, OverlayTexture.NO_OVERLAY);
                    }
                }
                pose.popPose();
            }
        }
    }

    private static void corner(PoseStack pose, int i) {
        pose.translate(WhaleDeck.X0 + WhaleDeck.ix(i), WhaleDeck.Y0 + WhaleDeck.iy(i), WhaleDeck.Z0 + WhaleDeck.iz(i));
    }

    static void forget(Whale w) {
        CACHE.remove(w);
    }
}
