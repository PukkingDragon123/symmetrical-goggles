package dev.lowpix.winterworks.eagle;

import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The Falconer's Glove. Held in either hand it calls the holder's tamed eagles to perch on that arm; put away, they
 * circle above the player and follow; held again, they come back. Right-click whistles: whatever the player looks at
 * up to {@link #RANGE} blocks away becomes the eagles' command: a dropped item is fetched and brought back, a mob or
 * another player is attacked with diving strikes (never the owner or the owner's pets), anything else calls them back.
 */
public class FalconersGloveItem extends Item {
    public static final double RANGE = 64.0;
    /** How far off the line of sight a target may be (blocks, added round it): a forgiving aim at long range. */
    private static final double ITEM_SLACK = 0.6, MOB_SLACK = 0.35;

    public FalconersGloveItem(Properties properties) {
        super(properties);
    }

    public static boolean holds(Player p) {
        return p.getMainHandItem().is(Eagles.FALCONERS_GLOVE) || p.getOffhandItem().is(Eagles.FALCONERS_GLOVE);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        player.getCooldowns().addCooldown(this, 10);
        level.playSound(null, player.getX(), player.getEyeY(), player.getZ(), Eagles.WHISTLE, SoundSource.PLAYERS, 1.2f,
                0.95f + level.random.nextFloat() * 0.1f);
        if (level instanceof ServerLevel sl && player instanceof ServerPlayer sp) {
            Entity target = aim(sl, sp, RANGE);
            EagleEntity.command(sp, target);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    /**
     * What the player is looking at up to `range` blocks (stopped by blocks): the nearest dropped item or living
     * entity close to the line of sight (items get a wider margin: they are small), or null.
     */
    @Nullable
    public static Entity aim(ServerLevel level, Player player, double range) {
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getViewVector(1f);
        Vec3 end = eye.add(look.scale(range));
        BlockHitResult block = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        if (block.getType() != HitResult.Type.MISS) {
            end = block.getLocation();
        }
        AABB sweep = new AABB(eye, end).inflate(1.0);
        Entity best = null;
        double bestD = Double.MAX_VALUE;
        for (Entity e : level.getEntities(player, sweep, e -> (e instanceof ItemEntity || e instanceof LivingEntity) && e.isAlive()
                && !e.isSpectator() && !(e instanceof EagleEntity eagle && eagle.isOwnedBy(player)))) {
            double slack = e instanceof ItemEntity ? ITEM_SLACK : MOB_SLACK;
            var hit = e.getBoundingBox().inflate(slack).clip(eye, end);
            if (hit.isPresent()) {
                double d = eye.distanceToSqr(hit.get());
                if (d < bestD) {
                    bestD = d;
                    best = e;
                }
            }
        }
        return best;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.winterworks.falconers_glove.tip").withStyle(net.minecraft.ChatFormatting.GRAY));
        lines.add(Component.translatable("item.winterworks.falconers_glove.tip2").withStyle(net.minecraft.ChatFormatting.GRAY));
    }
}
