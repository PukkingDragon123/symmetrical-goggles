package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/** A placed Nautilus Horn: keeps the item's binding (its custom data) and gives it back when broken. */
public class NautilusHornBlockEntity extends BlockEntity {
    private CustomData binding = CustomData.EMPTY;

    public NautilusHornBlockEntity(BlockPos pos, BlockState state) {
        super(OceanBlocks.NAUTILUS_HORN_BE, pos, state);
    }

    public CustomData binding() {
        return binding;
    }

    @Override
    protected void applyImplicitComponents(DataComponentInput in) {
        super.applyImplicitComponents(in);
        binding = in.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY);
    }

    @Override
    protected void collectImplicitComponents(DataComponentMap.Builder out) {
        super.collectImplicitComponents(out);
        if (!binding.isEmpty()) {
            out.set(DataComponents.CUSTOM_DATA, binding);
        }
    }

    @Override
    public void removeComponentsFromTag(CompoundTag t) {
        t.remove("Binding");
    }

    @Override
    protected void saveAdditional(CompoundTag t, HolderLookup.Provider regs) {
        super.saveAdditional(t, regs);
        if (!binding.isEmpty()) {
            t.put("Binding", binding.copyTag());
        }
    }

    @Override
    protected void loadAdditional(CompoundTag t, HolderLookup.Provider regs) {
        super.loadAdditional(t, regs);
        binding = t.contains("Binding") ? CustomData.of(t.getCompound("Binding")) : CustomData.EMPTY;
    }
}
