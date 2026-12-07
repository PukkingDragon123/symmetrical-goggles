package dev.lowpix.winterworks.fletching;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.RegistryOps;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * What each Fletching Table holds between uses (docs/feathers/FLETCHING.md "The table"): the quills left from the last
 * feather and the potion left in the vial, kept per table position in the level's saved data, so nothing is lost when
 * the screen closes. Players at the same table share it. Breaking the table spills it.
 */
public final class TableStore extends SavedData {
    private static final String NAME = "winterworks_fletching_tables";

    /** A table's quill holder and vial. */
    public static final class Reservoir {
        public Fletching quillType = Fletching.FEATHER;
        public int quillTrail = -1;
        public int quills;
        public FletchingRecipes.Coat coat = FletchingRecipes.Coat.NONE;
        public PotionContents potion = PotionContents.EMPTY;
        public int charges;

        boolean empty() {
            return quills <= 0 && charges <= 0;
        }

        public void emptyVial() {
            charges = 0;
            coat = FletchingRecipes.Coat.NONE;
            potion = PotionContents.EMPTY;
        }

        public void emptyQuills() {
            quills = 0;
        }

        /** The vial's colour (ARGB without alpha), for the screen. */
        public int vialColor() {
            return switch (coat) {
                case POTION -> potion.getColor() & 0xFFFFFF;
                case GLOW -> 0xF2C14A;
                case NONE -> 0;
            };
        }
    }

    private final Map<Long, Reservoir> tables = new HashMap<>();

    public static TableStore get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(new SavedData.Factory<>(TableStore::new, TableStore::load, null), NAME);
    }

    /** The reservoir of the table at `pos` (made empty if new). Call {@link #setDirty()} after changing it. */
    public Reservoir at(BlockPos pos) {
        return tables.computeIfAbsent(pos.asLong(), p -> new Reservoir());
    }

    public void remove(BlockPos pos) {
        if (tables.remove(pos.asLong()) != null) {
            setDirty();
        }
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        RegistryOps<Tag> ops = registries.createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE);
        ListTag list = new ListTag();
        for (Map.Entry<Long, Reservoir> e : tables.entrySet()) {
            Reservoir r = e.getValue();
            if (r.empty()) {
                continue;
            }
            CompoundTag t = new CompoundTag();
            t.putLong("Pos", e.getKey());
            t.putString("Quill", r.quillType.getSerializedName());
            t.putInt("QuillTrail", r.quillTrail);
            t.putInt("Quills", r.quills);
            t.putString("Coat", r.coat.name());
            t.putInt("Charges", r.charges);
            PotionContents.CODEC.encodeStart(ops, r.potion).result().ifPresent(p -> t.put("Potion", p));
            list.add(t);
        }
        tag.put("Tables", list);
        return tag;
    }

    private static TableStore load(CompoundTag tag, HolderLookup.Provider registries) {
        TableStore store = new TableStore();
        RegistryOps<Tag> ops = registries.createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE);
        for (Tag raw : tag.getList("Tables", Tag.TAG_COMPOUND)) {
            CompoundTag t = (CompoundTag) raw;
            Reservoir r = new Reservoir();
            for (Fletching f : Fletching.values()) {
                if (f.getSerializedName().equals(t.getString("Quill"))) {
                    r.quillType = f;
                }
            }
            r.quillTrail = t.getInt("QuillTrail");
            r.quills = Math.max(0, Math.min(FletchingRecipes.QUILLS_PER_FEATHER, t.getInt("Quills")));
            try {
                r.coat = FletchingRecipes.Coat.valueOf(t.getString("Coat"));
            } catch (IllegalArgumentException ex) {
                r.coat = FletchingRecipes.Coat.NONE;
            }
            r.charges = Math.max(0, Math.min(FletchingRecipes.VIAL_SIZE, t.getInt("Charges")));
            if (t.contains("Potion")) {
                r.potion = PotionContents.CODEC.parse(ops, t.get("Potion")).result().orElse(PotionContents.EMPTY);
            }
            if (r.coat == FletchingRecipes.Coat.NONE) {
                r.charges = 0;
            }
            store.tables.put(t.getLong("Pos"), r);
        }
        return store;
    }
}
