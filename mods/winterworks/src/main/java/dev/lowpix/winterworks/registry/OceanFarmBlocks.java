package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.oceanfarm.CrabBurrowBlock;
import dev.lowpix.winterworks.oceanfarm.EnrichedFarmlandBlock;
import dev.lowpix.winterworks.oceanfarm.OysterClusterBlock;
import dev.lowpix.winterworks.oceanfarm.ShellBlock;
import dev.lowpix.winterworks.oceanfarm.PearlSprinklerBlock;
import dev.lowpix.winterworks.oceanfarm.SeaGlassBlock;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.fabricmc.fabric.api.object.builder.v1.world.poi.PointOfInterestHelper;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.IronBarsBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.StainedGlassBlock;
import net.minecraft.world.level.block.StainedGlassPaneBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.TransparentBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockBehaviour.Properties;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;

/**
 * Blocks of the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13), and the three points of interest
 * that let them find each other cheaply: oysters (the water they filter), Pearl Sprinklers (the farmland they
 * keep wet) and Crab Burrows (a tamed crab's home). Vanilla's POI index is kept up to date on every block change and
 * chunk load, so nothing here ever scans an area for these blocks.
 */
public final class OceanFarmBlocks {
    public static final List<Block> ALL = new ArrayList<>();
    /** The sea glass colours, in the order every list of them uses. */
    public static final List<String> GLASS_COLOURS = List.of("green", "aqua", "amber", "white");
    private static final Map<String, DyeColor> BEAM = Map.of("green", DyeColor.GREEN, "aqua", DyeColor.CYAN, "amber", DyeColor.ORANGE,
            "white", DyeColor.WHITE);
    private static final Map<String, MapColor> MAP = Map.of("green", MapColor.COLOR_GREEN, "aqua", MapColor.COLOR_CYAN, "amber",
            MapColor.COLOR_ORANGE, "white", MapColor.SNOW);

    public static final Block OYSTER_CLUSTER = reg("oyster_cluster", new OysterClusterBlock(Properties.of().mapColor(MapColor.TERRACOTTA_LIGHT_GRAY)
            .strength(0.6f).sound(SoundType.CORAL_BLOCK).noOcclusion().pushReaction(PushReaction.DESTROY)
            .lightLevel(OysterClusterBlock::light)));
    public static final Block PEARL_SPRINKLER = reg("pearl_sprinkler", new PearlSprinklerBlock(Properties.of().mapColor(MapColor.COLOR_ORANGE)
            .strength(2.0f, 6f).sound(SoundType.COPPER).requiresCorrectToolForDrops().noOcclusion().pushReaction(PushReaction.DESTROY)));
    public static final Block POLISHED_NACRE = reg("polished_nacre", new Block(nacre()));
    public static final Block POLISHED_NACRE_STAIRS = reg("polished_nacre_stairs", new StairBlock(POLISHED_NACRE.defaultBlockState(), nacre()));
    public static final Block POLISHED_NACRE_SLAB = reg("polished_nacre_slab", new SlabBlock(nacre()));
    public static final Block POLISHED_NACRE_WALL = reg("polished_nacre_wall", new WallBlock(nacre().forceSolidOn()));
    public static final Block NACRE_BRICKS = reg("nacre_bricks", new Block(nacre()));
    public static final Block NACRE_BRICK_STAIRS = reg("nacre_brick_stairs", new StairBlock(NACRE_BRICKS.defaultBlockState(), nacre()));
    public static final Block NACRE_BRICK_SLAB = reg("nacre_brick_slab", new SlabBlock(nacre()));
    public static final Block NACRE_BRICK_WALL = reg("nacre_brick_wall", new WallBlock(nacre().forceSolidOn()));
    public static final Block CRAB_BURROW = reg("crab_burrow", new CrabBurrowBlock(Properties.of().mapColor(MapColor.SAND).strength(0.6f)
            .sound(SoundType.SAND).noOcclusion()));
    /** A hermit crab's three sea shells as decorations (what shears take off a crab). */
    public static final Block MOON_SHELL = reg("moon_shell", new ShellBlock(shell(MapColor.SNOW)));
    public static final Block CONCH_SHELL = reg("conch_shell", new ShellBlock(shell(MapColor.SAND)));
    public static final Block TURBAN_SHELL = reg("turban_shell", new ShellBlock(shell(MapColor.COLOR_GREEN)));
    public static final Block ENRICHED_FARMLAND = reg("enriched_farmland", new EnrichedFarmlandBlock(Properties.ofFullCopy(Blocks.FARMLAND)));
    /** Sea glass pebbles, by colour (the items are their block items). */
    public static final Map<String, Block> SEA_GLASS = new LinkedHashMap<>();
    public static final Map<String, Block> FROSTED_SEA_GLASS = new LinkedHashMap<>();
    public static final Map<String, Block> FROSTED_SEA_GLASS_PANE = new LinkedHashMap<>();

