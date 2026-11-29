package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import it.unimi.dsi.fastutil.ints.Int2ObjectMap;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import it.unimi.dsi.fastutil.objects.Object2IntOpenHashMap;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.FallingBlock;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.ChestType;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

/**
 * The whale's deck (docs/OCEAN_UPDATE.md section 8): a block grid 9 wide, 6 high and 21 long over the flat plate on
 * its back ({@code deck_plate}, top at the {@code deck} locator's height), axis-aligned with the whale. Cells are in
 * whale-local block units: cell (x, y, z) spans local x {@link #x0}+x.., y {@link #y0}+y.., z {@link #z0}+z..; y -1
 * is the plate itself. Blocks here are not in the level: they are drawn from a cached mesh (client.whale.DeckMesh),
 * collide through {@link #collect} (mixin.whale.DeckCollisionMixin), are picked by {@link #raycast} and saved with the
 * whale. Chests and barrels keep their items here ({@link Storage}), cannons their aim and powder ({@link Cannon}).
 * <p>
 * Everything that changes the grid bumps {@link #version}; the whale then re-sends {@link #syncTag} (states and cannon
 * aims only, never items) to the players tracking it.
 */
public final class WhaleDeck {
    public static final int W = 9, H = 6, L = 21, N = W * H * L;
    /** The plate's thickness under the cells (collision only). */
    public static final double PLATE = 0.5;
    /**
     * The deck's corner in whale-local blocks, from its species' {@code deck} locator (the deck's centre, on its plane:
     * an invisible flat surface just above the back). Set by the whale ({@link #setOrigin}).
     */
    public double x0, y0, z0;

    private final BlockState[] cells = new BlockState[N];

    public WhaleDeck(Vec3 centre) {
        setOrigin(centre);
    }

    /** Puts the deck's centre (on its plane) at `centre` (whale-local blocks). */
    public void setOrigin(Vec3 centre) {
        x0 = centre.x - W / 2.0;
        y0 = centre.y;
        z0 = centre.z - L / 2.0;
    }
    private final Int2ObjectMap<Object> data = new Int2ObjectOpenHashMap<>();
    @SuppressWarnings("unchecked")
    private final List<AABB>[] shapes = new List[N];
    private int built, barnacles;
    /** Bumped on every change (the client rebuilds its mesh, the whale re-syncs). */
    public int version;

    // ------------------------------------------------------------------------------------------ cells

    public static int idx(int x, int y, int z) {
        return (y * L + z) * W + x;
    }

    public static boolean inside(int x, int y, int z) {
        return x >= 0 && x < W && y >= 0 && y < H && z >= 0 && z < L;
    }

    public static int ix(int i) {
        return i % W;
    }

    public static int iy(int i) {
        return i / (W * L);
    }

    public static int iz(int i) {
        return (i / W) % L;
    }

    @Nullable
    public BlockState get(int x, int y, int z) {
        return inside(x, y, z) ? cells[idx(x, y, z)] : null;
    }

    @Nullable
    public BlockState get(int i) {
        return cells[i];
    }

    @Nullable
    public Object data(int i) {
        return data.get(i);
    }

    public Int2ObjectMap<Object> allData() {
        return data;
    }

    /** Sets a cell (null or air clears it); returns the old state. Storage and cannon data are made or dropped to match. */
    @Nullable
    public BlockState set(int x, int y, int z, @Nullable BlockState s) {
        int i = idx(x, y, z);
        if (s != null && s.isAir()) {
            s = null;
        }
        BlockState old = cells[i];
        if (old == s) {
            return old;
        }
        if (old != null) {
            if (old.is(OceanBlocks.BARNACLES)) {
                barnacles--;
            } else {
                built--;
            }
        }
        if (s != null) {
            if (s.is(OceanBlocks.BARNACLES)) {
                barnacles++;
            } else {
                built++;
            }
        }
        cells[i] = s;
        shapes[i] = null;
        boolean keep = s != null && old != null && kind(s) == kind(old) && kind(s) != 0;
        if (!keep) {
            data.remove(i);
            if (s != null && kind(s) == 1) {
                data.put(i, new Storage());
            } else if (s != null && kind(s) == 2) {
                data.put(i, new Cannon());
            }
        }
        version++;
        return old;
    }

    /** 0 plain, 1 storage (chest, barrel), 2 cannon. */
    public static int kind(BlockState s) {
        Block b = s.getBlock();
        if (b instanceof ChestBlock || b instanceof BarrelBlock) {
            return 1;
        }
        return b == OceanBlocks.CANNON ? 2 : 0;
    }

