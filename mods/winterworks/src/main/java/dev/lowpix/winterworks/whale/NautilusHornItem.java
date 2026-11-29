package dev.lowpix.winterworks.whale;

import dev.lowpix.winterworks.ocean.Trust;
import dev.lowpix.winterworks.registry.OceanSounds;
import java.util.List;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The Nautilus Horn (docs/OCEAN_UPDATE.md section 8): bound by using it on your tamed whale (one horn per whale, one
 * whale per horn: a new horn unbinds the old). Blown by its owner or a player they trust within 96 blocks, the whale
 * turns toward where you look and swims that way; a sneaking blow (or one blown at your feet) stops it. Sneak-use on a
 * block places it as a decorative horn that keeps its binding (NautilusHornBlockEntity). The binding is kept in the
 * item's custom data: {@code {horn: <id>, whale: <uuid>, name: <whale's name>}}.
 */
public class NautilusHornItem extends BlockItem {
    public static final int COOLDOWN = 30;

    public NautilusHornItem(Block block, Properties p) {
        super(block, p);
    }

    @Nullable
    public static UUID whale(ItemStack s) {
        CompoundTag t = s.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        return t.hasUUID("whale") ? t.getUUID("whale") : null;
    }

    @Nullable
    public static UUID hornId(ItemStack s) {
        CompoundTag t = s.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        return t.hasUUID("horn") ? t.getUUID("horn") : null;
    }

    /** Binds `s` to `w` (and `w` to this horn alone). */
    public static void bind(ItemStack s, Whale w) {
        UUID id = UUID.randomUUID();
        CompoundTag t = new CompoundTag();
        t.putUUID("horn", id);
        t.putUUID("whale", w.getUUID());
        t.putString("name", w.getName().getString());
        s.set(DataComponents.CUSTOM_DATA, CustomData.of(t));
        w.bindHorn(id);
    }

    @Override
    public InteractionResult useOn(UseOnContext ctx) {
        if (ctx.getPlayer() != null && ctx.getPlayer().isSecondaryUseActive()) {
            return super.useOn(ctx);   // sneak: place it as a block
        }
        return InteractionResult.PASS;   // else: blow it (use)
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player p, InteractionHand hand) {
        ItemStack s = p.getItemInHand(hand);
        p.startUsingItem(hand);
        p.getCooldowns().addCooldown(this, COOLDOWN);
        if (level instanceof ServerLevel sl && p instanceof ServerPlayer sp) {
            sl.playSound(null, p.getX(), p.getY(), p.getZ(), OceanSounds.HORN_COMMAND, SoundSource.PLAYERS, 6f, 1f);
            blow(sp, s);
        }
        return InteractionResultHolder.consume(s);
    }

    /** The command: find the bound whale (loaded, within range) and steer it. */
    static void blow(ServerPlayer p, ItemStack s) {
        UUID wid = whale(s), hid = hornId(s);
        if (wid == null) {
            p.displayClientMessage(Component.translatable("message.winterworks.horn.unbound"), true);
            return;
        }
        Whale w = p.serverLevel().getEntity(wid) instanceof Whale found ? found : null;
        if (w == null || !w.isAlive() || w.distanceToSqr(p) > Whale.HORN_RANGE * Whale.HORN_RANGE || hid == null || !hid.equals(w.hornId())) {
            p.displayClientMessage(Component.translatable("message.winterworks.horn.no_whale"), true);
            return;
        }
        if (w.owner() == null || !(w.owner().equals(p.getUUID()) || Trust.isTrusted(w.owner(), p))) {
            p.displayClientMessage(Component.translatable("message.winterworks.horn.not_trusted"), true);
            return;
        }
        boolean stop = p.isSecondaryUseActive() || p.getXRot() > 70f;
        Vec3 look = p.getLookAngle();
        w.hornCommand(look, stop);
        p.displayClientMessage(Component.translatable(stop ? "message.winterworks.horn.stop" : "message.winterworks.horn.go"), true);
    }

    @Override
    public int getUseDuration(ItemStack s, LivingEntity e) {
        return 30;
    }

    @Override
    public UseAnim getUseAnimation(ItemStack s) {
        return UseAnim.TOOT_HORN;
    }

    @Override
    public void appendHoverText(ItemStack s, TooltipContext ctx, List<Component> out, TooltipFlag flag) {
        CompoundTag t = s.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
        if (t.hasUUID("whale")) {
            out.add(Component.translatable("item.winterworks.nautilus_horn.bound", t.getString("name")).withStyle(ChatFormatting.AQUA));
        } else {
            out.add(Component.translatable("item.winterworks.nautilus_horn.unbound").withStyle(ChatFormatting.GRAY));
        }
    }
}
