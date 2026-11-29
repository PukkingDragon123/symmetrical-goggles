package dev.lowpix.winterworks;

import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.Map;
import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;

/**
 * Old registry ids that now name another entry, so old worlds keep their things (vanilla 1.21.1 has no registry
 * aliases): a lookup by the old id in that registry (saves, commands, loot tables, tags) finds the new entry, and the
 * entry saves under its new id. Read by mixin.RegistryAliasMixin on MappedRegistry's lookups; the old id is never a
 * registry key of its own, so iteration, network ids and registry sync are untouched.
 */
public final class RegistryAliases {
    /** registry -> old id -> new id; replaced whole on every add, so lookups need no lock. */
    private static volatile Map<ResourceKey<? extends Registry<?>>, Map<ResourceLocation, ResourceLocation>> aliases = Map.of();

    private RegistryAliases() {}

    /** From now on `from` in `registry` means `to`. */
    public static synchronized void add(ResourceKey<? extends Registry<?>> registry, ResourceLocation from, ResourceLocation to) {
        Map<ResourceKey<? extends Registry<?>>, Map<ResourceLocation, ResourceLocation>> copy = new IdentityHashMap<>(aliases);
        Map<ResourceLocation, ResourceLocation> ids = new HashMap<>(copy.getOrDefault(registry, Map.of()));
        ids.put(from, to);
        copy.put(registry, Map.copyOf(ids));
        aliases = copy;
    }

    /** The id `id` stands for in `registry` (itself unless it is an alias). */
    public static ResourceLocation resolve(ResourceKey<? extends Registry<?>> registry, ResourceLocation id) {
        if (id == null) {
            return null;
        }
        Map<ResourceLocation, ResourceLocation> ids = aliases.get(registry);
        return ids == null ? id : ids.getOrDefault(id, id);
    }

    /** The key `key` stands for in `registry` (itself unless its id is an alias). */
    public static <T> ResourceKey<T> resolve(ResourceKey<? extends Registry<?>> registry, ResourceKey<T> key) {
        if (key == null) {
            return null;
        }
        Map<ResourceLocation, ResourceLocation> ids = aliases.get(registry);
        if (ids == null) {
            return key;
        }
        ResourceLocation to = ids.get(key.location());
        return to == null ? key : ResourceKey.create(key.registryKey(), to);
    }
}
