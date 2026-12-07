package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.mixin.parrot.PlayerShoulderInvoker;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.NoteBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.pathfinder.Node;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Parrot post (docs/feathers/PARROTS.md "Deliveries"): learning recipients from note blocks, sending a bundle by playing
 * a learned note, and the delivery itself:
 * <pre>
 *   IDLE --owner plays a learned note, carrying a bundle--> OUTBOUND (cruises high over the land, loading chunks ahead)
 *   OUTBOUND --near the recipient--> APPROACH (pathfinds to them) --reached--> HANDOVER (drops it at their feet) --> RETURNING
 *   APPROACH --no path (cave, house)--> WAITING (at the nearest reachable spot: screams, waits 5 min for a right-click)
 *   WAITING --recipient right-clicks it / comes out--> HANDOVER; --5 min--> RETURNING with the bundle
 *   any --recipient logs out or changes dimension--> RETURNING with the bundle;  RETURNING --at its owner or home--> IDLE
 * </pre>
 * Driven every tick by ParrotDeliveryGoal; nothing here scans the world: only the parrot's own chunk and the one ahead are
 * kept loaded, by short-lived tickets, and at most {@link #MAX_FLIGHTS} parrots fly at once.
 */
public final class ParrotPost {
    /** A tamed parrot hears note blocks this far away (blocks). */
    public static final double HEAR_RANGE = 16;
    /** How long it waits for an enclosed recipient (5 minutes). */
    public static final int WAIT_TICKS = 6000;
    /** Within this horizontal distance it stops cruising and finds a way to the recipient (or its owner). */
    public static final double APPROACH = 14;
    /** It hands over when this close; it hovers by the recipient this long first (they may right-click it). */
    public static final double REACH = 2.2;
    public static final int HANDOVER_TICKS = 40;
    /** Cruising height over the ground ahead, and the most parrots in flight at once on a server. */
    public static final int CRUISE_ABOVE = 6, MAX_FLIGHTS = 16;
    /** Ticks between the waiting parrot's calls. */
    public static final int CALL_EVERY = 600;

    /** Keeps the flying parrot's chunk (and the next one) entity-ticking; expires 3 s after the last refresh. */
    static final TicketType<Integer> TICKET = TicketType.create("winterworks_parrot_post", Integer::compareTo, 60);
    /** Reloads a parrot that was in flight when the server stopped (ParrotFlights), long enough for it to tick again. */
    static final TicketType<ChunkPos> RESTORE = TicketType.create("winterworks_parrot_restore", Comparator.comparingLong(ChunkPos::toLong), 300);
    /** Parrots in flight -> the game time they last ticked (a parrot that stops ticking drops out after 10 s). */
    private static final Map<UUID, Long> FLYING = new HashMap<>();

    private static final String[] PITCHES = {"F#3", "G3", "G#3", "A3", "A#3", "B3", "C4", "C#4", "D4", "D#4", "E4", "F4", "F#4", "G4",
            "G#4", "A4", "A#4", "B4", "C5", "C#5", "D5", "D#5", "E5", "F5", "F#5"};

    private ParrotPost() {}

    static void reset() {
        FLYING.clear();
    }

    public static Component noteName(NoteBlockInstrument instrument, int note) {
        Component inst = Component.translatable("parrot.winterworks.instrument." + instrument.getSerializedName());
        return instrument.isTunable() ? Component.translatable("message.winterworks.parrot.note", inst, PITCHES[Mth.clamp(note, 0, 24)]) : inst;
    }

    // ------------------------------------------------------------------------------------------ hearing notes
    /** A player played a note block (mixin.parrot.NoteBlockMixin): parrots nearby learn it or set off. */
    public static void onNotePlayed(ServerLevel level, BlockPos pos, BlockState state, Player player) {
        if (!(player instanceof ServerPlayer sp) || sp.isSpectator()) {
            return;
        }
        NoteBlockInstrument inst = state.getValue(NoteBlock.INSTRUMENT);
        int note = state.getValue(NoteBlock.NOTE);
        AABB box = new AABB(pos).inflate(HEAR_RANGE);
        // parrots on shoulders hop down to listen
        for (ServerPlayer near : level.getEntitiesOfClass(ServerPlayer.class, box, p -> !p.getShoulderEntityLeft().isEmpty()
                || !p.getShoulderEntityRight().isEmpty())) {
            ((PlayerShoulderInvoker) near).ww$dropShoulderParrots();
        }
        Vec3 at = Vec3.atCenterOf(pos);
        List<Parrot> parrots = new ArrayList<>(level.getEntitiesOfClass(Parrot.class, box,
                p -> p.isAlive() && p.isTame() && !p.isBaby() && p.distanceToSqr(at) <= HEAR_RANGE * HEAR_RANGE));
        parrots.sort(Comparator.comparingDouble(p -> p.distanceToSqr(at)));
        // the player's own parrots: a learned note sends the nearest one carrying a bundle
        Parrot sender = null, knower = null;
        for (Parrot p : parrots) {
            ParrotData d = WWParrot.data(p);
            if (!p.isOwnedBy(sp) || d.busy() || d.recipientFor(inst, note) == null) {
                continue;
            }
            if (!WWParrot.of(p).ww$carried().isEmpty()) {
                sender = p;
                break;
            }
            if (knower == null) {
                knower = p;
            }
        }
        if (sender != null) {
            send(sender, WWParrot.data(sender), sp, inst, note);
        } else if (knower != null) {   // it knows who that is, but has nothing to carry
            sing(knower, WWParrot.data(knower), inst, note, false);
            ParrotLogic.shakeHead(knower);
            sp.displayClientMessage(Component.translatable("message.winterworks.parrot.nothing_to_carry", knower.getDisplayName()), true);
        }
        // everyone else's parrots learn this player's note
        for (Parrot p : parrots) {
            ParrotData d = WWParrot.data(p);
            if (p.isOwnedBy(sp) || d.busy() || d.songTicks >= 0) {
                continue;
            }
            if (canLearnFrom(p, d, sp)) {
                learn(p, d, sp, inst, note);
            } else {
                ParrotLogic.shakeHead(p);
            }
        }
    }

    /** It learns from a player its owner trusts, or from anyone while its owner is near (introducing them). */
    public static boolean canLearnFrom(Parrot p, ParrotData d, ServerPlayer player) {
        if (d.trusts(player.getUUID())) {
            return true;
        }
        LivingEntity owner = p.getOwner();
        return owner != null && owner.isAlive() && owner.distanceToSqr(p) <= HEAR_RANGE * HEAR_RANGE;
    }

    public static void learn(Parrot p, ParrotData d, ServerPlayer player, NoteBlockInstrument inst, int note) {
        ParrotData.Recipient forgotten = d.learn(new ParrotData.Recipient(player.getUUID(), player.getGameProfile().getName(), inst, note));
        d.trust(player.getUUID());
        d.alarmed.remove(player.getUUID());
        sing(p, d, inst, note, true);
        Component name = p.getDisplayName();
        player.displayClientMessage(Component.translatable("message.winterworks.parrot.learned", name, noteName(inst, note)), true);
        if (p.getOwner() instanceof ServerPlayer owner && owner != player) {
            owner.displayClientMessage(forgotten == null
                    ? Component.translatable("message.winterworks.parrot.learned_owner", name, player.getDisplayName(), noteName(inst, note))
                    : Component.translatable("message.winterworks.parrot.learned_forgot", name, player.getDisplayName(), noteName(inst, note),
                    forgotten.name()), false);
        }
    }

    /** It mimics the note (and, to confirm a new one, sings a little run up from it, nodding along). */
    public static void sing(Parrot p, ParrotData d, NoteBlockInstrument inst, int note, boolean confirm) {
        d.songTicks = 0;
        d.songInstrument = inst;
        d.songNote = note;
        d.songConfirm = confirm;
    }

    static void tickSong(Parrot p, ParrotData d, ServerLevel level) {
        if (d.songTicks < 0) {
            return;
        }
        int t = d.songTicks++;
        if (t == 8) {
            playNote(p, level, d.songInstrument, d.songNote);
            level.broadcastEntityEvent(p, WWParrot.EVENT_NOD);   // a bob of the head with the note it mimics
        } else if (d.songConfirm && (t == 20 || t == 24 || t == 28)) {
            int step = t == 20 ? 4 : t == 24 ? 7 : 12;
            int n = d.songNote + step <= 24 ? d.songNote + step : d.songNote + step - 12;
            playNote(p, level, d.songInstrument, n);
            if (t == 20) {
                level.broadcastEntityEvent(p, WWParrot.EVENT_NOD);
            }
        }
        if (t >= (d.songConfirm ? 34 : 14)) {
            d.songTicks = -1;
        }
    }

    private static void playNote(Parrot p, ServerLevel level, NoteBlockInstrument inst, int note) {
        float pitch = inst.isTunable() ? NoteBlock.getPitchFromNote(note) : 1f;
        level.playSeededSound(null, p.getX(), p.getY(), p.getZ(), inst.getSoundEvent(), SoundSource.RECORDS, 2.5f, pitch, level.random.nextLong());
        level.sendParticles(ParticleTypes.NOTE, p.getX(), p.getY() + p.getBbHeight() + 0.35, p.getZ(), 0, note / 24.0, 0, 0, 1.0);
    }

    // ------------------------------------------------------------------------------------------ sending
    /** The owner played a note this parrot knows while it carries a bundle: off it goes, or it shakes its head. */
    public static void send(Parrot p, ParrotData d, ServerPlayer owner, NoteBlockInstrument inst, int note) {
        ParrotData.Recipient r = d.recipientFor(inst, note);
        if (r == null) {
            return;
        }
        ServerLevel level = (ServerLevel) p.level();
        sing(p, d, inst, note, false);
        String why = whyNot(p, d, r, level);
        Component name = p.getDisplayName();
        if (why != null) {
            ParrotLogic.shakeHead(p);
            owner.displayClientMessage(Component.translatable("message.winterworks.parrot.cant." + why, name, r.name()), true);
            return;
        }
        ServerPlayer target = level.getServer().getPlayerList().getPlayer(r.player());
        depart(p, d, target);
        owner.displayClientMessage(Component.translatable("message.winterworks.parrot.departs", name, d.targetName,
                Math.round(Math.sqrt(horizontalSqr(p.position(), target.position())))), true);
    }

    /** Sets off from here towards `target` with the bundle it carries (send, once the checks have passed). */
    public static void depart(Parrot p, ParrotData d, ServerPlayer target) {
        ServerLevel level = (ServerLevel) p.level();
        d.target = target.getUUID();
        d.targetName = target.getGameProfile().getName();
        d.home = p.blockPosition();
        d.homeDim = level.dimension();
        d.delivered = false;
        d.spot = null;
        d.waitLeft = WAIT_TICKS;
        d.cruise = Vec3.ZERO;
        d.setState(ParrotData.State.OUTBOUND);
        p.setOrderedToSit(false);
        p.setInSittingPose(false);
        p.stopRiding();
        FLYING.put(p.getUUID(), level.getGameTime());
    }

    /** Null if it can go; else why not: offline, elsewhere (another dimension), too_far (its range), busy (the sky is full). */
    @Nullable
    public static String whyNot(Parrot p, ParrotData d, ParrotData.Recipient r, ServerLevel level) {
        ServerPlayer target = level.getServer().getPlayerList().getPlayer(r.player());
        if (target == null) {
            return "offline";
        }
        if (target.level() != level || target.isSpectator()) {
            return "elsewhere";
        }
        double range = ParrotLogic.stats(p).range();
        if (horizontalSqr(p.position(), target.position()) > range * range) {
            return "too_far";
        }
        long now = level.getGameTime();
        FLYING.values().removeIf(t -> now - t > 200);
        return FLYING.size() >= MAX_FLIGHTS ? "busy" : null;
    }

    // ------------------------------------------------------------------------------------------ the delivery
    public static void tickDelivery(Parrot p, ParrotData d) {
        if (!(p.level() instanceof ServerLevel level)) {
            return;
        }
        FLYING.put(p.getUUID(), level.getGameTime());
        ServerPlayer target = d.target == null ? null : level.getServer().getPlayerList().getPlayer(d.target);
        boolean here = target != null && target.level() == level && target.isAlive() && !target.isSpectator();
        if (d.state != ParrotData.State.RETURNING && (!here || WWParrot.of(p).ww$carried().isEmpty())) {
            giveUp(p, d, level, here ? null : "lost");
            return;
        }
        double speed = ParrotLogic.stats(p).speed();
        double slow = Math.min(0.35, speed * 0.5);
        switch (d.state) {
            case OUTBOUND -> {
                double h = Math.sqrt(horizontalSqr(p.position(), target.position()));
                if (h <= APPROACH) {
                    if (Math.abs(p.getY() - target.getY()) < 20) {
                        d.setState(ParrotData.State.APPROACH);
                    } else {   // far above or below (a deep cave): wait on the surface over them
                        enclosed(p, d, level, null, target);
                    }
                    return;
                }
                cruise(p, d, level, target.position(), speed);
            }
            case APPROACH -> {
                if (p.distanceToSqr(target) <= REACH * REACH) {
                    d.setState(ParrotData.State.HANDOVER);
                    return;
                }
                if (horizontalSqr(p.position(), target.position()) > 4 * APPROACH * APPROACH) {
                    d.setState(ParrotData.State.OUTBOUND);
                    return;
                }
                if (--d.repathIn <= 0 || d.path == null) {
                    d.repathIn = 20;
                    Path path = p.getNavigation().createPath(target, 0);
                    if (path == null || !path.canReach()) {
                        enclosed(p, d, level, path, target);
                        return;
                    }
                    d.path = path;
                    d.pathIndex = 0;
                }
                follow(p, d, level, slow);
            }
            case WAITING -> waiting(p, d, level, target, slow);
            case HANDOVER -> {
                if (p.distanceToSqr(target) > 4 * REACH * REACH) {
                    d.setState(ParrotData.State.APPROACH);
                    return;
                }
                Vec3 side = target.getEyePosition().add(target.getLookAngle().multiply(1, 0, 1).normalize().scale(1.1)).add(0, -0.5, 0);
                steer(p, d, level, side, 0.15);
                p.getLookControl().setLookAt(target);
                if (d.stateTicks >= HANDOVER_TICKS) {
                    handOver(p, d, target, false);
                }
            }
            case RETURNING -> returning(p, d, level, speed, slow);
            default -> { }
        }
    }

    /** It can't get to the recipient: it goes to the nearest spot it can reach (or the open sky over them) and waits. */
    private static void enclosed(Parrot p, ParrotData d, ServerLevel level, @Nullable Path path, ServerPlayer target) {
        Node end = path == null ? null : path.getEndNode();
        BlockPos spot = end != null && end.asBlockPos().distSqr(target.blockPosition()) < APPROACH * APPROACH * 2 ? end.asBlockPos()
                : openSkyAbove(level, target.blockPosition());
        d.setState(ParrotData.State.WAITING);
        d.spot = spot;
        if (end != null && spot.equals(end.asBlockPos())) {
            d.path = path;
            d.pathIndex = 0;
        }
    }

    private static BlockPos openSkyAbove(ServerLevel level, BlockPos pos) {
        return new BlockPos(pos.getX(), level.getHeight(Heightmap.Types.MOTION_BLOCKING, pos.getX(), pos.getZ()), pos.getZ());
    }

    private static void waiting(Parrot p, ParrotData d, ServerLevel level, ServerPlayer target, double slow) {
        if (d.spot == null) {
            d.spot = openSkyAbove(level, target.blockPosition());
        }
        if (p.distanceToSqr(target) <= REACH * REACH) {
            d.setState(ParrotData.State.HANDOVER);
            return;
        }
        Vec3 spot = Vec3.atBottomCenterOf(d.spot).add(0, 0.2, 0);
        boolean there = p.position().distanceToSqr(spot) < 2.0;
        if (!there) {
            if (d.path == null || !follow(p, d, level, slow)) {
                steer(p, d, level, spot, slow);
            }
        } else {
            if (!d.arrived) {   // announce itself
                d.arrived = true;
                ParrotLogic.scream(p, d, level);
                target.displayClientMessage(Component.translatable("message.winterworks.parrot.waiting", p.getDisplayName(),
                        ownerName(p, level), WAIT_TICKS / 1200), true);
            } else if (d.stateTicks % CALL_EVERY == 0) {
                level.playSound(null, p.getX(), p.getY(), p.getZ(), ParrotSounds.CALL, p.getSoundSource(), 1.2f, 1.0f);
                level.sendParticles(ParrotParticles.ALARM, p.getX(), p.getY() + p.getBbHeight() + 0.45, p.getZ(), 1, 0, 0, 0, 0);
            }
            d.cruise = Vec3.ZERO;
            p.setNoGravity(false);   // perches there
            p.setInSittingPose(p.onGround());
            p.getLookControl().setLookAt(target);
            if (--d.waitLeft <= 0) {
                giveUp(p, d, level, "timeout");
                return;
            }
        }
        if (d.stateTicks % 60 == 59) {   // did they come out?
            if (horizontalSqr(spot, target.position()) > 4 * APPROACH * APPROACH) {
                d.setState(ParrotData.State.OUTBOUND);
                return;
            }
            Path path = p.getNavigation().createPath(target, 0);
            if (path != null && path.canReach()) {
                p.setInSittingPose(false);
                d.setState(ParrotData.State.APPROACH);
                d.path = path;
                d.repathIn = 20;
            }
        }
    }

    /** Hands the bundle over: into the recipient's hands on a right-click, else dropped at their feet (only they can pick
     * it up, and it never despawns). */
    public static void handOver(Parrot p, ParrotData d, ServerPlayer target, boolean byHand) {
        ServerLevel level = (ServerLevel) p.level();
        WWParrot w = WWParrot.of(p);
        ItemStack bundle = w.ww$carried().copy();
        w.ww$setCarried(ItemStack.EMPTY);
        if (!bundle.isEmpty() && !(byHand && target.getInventory().add(bundle))) {
            ItemEntity e = new ItemEntity(level, target.getX(), target.getY() + 0.3, target.getZ(), bundle, 0, 0.1, 0);
            e.setTarget(target.getUUID());
            e.setUnlimitedLifetime();
            e.setNoPickUpDelay();
            level.addFreshEntity(e);
        }
        level.playSound(null, p.getX(), p.getY(), p.getZ(), ParrotSounds.DELIVER, p.getSoundSource(), 1f, 1.1f);
        level.sendParticles(ParticleTypes.HAPPY_VILLAGER, p.getX(), p.getY() + 0.6, p.getZ(), 5, 0.3, 0.3, 0.3, 0);
        target.displayClientMessage(Component.translatable("message.winterworks.parrot.delivered_you", p.getDisplayName(), ownerName(p, level)), true);
        d.delivered = true;
        p.setInSittingPose(false);
        d.setState(ParrotData.State.RETURNING);
    }

    private static void giveUp(Parrot p, ParrotData d, ServerLevel level, @Nullable String why) {
        if (why != null) {
            ServerPlayer target = d.target == null ? null : level.getServer().getPlayerList().getPlayer(d.target);
            if (target != null && "timeout".equals(why)) {
                target.displayClientMessage(Component.translatable("message.winterworks.parrot.gave_up_you", p.getDisplayName()), true);
            }
        }
        d.delivered = false;
        p.setInSittingPose(false);
        d.setState(ParrotData.State.RETURNING);
    }

    private static void returning(Parrot p, ParrotData d, ServerLevel level, double speed, double slow) {
        ServerPlayer owner = p.getOwnerUUID() == null ? null : level.getServer().getPlayerList().getPlayer(p.getOwnerUUID());
        boolean ownerHere = owner != null && owner.level() == level && owner.isAlive() && !owner.isSpectator();
        Vec3 goal = ownerHere ? owner.position()
                : d.home != null && d.homeDim == level.dimension() ? Vec3.atBottomCenterOf(d.home) : null;
        if (goal == null) {   // nowhere to go back to here: it waits where it is
            finish(p, d, level, owner, false);
            return;
        }
        if (horizontalSqr(p.position(), goal) > APPROACH * APPROACH) {
            cruise(p, d, level, goal, speed);
            return;
        }
        if (p.position().distanceToSqr(goal) <= 9) {
            finish(p, d, level, owner, ownerHere);
            return;
        }
        if (--d.repathIn <= 0 || d.path == null) {
            d.repathIn = 20;
            Path path = ownerHere ? p.getNavigation().createPath(owner, 1) : p.getNavigation().createPath(d.home, 1);
            if (path == null || !path.canReach()) {
                if (ownerHere) {
                    p.tryToTeleportToOwner();   // its owner is shut in: like any pet, it comes to them
                }
                finish(p, d, level, owner, ownerHere);
                return;
            }
            d.path = path;
            d.pathIndex = 0;
        }
        follow(p, d, level, slow);
    }

    /** Back home: the bundle (if it still has it) goes on waiting in its feet; without its owner about it sits. */
    private static void finish(Parrot p, ParrotData d, ServerLevel level, @Nullable ServerPlayer owner, boolean ownerHere) {
        Component name = p.getDisplayName();
        boolean failed = !WWParrot.of(p).ww$carried().isEmpty();
        if (owner != null) {
            owner.displayClientMessage(failed ? Component.translatable("message.winterworks.parrot.returned_failed", name, d.targetName)
                    : Component.translatable("message.winterworks.parrot.returned", name, d.targetName), true);
        }
        if (failed) {
            ParrotLogic.shakeHead(p);
        }
        if (!ownerHere) {
            p.setOrderedToSit(true);
        }
        forget(p);
        d.setState(ParrotData.State.IDLE);
        d.target = null;
        d.spot = null;
        d.cruise = Vec3.ZERO;
        d.arrived = false;
        p.setNoGravity(false);
        p.getNavigation().stop();
        ParrotFlights.get(level.getServer()).remove(p.getUUID());
    }

    static void forget(Parrot p) {
        FLYING.remove(p.getUUID());
    }

    // ------------------------------------------------------------------------------------------ flying
    /** Long-distance flight: straight at the goal, a few blocks over the highest ground ahead, through loaded chunks. */
    static void cruise(Parrot p, ParrotData d, ServerLevel level, Vec3 goal, double speed) {
        Vec3 pos = p.position();
        double dx = goal.x - pos.x, dz = goal.z - pos.z, h = Math.sqrt(dx * dx + dz * dz);
        Vec3 dir = h > 1e-4 ? new Vec3(dx / h, 0, dz / h) : Vec3.ZERO;
        int ground = Math.max(groundAt(level, pos), Math.max(groundAt(level, pos.add(dir.scale(6))), groundAt(level, pos.add(dir.scale(14)))));
        double wantY = ground + CRUISE_ABOVE;
        if (h < 48) {   // come down towards the goal's height as it nears
            wantY = Math.max(ground + 2.5, Math.min(wantY, goal.y + 3 + h * 0.08));
        }
        wantY = Math.min(wantY, level.getMaxBuildHeight() - 2);
        double vy = p.horizontalCollision ? 0.5 : Mth.clamp((wantY - pos.y) * 0.12, -0.45, 0.5);
        Vec3 want = h < speed ? new Vec3(dx, vy, dz) : new Vec3(dir.x * speed, vy, dir.z * speed);
        keepLoaded(p, d, level, dir);
        if (!level.isPositionEntityTicking(BlockPos.containing(pos.add(dir.scale(4 + speed * 4))))) {
            want = new Vec3(0, Math.max(0, vy) * 0.5, 0);   // hover until the chunk ahead is loaded
        }
        fly(p, d, want, 0.25);
    }

    /** Short hops: steer straight at a point (slowing as it gets there). */
    static void steer(Parrot p, ParrotData d, ServerLevel level, Vec3 to, double speed) {
        Vec3 delta = to.subtract(p.position());
        double len = delta.length();
        Vec3 want = len > speed ? delta.scale(speed / len) : delta.scale(0.5);
        if (p.horizontalCollision && len > 1) {
            want = want.add(0, 0.2, 0);
        }
        keepLoaded(p, d, level, delta.multiply(1, 0, 1).lengthSqr() > 1e-6 ? delta.multiply(1, 0, 1).normalize() : Vec3.ZERO);
        fly(p, d, want, 0.4);
    }

    /** Follows the path node by node; false when there is no path left. */
    static boolean follow(Parrot p, ParrotData d, ServerLevel level, double speed) {
        Path path = d.path;
        if (path == null) {
            return false;
        }
        Vec3 pos = p.position();
        while (d.pathIndex < path.getNodeCount() && pos.distanceToSqr(nodeCentre(path.getNode(d.pathIndex))) < 0.5) {
            d.pathIndex++;
        }
        if (d.pathIndex >= path.getNodeCount()) {
            d.path = null;
            return false;
        }
        steer(p, d, level, nodeCentre(path.getNode(d.pathIndex)), speed);
        return true;
    }

    private static Vec3 nodeCentre(Node n) {
        return new Vec3(n.x + 0.5, n.y + 0.15, n.z + 0.5);
    }

    private static void fly(Parrot p, ParrotData d, Vec3 want, double ease) {
        d.cruise = d.cruise.lerp(want, ease);
        p.setDeltaMovement(d.cruise);
        p.setNoGravity(true);
        p.getNavigation().stop();
        if (d.cruise.horizontalDistanceSqr() > 1e-4) {
            float yaw = (float) (Mth.atan2(d.cruise.z, d.cruise.x) * Mth.RAD_TO_DEG) - 90f;
            p.setYRot(yaw);
            p.yBodyRot = yaw;
            p.setYHeadRot(yaw);
        }
    }

    private static int groundAt(ServerLevel level, Vec3 at) {
        return level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(at.x), Mth.floor(at.z));
    }

    /** Short tickets on the parrot's chunk and the one ahead (renewed each second, gone 3 s after it stops). */
    private static void keepLoaded(Parrot p, ParrotData d, ServerLevel level, Vec3 dir) {
        ChunkPos here = p.chunkPosition();
        boolean moved = here.toLong() != d.lastTicketChunk;
        if (!moved && p.tickCount % 20 != 0) {
            return;
        }
        level.getChunkSource().addRegionTicket(TICKET, here, 2, p.getId());
        ChunkPos ahead = new ChunkPos(BlockPos.containing(p.position().add(dir.scale(16))));
        if (!ahead.equals(here)) {
            level.getChunkSource().addRegionTicket(TICKET, ahead, 2, p.getId());
        }
        if (moved) {
            d.lastTicketChunk = here.toLong();
            ParrotFlights.get(level.getServer()).put(p.getUUID(), level.dimension(), here);
        }
    }

    static double horizontalSqr(Vec3 a, Vec3 b) {
        double dx = a.x - b.x, dz = a.z - b.z;
        return dx * dx + dz * dz;
    }

    private static Component ownerName(Parrot p, ServerLevel level) {
        if (p.getOwnerUUID() != null) {
            ServerPlayer o = level.getServer().getPlayerList().getPlayer(p.getOwnerUUID());
            if (o != null) {
                return o.getDisplayName();
            }
        }
        return Component.translatable("message.winterworks.parrot.someone");
    }
}
