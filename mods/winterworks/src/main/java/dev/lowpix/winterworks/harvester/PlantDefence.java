package dev.lowpix.winterworks.harvester;

import dev.lowpix.winterworks.amber.TamedSniffer;
import dev.lowpix.winterworks.registry.WWParticles;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.animal.Bee;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.TorchflowerCropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;

/**
 * Pitcher plants feed the farm, torchflowers guard it (docs/FIXES_0_4.md "Torchflowers and plants", round 3).
 *
 * <p><b>Sweet scent.</b> A grown pitcher plant (the tall plant, or a pitcher crop at its last stage) keeps a scheduled
 * block tick every 40-60 ticks (started when it is placed or grows up; old ones start on their first random tick). Each
 * time it puffs sweet scent particles from its mouth and gives a few random spots within 4 blocks (a 9 x 9 area, one
 * block up and down) a crop growth tick: as many spots as random ticks would have hit there in that time, so every crop
 * in range grows about twice as fast. Scheduled ticks only run in chunks near players, and it skips the work when no
 * player is within 64 blocks. With randomTickSpeed 0 nothing grows, as in vanilla.
 *
 * <p><b>Fire.</b> A torchflower (and a torchflower crop once its flame bud has formed, age 1) sets whatever living thing
 * walks into it alight for 3 s, like a sweet berry bush pricks: players unless they sneak or have Fire Resistance;
 * never villagers, tamed pets (anything with an owner), bees (they pollinate it) or dropped items. Mosquitoes still
 * burn for 8 s near any torchflower (amber.MosquitoEntity).
 */
public final class PlantDefence {
    public static final int RADIUS = 4, PERIOD_MIN = 40, PERIOD_MAX = 60, BURN_TICKS = 60, PLAYER_RANGE = 64;
    private static final int CELLS = (2 * RADIUS + 1) * (2 * RADIUS + 1) * 3;

    private PlantDefence() {}

    // --------------------------------------------------------------------------------------- pitcher plants

    /** The block standing on the soil of a grown pitcher plant or a mature pitcher crop (where its tick lives). */
    public static boolean isScentSource(BlockState s) {
        return GlowPlants.isGrownPitcher(s) && s.getValue(DoublePlantBlock.HALF) == DoubleBlockHalf.LOWER;
    }

    /** Starts the scent tick for a grown pitcher's lower half, unless one is already waiting. */
    public static void ensureScheduled(ServerLevel level, BlockPos pos, BlockState s) {
        if (isScentSource(s) && !level.getBlockTicks().hasScheduledTick(pos, s.getBlock())) {
            level.scheduleTick(pos, s.getBlock(), PERIOD_MIN + level.random.nextInt(PERIOD_MAX - PERIOD_MIN + 1));
        }
    }

    /** The scheduled tick: puff and feed the crops (when a player is near), then come back in 40-60 ticks. */
    public static void scentTick(ServerLevel level, BlockPos pos, BlockState s, RandomSource r) {
        if (!isScentSource(s)) {
            return;   // picked or broken since: the chain ends
        }
        if (level.hasNearbyAlivePlayer(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, PLAYER_RANGE)) {
            int period = PERIOD_MIN + r.nextInt(PERIOD_MAX - PERIOD_MIN + 1);
            puff(level, pos);
            feed(level, pos, r, picks(period, level.getGameRules().getInt(GameRules.RULE_RANDOMTICKING), r));
            level.scheduleTick(pos, s.getBlock(), period);
        } else {
            level.scheduleTick(pos, s.getBlock(), PERIOD_MAX);
        }
    }

    /** How many spots match the random ticks the area gets in `period` game ticks (speed / 4096 per block per tick). */
    public static int picks(int period, int randomTickSpeed, RandomSource r) {
        double n = (double) CELLS * period * Math.max(0, randomTickSpeed) / 4096.0;
        int whole = (int) n;
        return Math.min(64, whole + (r.nextDouble() < n - whole ? 1 : 0));
    }

    /** Gives `picks` random spots in range a crop growth tick; returns how many crops grew. */
    public static int feed(ServerLevel level, BlockPos base, RandomSource r, int picks) {
        int grew = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int i = 0; i < picks; i++) {
            p.set(base.getX() + r.nextInt(2 * RADIUS + 1) - RADIUS, base.getY() + r.nextInt(3) - 1,
                    base.getZ() + r.nextInt(2 * RADIUS + 1) - RADIUS);
            BlockState s = level.getBlockState(p);
            if (!s.is(BlockTags.CROPS) || !s.isRandomlyTicking()) {
                continue;
            }
            s.randomTick(level, p, r);
            if (level.getBlockState(p) != s) {
                grew++;
                level.sendParticles(WWParticles.SWEET_SCENT, p.getX() + 0.5, p.getY() + 0.6, p.getZ() + 0.5, 2, 0.2, 0.15, 0.2, 0.0);
            }
        }
        return grew;
    }

    /** A puff of sweet scent from the pitcher's mouth (the top half). */
    public static void puff(ServerLevel level, BlockPos base) {
        level.sendParticles(WWParticles.SWEET_SCENT, base.getX() + 0.5, base.getY() + 1.8, base.getZ() + 0.5, 6, 0.35, 0.2, 0.35, 0.01);
    }

    // --------------------------------------------------------------------------------------- torchflowers

    /** A torchflower that burns: the flower, or the crop once its flame bud has formed. */
    public static boolean burns(BlockState s) {
        return s.is(Blocks.TORCHFLOWER) || (s.is(Blocks.TORCHFLOWER_CROP) && s.getValue(TorchflowerCropBlock.AGE) >= 1);
    }

    /** Would walking into a torchflower set this entity alight? */
    public static boolean burnable(Entity e) {
        if (!(e instanceof LivingEntity living) || living.fireImmune() || living.hasEffect(MobEffects.FIRE_RESISTANCE)) {
            return false;   // items, carts, arrows; fire-proof mobs
        }
        if (e instanceof AbstractVillager || e instanceof Bee) {
            return false;   // the farmers, and the bees that pollinate it
        }
        if ((e instanceof OwnableEntity pet && pet.getOwnerUUID() != null) || (e instanceof TamedSniffer t && t.ww$isTamed())) {
            return false;   // tamed pets, mounts, Harvesters and sniffers
        }
        if (e instanceof Player p) {
            return !p.isShiftKeyDown() && !p.isSpectator() && !p.getAbilities().invulnerable;
        }
        return true;
    }

    /** BlockBehaviour#entityInside: a torchflower sets trespassers alight (server side). */
    public static void entityInside(BlockState s, Level level, Entity e) {
        if (!level.isClientSide && burns(s) && burnable(e)) {
            e.igniteForTicks(BURN_TICKS);
        }
    }
}
