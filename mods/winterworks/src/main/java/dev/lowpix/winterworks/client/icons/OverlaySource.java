package dev.lowpix.winterworks.client.icons;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.mixin.harvester.client.SpriteSourcesAccessor;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.client.renderer.texture.SpriteContents;
import net.minecraft.client.renderer.texture.atlas.SpriteSource;
import net.minecraft.client.renderer.texture.atlas.SpriteSourceType;
import net.minecraft.client.resources.metadata.animation.FrameSize;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceMetadata;

/**
 * An atlas sprite source (`winterworks:overlay`, in assets/minecraft/atlases/blocks.json; written by
 * examples/src/winterworks_vanilla_icons.py) that stacks textures into a new sprite when the atlas is built: the first
 * is the base (the first frame of an animation), each next one is drawn over it (alpha over, scaled to the base's size
 * pixel for pixel). The cracked dragon eggs are vanilla's own egg texture with our cracks on top, so no vanilla pixel
 * ships in the jar and a resource pack's egg gets our cracks. Sibling of vanilla's paletted_permutations, which
 * recolours our other vanilla-derived icons.
 */
public record OverlaySource(Map<ResourceLocation, List<ResourceLocation>> sprites) implements SpriteSource {
    public static final MapCodec<OverlaySource> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.unboundedMap(ResourceLocation.CODEC, Codec.list(ResourceLocation.CODEC)).fieldOf("sprites")
                    .forGetter(OverlaySource::sprites)
    ).apply(i, OverlaySource::new));
    public static final SpriteSourceType TYPE = new SpriteSourceType(CODEC);

    /** Registers the source type (before the first resource load: the client initializer). */
    public static void register() {
        SpriteSourcesAccessor.ww$types().putIfAbsent(Winterworks.id("overlay"), TYPE);
    }

    @Override
    public void run(ResourceManager resources, Output out) {
        sprites.forEach((id, layers) -> {
            List<Resource> found = new ArrayList<>();
            for (ResourceLocation tex : layers) {
                Optional<Resource> res = resources.getResource(TEXTURE_ID_CONVERTER.idToFile(tex));
                if (res.isEmpty()) {
                    Winterworks.LOG.warn("overlay sprite {}: no texture {}", id, tex);
                    return;
                }
                found.add(res.get());
            }
            out.add(id, (SpriteSource.SpriteSupplier) loader -> stack(id, found));
        });
    }

    private static SpriteContents stack(ResourceLocation id, List<Resource> layers) {
        NativeImage dst = null;
        try {
            for (Resource r : layers) {
                try (InputStream in = r.open(); NativeImage src = NativeImage.read(in)) {
                    if (dst == null) {
                        int w = src.getWidth(), h = Math.min(src.getHeight(), w);
                        dst = new NativeImage(w, h, true);
                        dst.copyFrom(src);
                        continue;
                    }
                    int w = dst.getWidth(), h = dst.getHeight();
                    int sw = src.getWidth(), sh = Math.min(src.getHeight(), sw);
                    for (int y = 0; y < h; y++) {
                        for (int x = 0; x < w; x++) {
                            int top = src.getPixelRGBA(x * sw / w, y * sh / h);   // ABGR
                            int a = top >>> 24;
                            if (a == 0) {
                                continue;
                            }
                            dst.setPixelRGBA(x, y, a == 255 ? top : over(top, dst.getPixelRGBA(x, y)));
                        }
                    }
                }
            }
            return dst == null ? null : new SpriteContents(id, new FrameSize(dst.getWidth(), dst.getHeight()), dst,
                    ResourceMetadata.EMPTY);
        } catch (Exception e) {
            Winterworks.LOG.error("overlay sprite {} failed", id, e);
            if (dst != null) {
                dst.close();
            }
            return null;
        }
    }

    /** `top` over `under`, both ABGR. */
    private static int over(int top, int under) {
        float ta = (top >>> 24) / 255f, ua = (under >>> 24) / 255f;
        float oa = ta + ua * (1 - ta);
        if (oa <= 0) {
            return 0;
        }
        int out = Math.round(oa * 255) << 24;
        for (int s = 0; s < 24; s += 8) {
            float t = (top >> s) & 0xFF, u = (under >> s) & 0xFF;
            out |= Math.min(255, Math.round((t * ta + u * ua * (1 - ta)) / oa)) << s;
        }
        return out;
    }

    @Override
    public SpriteSourceType type() {
        return TYPE;
    }
}
