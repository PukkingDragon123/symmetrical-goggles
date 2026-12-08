package dev.lowpix.winterworks.client;

import dev.lowpix.winterworks.client.particle.GlobeSnowParticle;
import dev.lowpix.winterworks.client.particle.StunStarParticle;
import dev.lowpix.winterworks.client.render.IcebreakerRenderer;
import dev.lowpix.winterworks.client.render.LauncherItemRenderer;
import dev.lowpix.winterworks.client.render.SnowGlobeRenderer;
import dev.lowpix.winterworks.client.render.WWCartRenderer;
import dev.lowpix.winterworks.express.RailPaint;
import dev.lowpix.winterworks.registry.WWBlocks;
import dev.lowpix.winterworks.registry.WWEntities;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWParticles;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.renderer.entity.ThrownItemRenderer;

public final class WinterworksClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        WWLayers.init();
        EntityRendererRegistry.register(WWEntities.ICEBREAKER, IcebreakerRenderer::new);
        EntityRendererRegistry.register(WWEntities.ICE_SHOT, ThrownItemRenderer::new);
        EntityRendererRegistry.register(WWEntities.COBBLE_BALL, ctx -> new ThrownItemRenderer<>(ctx, 1.4f, false));
        EntityRendererRegistry.register(WWEntities.LOCOMOTIVE, WWCartRenderer::new);
        EntityRendererRegistry.register(WWEntities.DRAGON_LOCOMOTIVE, WWCartRenderer::new);
        EntityRendererRegistry.register(WWEntities.FOX_CART, WWCartRenderer::new);
        EntityRendererRegistry.register(WWEntities.ZOMBIE_CART, WWCartRenderer::new);
        BlockEntityRenderers.register(WWBlocks.SNOW_GLOBE_BE, SnowGlobeRenderer::new);

        LauncherItemRenderer launcher = new LauncherItemRenderer();
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.SNOWBALL_LAUNCHER, launcher);
        BuiltinItemRendererRegistry.INSTANCE.register(WWItems.SNOW_GLOBE, new SnowGlobeRenderer.Item());

        LauncherEffects.init();
        ParticleFactoryRegistry.getInstance().register(WWParticles.GLOBE_SNOW, GlobeSnowParticle.Provider::new);
        ParticleFactoryRegistry.getInstance().register(WWParticles.STUN_STAR, StunStarParticle.Provider::new);

        BlockRenderLayerMap.INSTANCE.putBlocks(RenderType.cutout(), WWBlocks.COASTER_RAIL, WWBlocks.BOOSTER_RAIL, WWBlocks.LIFT_RAIL,
                WWBlocks.TRAP_RAIL, WWBlocks.DROP_RAIL, WWBlocks.DROP_RAIL_OPEN);
        ColorProviderRegistry.BLOCK.register((state, view, pos, tint) -> tint == 0 ? RailPaint.tint(state) : -1,
                WWBlocks.COASTER_RAIL, WWBlocks.BOOSTER_RAIL, WWBlocks.LIFT_RAIL, WWBlocks.TRAP_RAIL, WWBlocks.DROP_RAIL,
                WWBlocks.DROP_RAIL_OPEN);
        ColorProviderRegistry.ITEM.register((stack, tint) -> tint == 0 ? 0xFF8A6B47 : -1,
                WWItems.COASTER_RAIL, WWItems.BOOSTER_RAIL, WWItems.LIFT_RAIL, WWItems.TRAP_RAIL, WWItems.DROP_RAIL);
        ClientTrains.init();
        dev.lowpix.winterworks.client.cold.ColdClient.init();
        dev.lowpix.winterworks.client.boss.BossClient.init();
        dev.lowpix.winterworks.client.bear.BearClient.init();
        dev.lowpix.winterworks.client.dagger.DaggerClient.init();
        dev.lowpix.winterworks.client.amber.AmberClient.init();
        dev.lowpix.winterworks.client.golem.GolemClient.init();
        dev.lowpix.winterworks.client.hex.HexClient.init();
        dev.lowpix.winterworks.client.curse.CurseClient.init();
        dev.lowpix.winterworks.client.nether.NetherClient.init();
        dev.lowpix.winterworks.client.fletching.FletchingClient.init();   // ---- Feathers & Flight: the Fletching Table
        dev.lowpix.winterworks.client.end.EndWorldClient.init();
        dev.lowpix.winterworks.client.endmob.EndMobClient.init();
        dev.lowpix.winterworks.client.endgear.EndGearClient.init();
        dev.lowpix.winterworks.client.endboss.EndBossClient.init();
        dev.lowpix.winterworks.client.end.MeteorClient.init();   // ---- section 16: falling meteorites
        // ---- 0.4 fixes: rails (docs/FIXES_0_4.md)
        dev.lowpix.winterworks.client.express.ExpressClient.init();
        // ---- 0.4 fixes: Soul Bull (docs/FIXES_0_4.md)
        dev.lowpix.winterworks.client.soulbull.SoulBullClient.init();
        // ---- 0.4 fixes: Harvester (docs/FIXES_0_4.md "The Harvester", the Amber Age plants and sniffers)
        dev.lowpix.winterworks.client.harvester.HarvesterClient.init();
        // ---- end 0.4 fixes: Harvester
        // ---- Feathers & Flight: eagles (docs/feathers/EAGLES.md)
        dev.lowpix.winterworks.client.eagle.EagleClient.init();
        // ---- Round 2 section 1: our 2D icons are vanilla's, restyled at atlas build time (docs/ROUND_2.md)
        dev.lowpix.winterworks.client.icons.OverlaySource.register();
        dev.lowpix.winterworks.client.icons.ModIconShots.init();   // dev only: -Dwinterworks.modiconshots=true
        BlockWallShots.init();   // dev only: -Dwinterworks.blockwallshots=true
        SpawnCensus.init();   // dev only: -Dwinterworks.spawncensus=true
        // ---- round 2: the 3D weapons and their icons (docs/ROUND_2.md section 2)
        dev.lowpix.winterworks.client.weapons.WeaponsClient.init();
        // ---- Feathers & Flight: parrots (docs/feathers/PARROTS.md)
        dev.lowpix.winterworks.client.parrot.ParrotClient.init();
        ShowcaseDirector.init();
    }
}
