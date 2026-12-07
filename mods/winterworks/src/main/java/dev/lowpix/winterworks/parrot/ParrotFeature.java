package dev.lowpix.winterworks.parrot;

import dev.lowpix.winterworks.registry.WWItems;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.fabric.api.loot.v3.LootTableEvents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.storage.loot.LootPool;
import net.minecraft.world.level.storage.loot.entries.LootItem;
import net.minecraft.world.level.storage.loot.functions.EnchantedCountIncreaseFunction;
import net.minecraft.world.level.storage.loot.functions.SetItemCountFunction;
import net.minecraft.world.level.storage.loot.providers.number.ConstantValue;
import net.minecraft.world.level.storage.loot.providers.number.UniformGenerator;

/**
 * Feathers & Flight, the parrots (docs/feathers/PARROTS.md): registries, the feather drop, never losing a bundle, the
 * creative tabs and restarting deliveries after a server restart. Vanilla's parrot is extended by mixin.parrot.*.
 */
public final class ParrotFeature {
    private ParrotFeature() {}

    public static void init() {
        ParrotItems.init();
        ParrotSounds.init();
        ParrotParticles.init();
        ParrotFeatherFunction.init();
        // 0-2 feathers in the parrot's own colour (golden feathers from a golden parrot), +1 per Looting level
        LootTableEvents.MODIFY.register((key, table, source, registries) -> {
            if (source.isBuiltin() && key.equals(EntityType.PARROT.getDefaultLootTable())) {
                table.withPool(LootPool.lootPool().setRolls(ConstantValue.exactly(1)).add(LootItem.lootTableItem(ParrotItems.PARROT_FEATHER)
                        .apply(SetItemCountFunction.setCount(UniformGenerator.between(0, 2)))
                        .apply(EnchantedCountIncreaseFunction.lootingMultiplier(registries, UniformGenerator.between(0, 1)))
                        .apply(ParrotFeatherFunction.colour())));
            }
        });
        // a parrot that dies on a delivery (or carrying a bundle at home) drops the bundle
        ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
            if (entity instanceof Parrot p) {
                WWParrot w = WWParrot.of(p);
                if (!w.ww$carried().isEmpty()) {
                    p.spawnAtLocation(w.ww$carried().copy());
                    w.ww$setCarried(ItemStack.EMPTY);
                }
                ParrotPost.forget(p);
                if (p.getServer() != null) {
                    ParrotFlights.get(p.getServer()).remove(p.getUUID());
                }
            }
        });
        ServerLifecycleEvents.SERVER_STARTING.register(server -> ParrotPost.reset());
        ServerLifecycleEvents.SERVER_STARTED.register(ParrotFlights::restore);
        ItemGroupEvents.modifyEntriesEvent(BuiltInRegistries.CREATIVE_MODE_TAB.getResourceKey(WWItems.TAB).orElseThrow()).register(e -> {
            for (ParrotBreed b : ParrotBreed.values()) {
                if (b != ParrotBreed.GOLDEN) {
                    e.accept(ParrotFeatherItem.of(b, 1));
                }
            }
            e.accept(ParrotItems.GOLDEN_FEATHER);
            e.accept(Items.BUNDLE);   // bundles are experimental in 1.21.1: Winterworks adds their recipe and lists them here
        });
        ItemGroupEvents.modifyEntriesEvent(CreativeModeTabs.INGREDIENTS).register(e ->
                e.addAfter(Items.FEATHER, ParrotFeatherItem.of(ParrotBreed.RED_BLUE, 1), new ItemStack(ParrotItems.GOLDEN_FEATHER)));
    }
}
