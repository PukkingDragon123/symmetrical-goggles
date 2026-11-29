package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.AbstractFish;
import net.minecraft.world.entity.animal.AbstractSchoolingFish;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Filtered water (docs/OCEAN_UPDATE.md section 13): living oysters clean the water within {@link #RADIUS} blocks.
 * There, the breeders of the sea ({@code #winterworks:filter_breeders}: turtles, axolotls, hermit crabs, frogs) get
 * over their breeding cooldown and grow up twice as fast, and schooling fish (cod, salmon, tropical fish) multiply:
 * now and then two of a kind with room round them spawn a third. Each mob looks once every {@link #EVERY} ticks
 * (staggered by id), through vanilla's POI index (oysters are a point of interest), so no area is ever scanned.
 */
public final class OysterFilter {
    public static final int RADIUS = 6;
    public static final int EVERY = 40;
    /** A filtered fish with a mate near spawns a fry with this chance per look (1 in n): about every 3 minutes. */
    public static final int FRY_CHANCE = 90;
    /** No more fry once this many fish of the kind swim within 8 blocks. */
    public static final int FRY_CAP = 8;
    public static final TagKey<EntityType<?>> BREEDERS = TagKey.create(Registries.ENTITY_TYPE, Winterworks.id("filter_breeders"));

    private OysterFilter() {}

    /** Is `pos` in filtered water: a waterlogged oyster within RADIUS? */
    public static boolean filtered(ServerLevel level, BlockPos pos) {
        return level.getPoiManager().getInRange(h -> h.is(OceanFarmBlocks.OYSTER_POI), pos, RADIUS, PoiManager.Occupancy.ANY)
                .anyMatch(r -> {
                    BlockState s = level.getBlockState(r.getPos());
                    return s.is(OceanFarmBlocks.OYSTER_CLUSTER) && s.getValue(OysterClusterBlock.WATERLOGGED);
                });
    }

    /** From AgeableMob#aiStep (mixin.oceanfarm.FilterMobMixin): the cooldown and the growing up run twice as fast. */
    public static void tickAgeable(AgeableMob mob) {
        if (!(mob.level() instanceof ServerLevel level) || (mob.tickCount + mob.getId()) % EVERY != 0 || !mob.getType().is(BREEDERS)) {
            return;
        }
        int age = mob.getAge();
        if (age == 0 || !filtered(level, mob.blockPosition())) {
            return;
        }
        mob.setAge(age > 0 ? Math.max(0, age - EVERY) : Math.min(0, age + EVERY));
    }

    /** From AbstractFish#aiStep: a schooling fish in filtered water, with a mate near and room to spare, spawns a fry. */
    public static void tickFish(AbstractFish fish) {
        if (!(fish.level() instanceof ServerLevel level) || !(fish instanceof AbstractSchoolingFish) || (fish.tickCount + fish.getId()) % EVERY != 0
                || !fish.isInWater() || fish.getRandom().nextInt(FRY_CHANCE) != 0) {
            return;
        }
        spawnFry(level, fish);
    }

    /** Spawns a fry of `fish`'s kind beside it if the water is filtered, a mate swims within RADIUS and the school has room. */
    public static AbstractFish spawnFry(ServerLevel level, AbstractFish fish) {
        if (!filtered(level, fish.blockPosition())) {
            return null;
        }
        List<? extends AbstractFish> near = level.getEntitiesOfClass(fish.getClass(), fish.getBoundingBox().inflate(8),
                f -> f.isAlive() && f.getType() == fish.getType());
        long mates = near.stream().filter(f -> f != fish && f.distanceToSqr(fish) <= RADIUS * RADIUS).count();
        if (mates == 0 || near.size() >= FRY_CAP) {
            return null;
        }
        var fry = (AbstractFish) fish.getType().create(level);
        if (fry == null) {
            return null;
        }
        fry.moveTo(fish.getX(), fish.getY(), fish.getZ(), fish.getRandom().nextFloat() * 360f, 0f);
        fry.finalizeSpawn(level, level.getCurrentDifficultyAt(fish.blockPosition()), MobSpawnType.BREEDING, null);
        if (fish instanceof TropicalFish parent && fry instanceof TropicalFish child) {   // the same colours and pattern
            ItemStack bucket = new ItemStack(Items.TROPICAL_FISH_BUCKET);
            parent.saveToBucketTag(bucket);
            child.loadFromBucketTag(bucket.getOrDefault(DataComponents.BUCKET_ENTITY_DATA, CustomData.EMPTY).copyTag());
            child.setHealth(child.getMaxHealth());
        }
        fry.setFromBucket(fish.fromBucket());
        level.addFreshEntityWithPassengers(fry);
        level.sendParticles(dev.lowpix.winterworks.registry.OceanFarmParticles.FILTERED_WATER, fish.getX(), fish.getY() + 0.2, fish.getZ(),
                6, 0.3, 0.2, 0.3, 0.01);
        return fry;
    }
}
