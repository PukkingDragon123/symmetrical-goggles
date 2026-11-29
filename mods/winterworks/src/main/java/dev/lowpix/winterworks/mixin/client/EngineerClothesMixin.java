package dev.lowpix.winterworks.mixin.client;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import dev.lowpix.winterworks.client.express.EngineerClothes;
import net.minecraft.client.renderer.entity.layers.VillagerProfessionLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;

/** The Locomotive Engineer's clothes per biome type and his own level badges (client/express/EngineerClothes). */
@Mixin(VillagerProfessionLayer.class)
public abstract class EngineerClothesMixin {
    @Shadow
    @Final
    private String path;

    @WrapOperation(method = "render(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;ILnet/minecraft/world/entity/LivingEntity;FFFFFF)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/client/renderer/entity/layers/VillagerProfessionLayer;getResourceLocation(Ljava/lang/String;Lnet/minecraft/resources/ResourceLocation;)Lnet/minecraft/resources/ResourceLocation;"))
    private ResourceLocation ww$engineerClothes(VillagerProfessionLayer<?, ?> layer, String folder, ResourceLocation id,
                                                Operation<ResourceLocation> original, @Local(argsOnly = true) LivingEntity entity) {
        ResourceLocation ours = EngineerClothes.texture(path, folder, entity);
        return ours != null ? ours : original.call(layer, folder, id);
    }
}
