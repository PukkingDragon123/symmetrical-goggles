package dev.lowpix.winterworks.oceanfarm;

import dev.lowpix.winterworks.Winterworks;
import net.minecraft.core.Holder;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Equipable;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.level.Level;

/**
 * The Pearl Necklace (docs/OCEAN_UPDATE.md section 13): a string of pearls with a little scallop-shell pendant, worn in
 * the head slot like a carved pumpkin (no new accessory slots). Worn: +1 Luck (better fishing treasure and chest loot)
 * and +1 Oxygen Bonus (breath lasts longer, like Respiration I). Drawn round the wearer's neck
 * (client.oceanfarm.NecklaceRenderer).
 */
public class PearlNecklaceItem extends Item implements Equipable {
    public PearlNecklaceItem(Properties p) {
        super(p.attributes(modifiers()));
    }

    public static ItemAttributeModifiers modifiers() {
        return ItemAttributeModifiers.builder()
                .add(Attributes.LUCK, new AttributeModifier(Winterworks.id("pearl_necklace_luck"), 1.0, AttributeModifier.Operation.ADD_VALUE),
                        EquipmentSlotGroup.HEAD)
                .add(Attributes.OXYGEN_BONUS, new AttributeModifier(Winterworks.id("pearl_necklace_breath"), 1.0,
                        AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.HEAD)
                .build();
    }

    @Override
    public EquipmentSlot getEquipmentSlot() {
        return EquipmentSlot.HEAD;
    }

    @Override
    public Holder<SoundEvent> getEquipSound() {
        return SoundEvents.ARMOR_EQUIP_CHAIN;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        return swapWithEquipmentSlot(this, level, player, hand);
    }
}
