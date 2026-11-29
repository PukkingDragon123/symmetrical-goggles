package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.registry.OceanFarmBlocks;
import dev.lowpix.winterworks.registry.OceanFarmSounds;
import java.util.EnumSet;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.Container;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * The hermit crab's goals (docs/OCEAN_UPDATE.md section 13): staying in its shell while it hides or sleeps, and the
 * tamed crab's errands round its burrow: collect one dropped item at a time, deliver it to the nearest chest, barrel or
 * hopper, go home when it strays or at night. Searches run only when a goal starts, a few seconds apart: items through
 * an entity query of the burrow's square, containers through the block entities of the few chunks round it.
 */
final class HermitCrabGoals {
    private HermitCrabGoals() {}

    /** Hiding or asleep: it keeps still in its shell. */
    static final class InShell extends Goal {
        private final HermitCrab crab;

        InShell(HermitCrab crab) {
            this.crab = crab;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
        }

        @Override
        public boolean canUse() {
            return crab.inShell();
        }

        @Override
        public void start() {
            crab.getNavigation().stop();
        }

        @Override
        public void tick() {
            crab.getNavigation().stop();
        }
    }

    /** A naked crab looks for a shell lying near it (a sea shell, a nautilus, a turtle shell shard, a Heart of the
     * Sea) every second and a half, walks to it and moves in. */
    static final class FindShell extends Goal {
        private final HermitCrab crab;
        private ItemEntity target;
        private int cooldown, timeout;

        FindShell(HermitCrab crab) {
            this.crab = crab;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (!crab.isNaked() || crab.isBaby() || --cooldown > 0) {
                return false;
            }
            cooldown = 30;
            target = null;
            double bestD = Double.MAX_VALUE;
            for (ItemEntity e : crab.level().getEntitiesOfClass(ItemEntity.class, crab.getBoundingBox().inflate(HermitCrab.RANGE, 3, HermitCrab.RANGE),
                    e -> e.isAlive() && !e.hasPickUpDelay() && HermitCrab.shellFor(e.getItem()) >= 0)) {
                double d = e.distanceToSqr(crab);
                if (d < bestD) {
                    bestD = d;
                    target = e;
                }
            }
            return target != null;
        }

        @Override
        public boolean canContinueToUse() {
            return crab.isNaked() && target != null && target.isAlive() && !target.getItem().isEmpty() && timeout > 0;
        }

        @Override
        public void start() {
            timeout = 200;
            crab.getNavigation().moveTo(target, 1.2);
        }

        @Override
        public void stop() {
            target = null;
        }

        @Override
        public void tick() {
            timeout--;
            crab.getLookControl().setLookAt(target);
            if (crab.distanceToSqr(target) < 1.5) {
                take(crab, target);
                return;
            }
            if (crab.getNavigation().isDone()) {
                crab.getMoveControl().setWantedPosition(target.getX(), target.getY(), target.getZ(), 1.2);
            } else if (timeout % 20 == 0) {
                crab.getNavigation().moveTo(target, 1.2);
            }
        }
    }

    /** A naked crab moves into the shell lying at its claws. */
    static void take(HermitCrab crab, ItemEntity e) {
        ItemStack one = e.getItem().split(1);
        if (e.getItem().isEmpty()) {
            e.discard();
        }
        crab.wear(HermitCrab.shellFor(one), one);
    }

    /** Walks to the nearest collectable item near its burrow and picks one of it up. */
    static final class Collect extends Goal {
        private final HermitCrab crab;
        private ItemEntity target;
        private int cooldown, timeout;

        Collect(HermitCrab crab) {
            this.crab = crab;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (!crab.canWork() || !crab.carried().isEmpty() || --cooldown > 0) {
                return false;
            }
            cooldown = 30 + crab.getRandom().nextInt(30);
            target = nearestItem(crab);
            return target != null;
        }

        @Override
        public boolean canContinueToUse() {
            return crab.canWork() && crab.carried().isEmpty() && target != null && target.isAlive() && !target.getItem().isEmpty() && timeout > 0;
        }

        @Override
        public void start() {
            timeout = 240;
            crab.getNavigation().moveTo(target, 1.0);
        }

        @Override
        public void stop() {
            target = null;
        }

        @Override
        public void tick() {
            timeout--;
            crab.getLookControl().setLookAt(target);
            if (crab.distanceToSqr(target) < 1.5) {   // within a claw's reach
                pickUp(crab, target);
                return;
            }
            if (crab.getNavigation().isDone()) {   // the path ends on its block: the last step straight to it
                crab.getMoveControl().setWantedPosition(target.getX(), target.getY(), target.getZ(), 1.0);
            } else if (timeout % 20 == 0) {
                crab.getNavigation().moveTo(target, 1.0);
            }
        }
    }

    /** The nearest item entity a crab collects, lying within RANGE of its home. */
    static ItemEntity nearestItem(HermitCrab crab) {
        BlockPos home = crab.home();
        if (home == null) {
            return null;
        }
        List<ItemEntity> items = crab.level().getEntitiesOfClass(ItemEntity.class, new AABB(home).inflate(HermitCrab.RANGE, 3, HermitCrab.RANGE),
                e -> e.isAlive() && !e.hasPickUpDelay() && e.getItem().is(OceanFarmBlocks.CRAB_COLLECTS));
        ItemEntity best = null;
        double bestD = Double.MAX_VALUE;
        for (ItemEntity e : items) {
            double d = e.distanceToSqr(crab);
            if (d < bestD) {
                bestD = d;
                best = e;
            }
        }
        return best;
    }

