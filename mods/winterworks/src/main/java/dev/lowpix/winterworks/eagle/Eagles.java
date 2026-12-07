package dev.lowpix.winterworks.eagle;

import dev.lowpix.winterworks.Winterworks;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;
import net.minecraft.world.level.material.MapColor;

/**
 * Everything the eagles register (docs/feathers/EAGLES.md): the eagle (adults and chicks are one entity type), the
 * eagle feather (shared ID winterworks:eagle_feather), the eagle egg (a block like turtle eggs, and its item), the eagle
 * nest (block, block entity, item), the Falconer's Glove, the spawn egg, the sounds (re-pitched vanilla placeholders in
 * sounds.json, tools/data_eagle.py) and the nest feature.
 */
public final class Eagles {
    private Eagles() {}

    // ------------------------------------------------------------------------------------------------ entity
    public static final EntityType<EagleEntity> EAGLE = Registry.register(BuiltInRegistries.ENTITY_TYPE, Winterworks.id("eagle"),
            EntityType.Builder.of(EagleEntity::new, MobCategory.CREATURE).sized(0.95f, 1.2f).eyeHeight(1.0f)
                    .clientTrackingRange(10).updateInterval(2).build(Winterworks.id("eagle").toString()));

    // ------------------------------------------------------------------------------------------------ blocks
    public static final EagleEggBlock EAGLE_EGG_BLOCK = Registry.register(BuiltInRegistries.BLOCK, Winterworks.id("eagle_egg"),
            new EagleEggBlock(BlockBehaviour.Properties.of().mapColor(MapColor.SAND).strength(0.5f).sound(SoundType.METAL)
                    .noOcclusion()));
    public static final EagleNestBlock EAGLE_NEST = Registry.register(BuiltInRegistries.BLOCK, Winterworks.id("eagle_nest"),
            new EagleNestBlock(BlockBehaviour.Properties.of().mapColor(MapColor.WOOD).strength(0.6f).sound(SoundType.GRASS)
                    .noOcclusion().ignitedByLava()));
    public static final BlockEntityType<EagleNestBlock.NestBlockEntity> EAGLE_NEST_BE = Registry.register(
            BuiltInRegistries.BLOCK_ENTITY_TYPE, Winterworks.id("eagle_nest"),
            FabricBlockEntityTypeBuilder.create(EagleNestBlock.NestBlockEntity::new, EAGLE_NEST).build());

    // ------------------------------------------------------------------------------------------------ items
    public static final Item EAGLE_FEATHER = item("eagle_feather", new Item(new Item.Properties()));
    public static final Item EAGLE_EGG = item("eagle_egg", new EagleEggItem(EAGLE_EGG_BLOCK, new Item.Properties().stacksTo(16)));
    public static final Item EAGLE_NEST_ITEM = item("eagle_nest", new BlockItem(EAGLE_NEST, new Item.Properties()));
    public static final Item FALCONERS_GLOVE = item("falconers_glove",
            new FalconersGloveItem(new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON)));
    public static final Item EAGLE_SPAWN_EGG = item("eagle_spawn_egg", new SpawnEggItem(EAGLE, 0x6B4428, 0xF4F1EA, new Item.Properties()));

    // ------------------------------------------------------------------------------------------------ sounds
    public static final SoundEvent EAGLE_AMBIENT = sound("entity.eagle.ambient");
    public static final SoundEvent EAGLE_SCREECH = sound("entity.eagle.screech");
    public static final SoundEvent EAGLE_HURT = sound("entity.eagle.hurt");
    public static final SoundEvent EAGLE_DEATH = sound("entity.eagle.death");
    public static final SoundEvent EAGLE_FLAP = sound("entity.eagle.flap");
    public static final SoundEvent EAGLE_DIVE = sound("entity.eagle.dive");
    public static final SoundEvent EAGLE_FEED = sound("entity.eagle.feed");
    public static final SoundEvent CHICK_AMBIENT = sound("entity.eagle_chick.ambient");
    public static final SoundEvent CHICK_CRY = sound("entity.eagle_chick.cry");
    public static final SoundEvent WHISTLE = sound("item.falconers_glove.whistle");
    public static final SoundEvent EGG_CRACK = sound("block.eagle_egg.crack");
    public static final SoundEvent EGG_BREAK = sound("block.eagle_egg.break");
    public static final SoundEvent EGG_HATCH = sound("block.eagle_egg.hatch");
    public static final SoundEvent EGG_COLLECT = sound("block.eagle_nest.collect_egg");

    // ------------------------------------------------------------------------------------------------ worldgen and tags
    public static final Feature<NoneFeatureConfiguration> NEST_FEATURE = Registry.register(BuiltInRegistries.FEATURE,
            Winterworks.id("eagle_nest"), new EagleNestFeature(NoneFeatureConfiguration.CODEC));
    public static final ResourceKey<PlacedFeature> TREE_NESTS = ResourceKey.create(Registries.PLACED_FEATURE, Winterworks.id("eagle_nest_tree"));
    public static final ResourceKey<PlacedFeature> CLIFF_NESTS = ResourceKey.create(Registries.PLACED_FEATURE, Winterworks.id("eagle_nest_cliff"));
    /** Where eagles live: mountains, windswept hills, taiga and savanna (tools/data_eagle.py). */
    public static final TagKey<Biome> HABITAT = TagKey.create(Registries.BIOME, Winterworks.id("eagle_habitat"));
    /** Mountains and windswept hills: the high cliffs eagles also nest on. */
    public static final TagKey<Biome> CLIFFS = TagKey.create(Registries.BIOME, Winterworks.id("eagle_cliffs"));
    /** What eagles hunt and what feeds a chick or tames a raised eagle. */
    public static final TagKey<Item> FOOD = TagKey.create(Registries.ITEM, Winterworks.id("eagle_food"));

    private static Item item(String name, Item item) {
        return Registry.register(BuiltInRegistries.ITEM, Winterworks.id(name), item);
    }

    private static SoundEvent sound(String name) {
        return Registry.register(BuiltInRegistries.SOUND_EVENT, Winterworks.id(name), SoundEvent.createVariableRangeEvent(Winterworks.id(name)));
    }

    static void init() {}
}
