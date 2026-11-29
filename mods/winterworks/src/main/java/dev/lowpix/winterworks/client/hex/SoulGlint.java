package dev.lowpix.winterworks.client.hex;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.blaze3d.vertex.VertexFormat;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.hex.CursedItems;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.IdentityHashMap;
import java.util.Map;
import java.util.SequencedMap;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;

/**
 * The soul glint (docs/FIXES_0_4.md "Cursed books and cursed gear"): every item carrying a curse (hex.CursedItems)
 * glints with three pixel-art soul-fire souls rising through it instead of vanilla's purple shimmer. These are
 * vanilla's five glint render types with the soul textures (misc/soul_glint_item.png, misc/soul_glint_entity.png;
 * additive like vanilla's) and their own texturing. While a cursed stack is drawn (mixin.client.hex.SoulGlintItemMixin and the armour
 * layers) the vanilla glint types resolve to these (mixin.client.hex.SoulGlintTypeMixin); they have fixed buffers
 * (mixin.client.hex.SoulGlintBuffersMixin) and are drawn when vanilla draws its glints.
 */
public final class SoulGlint extends RenderType {
    static final ResourceLocation ITEM_TEXTURE = Winterworks.id("textures/misc/soul_glint_item.png");
    static final ResourceLocation ENTITY_TEXTURE = Winterworks.id("textures/misc/soul_glint_entity.png");

    // The glint textures are pixel art (examples/src/winterworks_soul_art.py), sampled nearest and laid 1:1 on the
    // pixels they cover. Items: soul_glint_item.png is one 16 x 16 tile with three souls, and item uvs are atlas uvs,
    // so the matrix scales by (atlas width / 16, atlas height / 16): one glint texel = one atlas texel = one pixel of a
    // 16 px item, and every cursed item carries the three souls. The atlas size is read at runtime (it grows with
    // resource packs and mods). Armour: soul_glint_entity.png is 32 x 16 and the armour uv is scaled by 2, so one glint
    // texel = one pixel of a 64 x 32 armour texture.
    private static final int ITEM_TILE = 16, ENTITY_TILE_W = 32, ENTITY_TILE_H = 16;
    private static final TexturingStateShard ITEM_TEXTURING = new TexturingStateShard("winterworks_soul_glint_texturing",
            SoulGlint::setupItemTexturing, RenderSystem::resetTextureMatrix);
    private static final TexturingStateShard ENTITY_TEXTURING = new TexturingStateShard("winterworks_soul_entity_glint_texturing",
            () -> setupTexturing(2.0f, 2.0f, ENTITY_TILE_W, ENTITY_TILE_H), RenderSystem::resetTextureMatrix);

