package dev.lowpix.winterworks.parrot;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * Where parrots on a delivery are (one entry each: dimension and chunk, updated as they cross chunks), saved with the
 * world. When the server starts again, each of those chunks gets a short ticket so the parrot loads, ticks and carries on
 * (its own flight then keeps the chunks ahead loaded): a parrot never sits forgotten in an unloaded chunk with a bundle.
 */
public final class ParrotFlights extends SavedData {
    private static final String NAME = "winterworks_parrot_flights";

    private record Entry(ResourceKey<Level> dim, long chunk) {}

    private final Map<UUID, Entry> flights = new HashMap<>();

    public static ParrotFlights get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(new SavedData.Factory<>(ParrotFlights::new, ParrotFlights::load, null), NAME);
    }

    void put(UUID parrot, ResourceKey<Level> dim, ChunkPos chunk) {
        Entry e = new Entry(dim, chunk.toLong());
        if (!e.equals(flights.put(parrot, e))) {
            setDirty();
        }
    }

    void remove(UUID parrot) {
        if (flights.remove(parrot) != null) {
            setDirty();
        }
    }

    public int size() {
        return flights.size();
    }

    /** Server start: load every chunk with a parrot in flight for a while; the parrots re-register as they tick. */
    static void restore(MinecraftServer server) {
        ParrotFlights f = get(server);
        for (Entry e : f.flights.values()) {
            ServerLevel level = server.getLevel(e.dim);
            if (level != null) {
                ChunkPos c = new ChunkPos(e.chunk);
                level.getChunkSource().addRegionTicket(ParrotPost.RESTORE, c, 2, c);
            }
        }
        if (!f.flights.isEmpty()) {
            f.flights.clear();
            f.setDirty();
        }
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        CompoundTag all = new CompoundTag();
        flights.forEach((id, e) -> {
            CompoundTag t = new CompoundTag();
            t.putString("Dim", e.dim.location().toString());
            t.putLong("Chunk", e.chunk);
            all.put(id.toString(), t);
        });
        tag.put("Flights", all);
        return tag;
    }

    private static ParrotFlights load(CompoundTag tag, HolderLookup.Provider registries) {
        ParrotFlights f = new ParrotFlights();
        CompoundTag all = tag.getCompound("Flights");
        for (String k : all.getAllKeys()) {
            CompoundTag t = all.getCompound(k);
            ResourceLocation dim = ResourceLocation.tryParse(t.getString("Dim"));
            try {
                if (dim != null) {
                    f.flights.put(UUID.fromString(k), new Entry(ResourceKey.create(Registries.DIMENSION, dim), t.getLong("Chunk")));
                }
            } catch (IllegalArgumentException ignored) {
                // not a UUID: skip it
            }
        }
        return f;
    }
}
