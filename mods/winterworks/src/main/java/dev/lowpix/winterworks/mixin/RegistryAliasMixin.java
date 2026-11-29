package dev.lowpix.winterworks.mixin;

import dev.lowpix.winterworks.RegistryAliases;
import net.minecraft.core.MappedRegistry;
import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/**
 * Registry aliases (RegistryAliases): lookups by an old id find the entry it was renamed to. Old saves keep their
 * Netherite Spears as Withered Javelins (`winterworks:netherite_spear` -> `winterworks:withered_javelin`).
 */
@Mixin(MappedRegistry.class)
public abstract class RegistryAliasMixin<T> {
    @Shadow @Final private ResourceKey<? extends Registry<T>> key;

    @ModifyVariable(method = {"getHolder(Lnet/minecraft/resources/ResourceLocation;)Ljava/util/Optional;",
            "get(Lnet/minecraft/resources/ResourceLocation;)Ljava/lang/Object;",
            "containsKey(Lnet/minecraft/resources/ResourceLocation;)Z"}, at = @At("HEAD"), argsOnly = true)
    private ResourceLocation ww$aliasId(ResourceLocation id) {
        return RegistryAliases.resolve(key, id);
    }

    @ModifyVariable(method = {"getHolder(Lnet/minecraft/resources/ResourceKey;)Ljava/util/Optional;",
            "get(Lnet/minecraft/resources/ResourceKey;)Ljava/lang/Object;",
            "containsKey(Lnet/minecraft/resources/ResourceKey;)Z"}, at = @At("HEAD"), argsOnly = true)
    private ResourceKey<T> ww$aliasKey(ResourceKey<T> k) {
        return RegistryAliases.resolve(key, k);
    }
}
