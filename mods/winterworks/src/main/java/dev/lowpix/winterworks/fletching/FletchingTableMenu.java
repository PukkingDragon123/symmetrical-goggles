package dev.lowpix.winterworks.fletching;

import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;

/**
 * The Fletching Table's menu (docs/feathers/FLETCHING.md "The table"): a feather slot, an arrowhead slot (which also
 * takes finished arrows to tip), a potion slot (potions or glowstone), the output and the player inventory. Every slot
 * takes stacks; potions stack to 16 here.
 *
 * <p>Everything happens on the server. Button 0 starts and stops fletching; 1 empties the vial; 2 empties the quill
 * holder. While running, each arrow is made in its own little job: its materials leave the slots when it starts, it
 * takes 10 ticks at first and speeds up to 4 as the fletcher finds a rhythm, and it drops into the output when done.
 * The screen is told what is happening through data slots and two hidden slots (the arrow on the rack and the next
 * arrow's preview), and animates it. Closing the screen finishes the arrow on the rack into your inventory and gives
 * back what is in the slots; the quills and the vial stay in the table ({@link TableStore}).
 */
public class FletchingTableMenu extends AbstractContainerMenu {
    public static final int FEATHER_SLOT = 0, HEAD_SLOT = 1, COAT_SLOT = 2, OUTPUT_SLOT = 3, INV_START = 4, INV_END = 40,
            PREVIEW_SLOT = 40, RACK_SLOT = 41;
    /** Where the slots' items sit in the screen (client.fletching.FletchingGui draws the frames round them). */
    public static final int FEATHER_X = 12, FEATHER_Y = 21, HEAD_X = 12, HEAD_Y = 46, COAT_X = 148, COAT_Y = 70, OUTPUT_X = 117,
            OUTPUT_Y = 66, INV_X = 8, INV_Y = 108, HOTBAR_Y = 166;
    public static final int BUTTON_RUN = 0, BUTTON_EMPTY_VIAL = 1, BUTTON_EMPTY_QUILLS = 2;
    /** Ticks per arrow: the first arrows are slow, then the fletcher finds a rhythm. */
    public static final int SLOW_TICKS = 16, FAST_TICKS = 6, SPEED_UP = 2;

    // synced data
    public static final int D_PROGRESS = 0, D_DURATION = 1, D_RUNNING = 2, D_CHARGES = 3, D_COAT = 4, D_VIAL_HI = 5, D_VIAL_LO = 6,
            D_QUILLS = 7, D_QUILL_TYPE = 8, D_QUILL_HI = 9, D_QUILL_LO = 10, D_MADE = 11, D_PROBLEM = 12, D_POURS = 13, D_RACK_MODE = 14,
            D_BLOCKED = 15, D_COUNT = 16;

    private final ContainerLevelAccess access;
    private final Player player;
    private final ContainerData data = new SimpleContainerData(D_COUNT);
    private final Container table = new SimpleContainer(4) {
        @Override
        public void setChanged() {
            super.setChanged();
            FletchingTableMenu.this.slotsChanged(this);
        }

        @Override
        public int getMaxStackSize(ItemStack stack) {
            return FletchingRecipes.isPotion(stack) ? FletchingRecipes.POTION_STACK : super.getMaxStackSize(stack);
        }
    };
    /** Hidden: the next arrow (for the screen's tooltip) and the arrow on the rack. */
    private final SimpleContainer shown = new SimpleContainer(2);
    /** The table's quills and vial (a private one on the client and for tests without a level). */
    private TableStore.Reservoir held = new TableStore.Reservoir();
    private TableStore store;
    private ItemStack rack = ItemStack.EMPTY;
    private boolean running;
    private int progress, duration, streak, made, pours;
    private long lastTick = Long.MIN_VALUE;

    public FletchingTableMenu(int id, Inventory inventory) {
        this(id, inventory, ContainerLevelAccess.NULL);
    }

