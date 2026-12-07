package dev.lowpix.winterworks.fletching;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.ColorParticleOption;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.MenuType;

/** The Fletching Table's entity, menu and particles (items: {@link FletchingItems}). */
public final class FletchingRegistry {
    /** Every fletched and golden arrow in flight (vanilla arrows stay vanilla). */
    public static final EntityType<FletchedArrow> FLETCHED_ARROW = Registry.register(BuiltInRegistries.ENTITY_TYPE,
            Winterworks.id("fletched_arrow"), EntityType.Builder.<FletchedArrow>of(FletchedArrow::new, MobCategory.MISC)
                    .sized(0.5f, 0.5f).eyeHeight(0.13f).clientTrackingRange(6).updateInterval(20).build(Winterworks.id("fletched_arrow").toString()));

    public static final MenuType<FletchingTableMenu> FLETCHING_TABLE = Registry.register(BuiltInRegistries.MENU,
            Winterworks.id("fletching_table"), new MenuType<>(FletchingTableMenu::new, FeatureFlags.VANILLA_SET));

    /** A soft mote of down in a colour (the parrot trail; white streaks behind eagle arrows). */
    public static final ParticleType<ColorParticleOption> PLUME = Registry.register(BuiltInRegistries.PARTICLE_TYPE,
            Winterworks.id("plume"), FabricParticleTypes.complex(false, ColorParticleOption::codec, ColorParticleOption::streamCodec));
    /** A twinkling golden spark (golden arrows). */
    public static final SimpleParticleType GOLD_SPARK = Registry.register(BuiltInRegistries.PARTICLE_TYPE,
            Winterworks.id("gold_spark"), FabricParticleTypes.simple(false));
    /** A thin streak of air behind a very fast (eagle) arrow. */
    public static final SimpleParticleType AIR_STREAK = Registry.register(BuiltInRegistries.PARTICLE_TYPE,
            Winterworks.id("air_streak"), FabricParticleTypes.simple(false));

    private FletchingRegistry() {}

    public static void init() {}
}
