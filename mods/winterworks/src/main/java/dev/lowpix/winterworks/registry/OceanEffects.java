package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.ocean.CalmSeas;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.item.alchemy.Potion;

/** Tides & Treasures effects and potions (docs/OCEAN_UPDATE.md section 8): Calm Seas (ocean.CalmSeas). */
public final class OceanEffects {
    public static final Holder<MobEffect> CALM_SEAS = Registry.registerForHolder(BuiltInRegistries.MOB_EFFECT,
            Winterworks.id("calm_seas"), new CalmSeas.Effect());
    public static final Holder<Potion> CALM_SEAS_POTION = Registry.registerForHolder(BuiltInRegistries.POTION,
            Winterworks.id("calm_seas"), new Potion("calm_seas", new MobEffectInstance(CALM_SEAS, CalmSeas.DURATION)));
    public static final Holder<Potion> LONG_CALM_SEAS_POTION = Registry.registerForHolder(BuiltInRegistries.POTION,
            Winterworks.id("long_calm_seas"), new Potion("calm_seas", new MobEffectInstance(CALM_SEAS, CalmSeas.LONG_DURATION)));
    public static final Holder<Potion> STRONG_CALM_SEAS_POTION = Registry.registerForHolder(BuiltInRegistries.POTION,
            Winterworks.id("strong_calm_seas"), new Potion("calm_seas", new MobEffectInstance(CALM_SEAS, CalmSeas.STRONG_DURATION, 1)));

    /** The Calm Seas family (normal, long, strong). */
    public static final List<Holder<Potion>> CALM_SEAS_POTIONS = List.of(CALM_SEAS_POTION, LONG_CALM_SEAS_POTION, STRONG_CALM_SEAS_POTION);

    private OceanEffects() {}

    public static void init() {}
}
