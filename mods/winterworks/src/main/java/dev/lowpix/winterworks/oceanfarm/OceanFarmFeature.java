package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmEntities;
import dev.lowpix.winterworks.registry.OceanFarmItems;
import java.util.List;
import java.util.Map;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.level.storage.loot.LootPool;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.entries.EmptyLootItem;
import net.minecraft.world.level.storage.loot.entries.LootItem;
import net.minecraft.world.level.storage.loot.functions.SetItemCountFunction;
import net.minecraft.world.level.storage.loot.providers.number.ConstantValue;
import net.minecraft.world.level.storage.loot.providers.number.UniformGenerator;

/**
 * Pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13), a Tides & Treasures feature of its own
 * (package oceanfarm): oyster patches on the warm and lukewarm reefs and the temperate shelf, sea glass on beaches,
 * hermit crabs on beaches and in the warm shallows, treasure loot (buried treasure, shipwrecks, sunken treasure, deep
 * shipwrecks, ocean ruin archaeology), and dispensers spreading Shell Grit. Its blocks keep the rest: oysters
 * (OysterClusterBlock, OysterFilter), the Pearl Sprinkler, Enriched Farmland, Greenhouse Glass (Greenhouse), the Pearl
 * Compass and the crabs (HermitCrab). Data: tools/data_ocean_farm.py.
 */
public final class OceanFarmFeature {
    private OceanFarmFeature() {}

    private static ResourceKey<PlacedFeature> placed(String name) {
        return ResourceKey.create(Registries.PLACED_FEATURE, Winterworks.id(name));
    }

    private static ResourceKey<LootTable> table(String id) {
        return ResourceKey.create(Registries.LOOT_TABLE, ResourceLocation.parse(id));
    }

    public static void init() {
        OceanFarmWorldgen.init();
        // oysters: warm and lukewarm reefs, and the temperate ocean's shallow shelf; sea glass on beaches
        BiomeModifications.addFeature(BiomeSelectors.includeByKey(Biomes.WARM_OCEAN, Biomes.LUKEWARM_OCEAN, Biomes.DEEP_LUKEWARM_OCEAN),
                GenerationStep.Decoration.VEGETAL_DECORATION, placed("reef_oysters"));
        BiomeModifications.addFeature(BiomeSelectors.includeByKey(Biomes.OCEAN), GenerationStep.Decoration.VEGETAL_DECORATION,
                placed("shelf_oysters"));
        BiomeModifications.addFeature(BiomeSelectors.includeByKey(Biomes.BEACH), GenerationStep.Decoration.VEGETAL_DECORATION,
                placed("beach_sea_glass"));
        // hermit crabs: on the beach sand and on the floor of the warm shallows (HermitCrab#checkSpawnRules)
        SpawnPlacements.register(OceanFarmEntities.HERMIT_CRAB, SpawnPlacementTypes.NO_RESTRICTIONS, Heightmap.Types.OCEAN_FLOOR,
                HermitCrab::checkSpawnRules);
        BiomeModifications.addSpawn(BiomeSelectors.includeByKey(Biomes.BEACH), MobCategory.CREATURE, OceanFarmEntities.HERMIT_CRAB, 8, 2, 4);
        BiomeModifications.addSpawn(BiomeSelectors.includeByKey(Biomes.WARM_OCEAN, Biomes.LUKEWARM_OCEAN), MobCategory.CREATURE,
                OceanFarmEntities.HERMIT_CRAB, 4, 1, 3);
        ShellGritItem.registerDispenser(OceanFarmItems.SHELL_GRIT);
        loot();
    }

    private static List<Item> glass() {
        return OceanFarmBlocks.SEA_GLASS.values().stream().map(Block::asItem).toList();
    }

    /** Pearls and sea glass in the sea's treasure. */
    private static void loot() {
        Map<ResourceKey<LootTable>, Kind> pools = Map.of(
                table("minecraft:chests/buried_treasure"), Kind.BEACH,
                table("minecraft:chests/shipwreck_treasure"), Kind.WRECK,
                table("minecraft:chests/shipwreck_supply"), Kind.SUPPLY,
                table("winterworks:chests/sunken_treasure"), Kind.TREASURE,
                table("winterworks:chests/deep_shipwreck_treasure"), Kind.TREASURE,
                table("winterworks:chests/deep_shipwreck_supply"), Kind.SUPPLY);
        ResourceKey<LootTable> warmRuin = table("minecraft:archaeology/ocean_ruin_warm"), coldRuin = table("minecraft:archaeology/ocean_ruin_cold");
        LootTableEvents.MODIFY.register((key, builder, source, registries) -> {
            if (!source.isBuiltin()) {
                return;
            }
            Kind kind = pools.get(key);
            if (kind != null) {
                builder.withPool(pool(kind));
            } else if (key.equals(warmRuin) || key.equals(coldRuin)) {
                // archaeology gives one item a brush: sea glass joins the table's one pool
                builder.modifyPools(p -> glass().forEach(g -> p.add(LootItem.lootTableItem(g).setWeight(1))));
            }
        });
    }

    private enum Kind { BEACH, WRECK, SUPPLY, TREASURE }

    private static LootPool.Builder pool(Kind kind) {
        LootPool.Builder p = LootPool.lootPool().setRolls(ConstantValue.exactly(1));
        switch (kind) {
            case BEACH -> {
                p.add(LootItem.lootTableItem(OceanFarmItems.PEARL).setWeight(6).apply(SetItemCountFunction.setCount(UniformGenerator.between(1, 3))));
                glass().forEach(g -> p.add(LootItem.lootTableItem(g).setWeight(2).apply(SetItemCountFunction.setCount(UniformGenerator.between(2, 5)))));
                p.add(LootItem.lootTableItem(OceanFarmItems.PEARL_NECKLACE).setWeight(1));
                p.add(EmptyLootItem.emptyItem().setWeight(3));
            }
            case WRECK -> {
                p.add(LootItem.lootTableItem(OceanFarmItems.PEARL).setWeight(3).apply(SetItemCountFunction.setCount(UniformGenerator.between(1, 2))));
                p.add(EmptyLootItem.emptyItem().setWeight(3));
            }
            case SUPPLY -> {
                glass().forEach(g -> p.add(LootItem.lootTableItem(g).setWeight(1).apply(SetItemCountFunction.setCount(UniformGenerator.between(1, 3)))));
                p.add(LootItem.lootTableItem(OceanFarmItems.SHELL_GRIT).setWeight(2).apply(SetItemCountFunction.setCount(UniformGenerator.between(2, 6))));
                p.add(EmptyLootItem.emptyItem().setWeight(4));
            }
            case TREASURE -> {
                p.add(LootItem.lootTableItem(OceanFarmItems.PEARL).setWeight(5).apply(SetItemCountFunction.setCount(UniformGenerator.between(2, 4))));
                p.add(LootItem.lootTableItem(OceanFarmItems.PEARL_NECKLACE).setWeight(1));
                p.add(EmptyLootItem.emptyItem().setWeight(2));
            }
        }
        return p;
    }
}
