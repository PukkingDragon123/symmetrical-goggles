package dev.lowpix.winterworks.oceanmob;

/**
 * Duck interface for the overhauled vanilla turtle (implemented by mixin.oceanmob.TurtleMixin on every {@code Turtle}):
 * the synced basking, surfacing, hidden and peeking flags. Turtles keep vanilla's look; on the client the hidden and
 * peeking flags ease {@link #ww$tuck} in and out, which tucks vanilla's head and flippers into the shell
 * (mixin.oceanmob.client.TurtleModelMixin).
 */
public interface SeaTurtle {
    boolean ww$isBasking();

    void ww$setBasking(boolean basking);

    boolean ww$isSurfacing();

    void ww$setSurfacing(boolean surfacing);

    /** Pulled into its shell (head and flippers in): it doesn't move and takes {@link TurtleHiding#DAMAGE_TAKEN} of a hit. */
    boolean ww$isHidden();

    /** Coming back out of its shell after hiding (the `peek` clip); still keeping still. */
    boolean ww$isPeeking();

    /** Server: sets the synced hidden and peeking flags (TurtleHiding drives them). */
    void ww$setHidden(boolean hidden, boolean peeking);

    /** Server: the hiding timers. */
    TurtleHiding.State ww$hiding();

    /** Client: how far head and flippers are pulled into the shell (0 out .. 1 hidden), at `partial` of a tick. */
    float ww$tuck(float partial);
}
