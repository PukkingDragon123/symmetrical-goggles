package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.dispenser.BlockSource;
import net.minecraft.core.dispenser.OptionalDispenseItemBehavior;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.BoneMealItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseCoralWallFanBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BonemealableBlock;
import net.minecraft.world.level.block.DispenserBlock;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;

/**
 * Shell Grit (docs/OCEAN_UPDATE.md section 13): crushed shell, a lime fertiliser. On farmland (or on a crop planted in
 * it) it makes Enriched Farmland. Underwater it is bone meal for the sea: it grows kelp, sea pickles and seagrass, and
 * on the sea floor it sprouts seagrass, kelp and, in any ocean (bone meal only does it in warm ones), coral. Dispensers
 * use it the same way.
 */
public class ShellGritItem extends Item {
    public ShellGritItem(Properties p) {
        super(p);
    }

    @Override
    public InteractionResult useOn(UseOnContext ctx) {
        Level level = ctx.getLevel();
        if (apply(ctx.getItemInHand(), level, ctx.getClickedPos(), ctx.getClickedFace())) {
            if (!level.isClientSide && ctx.getPlayer() != null) {
                ctx.getPlayer().gameEvent(GameEvent.ITEM_INTERACT_FINISH);
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
        return InteractionResult.PASS;
    }

    /** Uses one grit on the block at `pos` (clicked on `face`); true if it did something. */
    public static boolean apply(ItemStack stack, Level level, BlockPos pos, Direction face) {
        BlockState s = level.getBlockState(pos);
        // farmland, or the farmland under a crop
        BlockPos farm = s.is(Blocks.FARMLAND) ? pos : s.is(BlockTags.CROPS) && level.getBlockState(pos.below()).is(Blocks.FARMLAND) ? pos.below() : null;
        if (farm != null) {
            if (!level.isClientSide) {
                BlockState f = level.getBlockState(farm);
                level.setBlock(farm, OceanFarmBlocks.ENRICHED_FARMLAND.defaultBlockState().setValue(FarmBlock.MOISTURE, f.getValue(FarmBlock.MOISTURE)),
                        Block.UPDATE_ALL);
                level.playSound(null, farm, OceanFarmSounds.SHELL_GRIT_USE, SoundSource.BLOCKS, 1f, 0.9f + level.random.nextFloat() * 0.2f);
                ((ServerLevel) level).sendParticles(ParticleTypes.COMPOSTER, farm.getX() + 0.5, farm.getY() + 1.0, farm.getZ() + 0.5, 12, 0.35,
                        0.05, 0.35, 0.0);
                stack.shrink(1);
            }
            return true;
        }
        // a sea plant: kelp, seagrass, a sea pickle (anything that bone meal grows, under water)
        if (s.getBlock() instanceof BonemealableBlock && level.getFluidState(pos).is(FluidTags.WATER)) {
            if (BoneMealItem.growCrop(stack, level, pos)) {
                if (!level.isClientSide) {
                    level.levelEvent(1505, pos, 15);
                }
                return true;
            }
        }
        // the sea floor: seagrass, kelp and coral sprout round the water block in front of it
        if (face != null && s.isFaceSturdy(level, pos, face) && growSeaFloor(stack, level, pos.relative(face), face)) {
            if (!level.isClientSide) {
                level.levelEvent(1505, pos.relative(face), 15);
            }
            return true;
        }
        return false;
    }

    /** Like bone meal on the sea floor (BoneMealItem#growWaterPlant), but coral grows in any ocean and kelp sprouts too. */
    public static boolean growSeaFloor(ItemStack stack, Level level, BlockPos at, Direction face) {
        if (!level.getBlockState(at).is(Blocks.WATER) || level.getFluidState(at).getAmount() != 8) {
            return false;
        }
        if (!(level instanceof ServerLevel server)) {
            return true;
        }
        RandomSource r = level.getRandom();
        attempts:
        for (int i = 0; i < 128; i++) {
            BlockPos p = at;
            BlockState plant = Blocks.SEAGRASS.defaultBlockState();
            for (int j = 0; j < i / 16; j++) {
                p = p.offset(r.nextInt(3) - 1, (r.nextInt(3) - 1) * r.nextInt(3) / 2, r.nextInt(3) - 1);
                if (level.getBlockState(p).isCollisionShapeFullBlock(level, p)) {
                    continue attempts;
                }
            }
            if (i == 0 && face.getAxis().isHorizontal()) {
                plant = BuiltInRegistries.BLOCK.getRandomElementOf(BlockTags.WALL_CORALS, r).map(h -> h.value().defaultBlockState()).orElse(plant);
                if (plant.hasProperty(BaseCoralWallFanBlock.FACING)) {
                    plant = plant.setValue(BaseCoralWallFanBlock.FACING, face);
                }
            } else if (r.nextInt(4) == 0) {
                plant = BuiltInRegistries.BLOCK.getRandomElementOf(BlockTags.UNDERWATER_BONEMEALS, r).map(h -> h.value().defaultBlockState()).orElse(plant);
            } else if (r.nextInt(12) == 0) {
                plant = Blocks.KELP.defaultBlockState();
            }
            if (plant.is(BlockTags.WALL_CORALS) && plant.hasProperty(BaseCoralWallFanBlock.FACING)) {
                for (int k = 0; !plant.canSurvive(level, p) && k < 4; k++) {
                    plant = plant.setValue(BaseCoralWallFanBlock.FACING, Direction.Plane.HORIZONTAL.getRandomDirection(r));
                }
            }
            if (plant.canSurvive(level, p)) {
                BlockState there = level.getBlockState(p);
                if (there.is(Blocks.WATER) && level.getFluidState(p).getAmount() == 8) {
                    level.setBlock(p, plant, Block.UPDATE_ALL);
                } else if (there.is(Blocks.SEAGRASS) && r.nextInt(10) == 0) {
                    ((BonemealableBlock) Blocks.SEAGRASS).performBonemeal(server, r, p, there);
                }
            }
        }
        stack.shrink(1);
        return true;
    }

    /** Dispensers spread shell grit on the block in front of them, like bone meal. */
    public static void registerDispenser(Item item) {
        DispenserBlock.registerBehavior(item, new OptionalDispenseItemBehavior() {
            @Override
            protected ItemStack execute(BlockSource src, ItemStack stack) {
                Direction facing = src.state().getValue(DispenserBlock.FACING);
                BlockPos front = src.pos().relative(facing);
                ServerLevel level = src.level();
                boolean ok = apply(stack, level, front, null);
                if (!ok) {   // into open water: the floor below the block in front
                    BlockPos floor = front.below();
                    ok = level.getBlockState(floor).isFaceSturdy(level, floor, Direction.UP) && growSeaFloor(stack, level, front, Direction.UP);
                    if (ok) {
                        level.levelEvent(1505, front, 15);
                    }
                }
                setSuccess(ok);
                return stack;
            }
        });
    }
}
