package dev.lowpix.winterworks.registry;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.express.CartKind;
import dev.lowpix.winterworks.express.WWCart;
import dev.lowpix.winterworks.express.LocomotiveCart;
import dev.lowpix.winterworks.icebreaker.IcebreakerEntity;
import dev.lowpix.winterworks.launcher.CobbleBallEntity;
import dev.lowpix.winterworks.launcher.IceShotEntity;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.levelgen.Heightmap;

public final class WWEntities {
    public static final EntityType<IcebreakerEntity> ICEBREAKER = reg("icebreaker",
            EntityType.Builder.of(IcebreakerEntity::new, MobCategory.CREATURE).sized(1.875f, 1.575f).eyeHeight(1.35f)
                    .clientTrackingRange(10));
    public static final EntityType<IceShotEntity> ICE_SHOT = reg("ice_shot",
            EntityType.Builder.<IceShotEntity>of(IceShotEntity::new, MobCategory.MISC).sized(0.25f, 0.25f)
                    .clientTrackingRange(4).updateInterval(10));
    public static final EntityType<CobbleBallEntity> COBBLE_BALL = reg("cobble_ball",
            EntityType.Builder.<CobbleBallEntity>of(CobbleBallEntity::new, MobCategory.MISC).sized(0.4f, 0.4f)
                    .clientTrackingRange(6).updateInterval(5));
    public static final EntityType<LocomotiveCart> LOCOMOTIVE = reg("locomotive",
            EntityType.Builder.<LocomotiveCart>of((t, l) -> new LocomotiveCart(t, l, CartKind.LOCOMOTIVE), MobCategory.MISC)
                    .sized(0.98f, 0.7f).clientTrackingRange(8));
    public static final EntityType<LocomotiveCart> DRAGON_LOCOMOTIVE = reg("dragon_locomotive",
            EntityType.Builder.<LocomotiveCart>of((t, l) -> new LocomotiveCart(t, l, CartKind.DRAGON_LOCOMOTIVE), MobCategory.MISC)
                    .sized(0.98f, 0.7f).clientTrackingRange(8));
    public static final EntityType<WWCart> FOX_CART = reg("fox_cart",
            EntityType.Builder.<WWCart>of((t, l) -> new WWCart(t, l, CartKind.FOX_CART), MobCategory.MISC)
                    .sized(0.98f, 0.7f).clientTrackingRange(8));
    public static final EntityType<WWCart> ZOMBIE_CART = reg("zombie_cart",
            EntityType.Builder.<WWCart>of((t, l) -> new WWCart(t, l, CartKind.ZOMBIE_CART), MobCategory.MISC)
                    .sized(0.98f, 0.7f).clientTrackingRange(8));


