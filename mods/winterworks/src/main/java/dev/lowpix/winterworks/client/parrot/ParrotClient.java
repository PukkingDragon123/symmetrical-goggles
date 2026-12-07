package dev.lowpix.winterworks.client.parrot;

import dev.lowpix.winterworks.parrot.ParrotBreed;
import dev.lowpix.winterworks.parrot.ParrotFeatherColors;
import dev.lowpix.winterworks.parrot.ParrotFeatherItem;
import dev.lowpix.winterworks.parrot.ParrotItems;
import dev.lowpix.winterworks.parrot.ParrotParticles;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback;
import net.minecraft.client.renderer.entity.ParrotRenderer;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import org.jetbrains.annotations.Nullable;

/**
 * Client side of the parrots (docs/feathers/PARROTS.md): the "!" and golden twinkle particles, the feather icon's tints
 * (ParrotFeatherColors), the bundle in a parrot's feet (ParrotBundleLayer) and the dev-only screenshots (ParrotShots).
 * Rare breeds' textures, the head shake / nod / baby head and the baby's size are mixin.parrot.client.*.
 */
public final class ParrotClient {
    /** The shoulder parrot being drawn (mixin.parrot.client.ParrotOnShoulderLayerMixin), so its rare texture is used. */
    @Nullable
    public static CompoundTag shoulder;

    private ParrotClient() {}

    public static void init() {
        ParticleFactoryRegistry.getInstance().register(ParrotParticles.ALARM, ParrotAlarmParticle.Provider::new);
        ParticleFactoryRegistry.getInstance().register(ParrotParticles.GLINT, ParrotGlintParticle.Provider::new);
        ColorProviderRegistry.ITEM.register((stack, tint) -> ParrotFeatherColors.tint(ParrotFeatherItem.color(stack), tint),
                ParrotItems.PARROT_FEATHER);
        LivingEntityFeatureRendererRegistrationCallback.EVENT.register((type, renderer, helper, ctx) -> {
            if (renderer instanceof ParrotRenderer parrots) {
                helper.register(new ParrotBundleLayer(parrots, ctx.getItemRenderer()));
            }
        });
        ParrotShots.init();
    }

    /** The rare texture of the shoulder parrot being drawn, or null (vanilla's own). */
    @Nullable
    public static ResourceLocation shoulderTexture() {
        CompoundTag tag = shoulder;
        if (tag == null || !tag.contains("WinterworksParrot")) {
            return null;
        }
        ParrotBreed b = ParrotBreed.byId(tag.getCompound("WinterworksParrot").getString("Breed"));
        return b == null ? null : b.texture();
    }
}
