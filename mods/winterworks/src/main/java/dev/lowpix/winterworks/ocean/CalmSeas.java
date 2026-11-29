package dev.lowpix.winterworks.ocean;

import dev.lowpix.winterworks.registry.OceanEffects;
import dev.lowpix.winterworks.registry.OceanItems;
import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.registry.FabricBrewingRecipeRegistryBuilder;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potions;
import org.jetbrains.annotations.Nullable;

/**
 * The Potion of Calm Seas (docs/OCEAN_UPDATE.md section 8, round 2): brewed from an awkward potion and
 * {@code ambergris} (redstone: longer, glowstone: stronger; gunpowder, dragon's breath and arrows make the splash,
 * lingering and tipped forms as for any potion). While it lasts, whales won't attack you, and an angry whale hit by a
 * splash of it calms down at once.
 * <p>
 * <b>API for the whale</b> (whale/ calls only this):
 * <ul>
 * <li>{@link #isCalm(LivingEntity)}: is this player (or any living entity) under Calm Seas? A whale must not attack
 * (lunge at, swallow, shake off on purpose) a player for whom this is true.</li>
 * <li>{@link Calmable}: an entity class that implements it (the whale) has {@link Calmable#calmSeas} called, on the
 * server, whenever Calm Seas is put on it: drunk (it can't), splashed ({@code splash} true), from a lingering cloud,
 * a tipped arrow or a command; {@code source} is whoever threw or shot it (or null). An angry whale calms at once.</li>
 * <li>{@link #CALMED}: the same moment as an event, for any living entity (Calmable or not).</li>
 * </ul>
 */
public final class CalmSeas {
    /** The potion's colour (a soft sea-foam teal). */
    public static final int COLOR = 0x5FC9B8;
    /** Durations in ticks: normal 3:00, long 8:00, strong (Calm Seas II) 1:30. */
    public static final int DURATION = 3600, LONG_DURATION = 9600, STRONG_DURATION = 1800;

    /** Fired on the server whenever a living entity gets Calm Seas (or has it renewed). */
    public static final Event<Calmed> CALMED = EventFactory.createArrayBacked(Calmed.class, listeners -> (target, source, splash) -> {
        for (Calmed l : listeners) {
            l.onCalmed(target, source, splash);
        }
    });

    /** Set while a splash potion is splashing (mixin.ocean.CalmSplashMixin), so the event can tell a splash from the rest. */
    private static final ThreadLocal<Boolean> SPLASHING = ThreadLocal.withInitial(() -> false);

    private CalmSeas() {}

    /** Is `e` under the Potion of Calm Seas? (Whales leave such players alone.) */
    public static boolean isCalm(@Nullable LivingEntity e) {
        return e != null && e.hasEffect(OceanEffects.CALM_SEAS);
    }

    /** An entity that reacts to being calmed (the whale). Called on the server. */
    public interface Calmable {
        /** Calm Seas was just put on this entity; `splash`: by a splash potion's hit; `source`: who threw or shot it. */
        void calmSeas(@Nullable Entity source, boolean splash);
    }

    @FunctionalInterface
    public interface Calmed {
        void onCalmed(LivingEntity target, @Nullable Entity source, boolean splash);
    }

    /** The mixin's hook (LivingEntity.addEffect, server): Calm Seas is being put on `target`. */
    public static void calmed(LivingEntity target, @Nullable Entity source) {
        boolean splash = SPLASHING.get();
        if (target instanceof Calmable c) {
            c.calmSeas(source, splash);
        }
        CALMED.invoker().onCalmed(target, source, splash);
    }

    /** mixin.ocean.CalmSplashMixin: a splash potion starts or ends its splash. */
    public static void splashing(boolean on) {
        SPLASHING.set(on);
    }

    public static void init() {
        FabricBrewingRecipeRegistryBuilder.BUILD.register(b -> {
            b.addMix(Potions.AWKWARD, OceanItems.AMBERGRIS, OceanEffects.CALM_SEAS_POTION);
            b.addMix(OceanEffects.CALM_SEAS_POTION, Items.REDSTONE, OceanEffects.LONG_CALM_SEAS_POTION);
            b.addMix(OceanEffects.CALM_SEAS_POTION, Items.GLOWSTONE_DUST, OceanEffects.STRONG_CALM_SEAS_POTION);
        });
    }

    /** The effect: no ticking of its own (the whale asks {@link #isCalm}). */
    public static final class Effect extends MobEffect {
        public Effect() {
            super(MobEffectCategory.BENEFICIAL, COLOR);
        }
    }
}
