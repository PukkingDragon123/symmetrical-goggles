package dev.lowpix.winterworks.client.endgear;

import com.mojang.blaze3d.platform.InputConstants;
import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.client.weapons.WeaponIcons;
import dev.lowpix.winterworks.end.Petrify;
import dev.lowpix.winterworks.endgear.DragonEggs;
import dev.lowpix.winterworks.endgear.Dragonling;
import dev.lowpix.winterworks.endgear.EndGearPayloads;
import dev.lowpix.winterworks.registry.EndEntities;
import dev.lowpix.winterworks.registry.EndItems;
import dev.lowpix.winterworks.registry.EndParticles;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.item.v1.ItemTooltipCallback;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.particle.v1.ParticleFactoryRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.BuiltinItemRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Items;
import org.lwjgl.glfw.GLFW;

/**
 * Client side of the Living End's gear (docs/END_UPDATE.md sections 9, 11-13): the 3D Obsidian Shield and Monolith Wand
 * (with 16 x 16 icons in slots) and End Glider (3D in slots too), the Dragonling renderer, the petrification shell, the
 * obsidian_crack particle, the wand beam, the glider's jets, the cracked-egg item models and the dragon breath key.
 */
public final class EndGearClient {
    public static final KeyMapping DRAGON_BREATH = new KeyMapping("key.winterworks.dragon_breath", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_R,
            "key.categories.winterworks");

    private EndGearClient() {}

    public static void init() {
        GearLayers.init();
        BuiltinItemRendererRegistry.INSTANCE.register(EndItems.OBSIDIAN_SHIELD, new ObsidianShieldRenderer());
        BuiltinItemRendererRegistry.INSTANCE.register(EndItems.MONOLITH_BULWARK, new ObsidianShieldRenderer(GearLayers.MONOLITH_BULWARK,
                "monolith_bulwark", WeaponIcons.MONOLITH_BULWARK, "gem"));
        BuiltinItemRendererRegistry.INSTANCE.register(EndItems.MONOLITH_WAND, new MonolithWandRenderer());
        BuiltinItemRendererRegistry.INSTANCE.register(EndItems.END_GLIDER, new EndGliderRenderer());
        EntityRendererRegistry.register(EndEntities.DRAGONLING, DragonlingRenderer::new);
        ParticleFactoryRegistry pf = ParticleFactoryRegistry.getInstance();
        pf.register(EndParticles.OBSIDIAN_CRACK, ObsidianCrackParticle.Provider::new);
        pf.register(EndParticles.GLIDER_ROCK, s -> new GliderParticle.Provider(s, GliderParticle.Kind.ROCK));
        pf.register(EndParticles.GLIDER_SPARK, s -> new GliderParticle.Provider(s, GliderParticle.Kind.SPARK));
        pf.register(EndParticles.GLIDER_EMBER, s -> new GliderParticle.Provider(s, GliderParticle.Kind.EMBER));
        pf.register(EndParticles.END_POLLEN, s -> new GliderParticle.Provider(s, GliderParticle.Kind.POLLEN));
        pf.register(EndParticles.WAND_MOTE, s -> new WandParticle.Provider(s, WandParticle.Kind.MOTE));
        pf.register(EndParticles.WAND_RUNE, s -> new WandParticle.Provider(s, WandParticle.Kind.RUNE));
        HudRenderCallback.EVENT.register(GliderHud::render);
        ItemTooltipCallback.EVENT.register((stack, ctx, type, lines) -> {
            if (stack.is(EndItems.END_POLLEN)) {
                lines.add(Component.translatable("item.winterworks.end_pollen.tip").withStyle(ChatFormatting.GRAY));
            }
        });

        // item model overrides: the shield's blocking pose; the cracked dragon eggs (item/dragon_egg_cracked_1, _2)
        for (net.minecraft.world.item.Item shield : new net.minecraft.world.item.Item[]{EndItems.OBSIDIAN_SHIELD, EndItems.MONOLITH_BULWARK}) {
            ItemProperties.register(shield, ResourceLocation.withDefaultNamespace("blocking"),
                    (stack, level, entity, seed) -> entity != null && entity.isUsingItem() && entity.getUseItem() == stack ? 1f : 0f);
        }
        ItemProperties.register(Items.DRAGON_EGG, Winterworks.id("egg_cracks"),
                (stack, level, entity, seed) -> Math.min(2, DragonEggs.cracks(stack)) / 2f);

        KeyBindingHelper.registerKeyBinding(DRAGON_BREATH);
        ClientPlayNetworking.registerGlobalReceiver(EndGearPayloads.WandBeam.TYPE, (payload, ctx) -> GearEffects.onBeam(payload));
        ClientPlayNetworking.registerGlobalReceiver(EndGearPayloads.WandSummon.TYPE, (payload, ctx) -> WandFx.onSummon(payload));
        ClientPlayNetworking.registerGlobalReceiver(EndGearPayloads.WandFizzle.TYPE, (payload, ctx) -> WandFx.onFizzle(payload));
        WorldRenderEvents.AFTER_ENTITIES.register(GearEffects::renderBeams);
        WorldRenderEvents.AFTER_ENTITIES.register(WandFx::render);
        WorldRenderEvents.LAST.register(WandFx::frame);
        HudRenderCallback.EVENT.register(WandFx::hud);
        HudRenderCallback.EVENT.register(PetrifyShell::hud);
        ClientTickEvents.END_CLIENT_TICK.register(mc -> {
            GearEffects.tickGliders(mc);
            WandFx.tick(mc);
            while (DRAGON_BREATH.consumeClick()) {
                if (mc.player != null && mc.player.getVehicle() instanceof Dragonling d && d.isTeen()
                        && ClientPlayNetworking.canSend(EndGearPayloads.DragonBreath.TYPE)) {
                    ClientPlayNetworking.send(new EndGearPayloads.DragonBreath());
                }
            }
        });
        ClientTickEvents.START_CLIENT_TICK.register(mc -> {   // petrified: the hands are stone too (no dropping, swapping or switching)
            if (localFrozen()) {
                while (mc.options.keyDrop.consumeClick()) {
                    // swallowed
                }
                while (mc.options.keySwapOffhand.consumeClick()) {
                    // swallowed
                }
                for (KeyMapping k : mc.options.keyHotbarSlots) {
                    while (k.consumeClick()) {
                        // swallowed
                    }
                }
            }
        });
        EndGearShots.init();
        WandShots.init();
        GliderShots.init();
        Round3Shots.init();
    }

    /** The local player is petrified: no turning, no input, no attacking or using. */
    public static boolean localFrozen() {
        Minecraft mc = Minecraft.getInstance();
        return mc.player != null && Petrify.isFrozen(mc.player);
    }
}
