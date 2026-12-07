package dev.lowpix.winterworks.parrot;

import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.Parrot;

/**
 * Runs a delivery (ParrotPost.tickDelivery) every tick while one is under way. Highest priority and not interruptible,
 * holding movement, looking and jumping, so following its owner (and vanilla's teleport to them), panicking, sitting
 * and wandering all wait until it is home again.
 */
public final class ParrotDeliveryGoal extends Goal {
    private final Parrot parrot;

    public ParrotDeliveryGoal(Parrot parrot) {
        this.parrot = parrot;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
    }

    @Override
    public boolean canUse() {
        return WWParrot.data(parrot).busy();
    }

    @Override
    public boolean isInterruptable() {
        return false;
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        parrot.getNavigation().stop();
        parrot.setOrderedToSit(false);
        parrot.setInSittingPose(false);
    }

    @Override
    public void stop() {
        parrot.setNoGravity(false);
        parrot.getNavigation().stop();
    }

    @Override
    public void tick() {
        ParrotPost.tickDelivery(parrot, WWParrot.data(parrot));
    }
}