    static {
        for (String c : GLASS_COLOURS) {
            SEA_GLASS.put(c, reg(c + "_sea_glass", new SeaGlassBlock(Properties.of().mapColor(MAP.get(c)).instabreak().noCollission()
                    .sound(SoundType.SMALL_AMETHYST_BUD).noOcclusion().pushReaction(PushReaction.DESTROY))));
        }
        for (String c : GLASS_COLOURS) {
            FROSTED_SEA_GLASS.put(c, reg(c + "_frosted_sea_glass", new StainedGlassBlock(BEAM.get(c),
                    Properties.ofFullCopy(Blocks.GLASS).mapColor(MAP.get(c)))));
        }
        for (String c : GLASS_COLOURS) {
            FROSTED_SEA_GLASS_PANE.put(c, reg(c + "_frosted_sea_glass_pane", new StainedGlassPaneBlock(BEAM.get(c),
                    Properties.ofFullCopy(Blocks.GLASS_PANE).mapColor(MAP.get(c)))));
        }
    }

    public static final Block GREENHOUSE_GLASS = reg("greenhouse_glass", new TransparentBlock(Properties.ofFullCopy(Blocks.GLASS)));
    public static final Block GREENHOUSE_GLASS_PANE = reg("greenhouse_glass_pane", new IronBarsBlock(Properties.ofFullCopy(Blocks.GLASS_PANE)));

    // ---- points of interest (every state of the block)
    public static final ResourceKey<PoiType> OYSTER_POI = poi("oyster_cluster");
    public static final ResourceKey<PoiType> SPRINKLER_POI = poi("pearl_sprinkler");
    public static final ResourceKey<PoiType> BURROW_POI = poi("crab_burrow");

    // ---- tags
    /** Where oyster patches generate: sand, red sand, gravel, ash sand (placed oysters sit on anything). */
    public static final TagKey<Block> OYSTER_BEDS = TagKey.create(Registries.BLOCK, Winterworks.id("oyster_beds"));
    /** Greenhouse glass, the block and its pane. */
    public static final TagKey<Block> GREENHOUSE = TagKey.create(Registries.BLOCK, Winterworks.id("greenhouse_glass"));
    /** Where hermit crabs spawn: sand and gravel. */
    public static final TagKey<Block> CRAB_SPAWNABLE_ON = TagKey.create(Registries.BLOCK, Winterworks.id("hermit_crabs_spawnable_on"));
    /** Items a tamed hermit crab collects: seeds, crops, saplings, kelp. */
    public static final TagKey<Item> CRAB_COLLECTS = TagKey.create(Registries.ITEM, Winterworks.id("hermit_crab_collects"));
    /** Every sea glass pebble. */
    public static final TagKey<Item> SEA_GLASS_ITEMS = TagKey.create(Registries.ITEM, Winterworks.id("sea_glass"));

    private OceanFarmBlocks() {}

    private static Properties nacre() {
        return Properties.ofFullCopy(Blocks.CALCITE).mapColor(MapColor.QUARTZ).strength(1.5f, 6f).requiresCorrectToolForDrops()
                .sound(SoundType.CALCITE);
    }

    private static Properties shell(MapColor c) {
        return Properties.of().mapColor(c).strength(0.4f).sound(SoundType.BONE_BLOCK).noOcclusion().pushReaction(PushReaction.DESTROY);
    }

    private static Block reg(String name, Block b) {
        Registry.register(BuiltInRegistries.BLOCK, Winterworks.id(name), b);
        ALL.add(b);
        return b;
    }

    private static ResourceKey<PoiType> poi(String name) {
        return ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE, Winterworks.id(name));
    }

    public static void init() {
        PointOfInterestHelper.register(OYSTER_POI.location(), 0, 1, OYSTER_CLUSTER);
        PointOfInterestHelper.register(SPRINKLER_POI.location(), 0, 1, PEARL_SPRINKLER);
        PointOfInterestHelper.register(BURROW_POI.location(), 1, 1, CRAB_BURROW);
    }
}
