package dev.lowpix.winterworks.client.fletching;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.fletching.ArrowSpec;
import dev.lowpix.winterworks.fletching.FletchedArrowItem;
import dev.lowpix.winterworks.fletching.Fletching;
import dev.lowpix.winterworks.fletching.FletchingItems;
import dev.lowpix.winterworks.fletching.FletchingRegistry;
import net.fabricmc.fabric.api.client.item.v1.ItemTooltipCallback;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.core.component.DataComponents;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * The Fletching Table's client side: its screen, the arrow renderer and trails, the layered arrow icons (the model
 * picks the head and fletching layers through item properties; the parrot vanes and the dipped tip are tinted) and
 * the bow's pull animation, which follows the arrow's draw time.
 */
public final class FletchingClient {
    /** Item properties: index / 10 + 0.01 (they're clamped to 0..1, so the models test index / 10). */
    static final ResourceLocation HEAD = Winterworks.id("head"), FLETCHING = Winterworks.id("fletching"), TIPPED = Winterworks.id("tipped");

    private FletchingClient() {}

    public static void init() {
        MenuScreens.register(FletchingRegistry.FLETCHING_TABLE, FletchingTableScreen::new);
        EntityRendererRegistry.register(FletchingRegistry.FLETCHED_ARROW, FletchedArrowRenderer::new);
        ParticleFactoryRegistry.getInstance().register(FletchingRegistry.PLUME, FletchingParticles.Plume.Provider::new);
        ParticleFactoryRegistry.getInstance().register(FletchingRegistry.GOLD_SPARK, FletchingParticles.Spark.Provider::new);
        ParticleFactoryRegistry.getInstance().register(FletchingRegistry.AIR_STREAK, FletchingParticles.AirRing.Provider::new);

        ColorProviderRegistry.ITEM.register(FletchingClient::tint, FletchingItems.FLETCHED_ARROW, FletchingItems.GOLDEN_ARROW);
        for (Item item : new Item[]{FletchingItems.FLETCHED_ARROW, FletchingItems.GOLDEN_ARROW}) {
            ItemProperties.register(item, HEAD, (stack, level, entity, seed) -> spec(stack).head().ordinal() / 10f + 0.01f);
            ItemProperties.register(item, FLETCHING, (stack, level, entity, seed) -> spec(stack).fletching().ordinal() / 10f + 0.01f);
            ItemProperties.register(item, TIPPED, (stack, level, entity, seed) -> stack.has(DataComponents.POTION_CONTENTS) ? 1f : 0f);
        }
        // the bow's pull follows the draw time of the arrow it would shoot (heavy heads draw slower)
        ItemProperties.register(Items.BOW, ResourceLocation.withDefaultNamespace("pull"), (stack, level, entity, seed) -> {
            if (entity == null || entity.getUseItem() != stack) {
                return 0f;
            }
            return (stack.getUseDuration(entity) - entity.getUseItemRemainingTicks()) / (20f * drawScale(entity, stack));
        });
        // vanilla's arrows get the same numbers as ours
        ItemTooltipCallback.EVENT.register((stack, context, type, lines) -> {
            if (stack.is(Items.ARROW) || stack.is(Items.TIPPED_ARROW) || stack.is(Items.SPECTRAL_ARROW)) {
                FletchedArrowItem.statLines(ArrowSpec.PLAIN, lines::add);
            }
        });
        FletchingShots.init();   // dev only: -Dwinterworks.fletchingshots=true
    }

    private static ArrowSpec spec(ItemStack stack) {
        ArrowSpec spec = ArrowSpec.of(stack);
        return spec == null ? ArrowSpec.PLAIN : spec;
    }

    private static float drawScale(LivingEntity entity, ItemStack bow) {
        ArrowSpec spec = ArrowSpec.of(entity.getProjectile(bow));
        return spec == null ? 1f : spec.drawScale();
    }

    /** Layer 2 (the vanes) takes a parrot feather's colour; layer 3 (the dipped tip) the potion's. */
    private static int tint(ItemStack stack, int layer) {
        if (layer == 2) {
            ArrowSpec spec = spec(stack);
            return spec.fletching() == Fletching.PARROT ? 0xFF000000 | spec.trail() : -1;
        }
        if (layer == 3) {
            PotionContents p = stack.get(DataComponents.POTION_CONTENTS);
            return p == null ? -1 : 0xFF000000 | p.getColor();
        }
        return -1;
    }
}
