package dev.lowpix.winterworks.hex;

import dev.lowpix.winterworks.registry.WWEffects;
import dev.lowpix.winterworks.registry.WWItems;
import dev.lowpix.winterworks.registry.WWSounds;
import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUtils;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.level.Level;

/**
 * Soul Elixir, Elixir of Greed, Cursed Elixir (docs/HEXES_UPDATE.md section 1). Their uses on blocks and mobs come
 * first (a Soul Tank, the Hexing Table's slot, a Piglin, the Piglin Witch); otherwise you can drink one, a short sip
 * (24 ticks, the flask tipped up in first person: client.hex.ElixirFlaskRenderer), and keep the empty Elixir Bottle:
 *
 * <ul>
 *   <li>Soul Elixir: the souls light your way, Night Vision for 45 s;</li>
 *   <li>Elixir of Greed: Luck for 2 min;</li>
 *   <li>Cursed Elixir: gold bound with souls, Fire Resistance for 45 s, but `hexed` (no natural regeneration) for 30 s.</li>
 * </ul>
 */
public class ElixirItem extends Item {
    public static final int DRINK_TICKS = 24;

    public ElixirItem(Properties properties) {
        super(properties);
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.DRINK;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return DRINK_TICKS;
    }

    @Override
    public SoundEvent getDrinkingSound() {
        return WWSounds.ELIXIR_DRINK;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        return ItemUtils.startUsingInstantly(level, player, hand);
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity drinker) {
        Player player = drinker instanceof Player p ? p : null;
        if (player instanceof ServerPlayer sp) {
            CriteriaTriggers.CONSUME_ITEM.trigger(sp, stack);
        }
        if (!level.isClientSide) {
            drink(stack, drinker);
        }
        if (player != null) {
            player.awardStat(Stats.ITEM_USED.get(this));
        }
        stack.consume(1, drinker);
        if (player == null || !player.hasInfiniteMaterials()) {
            if (stack.isEmpty()) {
                return new ItemStack(WWItems.ELIXIR_BOTTLE);
            }
            if (player != null && !player.getInventory().add(new ItemStack(WWItems.ELIXIR_BOTTLE))) {
                player.drop(new ItemStack(WWItems.ELIXIR_BOTTLE), false);
            }
        }
        return stack;
    }

    /** What drinking one does (server side). */
    public static void drink(ItemStack stack, LivingEntity drinker) {
        if (stack.is(WWItems.SOUL_ELIXIR)) {
            drinker.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 45 * 20));
        } else if (stack.is(WWItems.ELIXIR_OF_GREED)) {
            drinker.addEffect(new MobEffectInstance(MobEffects.LUCK, 120 * 20));
        } else if (stack.is(WWItems.CURSED_ELIXIR)) {
            drinker.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 45 * 20));
            drinker.addEffect(new MobEffectInstance(WWEffects.HEXED, 30 * 20));
        }
    }
}
