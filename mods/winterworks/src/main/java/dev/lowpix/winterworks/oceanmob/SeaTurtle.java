package dev.lowpix.winterworks.oceanmob;

/**
 * Duck interface for the overhauled vanilla turtle (implemented by mixin.oceanmob.TurtleMixin on every {@code Turtle}):
 * the synced basking, surfacing, hidden and peeking flags that the renderer turns into the `bask`, `hide` / `hidden`
 * and `peek` clips and a head held up for air.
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
}
