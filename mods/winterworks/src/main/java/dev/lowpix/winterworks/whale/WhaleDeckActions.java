package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanItems;
import dev.lowpix.winterworks.registry.OceanSounds;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.Mth;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.CraftingMenu;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CraftingTableBlock;
import net.minecraft.world.level.block.CrossCollisionBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.level.block.state.properties.WallSide;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * What players do to a whale's deck (the client picks the cell and sends WhalePayloads; this checks and does it on the
 * server): place blocks (oriented as the player faces, kept in the deck's own frame so they turn with the whale), mine
 * them (the client times the mining; drops come from the block's loot table and the tool), open deck chests, barrels
 * and crafting tables, swing trapdoors and gates, and work deck cannons (aim, load, fire). Nothing here scans: every
 * action touches one cell.
 */
public final class WhaleDeckActions {
    private WhaleDeckActions() {}

    /** The deck's 90-degree step from world to deck-local (for block orientations). */
    static Rotation worldToLocal(Whale w) {
        int step = Math.floorMod(Math.round(w.getYRot() / 90f), 4);
        return switch (step) {
            case 1 -> Rotation.COUNTERCLOCKWISE_90;
            case 2 -> Rotation.CLOCKWISE_180;
            case 3 -> Rotation.CLOCKWISE_90;
            default -> Rotation.NONE;
        };
    }

    static Rotation localToWorld(Whale w) {
        return switch (worldToLocal(w)) {
            case COUNTERCLOCKWISE_90 -> Rotation.CLOCKWISE_90;
            case CLOCKWISE_90 -> Rotation.COUNTERCLOCKWISE_90;
            default -> worldToLocal(w);
        };
    }

    static boolean reachable(Player p, Whale w, int x, int y, int z) {
        Vec3 c = WhaleDeck.cellCentre(w.frame(), x, y, z);
        double r = p.blockInteractionRange() + 2;
        return p.getEyePosition().distanceToSqr(c) < r * r && w.isAlive() && !w.isCalf();
    }

    // ------------------------------------------------------------------------------------------ using

    /** A right-click on cell (x, y, z) (y -1 is the plate) at local point `hit`, on its face `face` (deck-local). */
    public static void use(ServerPlayer p, Whale w, int x, int y, int z, Direction face, Vec3 hit, InteractionHand hand) {
        if (!reachable(p, w, x, Math.max(0, y), z) || p.isSpectator()) {
            return;
        }
        ServerLevel sl = p.serverLevel();
        ItemStack held = p.getItemInHand(hand);
        BlockState s = y >= 0 ? w.deck.get(x, y, z) : null;
        boolean sneak = p.isSecondaryUseActive();
        if (held.is(OceanItems.NAUTILUS_HORN) && !sneak) {
            w.interact(p, hand);   // binding the horn: the deck is the whale's back
            return;
        }
        if (s != null && (!sneak || held.isEmpty() || WhaleDeck.kind(s) == 2)) {
            if (interact(p, w, x, y, z, s, hand, held, sneak)) {
                return;
            }
        }
        if (held.getItem() instanceof BlockItem bi) {
            int tx = x + face.getStepX(), ty = y + face.getStepY(), tz = z + face.getStepZ();
            if (s != null && s.getBlock() instanceof SlabBlock && s.getBlock() == bi.getBlock() && s.getValue(SlabBlock.TYPE) != SlabType.DOUBLE
                    && (face == Direction.UP && s.getValue(SlabBlock.TYPE) == SlabType.BOTTOM || face == Direction.DOWN && s.getValue(SlabBlock.TYPE) == SlabType.TOP)) {
                tx = x;
                ty = y;
                tz = z;   // a slab on a slab: a double slab
            }
            if (!WhaleDeck.inside(tx, ty, tz)) {
                return;
            }
            BlockState there = w.deck.get(tx, ty, tz);
            BlockState want;
            if (there != null && there.getBlock() instanceof SlabBlock && there.getBlock() == bi.getBlock()) {
                want = there.setValue(SlabBlock.TYPE, SlabType.DOUBLE);
            } else if (there != null && !there.is(OceanBlocks.BARNACLES)) {
                return;
            } else if (there != null) {
                return;   // barnacles have to be mined off first
            } else {
                if (!w.decked()) {
                    squareUp(w);
                }
                want = placementState(p, w, bi.getBlock(), face, hit.y - Math.floor(hit.y));
            }
            if (want == null || !WhaleDeck.placeable(want) || blocked(w, tx, ty, tz, want)) {
                return;
            }
            w.deck.set(tx, ty, tz, WhaleDeck.normalise(want));
            connectAround(w, tx, ty, tz);
            w.markDeckDirty();
            Vec3 c = WhaleDeck.cellCentre(w.frame(), tx, ty, tz);
            var sound = want.getSoundType();
            sl.playSound(null, c.x, c.y, c.z, sound.getPlaceSound(), SoundSource.BLOCKS, (sound.getVolume() + 1) / 2, sound.getPitch() * 0.8f);
            p.swing(hand, true);
            p.awardStat(Stats.ITEM_USED.get(bi));
            if (!p.getAbilities().instabuild) {
                held.shrink(1);
            }
        }
    }

    /** Squares a freely-turning whale up to the nearest 90 degrees (its first deck block). */
    static void squareUp(Whale w) {
        float snapped = Math.round(w.getYRot() / 90f) * 90f;
        w.turnBy(Mth.wrapDegrees(snapped - w.getYRot()));
        w.setXRot(0f);
        w.xRotO = 0f;
    }

    /** Anyone standing where the new block would be? */
    private static boolean blocked(Whale w, int x, int y, int z, BlockState s) {
        if (s.getCollisionShape(w.deck.view(), new BlockPos(x, y, z)).isEmpty()) {
            return false;
        }
        AABB cell = w.frame().toWorld(new AABB(WhaleDeck.X0 + x, WhaleDeck.Y0 + y, WhaleDeck.Z0 + z,
                WhaleDeck.X0 + x + 1, WhaleDeck.Y0 + y + 1, WhaleDeck.Z0 + z + 1)).deflate(0.02);
        return !w.level().getEntities(w, cell, e -> e.isAlive() && !e.isSpectator() && !(e instanceof ItemEntity) && !(e instanceof WhalePart)
                && !(e instanceof Whale)).isEmpty();
    }

    /**
     * The state `block` is placed in on the deck, worked out as vanilla would for the common block shapes (facing the
     * player, slabs and stairs by where you clicked, logs along the face, lanterns hanging under things), then turned
     * from the world into the deck's frame.
     */
    @Nullable
    static BlockState placementState(Player p, Whale w, Block block, Direction localFace, double hitY) {
        Rotation toWorld = localToWorld(w);
        Direction face = toWorld.rotate(localFace);
        Direction look = p.getDirection();
        boolean top = face == Direction.DOWN || face != Direction.UP && hitY > 0.5;
        BlockState s = block.defaultBlockState();
        if (block instanceof StairBlock) {
            s = s.setValue(StairBlock.FACING, look).setValue(StairBlock.HALF, top ? Half.TOP : Half.BOTTOM);
        } else if (block instanceof SlabBlock) {
            s = s.setValue(SlabBlock.TYPE, top ? SlabType.TOP : SlabType.BOTTOM);
        } else if (block instanceof TrapDoorBlock) {
            s = s.setValue(TrapDoorBlock.FACING, face.getAxis().isHorizontal() ? face : look.getOpposite())
                    .setValue(TrapDoorBlock.HALF, top ? Half.TOP : Half.BOTTOM);
        } else if (block instanceof RotatedPillarBlock && s.hasProperty(RotatedPillarBlock.AXIS)) {
            s = s.setValue(RotatedPillarBlock.AXIS, face.getAxis());
        } else if (block instanceof LanternBlock) {
            s = s.setValue(LanternBlock.HANGING, face == Direction.DOWN);
        } else if (block instanceof FenceGateBlock) {
            s = s.setValue(FenceGateBlock.FACING, look);
        } else if (s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
            s = s.setValue(BlockStateProperties.HORIZONTAL_FACING, look.getOpposite());
        } else if (s.hasProperty(BlockStateProperties.FACING)) {
            s = s.setValue(BlockStateProperties.FACING, face);
        }
        return s.rotate(worldToLocal(w));
    }

    /** Fences, panes, bars and walls join their deck neighbours (the cell and the four round it). */
    static void connectAround(Whale w, int x, int y, int z) {
        connect(w, x, y, z);
        for (Direction d : Direction.Plane.HORIZONTAL) {
            connect(w, x + d.getStepX(), y, z + d.getStepZ());
        }
        if (WhaleDeck.inside(x, y - 1, z)) {
            connect(w, x, y - 1, z);
        }
    }

    private static void connect(Whale w, int x, int y, int z) {
        BlockState s = w.deck.get(x, y, z);
        if (s == null || !(s.getBlock() instanceof CrossCollisionBlock || s.getBlock() instanceof WallBlock)) {
            return;
        }
        BlockState n = s;
        for (Direction d : Direction.Plane.HORIZONTAL) {
            BlockState o = w.deck.get(x + d.getStepX(), y, z + d.getStepZ());
            boolean join = o != null && (o.getBlock() == s.getBlock() || o.getBlock() instanceof CrossCollisionBlock && s.getBlock() instanceof CrossCollisionBlock
                    && (o.getBlock() instanceof net.minecraft.world.level.block.FenceBlock) == (s.getBlock() instanceof net.minecraft.world.level.block.FenceBlock)
                    || o.getBlock() instanceof WallBlock && s.getBlock() instanceof WallBlock || o.isSolidRender(w.deck.view(), BlockPos.ZERO));
            if (s.getBlock() instanceof WallBlock) {
                var prop = switch (d) {
                    case NORTH -> WallBlock.NORTH_WALL;
                    case SOUTH -> WallBlock.SOUTH_WALL;
                    case EAST -> WallBlock.EAST_WALL;
                    default -> WallBlock.WEST_WALL;
                };
                n = n.setValue(prop, join ? WallSide.LOW : WallSide.NONE);
            } else {
                var prop = switch (d) {
                    case NORTH -> CrossCollisionBlock.NORTH;
                    case SOUTH -> CrossCollisionBlock.SOUTH;
                    case EAST -> CrossCollisionBlock.EAST;
                    default -> CrossCollisionBlock.WEST;
                };
                n = n.setValue(prop, join);
            }
        }
        if (s.getBlock() instanceof WallBlock) {
            boolean ns = n.getValue(WallBlock.NORTH_WALL) != WallSide.NONE && n.getValue(WallBlock.SOUTH_WALL) != WallSide.NONE
                    && n.getValue(WallBlock.EAST_WALL) == WallSide.NONE && n.getValue(WallBlock.WEST_WALL) == WallSide.NONE;
            boolean ew = n.getValue(WallBlock.EAST_WALL) != WallSide.NONE && n.getValue(WallBlock.WEST_WALL) != WallSide.NONE
                    && n.getValue(WallBlock.NORTH_WALL) == WallSide.NONE && n.getValue(WallBlock.SOUTH_WALL) == WallSide.NONE;
            n = n.setValue(WallBlock.UP, !(ns || ew) || w.deck.get(x, y + 1, z) != null);
        }
        if (n != s) {
            w.deck.set(x, y, z, n);
        }
    }

    /** Uses the block in a cell; true if it did something (else the click places against it). */
    private static boolean interact(ServerPlayer p, Whale w, int x, int y, int z, BlockState s, InteractionHand hand, ItemStack held, boolean sneak) {
        int i = WhaleDeck.idx(x, y, z);
        ServerLevel sl = p.serverLevel();
        Vec3 c = WhaleDeck.cellCentre(w.frame(), x, y, z);
        Object data = w.deck.data(i);
        if (data instanceof WhaleDeck.Storage st) {
            boolean barrel = s.getBlock() instanceof BarrelBlock;
            p.openMenu(new SimpleMenuProvider((id, inv, pl) -> ChestMenu.threeRows(id, inv, new View(st, w, i)),
                    Component.translatable(barrel ? "container.barrel" : "container.chest")));
            sl.playSound(null, c.x, c.y, c.z, barrel ? SoundEvents.BARREL_OPEN : SoundEvents.CHEST_OPEN, SoundSource.BLOCKS, 0.5f, 0.95f);
            return true;
        }
        if (data instanceof WhaleDeck.Cannon cn) {
            if (held.is(Items.GUNPOWDER)) {
                if (cn.ammo < CannonBlockEntity.MAX_AMMO) {
                    cn.ammo++;
                    if (!p.getAbilities().instabuild) {
                        held.shrink(1);
                    }
                    sl.playSound(null, c.x, c.y, c.z, OceanSounds.CANNON_LOAD, SoundSource.BLOCKS, 1f, 1f);
                    w.markDeckDirty();
                    w.deck.version++;
                }
                return true;
            }
            if (sneak) {
                fireDeckCannon(sl, w, i, p);
                return true;
            }
            if (held.isEmpty()) {
                cn.yaw = Mth.wrapDegrees(p.getYRot() - w.getYRot());
                cn.pitch = Mth.clamp(-p.getXRot(), CannonBlockEntity.MIN_PITCH, CannonBlockEntity.MAX_PITCH);
                sl.playSound(null, c.x, c.y, c.z, OceanSounds.CANNON_AIM, SoundSource.BLOCKS, 0.8f, 1f);
                w.deck.version++;
                w.markDeckDirty();
                return true;
            }
            return false;
        }
        if (s.getBlock() instanceof CraftingTableBlock) {
            p.openMenu(new SimpleMenuProvider((id, inv, pl) -> new DeckCrafting(id, inv), Component.translatable("container.crafting")));
            return true;
        }
        if (s.hasProperty(BlockStateProperties.OPEN) && (s.is(net.minecraft.tags.BlockTags.WOODEN_TRAPDOORS) || s.getBlock() instanceof FenceGateBlock)) {
            boolean open = !s.getValue(BlockStateProperties.OPEN);
            w.deck.set(x, y, z, s.setValue(BlockStateProperties.OPEN, open));
            w.markDeckDirty();
            sl.playSound(null, c.x, c.y, c.z, open ? SoundEvents.WOODEN_TRAPDOOR_OPEN : SoundEvents.WOODEN_TRAPDOOR_CLOSE, SoundSource.BLOCKS, 1f, 1f);
            return true;
        }
        return false;
    }

    /** Fires a deck cannon (if loaded) along its aim, from the moving whale. */
    public static boolean fireDeckCannon(ServerLevel sl, Whale w, int i, @Nullable Entity shooter) {
        if (!(w.deck.data(i) instanceof WhaleDeck.Cannon cn) || cn.ammo <= 0) {
            if (w.deck.data(i) instanceof WhaleDeck.Cannon) {
                Vec3 c = WhaleDeck.cellCentre(w.frame(), WhaleDeck.ix(i), WhaleDeck.iy(i), WhaleDeck.iz(i));
                sl.playSound(null, c.x, c.y, c.z, SoundEvents.DISPENSER_FAIL, SoundSource.BLOCKS, 1f, 1.2f);
            }
            return false;
        }
        cn.ammo--;
        cn.fired = sl.getGameTime();
        WhaleFrame f = w.frame();
        Vec3 base = f.toWorld(WhaleDeck.X0 + WhaleDeck.ix(i) + 0.5, WhaleDeck.Y0 + WhaleDeck.iy(i), WhaleDeck.Z0 + WhaleDeck.iz(i) + 0.5);
        Cannonball.fire(sl, base, w.getYRot() + cn.yaw, cn.pitch, shooter, w, w.getDeltaMovement());
        w.deck.version++;
        w.markDeckDirty();
        return true;
    }

    // ------------------------------------------------------------------------------------------ mining

    /** The client finished mining cell (x, y, z). */
    public static void breakCell(ServerPlayer p, Whale w, int x, int y, int z) {
        if (!WhaleDeck.inside(x, y, z) || !reachable(p, w, x, y, z) || p.isSpectator() || !p.mayBuild()) {
            return;
        }
        BlockState s = w.deck.get(x, y, z);
        if (s == null || s.getDestroySpeed(w.deck.view(), BlockPos.ZERO) < 0) {
            return;
        }
        ServerLevel sl = p.serverLevel();
        ItemStack tool = p.getMainHandItem();
        int i = WhaleDeck.idx(x, y, z);
        Vec3 c = WhaleDeck.cellCentre(w.frame(), x, y, z);
        boolean drops = !p.getAbilities().instabuild && (!s.requiresCorrectToolForDrops() || tool.isCorrectToolForDrops(s));
        dropCell(sl, w, i, drops ? p : null, drops ? tool : ItemStack.EMPTY);
        if (!p.getAbilities().instabuild) {
            tool.mineBlock(sl, s, BlockPos.containing(c), p);
            p.causeFoodExhaustion(0.005f);
        }
        p.awardStat(Stats.BLOCK_MINED.get(s.getBlock()));
        w.onDeckBroken(s);
        if (s.is(OceanBlocks.BARNACLES)) {
            sl.playSound(null, c.x, c.y, c.z, OceanSounds.BARNACLES_BREAK, SoundSource.BLOCKS, 1f, 1f);
        }
    }

    /**
     * Takes a cell off the deck and drops what it was (by its loot table, with `by`'s tool; with no `by`, the block
     * itself, as when a shake knocks it loose or the whale dies), and a chest's or barrel's items.
     */
    public static void dropCell(ServerLevel sl, Whale w, int i, @Nullable Player by, ItemStack tool) {
        BlockState s = w.deck.get(i);
        if (s == null) {
            return;
        }
        Object data = w.deck.data(i);
        int x = WhaleDeck.ix(i), y = WhaleDeck.iy(i), z = WhaleDeck.iz(i);
        Vec3 c = WhaleDeck.cellCentre(w.frame(), x, y, z);
        w.deck.set(x, y, z, null);
        connectAround(w, x, y, z);
        w.markDeckDirty();
        sl.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, s), c.x, c.y, c.z, 24, 0.3, 0.3, 0.3, 0.1);
        var sound = s.getSoundType();
        sl.playSound(null, c.x, c.y, c.z, sound.getBreakSound(), SoundSource.BLOCKS, (sound.getVolume() + 1) / 2, sound.getPitch() * 0.8f);
        List<ItemStack> out;
        if (by != null) {
            out = Block.getDrops(s, sl, BlockPos.containing(c), null, by, tool);
        } else if (by == null && tool == ItemStack.EMPTY && s.getBlock().asItem() != Items.AIR && !s.is(OceanBlocks.BARNACLES)) {
            out = List.of(new ItemStack(s.getBlock().asItem(), s.getBlock() instanceof SlabBlock && s.getValue(SlabBlock.TYPE) == SlabType.DOUBLE ? 2 : 1));
        } else {
            out = List.of();
        }
        for (ItemStack st : out) {
            spawn(sl, c, st);
        }
        if (data instanceof WhaleDeck.Storage st) {
            for (ItemStack it : st.items()) {
                if (!it.isEmpty()) {
                    spawn(sl, c, it.copy());
                }
            }
            st.clearContent();
        }
        if (data instanceof WhaleDeck.Cannon cn && cn.ammo > 0 && by == null) {
            spawn(sl, c, new ItemStack(Items.GUNPOWDER, cn.ammo));
        }
    }

    private static void spawn(ServerLevel sl, Vec3 c, ItemStack st) {
        ItemEntity it = new ItemEntity(sl, c.x, c.y, c.z, st);
        it.setDefaultPickUpDelay();
        it.setDeltaMovement((sl.random.nextDouble() - 0.5) * 0.15, 0.2, (sl.random.nextDouble() - 0.5) * 0.15);
        sl.addFreshEntity(it);
    }

    /** Test/API helper: puts a block straight onto the deck (no player). */
    public static boolean place(Whale w, int x, int y, int z, BlockState s) {
        if (!WhaleDeck.inside(x, y, z) || w.deck.get(x, y, z) != null || !WhaleDeck.placeable(s)) {
            return false;
        }
        if (!w.decked() && !s.is(OceanBlocks.BARNACLES)) {
            squareUp(w);
        }
        w.deck.set(x, y, z, WhaleDeck.normalise(s));
        connectAround(w, x, y, z);
        w.markDeckDirty();
        return true;
    }

    // ------------------------------------------------------------------------------------------ menus

    /** A deck chest's slots as a Container that stays valid while its whale, its cell and the player are there. */
    static final class View implements Container {
        private final WhaleDeck.Storage st;
        private final Whale w;
        private final int i;

        View(WhaleDeck.Storage st, Whale w, int i) {
            this.st = st;
            this.w = w;
            this.i = i;
        }

        @Override
        public int getContainerSize() {
            return st.getContainerSize();
        }

        @Override
        public boolean isEmpty() {
            return st.isEmpty();
        }

        @Override
        public ItemStack getItem(int slot) {
            return st.getItem(slot);
        }

        @Override
        public ItemStack removeItem(int slot, int n) {
            return st.removeItem(slot, n);
        }

        @Override
        public ItemStack removeItemNoUpdate(int slot) {
            return st.removeItemNoUpdate(slot);
        }

        @Override
        public void setItem(int slot, ItemStack s) {
            st.setItem(slot, s);
        }

        @Override
        public void setChanged() {
            st.setChanged();
        }

        @Override
        public boolean stillValid(Player p) {
            return w.isAlive() && !w.isRemoved() && w.deck.data(i) == st
                    && p.distanceToSqr(WhaleDeck.cellCentre(w.frame(), WhaleDeck.ix(i), WhaleDeck.iy(i), WhaleDeck.iz(i))) < 64;
        }

        @Override
        public void clearContent() {
            st.clearContent();
        }
    }

    /** A crafting table on a deck: no block to stand by, so the grid's items go back to the player when it closes. */
    static final class DeckCrafting extends CraftingMenu {
        DeckCrafting(int id, net.minecraft.world.entity.player.Inventory inv) {
            super(id, inv, ContainerLevelAccess.NULL);
        }

        @Override
        public void removed(Player p) {
            super.removed(p);
            clearContainer(p, ((net.minecraft.world.inventory.CraftingMenu) this).getSlot(1).container);
        }

        @Override
        public boolean stillValid(Player p) {
            return true;
        }
    }
}
