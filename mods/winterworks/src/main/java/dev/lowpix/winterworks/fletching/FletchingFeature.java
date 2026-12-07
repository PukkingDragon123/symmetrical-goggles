package dev.lowpix.winterworks.fletching;

import dev.lowpix.winterworks.registry.WWItems;
import java.util.List;
import java.util.Map;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ProjectileWeaponItem;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DispenserBlock;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.LootPool;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.entries.LootItem;
import net.minecraft.world.level.storage.loot.functions.SetItemCountFunction;
import net.minecraft.world.level.storage.loot.predicates.LootItemRandomChanceCondition;
import net.minecraft.world.level.storage.loot.providers.number.ConstantValue;
import net.minecraft.world.level.storage.loot.providers.number.UniformGenerator;

/**
 * The Fletching Table and its arrows (docs/feathers/FLETCHING.md). Using a fletching table opens
 * {@link FletchingTableMenu}; the vanilla arrow recipes are removed by data (tools/data_fletching.py); fletchers trade
 * the new arrowheads and arrows ({@link FletcherTrades}); golden arrows lie in desert pyramids and rare chests.
 */
public final class FletchingFeature {
    public static final Component TITLE = Component.translatable("container.winterworks.fletching_table");
    /** Golden arrow loot: chest -> chance of a stack (2-5 arrows). */
    public static final Map<ResourceKey<LootTable>, Float> GOLDEN_LOOT = Map.of(
            BuiltInLootTables.DESERT_PYRAMID, 0.45f,
            BuiltInLootTables.JUNGLE_TEMPLE, 0.30f,
            BuiltInLootTables.WOODLAND_MANSION, 0.30f,
            BuiltInLootTables.ANCIENT_CITY, 0.20f,
            BuiltInLootTables.BURIED_TREASURE, 0.25f,
            BuiltInLootTables.END_CITY_TREASURE, 0.20f);

    private FletchingFeature() {}

    public static void init() {
        FletchingItems.init();
        FletchingRegistry.init();
        FletcherTrades.init();
        DispenserBlock.registerProjectileBehavior(FletchingItems.FLETCHED_ARROW);
        DispenserBlock.registerProjectileBehavior(FletchingItems.GOLDEN_ARROW);

        UseBlockCallback.EVENT.register((player, level, hand, hit) -> {
            if (player.isSpectator() || !level.getBlockState(hit.getBlockPos()).is(Blocks.FLETCHING_TABLE)) {
                return InteractionResult.PASS;
            }
            if (player.isSecondaryUseActive() && (!player.getMainHandItem().isEmpty() || !player.getOffhandItem().isEmpty())) {
                return InteractionResult.PASS;   // sneak-use with an item places it, as on any block
            }
            if (!level.isClientSide) {
                player.openMenu(new SimpleMenuProvider((id, inv, p) ->
                        new FletchingTableMenu(id, inv, ContainerLevelAccess.create(level, hit.getBlockPos())), TITLE));
            }
            return InteractionResult.sidedSuccess(level.isClientSide);
        });
        PlayerBlockBreakEvents.AFTER.register((level, player, pos, state, be) -> {
            if (state.is(Blocks.FLETCHING_TABLE) && level instanceof ServerLevel server) {
                TableStore.get(server).remove(pos);   // the quills and the vial spill with the table
            }
        });

        LootTableEvents.MODIFY.register((key, builder, source, registries) -> {
            if (!source.isBuiltin()) {
                return;
            }
            Float chance = GOLDEN_LOOT.get(key);
            if (chance != null) {
                builder.withPool(LootPool.lootPool().setRolls(ConstantValue.exactly(1))
                        .add(LootItem.lootTableItem(FletchingItems.GOLDEN_ARROW).apply(SetItemCountFunction.setCount(UniformGenerator.between(2, 5))))
                        .when(LootItemRandomChanceCondition.randomChance(chance)));
            } else if (BuiltInLootTables.PILLAGER_OUTPOST.equals(key)) {
                builder.withPool(LootPool.lootPool().setRolls(ConstantValue.exactly(1))
                        .add(LootItem.lootTableItem(FletchingItems.IRON_ARROWHEAD).setWeight(3)
                                .apply(SetItemCountFunction.setCount(UniformGenerator.between(4, 12))))
                        .add(LootItem.lootTableItem(FletchingItems.GUNPOWDER_ARROWHEAD).setWeight(1)
                                .apply(SetItemCountFunction.setCount(UniformGenerator.between(2, 6))))
                        .when(LootItemRandomChanceCondition.randomChance(0.5f)));
            }
        });

        ItemGroupEvents.modifyEntriesEvent(BuiltInRegistries.CREATIVE_MODE_TAB.getResourceKey(WWItems.TAB).orElseThrow())
                .register(entries -> showcase().forEach(entries::accept));
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.COMBAT).register(entries -> {
            for (ItemStack s : showcase()) {
                if (ArrowSpec.of(s) != null) {
                    entries.addAfter(Items.SPECTRAL_ARROW, s);
                }
            }
        });
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.INGREDIENTS).register(entries -> entries.addAfter(Items.FLINT,
                FletchingItems.FLINT_ARROWHEAD, FletchingItems.IRON_ARROWHEAD, FletchingItems.GOLDEN_ARROWHEAD,
                FletchingItems.GUNPOWDER_ARROWHEAD));
    }

    /** One of each kind, for the creative tabs: the arrowheads, then every head with each fletching. */
    public static List<ItemStack> showcase() {
        java.util.ArrayList<ItemStack> out = new java.util.ArrayList<>();
        for (Head h : Head.values()) {
            out.add(new ItemStack(h.item()));
        }
        for (Fletching f : new Fletching[]{Fletching.FEATHER, Fletching.PARROT, Fletching.EAGLE, Fletching.GOLDEN}) {
            for (Head h : Head.values()) {
                ArrowSpec spec = new ArrowSpec(h, f);
                if (!spec.plain()) {
                    out.add(FletchingItems.arrow(spec, 1));
                }
            }
        }
        out.add(FletchingItems.tipped(new ArrowSpec(Head.IRON, Fletching.FEATHER), new PotionContents(Potions.POISON), 1));
        out.add(FletchingItems.spectral(new ArrowSpec(Head.GOLD, Fletching.FEATHER), 1));
        return out;
    }

    /**
     * How much longer than a vanilla arrow the bow (or crossbow) takes to draw with the arrow it would shoot next: the
     * arrow {@code getProjectile} picks. 1 for vanilla arrows and anything that is no arrow.
     */
    public static float drawScale(LivingEntity shooter, ItemStack weapon) {
        if (shooter == null || !(weapon.getItem() instanceof ProjectileWeaponItem)) {
            return 1f;
        }
        ArrowSpec spec = ArrowSpec.of(shooter.getProjectile(weapon));
        return spec == null ? 1f : spec.drawScale();
    }
}
