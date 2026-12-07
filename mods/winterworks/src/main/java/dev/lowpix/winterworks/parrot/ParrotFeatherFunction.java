package dev.lowpix.winterworks.parrot;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.lowpix.winterworks.Winterworks;
import java.util.List;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.functions.LootItemConditionalFunction;
import net.minecraft.world.level.storage.loot.functions.LootItemFunctionType;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;

/**
 * Loot function `winterworks:parrot_feather_colour`: colours dropped parrot feathers like the parrot that dropped them
 * (`this_entity`), and turns them into golden feathers when that parrot is golden.
 */
public class ParrotFeatherFunction extends LootItemConditionalFunction {
    public static final MapCodec<ParrotFeatherFunction> CODEC = RecordCodecBuilder.mapCodec(i -> commonFields(i).apply(i, ParrotFeatherFunction::new));
    public static final LootItemFunctionType<ParrotFeatherFunction> TYPE = Registry.register(BuiltInRegistries.LOOT_FUNCTION_TYPE,
            Winterworks.id("parrot_feather_colour"), new LootItemFunctionType<>(CODEC));

    private ParrotFeatherFunction(List<LootItemCondition> conditions) {
        super(conditions);
    }

    public static LootItemConditionalFunction.Builder<?> colour() {
        return simpleBuilder(ParrotFeatherFunction::new);
    }

    @Override
    public LootItemFunctionType<ParrotFeatherFunction> getType() {
        return TYPE;
    }

    @Override
    protected ItemStack run(ItemStack stack, LootContext context) {
        Entity e = context.getParamOrNull(LootContextParams.THIS_ENTITY);
        if (stack.isEmpty() || !(e instanceof Parrot p)) {
            return stack;
        }
        return ParrotLogic.featherOf(WWParrot.breed(p), stack.getCount());
    }

    static void init() {}
}