    // ---- Cold Zone update (docs/COLD_UPDATE.md)
    public static final EntityType<dev.lowpix.winterworks.boss.FrostMaulerEntity> FROST_MAULER = reg("frost_mauler",
            EntityType.Builder.of(dev.lowpix.winterworks.boss.FrostMaulerEntity::new, MobCategory.MONSTER).sized(2.4f, 2.6f)
                    .eyeHeight(2.1f).immuneTo(net.minecraft.world.level.block.Blocks.POWDER_SNOW).clientTrackingRange(10));
    public static final EntityType<dev.lowpix.winterworks.bear.FrostZombie> FROST_ZOMBIE = reg("frost_zombie",
            EntityType.Builder.<dev.lowpix.winterworks.bear.FrostZombie>of(dev.lowpix.winterworks.bear.FrostZombie::new,
                            MobCategory.MONSTER).sized(0.6f, 1.95f).eyeHeight(1.74f).passengerAttachments(2.0125f)
                    .ridingOffset(-0.7f).immuneTo(net.minecraft.world.level.block.Blocks.POWDER_SNOW).clientTrackingRange(8));
    public static final EntityType<dev.lowpix.winterworks.bear.ZombiePolarBear> ZOMBIE_POLAR_BEAR = reg("zombie_polar_bear",
            EntityType.Builder.of(dev.lowpix.winterworks.bear.ZombiePolarBear::new, MobCategory.MONSTER).sized(1.4f, 1.4f)
                    .immuneTo(net.minecraft.world.level.block.Blocks.POWDER_SNOW).clientTrackingRange(10));
    public static final EntityType<dev.lowpix.winterworks.boss.FallingIcicleEntity> FALLING_ICICLE = reg("falling_icicle",
            EntityType.Builder.<dev.lowpix.winterworks.boss.FallingIcicleEntity>of(dev.lowpix.winterworks.boss.FallingIcicleEntity::new,
                    MobCategory.MISC).sized(0.5f, 0.9f).clientTrackingRange(8).updateInterval(2));
    // ---- Amber Age update (docs/AMBER_UPDATE.md)
    public static final EntityType<dev.lowpix.winterworks.amber.MosquitoEntity> MOSQUITO = reg("mosquito",
            EntityType.Builder.of(dev.lowpix.winterworks.amber.MosquitoEntity::new, MobCategory.MONSTER).sized(0.5f, 0.4f)
                    .clientTrackingRange(8));
    /** 3 high so the pot (its head, ~2.4-3.4 blocks up) can be hit; eyes at the chest so mobs swing at its body. */
    public static final EntityType<dev.lowpix.winterworks.golem.PotGolemEntity> POT_GOLEM = reg("pot_golem",
            EntityType.Builder.of(dev.lowpix.winterworks.golem.PotGolemEntity::new, MobCategory.MISC).sized(1.4f, 3.0f).eyeHeight(1.9f)
                    .clientTrackingRange(10));
    // ---- Hexes & Havoc (docs/HEXES_UPDATE.md)
    public static final EntityType<dev.lowpix.winterworks.nether.PiglinWitch> PIGLIN_WITCH = reg("piglin_witch",
            EntityType.Builder.of(dev.lowpix.winterworks.nether.PiglinWitch::new, MobCategory.MISC).sized(0.9f, 2.0f).fireImmune()
                    .clientTrackingRange(10));
    public static final EntityType<dev.lowpix.winterworks.nether.GoldenPiglin> GOLDEN_PIGLIN = reg("golden_piglin",
            EntityType.Builder.<dev.lowpix.winterworks.nether.GoldenPiglin>of(dev.lowpix.winterworks.nether.GoldenPiglin::new,
                    MobCategory.MONSTER).sized(0.6f, 1.95f).fireImmune().clientTrackingRange(8));

    // ---- 0.4 fixes: amber (docs/FIXES_0_4.md): Amberwood boats (own entity types: Boat.Type can't be extended in 1.21.1)
    public static final EntityType<dev.lowpix.winterworks.amber.AmberwoodBoat.Plain> AMBERWOOD_BOAT = reg("amberwood_boat",
            EntityType.Builder.<dev.lowpix.winterworks.amber.AmberwoodBoat.Plain>of(dev.lowpix.winterworks.amber.AmberwoodBoat.Plain::new,
                    MobCategory.MISC).sized(1.375f, 0.5625f).eyeHeight(0.5625f).clientTrackingRange(10));
    public static final EntityType<dev.lowpix.winterworks.amber.AmberwoodBoat.WithChest> AMBERWOOD_CHEST_BOAT = reg("amberwood_chest_boat",
            EntityType.Builder.<dev.lowpix.winterworks.amber.AmberwoodBoat.WithChest>of(
                    dev.lowpix.winterworks.amber.AmberwoodBoat.WithChest::new, MobCategory.MISC).sized(1.375f, 0.5625f).eyeHeight(0.5625f)
                    .clientTrackingRange(10));

    // ---- 0.4 fixes: Soul Bull (docs/FIXES_0_4.md)
    /** The trunk and legs are ~1.7 wide, the withers 2.0 up. Rider seat: the model's `rider` locator, (0, -11.25, 3.5) px in
     * model space: 2.2 blocks up, a little behind the middle (players, Wither Skeletons and piglins alike). */
    public static final EntityType<dev.lowpix.winterworks.soulbull.SoulBull> SOUL_BULL = reg("soul_bull",
            EntityType.Builder.of(dev.lowpix.winterworks.soulbull.SoulBull::new, MobCategory.MONSTER).sized(1.7f, 2.5f)
                    .eyeHeight(1.5f).passengerAttachments(new net.minecraft.world.phys.Vec3(0, 2.203, -0.219)).fireImmune()
                    .clientTrackingRange(10));

