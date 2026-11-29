package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.oceanfarm.HermitCrab;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

/** The hermit crab (docs/OCEAN_UPDATE.md section 13). Its spawn rules are in oceanfarm.OceanFarmFeature. */
public final class OceanFarmEntities {
    public static final EntityType<HermitCrab> HERMIT_CRAB = reg("hermit_crab",
            EntityType.Builder.of(HermitCrab::new, MobCategory.CREATURE).sized(0.5f, 0.4f).eyeHeight(0.25f).clientTrackingRange(8));

    private OceanFarmEntities() {}

    private static <T extends Entity> EntityType<T> reg(String name, EntityType.Builder<T> b) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, Winterworks.id(name), b.build(Winterworks.id(name).toString()));
    }

    public static void init() {
        FabricDefaultAttributeRegistry.register(HERMIT_CRAB, HermitCrab.createAttributes());
    }
}
