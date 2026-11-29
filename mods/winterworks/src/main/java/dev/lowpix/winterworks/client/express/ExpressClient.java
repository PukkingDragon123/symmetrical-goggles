package dev.lowpix.winterworks.client.express;

import dev.lowpix.winterworks.express.CartKind;
import dev.lowpix.winterworks.express.RailPaint;
import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWItems;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import net.minecraft.client.renderer.RenderType;

/**
 * Client side of the Winter Express 0.4 fixes: the Switch Rail's render layer and paint, and the 3D inventory icons
 * of the locomotives and carts.
 */
public final class ExpressClient {
    private ExpressClient() {}

    public static void init() {
        BlockRenderLayerMap.INSTANCE.putBlocks(RenderType.cutout(), WWBlocks.SWITCH_RAIL);
        ColorProviderRegistry.BLOCK.register((state, view, pos, tint) -> tint == 0 ? RailPaint.tint(state) : -1, WWBlocks.SWITCH_RAIL);
        ColorProviderRegistry.ITEM.register((stack, tint) -> tint == 0 ? 0xFF8A6B47 : -1, WWItems.SWITCH_RAIL);

        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.LOCOMOTIVE, new CartItemRenderer(CartKind.LOCOMOTIVE));
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.DRAGON_LOCOMOTIVE, new CartItemRenderer(CartKind.DRAGON_LOCOMOTIVE));
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.FOX_CART, new CartItemRenderer(CartKind.FOX_CART));
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.ZOMBIE_CART, new CartItemRenderer(CartKind.ZOMBIE_CART));
        MinecartModels.init();   // round 2: the new minecarts
        ExpressShots.init();
        RailShots.init();
        RailsV2Shots.init();
    }
}