    // ---- 0.4 fixes: Nether (docs/FIXES_0_4.md "Piglins, hoglins and the Withered Commander", "The Hex Fortress, reworked")
    /** A towering wither skeleton officer: vanilla's wither skeleton at 1.4 x (a wither skeleton is 1.2) with a soul
     * inside; it rides an unarmoured Soul Bull. */
    public static final EntityType<dev.lowpix.winterworks.nether.WitheredCommander> WITHERED_COMMANDER = reg("withered_commander",
            EntityType.Builder.of(dev.lowpix.winterworks.nether.WitheredCommander::new, MobCategory.MONSTER).sized(0.85f, 2.9f)
                    .eyeHeight(2.4f).ridingOffset(-1.15f).fireImmune().immuneTo(net.minecraft.world.level.block.Blocks.WITHER_ROSE)
                    .clientTrackingRange(10));
    /** The Piglin Witch's homing soul-fire bolt. */
    public static final EntityType<dev.lowpix.winterworks.nether.HexBolt> HEX_BOLT = reg("hex_bolt",
            EntityType.Builder.<dev.lowpix.winterworks.nether.HexBolt>of(dev.lowpix.winterworks.nether.HexBolt::new, MobCategory.MISC)
                    .sized(0.4f, 0.4f).fireImmune().clientTrackingRange(6).updateInterval(2));
    /** A thrown Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"). */
    public static final EntityType<dev.lowpix.winterworks.nether.ThrownJavelin> THROWN_JAVELIN = reg("withered_javelin",
            EntityType.Builder.<dev.lowpix.winterworks.nether.ThrownJavelin>of(dev.lowpix.winterworks.nether.ThrownJavelin::new,
                    MobCategory.MISC).sized(0.5f, 0.5f).eyeHeight(0.13f).fireImmune().clientTrackingRange(6).updateInterval(2));
    // ---- end 0.4 fixes: Nether

    // ---- 0.4 fixes: Harvester (docs/FIXES_0_4.md "The Harvester"; attributes in harvester.HarvesterFeature; no natural spawns)
    public static final EntityType<dev.lowpix.winterworks.harvester.HarvesterEntity> HARVESTER = reg("harvester",
            EntityType.Builder.of(dev.lowpix.winterworks.harvester.HarvesterEntity::new, MobCategory.CREATURE).sized(1.8f, 2.8f)
                    .eyeHeight(2.6f).passengerAttachments(new net.minecraft.world.phys.Vec3(0.0, 2.6, -0.31)).clientTrackingRange(10));
    // ---- end 0.4 fixes: Harvester

    private WWEntities() {}

    private static <T extends net.minecraft.world.entity.Entity> EntityType<T> reg(String name, EntityType.Builder<T> b) {
        return Registry.register(BuiltInRegistries.ENTITY_TYPE, Winterworks.id(name), b.build(Winterworks.id(name).toString()));
    }

    public static void init() {
        FabricDefaultAttributeRegistry.register(ICEBREAKER, IcebreakerEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(FROST_MAULER, dev.lowpix.winterworks.boss.FrostMaulerEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(FROST_ZOMBIE, dev.lowpix.winterworks.bear.FrostZombie.createAttributes());
        FabricDefaultAttributeRegistry.register(PIGLIN_WITCH, dev.lowpix.winterworks.nether.PiglinWitch.createAttributes());
        FabricDefaultAttributeRegistry.register(GOLDEN_PIGLIN, dev.lowpix.winterworks.nether.GoldenPiglin.createAttributes());
        FabricDefaultAttributeRegistry.register(MOSQUITO, dev.lowpix.winterworks.amber.MosquitoEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(POT_GOLEM, dev.lowpix.winterworks.golem.PotGolemEntity.createAttributes());
        FabricDefaultAttributeRegistry.register(ZOMBIE_POLAR_BEAR, dev.lowpix.winterworks.bear.ZombiePolarBear.createAttributes());
        SpawnPlacements.register(ICEBREAKER, IcebreakerEntity.ON_ICE_OR_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                IcebreakerEntity::checkIcebreakerSpawnRules);
        // frozen lakes, rivers and coasts
        BiomeModifications.addSpawn(BiomeSelectors.includeByKey(Biomes.FROZEN_RIVER, Biomes.SNOWY_PLAINS, Biomes.ICE_SPIKES,
                        Biomes.SNOWY_BEACH, Biomes.FROZEN_OCEAN, Biomes.DEEP_FROZEN_OCEAN, Biomes.SNOWY_TAIGA),
                MobCategory.CREATURE, ICEBREAKER, 5, 1, 3);
    }
}
