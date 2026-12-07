package dev.lowpix.winterworks.parrot;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * What a Winterworks parrot remembers, on the server (held by mixin.parrot.ParrotMixin, saved with the parrot under
 * "WinterworksParrot"): its stats, the players its owner trusts, up to three learned notes (recipients), the delivery
 * in progress and a few timers. Fields marked transient are not saved.
 */
public final class ParrotData {
    /** At most this many recipients (notes) per parrot; learning a fourth forgets the oldest. */
    public static final int MEMORY = 3;
    /** At most this many trusted players per parrot. */
    public static final int MAX_TRUSTED = 16;

    public enum State { IDLE, OUTBOUND, APPROACH, WAITING, HANDOVER, RETURNING }

    /** A learned note: who it calls, and the note block's instrument and pitch (0..24). */
    public record Recipient(UUID player, String name, NoteBlockInstrument instrument, int note) {
        boolean sameNote(NoteBlockInstrument i, int n) {
            return instrument == i && (note == n || !i.isTunable());
        }
    }

    @Nullable
    public ParrotStats stats;
    public final List<UUID> trusted = new ArrayList<>();
    /** Oldest first. */
    public final List<Recipient> memory = new ArrayList<>();

    // ---- the delivery
    public State state = State.IDLE;
    @Nullable
    public UUID target;
    public String targetName = "";
    /** Where it set off from (it returns here if its owner is away), and in which dimension. */
    @Nullable
    public BlockPos home;
    public ResourceKey<Level> homeDim = Level.OVERWORLD;
    /** Ticks left to wait for the recipient (WAITING), then it flies back. */
    public int waitLeft;
    /** The reachable spot where it waits (WAITING). */
    @Nullable
    public BlockPos spot;
    /** Set when it is flying home after handing the bundle over. */
    public boolean delivered;

    // ---- timers
    /** Ticks to the next shed feather. */
    public int shedTimer = -1;

    // ---- transient
    public int stateTicks;
    public int alarmCooldown;
    public final Map<UUID, Long> alarmed = new HashMap<>();
    /** The song it sings after learning a note or before setting off: ticks since it started, -1 when quiet. */
    public int songTicks = -1;
    public NoteBlockInstrument songInstrument = NoteBlockInstrument.HARP;
    public int songNote;
    public boolean songConfirm;
    @Nullable
    public Path path;
    public int pathIndex;
    public int repathIn;
    public long lastTicketChunk = Long.MIN_VALUE;
    /** The smoothed flying velocity it steers with. */
    public Vec3 cruise = Vec3.ZERO;
    /** WAITING: it has reached its spot and announced itself. */
    public boolean arrived;

    public boolean busy() {
        return state != State.IDLE;
    }

    public void setState(State s) {
        state = s;
        stateTicks = 0;
        arrived = false;
        path = null;
        repathIn = 0;
    }

    public boolean trusts(UUID player) {
        return trusted.contains(player);
    }

    public void trust(UUID player) {
        if (!trusted.contains(player)) {
            if (trusted.size() >= MAX_TRUSTED) {
                trusted.remove(0);
            }
            trusted.add(player);
        }
    }

    @Nullable
    public Recipient recipientFor(NoteBlockInstrument i, int note) {
        for (Recipient r : memory) {
            if (r.sameNote(i, note)) {
                return r;
            }
        }
        return null;
    }

    @Nullable
    public Recipient recipient(UUID player) {
        for (Recipient r : memory) {
            if (r.player.equals(player)) {
                return r;
            }
        }
        return null;
    }

    /**
     * Learns a note for a player. One note per player and one player per note: an old entry for either is replaced;
     * otherwise, with three already known, the oldest is forgotten. Returns the forgotten recipient, if any.
     */
    @Nullable
    public Recipient learn(Recipient r) {
        memory.removeIf(m -> m.player.equals(r.player) || m.sameNote(r.instrument, r.note));
        Recipient forgotten = null;
        while (memory.size() >= MEMORY) {
            forgotten = memory.remove(0);
        }
        memory.add(r);
        return forgotten;
    }

    // ------------------------------------------------------------------------------------------ saving
    public CompoundTag save() {
        CompoundTag t = new CompoundTag();
        if (stats != null) {
            t.put("Stats", stats.save());
        }
        ListTag tr = new ListTag();
        for (UUID u : trusted) {
            tr.add(NbtUtils.createUUID(u));
        }
        t.put("Trusted", tr);
        ListTag mem = new ListTag();
        for (Recipient r : memory) {
            CompoundTag m = new CompoundTag();
            m.putUUID("Player", r.player);
            m.putString("Name", r.name);
            m.putString("Instrument", r.instrument.getSerializedName());
            m.putInt("Note", r.note);
            mem.add(m);
        }
        t.put("Memory", mem);
        t.putString("State", state.name());
        if (target != null) {
            t.putUUID("Target", target);
            t.putString("TargetName", targetName);
        }
        if (home != null) {
            t.put("Home", NbtUtils.writeBlockPos(home));
            t.putString("HomeDim", homeDim.location().toString());
        }
        if (spot != null) {
            t.put("Spot", NbtUtils.writeBlockPos(spot));
        }
        t.putInt("WaitLeft", waitLeft);
        t.putBoolean("Delivered", delivered);
        t.putInt("ShedTimer", shedTimer);
        return t;
    }

    public void load(CompoundTag t) {
        stats = t.contains("Stats") ? ParrotStats.load(t.getCompound("Stats")) : null;
        trusted.clear();
        for (Tag u : t.getList("Trusted", Tag.TAG_INT_ARRAY)) {
            trusted.add(NbtUtils.loadUUID(u));
        }
        memory.clear();
        for (Tag e : t.getList("Memory", Tag.TAG_COMPOUND)) {
            CompoundTag m = (CompoundTag) e;
            NoteBlockInstrument inst = instrument(m.getString("Instrument"));
            if (m.hasUUID("Player") && inst != null && memory.size() < MEMORY) {
                memory.add(new Recipient(m.getUUID("Player"), m.getString("Name"), inst, Math.clamp(m.getInt("Note"), 0, 24)));
            }
        }
        try {
            state = State.valueOf(t.getString("State"));
        } catch (IllegalArgumentException e) {
            state = State.IDLE;
        }
        target = t.hasUUID("Target") ? t.getUUID("Target") : null;
        targetName = t.getString("TargetName");
        home = NbtUtils.readBlockPos(t, "Home").orElse(null);
        ResourceLocation dim = ResourceLocation.tryParse(t.getString("HomeDim"));
        homeDim = dim == null ? Level.OVERWORLD : ResourceKey.create(Registries.DIMENSION, dim);
        spot = NbtUtils.readBlockPos(t, "Spot").orElse(null);
        waitLeft = t.getInt("WaitLeft");
        delivered = t.getBoolean("Delivered");
        shedTimer = t.contains("ShedTimer") ? t.getInt("ShedTimer") : -1;
        if (state != State.IDLE && target == null) {
            state = State.IDLE;
        }
    }

    @Nullable
    static NoteBlockInstrument instrument(String name) {
        for (NoteBlockInstrument i : NoteBlockInstrument.values()) {
            if (i.getSerializedName().equals(name)) {
                return i;
            }
        }
        return null;
    }
}