    public static final RenderType ARMOR_ENTITY_GLINT = create("winterworks_soul_armor_entity_glint", DefaultVertexFormat.POSITION_TEX,
            VertexFormat.Mode.QUADS, 1536, CompositeState.builder()
                    .setShaderState(RENDERTYPE_ARMOR_ENTITY_GLINT_SHADER)
                    .setTextureState(new TextureStateShard(ENTITY_TEXTURE, false, false))
                    .setWriteMaskState(COLOR_WRITE)
                    .setCullState(NO_CULL)
                    .setDepthTestState(EQUAL_DEPTH_TEST)
                    .setTransparencyState(GLINT_TRANSPARENCY)
                    .setTexturingState(ENTITY_TEXTURING)
                    .setLayeringState(VIEW_OFFSET_Z_LAYERING)
                    .createCompositeState(false));
    public static final RenderType GLINT_TRANSLUCENT = create("winterworks_soul_glint_translucent", DefaultVertexFormat.POSITION_TEX,
            VertexFormat.Mode.QUADS, 1536, CompositeState.builder()
                    .setShaderState(RENDERTYPE_GLINT_TRANSLUCENT_SHADER)
                    .setTextureState(new TextureStateShard(ITEM_TEXTURE, false, false))
                    .setWriteMaskState(COLOR_WRITE)
                    .setCullState(NO_CULL)
                    .setDepthTestState(EQUAL_DEPTH_TEST)
                    .setTransparencyState(GLINT_TRANSPARENCY)
                    .setTexturingState(ITEM_TEXTURING)
                    .setOutputState(ITEM_ENTITY_TARGET)
                    .createCompositeState(false));
    public static final RenderType GLINT = create("winterworks_soul_glint", DefaultVertexFormat.POSITION_TEX,
            VertexFormat.Mode.QUADS, 1536, CompositeState.builder()
                    .setShaderState(RENDERTYPE_GLINT_SHADER)
                    .setTextureState(new TextureStateShard(ITEM_TEXTURE, false, false))
                    .setWriteMaskState(COLOR_WRITE)
                    .setCullState(NO_CULL)
                    .setDepthTestState(EQUAL_DEPTH_TEST)
                    .setTransparencyState(GLINT_TRANSPARENCY)
                    .setTexturingState(ITEM_TEXTURING)
                    .createCompositeState(false));
    public static final RenderType ENTITY_GLINT = create("winterworks_soul_entity_glint", DefaultVertexFormat.POSITION_TEX,
            VertexFormat.Mode.QUADS, 1536, CompositeState.builder()
                    .setShaderState(RENDERTYPE_ENTITY_GLINT_SHADER)
                    .setTextureState(new TextureStateShard(ENTITY_TEXTURE, false, false))
                    .setWriteMaskState(COLOR_WRITE)
                    .setCullState(NO_CULL)
                    .setDepthTestState(EQUAL_DEPTH_TEST)
                    .setTransparencyState(GLINT_TRANSPARENCY)
                    .setOutputState(ITEM_ENTITY_TARGET)
                    .setTexturingState(ENTITY_TEXTURING)
                    .createCompositeState(false));
    public static final RenderType ENTITY_GLINT_DIRECT = create("winterworks_soul_entity_glint_direct", DefaultVertexFormat.POSITION_TEX,
            VertexFormat.Mode.QUADS, 1536, CompositeState.builder()
                    .setShaderState(RENDERTYPE_ENTITY_GLINT_DIRECT_SHADER)
                    .setTextureState(new TextureStateShard(ENTITY_TEXTURE, false, false))
                    .setWriteMaskState(COLOR_WRITE)
                    .setCullState(NO_CULL)
                    .setDepthTestState(EQUAL_DEPTH_TEST)
                    .setTransparencyState(GLINT_TRANSPARENCY)
                    .setTexturingState(ENTITY_TEXTURING)
                    .createCompositeState(false));

    /** Vanilla glint type -> its soul twin (built with the flag down, so these are vanilla's own instances). */
    private static final Map<RenderType, RenderType> SOUL = new IdentityHashMap<>();
    private static final Deque<Boolean> DRAWING = new ArrayDeque<>();
    private static final Deque<Float> SCALES = new ArrayDeque<>();
    private static boolean cursed;
    private static float uvScale = 1f;

    static {
        SOUL.put(RenderType.armorEntityGlint(), ARMOR_ENTITY_GLINT);
        SOUL.put(RenderType.glint(), GLINT);
        SOUL.put(RenderType.glintTranslucent(), GLINT_TRANSLUCENT);
        SOUL.put(RenderType.entityGlint(), ENTITY_GLINT);
        SOUL.put(RenderType.entityGlintDirect(), ENTITY_GLINT_DIRECT);
    }

    private SoulGlint(String name, VertexFormat format, VertexFormat.Mode mode, int size, boolean crumbling, boolean sort,
                      Runnable setup, Runnable clear) {
        super(name, format, mode, size, crumbling, sort, setup, clear);
    }

    /** The item glint: atlas uv * (atlas size / 16), so a glint texel lands on exactly one item pixel. */
    private static void setupItemTexturing() {
        TextureAtlasSprite probe = Minecraft.getInstance().getTextureAtlas(TextureAtlas.LOCATION_BLOCKS)
                .apply(MissingTextureAtlasSprite.getLocation());
        float atlasW = Math.round(probe.contents().width() / (probe.getU1() - probe.getU0()));
        float atlasH = Math.round(probe.contents().height() / (probe.getV1() - probe.getV0()));
        if (!(atlasW > 0) || !(atlasH > 0)) {   // no atlas yet: vanilla's usual 1024
            atlasW = atlasH = 1024;
        }
        setupTexturing(atlasW / ITEM_TILE, atlasH / ITEM_TILE, ITEM_TILE, ITEM_TILE);
    }

