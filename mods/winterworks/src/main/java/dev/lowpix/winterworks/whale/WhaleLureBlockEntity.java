package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A Whale Lure (docs/OCEAN_UPDATE.md section 8): while it sits underwater (water on at least three sides) it is
 * "active" and listed in {@link #ACTIVE}, where wild whales within 96 blocks find it (every two seconds, a check of the
 * few lures loaded, never a block scan). Its blink and pulse are drawn by client.whale.WhaleLureRenderer.
 */
public class WhaleLureBlockEntity extends BlockEntity {
    /** Active lures in loaded chunks (server). */
    static final Set<WhaleLureBlockEntity> ACTIVE = ConcurrentHashMap.newKeySet();
    private boolean active;

    public WhaleLureBlockEntity(BlockPos pos, BlockState state) {
        super(OceanBlocks.WHALE_LURE_BE, pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, WhaleLureBlockEntity be) {
        if (level.getGameTime() % 40 != (pos.asLong() & 31)) {
            return;
        }
        int wet = 0;
        for (Direction d : Direction.values()) {
            if (level.getFluidState(pos.relative(d)).is(FluidTags.WATER)) {
                wet++;
            }
        }
        be.active = wet >= 3 || state.getOptionalValue(WhaleLureBlock.WATERLOGGED).orElse(false);
        if (be.active) {
            ACTIVE.add(be);
        } else {
            ACTIVE.remove(be);
        }
    }

    public boolean active() {
        return active;
    }

    @Override
    public void setRemoved() {
        ACTIVE.remove(this);
        super.setRemoved();
    }

    /** The nearest active lure to `at` within `range` in `level`, or null. */
    @Nullable
    public static BlockPos nearest(ServerLevel level, Vec3 at, double range) {
        BlockPos best = null;
        double bd = range * range;
        for (WhaleLureBlockEntity be : ACTIVE) {
            if (be.isRemoved() || be.getLevel() != level) {
                if (be.isRemoved()) {
                    ACTIVE.remove(be);
                }
                continue;
            }
            double d = Vec3.atCenterOf(be.getBlockPos()).distanceToSqr(at);
            if (d < bd) {
                bd = d;
                best = be.getBlockPos();
            }
        }
        return best;
    }

    public static boolean isActive(ServerLevel level, BlockPos pos) {
        return level.isLoaded(pos) && level.getBlockEntity(pos) instanceof WhaleLureBlockEntity be && !be.isRemoved() && be.active;
    }

    /** Tests: count it as active now. */
    public void activateNow() {
        active = true;
        ACTIVE.add(this);
    }
}
