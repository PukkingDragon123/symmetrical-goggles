package dev.lowpix.winterworks.client.express;

import dev.lowpix.winterworks.Winterworks;
import dev.lowpix.winterworks.express.LocomotiveEngineer;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.npc.VillagerData;
import net.minecraft.world.entity.npc.VillagerDataHolder;
import org.jetbrains.annotations.Nullable;

/**
 * Which overlay the Locomotive Engineer wears (mixin.client.EngineerClothesMixin asks, from the villager profession
 * layer): his clothes for the villager's biome type (examples/src/winterworks_engineer_art.py draws one per vanilla
 * type; other types keep the default plains look) and his own level badges instead of vanilla's belt badges.
 * Zombie villagers wear the torn default overlay and the same badges. Null = vanilla's texture.
 */
public final class EngineerClothes {
    private static final Map<ResourceLocation, Boolean> EXISTS = new HashMap<>();

    private EngineerClothes() {}

    @Nullable
    public static ResourceLocation texture(String path, String folder, Entity entity) {
        if (!(entity instanceof VillagerDataHolder holder)) {
            return null;
        }
        VillagerData data = holder.getVillagerData();
        if (data.getProfession() != LocomotiveEngineer.PROFESSION) {
            return null;
        }
        if (folder.equals("profession_level")) {
            int level = Mth.clamp(data.getLevel(), 1, 5);
            return Winterworks.id("textures/entity/villager/profession_level/locomotive_engineer_" + level + ".png");
        }
        if (folder.equals("profession") && path.equals("villager")) {
            ResourceLocation type = BuiltInRegistries.VILLAGER_TYPE.getKey(data.getType());
            ResourceLocation tex = Winterworks.id("textures/entity/villager/profession/locomotive_engineer/" + type.getPath() + ".png");
            return exists(tex) ? tex : null;
        }
        return null;
    }

    private static boolean exists(ResourceLocation tex) {
        return EXISTS.computeIfAbsent(tex, t -> Minecraft.getInstance().getResourceManager().getResource(t).isPresent());
    }
}
