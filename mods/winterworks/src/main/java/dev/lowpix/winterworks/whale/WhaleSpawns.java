package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.ocean.OceanWorldgen;
import dev.lowpix.winterworks.registry.OceanEntities;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import org.jetbrains.annotations.Nullable;

/**
 * Natural whale spawns (docs/OCEAN_UPDATE.md section 8): rare, in the deep oceans (and the abyssal trench), well under
 * the surface in open water, and never within {@link #POD_SPACING} blocks of another whale, so a player meets at most
 * one pod: an adult, often with its calf (Whale#finalizeSpawn).
 */
public final class WhaleSpawns {
    public static final int POD_SPACING = 160;
    /** One in this many otherwise good spots gets a whale. */
    public static final int RARITY = 8;
    /** Weight in the deep oceans' water creatures (vanilla deep ocean: squid 1, dolphin 1). */
    public static final int WEIGHT = 1;

    private WhaleSpawns() {}

    static void init() {
        BiomeModifications.addSpawn(BiomeSelectors.tag(BiomeTags.IS_DEEP_OCEAN).or(BiomeSelectors.includeByKey(OceanWorldgen.ABYSSAL_TRENCH)),
                MobCategory.WATER_CREATURE, OceanEntities.WHALE, WEIGHT, 1, 1);
        SpawnPlacements.register(OceanEntities.WHALE, SpawnPlacementTypes.IN_WATER, Heightmap.Types.OCEAN_FLOOR, WhaleSpawns::canSpawn);
    }

    /** Deep open water, below the surface, no other whale near, and rare. */
    public static boolean canSpawn(EntityType<Whale> type, ServerLevelAccessor level, MobSpawnType why, BlockPos pos, RandomSource r) {
        if (why == MobSpawnType.SPAWN_EGG || why == MobSpawnType.COMMAND || why == MobSpawnType.SPAWNER) {
            return true;
        }
        return r.nextInt(RARITY) == 0 && deepEnough(level, pos) && podAllowed(level, pos);
    }

    /** Open water here and 8 and 14 blocks up (a whale's room to swim, under the surface). */
    public static boolean deepEnough(ServerLevelAccessor level, BlockPos pos) {
        return level.getFluidState(pos).is(FluidTags.WATER) && level.getFluidState(pos.above(8)).is(FluidTags.WATER)
                && level.getFluidState(pos.above(14)).is(FluidTags.WATER);
    }

    /** No whale within {@link #POD_SPACING} blocks. */
    public static boolean podAllowed(ServerLevelAccessor level, BlockPos pos) {
        return level.getEntitiesOfClass(Whale.class, new AABB(pos).inflate(POD_SPACING, 96, POD_SPACING), w -> true).isEmpty();
    }

    /** A calf for `mother`, at her side, in her colours. */
    @Nullable
    public static Whale spawnCalf(ServerLevel sl, Whale mother) {
        Whale calf = OceanEntities.WHALE.create(sl);
        if (calf == null) {
            return null;
        }
        calf.setCalf(true);
        calf.setSpecies(mother.species());
        calf.setVariant(mother.getVariant());
        calf.setMother(mother.getUUID());
        var at = mother.frame().toWorld(7.5, 1.5, -1.0);
        calf.moveTo(at.x, at.y, at.z, mother.getYRot(), 0f);
        return calf;
    }
}