    /** Takes one of the item (it carries one item at a time). */
    static void pickUp(HermitCrab crab, ItemEntity e) {
        ItemStack one = e.getItem().split(1);
        if (e.getItem().isEmpty()) {
            e.discard();
        }
        crab.setCarried(one);
        crab.level().broadcastEntityEvent(crab, HermitCrab.EVENT_PICK_UP);
        crab.playSound(OceanFarmSounds.CRAB_PICK_UP, 0.6f, 1.1f + crab.getRandom().nextFloat() * 0.3f);
    }

    /** Carries what it holds to the nearest chest, barrel or hopper within RANGE of home and puts it in. */
    static final class Deliver extends Goal {
        private final HermitCrab crab;
        private BlockPos target;
        private int cooldown, timeout;

        Deliver(HermitCrab crab) {
            this.crab = crab;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (!crab.canWork() || crab.carried().isEmpty() || --cooldown > 0) {
                return false;
            }
            cooldown = 40;
            target = nearestContainer(crab.level(), crab.home(), crab.position(), crab.carried());
            return target != null;
        }

        @Override
        public boolean canContinueToUse() {
            return crab.canWork() && !crab.carried().isEmpty() && target != null && timeout > 0;
        }

        @Override
        public void start() {
            timeout = 300;
            path();
        }

        private void path() {
            Path p = crab.getNavigation().createPath(target, 1);
            crab.getNavigation().moveTo(p, 1.0);
        }

        @Override
        public void stop() {
            target = null;
        }

        @Override
        public void tick() {
            timeout--;
            Vec3 c = Vec3.atCenterOf(target);
            crab.getLookControl().setLookAt(c.x, c.y, c.z);
            double dx = c.x - crab.getX(), dz = c.z - crab.getZ(), dy = c.y - crab.getY();
            if (dx * dx + dz * dz < 1.7 * 1.7 && Math.abs(dy) < 2.0) {
                deliver(crab, target);
                target = null;
                timeout = 0;
                return;
            }
            if (timeout % 20 == 0) {
                path();
            }
        }
    }

    /** Puts the carried item into the container at `pos` (what doesn't fit stays carried). */
    static boolean deliver(HermitCrab crab, BlockPos pos) {
        Container c = HopperBlockEntity.getContainerAt(crab.level(), pos);
        if (c == null) {
            return false;
        }
        ItemStack held = crab.carried();
        ItemStack left = HopperBlockEntity.addItem(null, c, held.copy(), Direction.UP);
        if (left.getCount() == held.getCount()) {
            return false;
        }
        c.setChanged();
        crab.setCarried(left);
        crab.level().broadcastEntityEvent(crab, HermitCrab.EVENT_DROP_OFF);
        crab.playSound(OceanFarmSounds.CRAB_DROP_OFF, 0.7f, 1.0f + crab.getRandom().nextFloat() * 0.2f);
        return true;
    }

    /** The nearest chest, barrel or hopper (to `from`) within RANGE of `home` that has room for `stack`. */
    static BlockPos nearestContainer(Level level, BlockPos home, Vec3 from, ItemStack stack) {
        if (home == null) {
            return null;
        }
        int r = HermitCrab.RANGE;
        BlockPos best = null;
        double bestD = Double.MAX_VALUE;
        for (int cx = (home.getX() - r) >> 4; cx <= (home.getX() + r) >> 4; cx++) {
            for (int cz = (home.getZ() - r) >> 4; cz <= (home.getZ() + r) >> 4; cz++) {
                if (!level.hasChunk(cx, cz)) {
                    continue;
                }
                for (BlockEntity be : level.getChunk(cx, cz).getBlockEntities().values()) {
                    if (!(be instanceof ChestBlockEntity || be instanceof BarrelBlockEntity || be instanceof HopperBlockEntity)) {
                        continue;
                    }
                    BlockPos p = be.getBlockPos();
                    if (p.distSqr(home) > r * r || !hasRoom((Container) be, stack)) {
                        continue;
                    }
                    double d = Vec3.atCenterOf(p).distanceToSqr(from);
                    if (d < bestD) {
                        bestD = d;
                        best = p;
                    }
                }
            }
        }
        return best;
    }

    static boolean hasRoom(Container c, ItemStack s) {
        for (int i = 0; i < c.getContainerSize(); i++) {
            ItemStack in = c.getItem(i);
            if (in.isEmpty() ? c.canPlaceItem(i, s) : ItemStack.isSameItemSameComponents(in, s) && in.getCount() < in.getMaxStackSize()) {
                return true;
            }
        }
        return false;
    }

    /** Goes back to its burrow when it strays more than RANGE + 4 away, or at night to sleep there. */
    static final class GoHome extends Goal {
        private final HermitCrab crab;

        GoHome(HermitCrab crab) {
            this.crab = crab;
            setFlags(EnumSet.of(Flag.MOVE));
        }

        private boolean wants() {
            BlockPos h = crab.home();
            if (h == null || !crab.isTame() || crab.isOrderedToSit() || crab.inShell()) {
                return false;
            }
            double far = HermitCrab.RANGE + 4;
            boolean night = !crab.level().isDay() && crab.carried().isEmpty();
            return !h.closerToCenterThan(crab.position(), night ? 1.8 : far);
        }

        @Override
        public boolean canUse() {
            return wants() && crab.getRandom().nextInt(10) == 0;
        }

        @Override
        public boolean canContinueToUse() {
            return wants() && !crab.getNavigation().isDone();
        }

        @Override
        public void start() {
            BlockPos h = crab.home();
            crab.getNavigation().moveTo(h.getX() + 0.5, h.getY(), h.getZ() + 0.5, 1.0);
        }
    }
}