    public FletchingTableMenu(int id, Inventory inventory, ContainerLevelAccess access) {
        super(FletchingRegistry.FLETCHING_TABLE, id);
        this.access = access;
        this.player = inventory.player;
        access.execute((level, pos) -> {
            if (level instanceof ServerLevel server) {
                store = TableStore.get(server);
                held = store.at(pos);
            }
        });
        addSlot(new Slot(table, FEATHER_SLOT, FEATHER_X, FEATHER_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return Fletching.of(stack) != null;
            }
        });
        addSlot(new Slot(table, HEAD_SLOT, HEAD_X, HEAD_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return Head.of(stack) != null || FletchingRecipes.isTippable(stack);
            }
        });
        addSlot(new Slot(table, COAT_SLOT, COAT_X, COAT_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return FletchingRecipes.isCoating(stack);
            }

            @Override
            public int getMaxStackSize(ItemStack stack) {
                return FletchingRecipes.isPotion(stack) ? FletchingRecipes.POTION_STACK : super.getMaxStackSize(stack);
            }
        });
        addSlot(new Slot(table, OUTPUT_SLOT, OUTPUT_X, OUTPUT_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }
        });
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) {
                addSlot(new Slot(inventory, col + row * 9 + 9, INV_X + col * 18, INV_Y + row * 18));
            }
        }
        for (int col = 0; col < 9; col++) {
            addSlot(new Slot(inventory, col, INV_X + col * 18, HOTBAR_Y));
        }
        for (int i = 0; i < 2; i++) {
            addSlot(new Slot(shown, i, -10000, -10000) {
                @Override
                public boolean mayPlace(ItemStack stack) {
                    return false;
                }

                @Override
                public boolean mayPickup(Player player) {
                    return false;
                }

                @Override
                public boolean isActive() {
                    return false;
                }
            });
        }
        addDataSlots(data);
        sync();
    }

    // ------------------------------------------------------------------------------------------------ server

    @Override
    public void slotsChanged(Container container) {
        super.slotsChanged(container);
        if (container == table) {
            sync();
        }
    }

    @Override
    public void broadcastChanges() {
        access.execute((level, pos) -> {
            if (level.getGameTime() != lastTick) {   // once a game tick, however often this is called
                lastTick = level.getGameTime();
                tick(level, pos);
            }
        });
        super.broadcastChanges();
    }

    /** One tick of work (public for tests, which drive a menu without a screen). */
    public void tick(Level level, BlockPos pos) {
        if (rack.isEmpty()) {
            if (running) {
                FletchingRecipes.Plan plan = plan();
                if (!plan.ok()) {
                    running = false;   // out of materials
                    streak = 0;
                } else if (fits(plan.result())) {
                    start(plan, level, pos);
                }
            }
        } else if (++progress >= duration) {
            progress = duration;
            if (fits(rack)) {
                ItemStack out = table.getItem(OUTPUT_SLOT);
                if (out.isEmpty()) {
                    table.setItem(OUTPUT_SLOT, rack.copy());
                } else {
                    out.grow(rack.getCount());
                    table.setChanged();
                }
                rack = ItemStack.EMPTY;
                progress = 0;
                made = (made + 1) & 0x7FFF;
                streak++;
                level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, 0.18f, 1.6f + level.random.nextFloat() * 0.3f);
                if (running) {   // straight on to the next one, so the rhythm doesn't stutter
                    FletchingRecipes.Plan plan = plan();
                    if (plan.ok() && fits(plan.result())) {
                        start(plan, level, pos);
                    } else if (!plan.ok()) {
                        running = false;
                        streak = 0;
                    }
                }
            }
        }
        sync();
    }

    private FletchingRecipes.Plan plan() {
        return FletchingRecipes.plan(table.getItem(FEATHER_SLOT), table.getItem(HEAD_SLOT), table.getItem(COAT_SLOT), held);
    }

    /** Can `stack` go into the output (with what is there now and the arrow on the rack)? */
    private boolean fits(ItemStack stack) {
        ItemStack out = table.getItem(OUTPUT_SLOT);
        return out.isEmpty() || ItemStack.isSameItemSameComponents(out, stack) && out.getCount() + stack.getCount() <= out.getMaxStackSize();
    }

    /** Take the materials for one arrow and put it on the rack. */
    private void start(FletchingRecipes.Plan plan, Level level, BlockPos pos) {
        ItemStack head = table.getItem(HEAD_SLOT);
        head.shrink(1);
        if (plan.mode() == FletchingRecipes.Mode.ASSEMBLE) {
            if (held.quills > 0) {
                held.quills--;
            } else {
                ItemStack feather = table.getItem(FEATHER_SLOT);
                held.quillType = plan.spec().fletching();
                held.quillTrail = plan.spec().trail();
                held.quills = FletchingRecipes.QUILLS_PER_FEATHER - 1;
                feather.shrink(1);
            }
        }
        if (plan.coat() != FletchingRecipes.Coat.NONE) {
            if (held.charges > 0) {
                held.charges--;
            } else {
                pour(level, pos);
                held.charges--;
            }
            if (held.charges <= 0) {
                held.emptyVial();
            }
        }
        if (store != null) {
            store.setDirty();
        }
        rack = plan.result().copy();
        data.set(D_RACK_MODE, plan.mode().ordinal());
        progress = 0;
        duration = Math.max(FAST_TICKS, SLOW_TICKS - SPEED_UP * streak);
        table.setChanged();
    }

    /** Fill the vial from the coating slot: a potion bottle (16 doses; the glass comes back) or a glowstone dust (4). */
    private void pour(Level level, BlockPos pos) {
        ItemStack coating = table.getItem(COAT_SLOT);
        if (FletchingRecipes.isPotion(coating)) {
            held.coat = FletchingRecipes.Coat.POTION;
            held.potion = coating.getOrDefault(DataComponents.POTION_CONTENTS, held.potion);
            held.charges = FletchingRecipes.VIAL_SIZE;
            coating.shrink(1);
            ItemStack glass = new ItemStack(Items.GLASS_BOTTLE);
            if (!player.getInventory().add(glass)) {
                player.drop(glass, false);
            }
            level.playSound(null, pos, SoundEvents.BOTTLE_EMPTY, SoundSource.BLOCKS, 0.7f, 1.0f);
        } else {
            held.coat = FletchingRecipes.Coat.GLOW;
            held.potion = net.minecraft.world.item.alchemy.PotionContents.EMPTY;
            held.charges = FletchingRecipes.GLOW_DOSES;
            coating.shrink(1);
            level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.BLOCKS, 0.8f, 1.4f);
        }
        pours = (pours + 1) & 0x7FFF;
    }

    @Override
    public boolean clickMenuButton(Player player, int id) {
        switch (id) {
            case BUTTON_RUN -> {
                running = !running;
                streak = 0;
                if (running && !plan().ok()) {
                    running = false;
                    return false;
                }
            }
            case BUTTON_EMPTY_VIAL -> {
                if (held.charges <= 0) {
                    return false;
                }
                held.emptyVial();
                access.execute((level, pos) -> level.playSound(null, pos, SoundEvents.BUCKET_EMPTY, SoundSource.BLOCKS, 0.5f, 1.6f));
            }
            case BUTTON_EMPTY_QUILLS -> {
                if (held.quills <= 0) {
                    return false;
                }
                held.emptyQuills();
            }
            default -> {
                return false;
            }
        }
        if (store != null) {
            store.setDirty();
        }
        sync();
        return true;
    }

    /** Push the state into the data slots and the hidden slots. */
    private void sync() {
        if (access == ContainerLevelAccess.NULL) {
            return;   // the client shows what the server says
        }
        FletchingRecipes.Plan plan = plan();
        data.set(D_PROGRESS, rack.isEmpty() ? 0 : progress);
        data.set(D_DURATION, rack.isEmpty() ? 0 : duration);
        data.set(D_RUNNING, running ? 1 : 0);
        data.set(D_CHARGES, held.charges);
        data.set(D_COAT, held.charges > 0 ? held.coat.ordinal() : 0);
        int vial = held.vialColor();
        data.set(D_VIAL_HI, vial >> 16 & 0xFF);
        data.set(D_VIAL_LO, vial & 0xFFFF);
        data.set(D_QUILLS, held.quills);
        data.set(D_QUILL_TYPE, held.quillType.ordinal());
        int quill = new ArrowSpec(Head.FLINT, held.quillType, held.quillTrail).trail();
        data.set(D_QUILL_HI, quill >> 16 & 0xFF);
        data.set(D_QUILL_LO, quill & 0xFFFF);
        data.set(D_MADE, made);
        data.set(D_PROBLEM, plan.problem());
        data.set(D_POURS, pours);
        // blocked: the finished arrow can't go out, or (with an empty rack) the next one couldn't; an arrow still being
        // made is never blocked, so it plays out to the end
        boolean blocked = rack.isEmpty() ? plan.ok() && !fits(plan.result()) : progress >= duration && !fits(rack);
        data.set(D_BLOCKED, blocked ? 1 : 0);
        shown.setItem(0, plan.result().copy());
        shown.setItem(1, rack.copy());
    }

    // ------------------------------------------------------------------------------------------------ what the screen reads

    public int progress() {
        return data.get(D_PROGRESS);
    }

    public int duration() {
        return data.get(D_DURATION);
    }

    public boolean running() {
        return data.get(D_RUNNING) != 0;
    }

    public int charges() {
        return data.get(D_CHARGES);
    }

    public FletchingRecipes.Coat vialCoat() {
        return FletchingRecipes.Coat.values()[Math.floorMod(data.get(D_COAT), 3)];
    }

    public int vialColor() {
        return (data.get(D_VIAL_HI) & 0xFF) << 16 | data.get(D_VIAL_LO) & 0xFFFF;
    }

    public int quills() {
        return data.get(D_QUILLS);
    }

    public Fletching quillType() {
        return Fletching.byId(data.get(D_QUILL_TYPE));
    }

    public int quillColor() {
        return (data.get(D_QUILL_HI) & 0xFF) << 16 | data.get(D_QUILL_LO) & 0xFFFF;
    }

    /** Arrows finished while open (counts up; the screen pops one into the output when it changes). */
    public int made() {
        return data.get(D_MADE);
    }

    public int pours() {
        return data.get(D_POURS);
    }

    public int problem() {
        return data.get(D_PROBLEM);
    }

    /** The output is full (or holds other arrows), so the next arrow waits. */
    public boolean blocked() {
        return data.get(D_BLOCKED) != 0;
    }

    public FletchingRecipes.Mode rackMode() {
        return FletchingRecipes.Mode.values()[Math.floorMod(data.get(D_RACK_MODE), 2)];
    }

    /** The next arrow the table would make (empty if it can't). */
    public ItemStack preview() {
        return shown.getItem(0);
    }

    /** The arrow on the rack (empty if none). */
    public ItemStack rack() {
        return shown.getItem(1);
    }

    public ItemStack slotItem(int slot) {
        return table.getItem(slot);
    }

    // ------------------------------------------------------------------------------------------------ inventory

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = index >= 0 && index < INV_END ? this.slots.get(index) : null;
        if (slot == null || !slot.hasItem()) {
            return ItemStack.EMPTY;
        }
        ItemStack stack = slot.getItem();
        ItemStack moved = stack.copy();
        if (index < INV_START) {
            if (!moveItemStackTo(stack, INV_START, INV_END, true)) {
                return ItemStack.EMPTY;
            }
            if (index == OUTPUT_SLOT) {
                slot.onQuickCraft(stack, moved);
            }
        } else if (Fletching.of(stack) != null) {
            if (!moveItemStackTo(stack, FEATHER_SLOT, FEATHER_SLOT + 1, false)) {
                return ItemStack.EMPTY;
            }
        } else if (Head.of(stack) != null || FletchingRecipes.isTippable(stack)) {
            if (!moveItemStackTo(stack, HEAD_SLOT, HEAD_SLOT + 1, false)) {
                return ItemStack.EMPTY;
            }
        } else if (FletchingRecipes.isCoating(stack)) {
            if (!moveItemStackTo(stack, COAT_SLOT, COAT_SLOT + 1, false)) {
                return ItemStack.EMPTY;
            }
        } else if (index < INV_END - 9) {
            if (!moveItemStackTo(stack, INV_END - 9, INV_END, false)) {
                return ItemStack.EMPTY;
            }
        } else if (!moveItemStackTo(stack, INV_START, INV_END - 9, false)) {
            return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) {
            slot.setByPlayer(ItemStack.EMPTY);
        } else {
            slot.setChanged();
        }
        if (stack.getCount() == moved.getCount()) {
            return ItemStack.EMPTY;
        }
        slot.onTake(player, stack);
        return moved;
    }

    @Override
    public boolean canTakeItemForPickAll(ItemStack stack, Slot slot) {
        return slot.container != shown && slot.index != OUTPUT_SLOT && super.canTakeItemForPickAll(stack, slot);
    }

    @Override
    public void removed(Player player) {
        super.removed(player);
        access.execute((level, pos) -> {
            if (!rack.isEmpty()) {   // the arrow on the rack is finished in a hurry
                player.getInventory().placeItemBackInInventory(rack);
                rack = ItemStack.EMPTY;
            }
            clearContainer(player, table);
            if (store != null) {
                store.setDirty();
            }
        });
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, Blocks.FLETCHING_TABLE);
    }
}
