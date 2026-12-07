package dev.lowpix.winterworks.eagle;

import dev.lowpix.winterworks.registry.WWItems;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Eagles (docs/feathers/EAGLES.md): registration, attributes, natural spawns (rare, in mountains, windswept hills, taiga
 * and savanna), the wild nests (tree crowns there, high cliffs in the mountains) and the creative tab entries. Brushing
 * eggs out of nests is mixin.eagle.BrushItemEagleMixin; the client is client.eagle.EagleClient.
 */
public final class EagleFeature {
    private EagleFeature() {}

    public static void init() {
        Eagles.init();
        FabricDefaultAttributeRegistry.register(Eagles.EAGLE, EagleEntity.createAttributes());
        SpawnPlacements.register(Eagles.EAGLE, SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING, EagleEntity::checkSpawnRules);
        BiomeModifications.addSpawn(BiomeSelectors.tag(Eagles.HABITAT), MobCategory.CREATURE, Eagles.EAGLE, 2, 1, 1);
        BiomeModifications.addFeature(BiomeSelectors.tag(Eagles.HABITAT), GenerationStep.Decoration.TOP_LAYER_MODIFICATION, Eagles.TREE_NESTS);
        BiomeModifications.addFeature(BiomeSelectors.tag(Eagles.CLIFFS), GenerationStep.Decoration.TOP_LAYER_MODIFICATION, Eagles.CLIFF_NESTS);
        ItemGroupEvents.modifyEntriesEvent(BuiltInRegistries.CREATIVE_MODE_TAB.getResourceKey(WWItems.TAB).orElseThrow())
                .register(entries -> {
                    entries.accept(Eagles.EAGLE_FEATHER);
                    entries.accept(Eagles.EAGLE_EGG);
                    entries.accept(Eagles.EAGLE_NEST_ITEM);
                    entries.accept(Eagles.FALCONERS_GLOVE);
                    entries.accept(Eagles.EAGLE_SPAWN_EGG);
                });
    }
}
