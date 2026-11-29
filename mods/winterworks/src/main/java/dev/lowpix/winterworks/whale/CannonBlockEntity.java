package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.registry.OceanBlocks;
import dev.lowpix.winterworks.registry.OceanSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A cannon (docs/OCEAN_UPDATE.md section 9): its aim (yaw as an entity's, pitch up from -10 to 60), its powder (up to
 * 4 shots) and when it last fired (for the recoil clip). Synced to clients for drawing.
 */
public class CannonBlockEntity extends BlockEntity {
    public static final int MAX_AMMO = 4;
    public static final float MIN_PITCH = -10f, MAX_PITCH = 60f;
    public float yaw, pitch = 15f;
    public int ammo;
    public long fired = -1000;
    boolean powered;

    public CannonBlockEntity(BlockPos pos, BlockState state) {
        super(OceanBlocks.CANNON_BE, pos, state);
    }

    /** Turns to where `p` looks. */
    public void aim(Player p) {
        yaw = Mth.wrapDegrees(p.getYRot());
        pitch = Mth.clamp(-p.getXRot(), MIN_PITCH, MAX_PITCH);
        if (level != null) {
            level.playSound(null, worldPosition, OceanSounds.CANNON_AIM, SoundSource.BLOCKS, 0.8f, 1f);
        }
        changed();
    }

    public boolean load() {
        if (ammo >= MAX_AMMO) {
            return false;
        }
        ammo++;
        if (level != null) {
            level.playSound(null, worldPosition, OceanSounds.CANNON_LOAD, SoundSource.BLOCKS, 1f, 1f);
        }
        changed();
        return true;
    }

    /** Fires one shot, if loaded. */
    public boolean fire(@Nullable Entity shooter) {
        if (!(level instanceof ServerLevel sl)) {
            return false;
        }
        if (ammo <= 0) {
            sl.playSound(null, worldPosition, SoundEvents.DISPENSER_FAIL, SoundSource.BLOCKS, 1f, 1.2f);
            return false;
        }
        ammo--;
        fired = sl.getGameTime();
        Cannonball.fire(sl, Vec3.atBottomCenterOf(worldPosition), yaw, pitch, shooter, null, Vec3.ZERO);
        changed();
        return true;
    }

    private void changed() {
        setChanged();
        if (level != null && !level.isClientSide) {
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    @Override
    protected void saveAdditional(CompoundTag t, HolderLookup.Provider regs) {
        super.saveAdditional(t, regs);
        t.putFloat("Yaw", yaw);
        t.putFloat("Pitch", pitch);
        t.putInt("Ammo", ammo);
        t.putLong("Fired", fired);
        t.putBoolean("Powered", powered);
    }

    @Override
    protected void loadAdditional(CompoundTag t, HolderLookup.Provider regs) {
        super.loadAdditional(t, regs);
        yaw = t.getFloat("Yaw");
        pitch = t.contains("Pitch") ? t.getFloat("Pitch") : 15f;
        ammo = Mth.clamp(t.getInt("Ammo"), 0, MAX_AMMO);
        fired = t.contains("Fired") ? t.getLong("Fired") : -1000;
        powered = t.getBoolean("Powered");
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider regs) {
        return saveWithoutMetadata(regs);
    }

    @Nullable
    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