    /** Blocks that aren't barnacles (a deck with any keeps the whale level at the surface, turning in 90-degree steps). */
    public int built() {
        return built;
    }

    public int barnacles() {
        return barnacles;
    }

    public boolean isEmpty() {
        return built == 0 && barnacles == 0;
    }

    public void clear() {
        for (int i = 0; i < N; i++) {
            cells[i] = null;
            shapes[i] = null;
        }
        data.clear();
        built = barnacles = 0;
        version++;
    }

    /** Can this block go on a deck? Plain blocks, slabs, stairs, fences, glass, lanterns..., chests, barrels, cannons. */
    public static boolean placeable(BlockState s) {
        Block b = s.getBlock();
        if (s.isAir() || b instanceof LiquidBlock || b instanceof FallingBlock || b instanceof DoorBlock || b instanceof BedBlock
                || b instanceof DoublePlantBlock || s.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)) {
            return false;
        }
        if (b instanceof BaseEntityBlock || s.hasBlockEntity()) {
            return kind(s) != 0;
        }
        if (s.getRenderShape() == RenderShape.INVISIBLE || s.getDestroySpeed(BlockGetterView.EMPTY, BlockPos.ZERO) < 0) {
            return false;
        }
        return !s.getCollisionShape(BlockGetterView.EMPTY, BlockPos.ZERO).isEmpty() || s.canOcclude();
    }

    /** A deck block's state as it is kept: dry, single chests. */
    public static BlockState normalise(BlockState s) {
        if (s.hasProperty(BlockStateProperties.WATERLOGGED)) {
            s = s.setValue(BlockStateProperties.WATERLOGGED, false);
        }
        if (s.hasProperty(BlockStateProperties.CHEST_TYPE)) {
            s = s.setValue(BlockStateProperties.CHEST_TYPE, ChestType.SINGLE);
        }
        return s;
    }

    // ------------------------------------------------------------------------------------------ collisions

    /** A cell's collision boxes in deck-cell units (0..1 inside the cell), cached. */
    private List<AABB> cellShapes(int i) {
        List<AABB> l = shapes[i];
        if (l == null) {
            BlockState s = cells[i];
            if (s == null) {
                l = List.of();
            } else {
                VoxelShape v = s.getCollisionShape(view(), new BlockPos(ix(i), iy(i), iz(i)), CollisionContext.empty());
                l = v.isEmpty() ? List.of() : v.toAabbs();
            }
            shapes[i] = l;
        }
        return l;
    }

    /** Local (whale-local blocks) bounds of the whole grid, plate included. */
    public AABB localBounds() {
        return new AABB(x0, y0 - PLATE, z0, x0 + W, y0 + H, z0 + L);
    }

    /**
     * Adds the collision shapes of the plate and the cells that meet `query` (a world box) to `out`. When the frame is
     * {@link WhaleFrame#aligned} the shapes are exact; while the whale turns freely each cell (and each plate tile)
     * stands in as a level unit box at its turned centre.
     */
    public void collect(WhaleFrame f, AABB query, List<VoxelShape> out, boolean plate) {
        AABB lq = f.toLocal(query);
        boolean exact = f.aligned();
        int m = exact ? 0 : 1;
        int xa = Math.max(0, (int) Math.floor(lq.minX - x0 - m)), xb = Math.min(W - 1, (int) Math.floor(lq.maxX - x0 + m));
        int za = Math.max(0, (int) Math.floor(lq.minZ - z0 - m)), zb = Math.min(L - 1, (int) Math.floor(lq.maxZ - z0 + m));
        int ya = Math.max(0, (int) Math.floor(lq.minY - y0 - 1)), yb = Math.min(H - 1, (int) Math.floor(lq.maxY - y0 + 1));
        if (xa > xb || za > zb) {
            return;
        }
        if (plate && lq.minY < y0 + 0.5 && lq.maxY > y0 - PLATE - 1) {
            if (exact) {
                AABB w = f.toWorld(new AABB(x0, y0 - PLATE, z0, x0 + W, y0, z0 + L));
                if (w.intersects(query)) {
                    out.add(Shapes.create(w));
                }
            } else {
                for (int x = xa; x <= xb; x++) {
                    for (int z = za; z <= zb; z++) {
                        AABB w = f.centred(x0 + x + 0.5, y0 - PLATE / 2, z0 + z + 0.5, 0.5, PLATE / 2, 0.5);
                        if (w.intersects(query)) {
                            out.add(Shapes.create(w));
                        }
                    }
                }
            }
        }
        if (isEmpty()) {
            return;
        }
        for (int y = ya; y <= yb; y++) {
            for (int z = za; z <= zb; z++) {
                for (int x = xa; x <= xb; x++) {
                    int i = idx(x, y, z);
                    if (cells[i] == null) {
                        continue;
                    }
                    for (AABB b : cellShapes(i)) {
                        AABB w;
                        if (exact) {
                            w = f.toWorld(b.move(x0 + x, y0 + y, z0 + z));
                        } else {
                            double hy = (b.maxY - b.minY) / 2;
                            w = f.centred(x0 + x + 0.5, y0 + y + (b.minY + b.maxY) / 2, z0 + z + 0.5, 0.5, hy, 0.5);
                        }
                        if (w.intersects(query)) {
                            out.add(Shapes.create(w));
                        }
                    }
                }
            }
        }
    }

    // ------------------------------------------------------------------------------------------ picking

    /** A ray hit on the deck: the cell (y -1 is the plate), the face hit (deck-local), the local point, the distance. */
    public record Hit(int x, int y, int z, Direction face, Vec3 local, double distance) {
        public boolean plate() {
            return y < 0;
        }
    }

    /** The first cell (or the plate) the world ray `from`-`to` meets, or null. */
    @Nullable
    public Hit raycast(WhaleFrame f, Vec3 from, Vec3 to) {
        // into deck-cell units: (0,0,0) is the corner of cell (0,0,0)
        Vec3 off = new Vec3(x0, y0, z0);
        Vec3 a = f.toLocal(from).subtract(off), b = f.toLocal(to).subtract(off);
        AABB grid = new AABB(0, -PLATE, 0, W, H, L);
        if (grid.clip(a, b).isEmpty() && !grid.contains(a)) {
            return null;
        }
        BlockGetter view = view();
        Hit hit = BlockGetter.traverseBlocks(a, b, this, (deck, pos) -> {
            if (pos.getY() < -1 || pos.getY() >= H || pos.getX() < 0 || pos.getX() >= W || pos.getZ() < 0 || pos.getZ() >= L) {
                return null;
            }
            VoxelShape shape;
            if (pos.getY() == -1) {
                shape = Shapes.box(0, 1 - PLATE, 0, 1, 1, 1);
            } else {
                BlockState s = cells[idx(pos.getX(), pos.getY(), pos.getZ())];
                if (s == null) {
                    return null;
                }
                shape = s.getShape(view, pos, CollisionContext.empty());
                if (shape.isEmpty()) {
                    shape = Shapes.block();
                }
            }
            BlockHitResult r = shape.clip(a, b, pos);
            if (r == null) {
                return null;
            }
            Vec3 at = r.getLocation();
            double dist = f.toWorld(at.add(off)).distanceTo(from);
            return new Hit(pos.getX(), pos.getY(), pos.getZ(), r.getDirection(), at.add(off), dist);
        }, deck -> null);
        return hit;
    }

    /** World centre of a cell. */
    public Vec3 cellCentre(WhaleFrame f, int x, int y, int z) {
        return f.toWorld(x0 + x + 0.5, y0 + y + 0.5, z0 + z + 0.5);
    }

    // ------------------------------------------------------------------------------------------ saving and syncing

    public CompoundTag save(HolderLookup.Provider regs) {
        CompoundTag t = writeStates();
        ListTag extra = new ListTag();
        for (Int2ObjectMap.Entry<Object> e : data.int2ObjectEntrySet()) {
            CompoundTag c = new CompoundTag();
            c.putInt("i", e.getIntKey());
            if (e.getValue() instanceof Storage st) {
                ContainerHelper.saveAllItems(c, st.items(), regs);
            } else if (e.getValue() instanceof Cannon cn) {
                cn.save(c);
            }
            extra.add(c);
        }
        t.put("D", extra);
        return t;
    }

    public void load(CompoundTag t, HolderLookup.Provider regs) {
        readStates(t);
        ListTag extra = t.getList("D", Tag.TAG_COMPOUND);
        for (int k = 0; k < extra.size(); k++) {
            CompoundTag c = extra.getCompound(k);
            Object d = data.get(c.getInt("i"));
            if (d instanceof Storage st) {
                ContainerHelper.loadAllItems(c, st.items(), regs);
            } else if (d instanceof Cannon cn) {
                cn.load(c);
            }
        }
    }

    /** What the client needs: the states and the cannons' aim. */
    public CompoundTag syncTag() {
        CompoundTag t = writeStates();
        t.putInt("V", version);
        ListTag guns = new ListTag();
        for (Int2ObjectMap.Entry<Object> e : data.int2ObjectEntrySet()) {
            if (e.getValue() instanceof Cannon cn) {
                CompoundTag c = new CompoundTag();
                c.putInt("i", e.getIntKey());
                cn.save(c);
                guns.add(c);
            }
        }
        t.put("G", guns);
        return t;
    }

    public void readSync(CompoundTag t) {
        readStates(t);
        ListTag guns = t.getList("G", Tag.TAG_COMPOUND);
        for (int k = 0; k < guns.size(); k++) {
            CompoundTag c = guns.getCompound(k);
            if (data.get(c.getInt("i")) instanceof Cannon cn) {
                cn.load(c);
            }
        }
        version++;
    }

    private CompoundTag writeStates() {
        CompoundTag t = new CompoundTag();
        ListTag palette = new ListTag();
        Object2IntOpenHashMap<BlockState> ids = new Object2IntOpenHashMap<>();
        int n = built + barnacles;
        int[] packed = new int[n * 2];
        int k = 0;
        for (int i = 0; i < N && k < packed.length; i++) {
            BlockState s = cells[i];
            if (s == null) {
                continue;
            }
            int id = ids.computeIfAbsent(s, st -> {
                palette.add(NbtUtils.writeBlockState((BlockState) st));
                return palette.size() - 1;
            });
            packed[k++] = i;
            packed[k++] = id;
        }
        t.put("P", palette);
        t.putIntArray("C", packed);
        return t;
    }

    private void readStates(CompoundTag t) {
        clear();
        ListTag palette = t.getList("P", Tag.TAG_COMPOUND);
        BlockState[] states = new BlockState[palette.size()];
        for (int k = 0; k < states.length; k++) {
            states[k] = NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), palette.getCompound(k));
        }
        int[] packed = t.getIntArray("C");
        for (int k = 0; k + 1 < packed.length; k += 2) {
            int i = packed[k], id = packed[k + 1];
            if (i >= 0 && i < N && id >= 0 && id < states.length) {
                set(ix(i), iy(i), iz(i), states[id]);
            }
        }
    }

    // ------------------------------------------------------------------------------------------ cell data

    /** A deck chest's or barrel's 27 slots. */
    public static final class Storage extends SimpleContainer {
        Storage() {
            super(27);
        }

        public NonNullList<ItemStack> items() {
            return getItems();
        }
    }

    /** A deck cannon: its aim (yaw relative to the whale, pitch up), its powder, when it last fired (game time). */
    public static final class Cannon {
        public float yaw, pitch = 15f;
        public int ammo;
        public long fired = -1000;

        void save(CompoundTag c) {
            c.putFloat("yaw", yaw);
            c.putFloat("pitch", pitch);
            c.putInt("ammo", ammo);
            c.putLong("fired", fired);
        }

        void load(CompoundTag c) {
            yaw = c.getFloat("yaw");
            pitch = c.getFloat("pitch");
            ammo = c.getInt("ammo");
            fired = c.getLong("fired");
        }
    }

    // ------------------------------------------------------------------------------------------ a BlockGetter view

    /** The grid as a BlockGetter (cell coordinates; outside is air, under the grid is the whale's solid back). */
    public BlockGetter view() {
        return new BlockGetterView(this);
    }

    public static final class BlockGetterView implements BlockGetter {
        static final BlockGetterView EMPTY = new BlockGetterView(null);
        private final WhaleDeck deck;

        BlockGetterView(@Nullable WhaleDeck deck) {
            this.deck = deck;
        }

        @Nullable
        @Override
        public BlockEntity getBlockEntity(BlockPos pos) {
            return null;
        }

        @Override
        public BlockState getBlockState(BlockPos pos) {
            if (pos.getY() < 0 && pos.getY() >= -1 && pos.getX() >= 0 && pos.getX() < W && pos.getZ() >= 0 && pos.getZ() < L) {
                return Blocks.STONE.defaultBlockState();   // the plate: deck blocks' bottoms never show
            }
            BlockState s = deck == null ? null : deck.get(pos.getX(), pos.getY(), pos.getZ());
            return s == null ? Blocks.AIR.defaultBlockState() : s;
        }

        @Override
        public FluidState getFluidState(BlockPos pos) {
            return Fluids.EMPTY.defaultFluidState();
        }

        @Override
        public int getHeight() {
            return H + 2;
        }

        @Override
        public int getMinBuildHeight() {
            return -1;
        }
    }

    /** Every non-empty cell index (for drawing, dropping). */
    public List<Integer> filled() {
        List<Integer> l = new ArrayList<>(built + barnacles);
        for (int i = 0; i < N; i++) {
            if (cells[i] != null) {
                l.add(i);
            }
        }
        return l;
    }
}