    /**
     * The souls rise through the item one pixel at a time (a whole tile every 8 glint seconds, so 16 s at the default
     * glint speed) and sway a pixel to each side; the offset is always a whole number of texels, so glint pixels stay
     * on item pixels and never smear. Only translation: a turning texture matrix pivots on the atlas corner, which would
     * sweep each item's souls past at a speed set by where its sprite sits in the atlas. The glint speed option applies.
     */
    private static void setupTexturing(float scaleU, float scaleV, int tileW, int tileH) {
        double t = Util.getMillis() / 1000.0 * Minecraft.getInstance().options.glintSpeed().get();
        int sway = (int) Math.round(Math.sin(t * 0.8) * 1.2 + Math.sin(t * 0.31 + 1.0) * 0.4);   // -1, 0 or +1 px
        long rise = (long) Math.floor(t * tileH / 8.0) % tileH;
        RenderSystem.setTextureMatrix(new Matrix4f().translation((float) sway / tileW, (float) rise / tileH, 0f)
                .scale(scaleU, scaleV, 1f));
    }

    // ------------------------------------------------------------------------------------------------ while drawing

    /** A stack starts being drawn (the armour layers): glint with souls if it carries a curse. */
    public static void push(ItemStack stack) {
        push(stack, null);
    }

    /**
     * A stack starts being drawn with this model (ItemRenderer.render). An item whose sprite is bigger than 16 px (the
     * 32 x 32 hexed and cursed books) gets its glint uvs scaled by 16 / sprite size (itemGlint), so its souls come out
     * the same size as on any 16 px item: three per item, one glint texel = a 2 x 2 block of its pixels, still crisp.
     */
    public static void push(ItemStack stack, BakedModel model) {
        DRAWING.push(cursed);
        SCALES.push(uvScale);
        cursed = !stack.isEmpty() && stack.hasFoil() && CursedItems.cursed(stack);
        uvScale = 1f;
        if (cursed && model != null) {
            TextureAtlasSprite sprite = model.getParticleIcon();
            int size = sprite == null ? 16 : Math.max(sprite.contents().width(), sprite.contents().height());
            if (size > ITEM_TILE) {
                uvScale = (float) ITEM_TILE / size;
            }
        }
    }

    public static void pop() {
        cursed = !DRAWING.isEmpty() && DRAWING.pop();
        uvScale = SCALES.isEmpty() ? 1f : SCALES.pop();
    }

    /**
     * ItemRenderer.getFoilBuffer: the glint half of the item's vertex consumer. For a big-sprite cursed item it is
     * wrapped so its uvs are scaled (see push); everything else passes through untouched.
     */
    public static VertexConsumer itemGlint(VertexConsumer glint) {
        return cursed && uvScale != 1f ? new ScaledUv(glint, uvScale) : glint;
    }

    /** A vertex consumer that scales the uvs it passes on (positions and everything else unchanged). */
    private record ScaledUv(VertexConsumer to, float k) implements VertexConsumer {
        @Override
        public VertexConsumer addVertex(float x, float y, float z) {
            to.addVertex(x, y, z);
            return this;
        }

        @Override
        public VertexConsumer setColor(int r, int g, int b, int a) {
            to.setColor(r, g, b, a);
            return this;
        }

        @Override
        public VertexConsumer setUv(float u, float v) {
            to.setUv(u * k, v * k);
            return this;
        }

        @Override
        public VertexConsumer setUv1(int u, int v) {
            to.setUv1(u, v);
            return this;
        }

        @Override
        public VertexConsumer setUv2(int u, int v) {
            to.setUv2(u, v);
            return this;
        }

        @Override
        public VertexConsumer setNormal(float x, float y, float z) {
            to.setNormal(x, y, z);
            return this;
        }

        @Override
        public void addVertex(float x, float y, float z, int color, float u, float v, int overlay, int light,
                              float nx, float ny, float nz) {
            to.addVertex(x, y, z, color, u * k, v * k, overlay, light, nx, ny, nz);
        }
    }

    /** The glint type to use now for a vanilla one. */
    public static RenderType resolve(RenderType vanilla) {
        if (!cursed) {
            return vanilla;
        }
        RenderType soul = SOUL.get(vanilla);
        return soul == null ? vanilla : soul;
    }

    /** RenderBuffers: give each soul glint its own fixed buffer, like vanilla's glints. */
    public static void addFixedBuffers(SequencedMap<RenderType, ByteBufferBuilder> buffers) {
        for (RenderType soul : SOUL.values()) {
            buffers.putIfAbsent(soul, new ByteBufferBuilder(soul.bufferSize()));
        }
    }

    /** LevelRenderer ended a vanilla glint batch: end its soul twin with it. */
    public static void endWith(MultiBufferSource.BufferSource buffers, RenderType vanilla) {
        RenderType soul = SOUL.get(vanilla);
        if (soul != null) {
            buffers.endBatch(soul);
        }
    }
}
