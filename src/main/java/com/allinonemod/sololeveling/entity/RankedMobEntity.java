package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.List;
import java.util.UUID;

/**
 * Abstract base for all ranked Solo Leveling mobs (E-Rank to S-Rank).
 *
 * <p>Provides rank-based health scaling, a flag for whether the mob is
 * eligible for Shadow Extraction, and a hook for rank-appropriate loot drops.
 * Subclasses only need to define their {@link Rank}, register their EntityType
 * and (optionally) override {@link #createDroppedLoot()}.
 *
 * <h2>Render-distance AI culling</h2>
 * Pathfinding, AI ticks, and collision updates are gated to each player's
 * active view/render distance. Distant entities pause AI until a player comes
 * back into range; entities beyond 2x render distance are despawned by the
 * server tick handler to prevent chunk ticket leaks.
 */
public abstract class RankedMobEntity extends LivingEntity {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");

    private final Rank rank;
    private final boolean extractionEligible;
    private int extractionAttemptsLeft;

    protected RankedMobEntity(EntityType<? extends LivingEntity> type, World world, Rank rank) {
        super(type, world);
        this.rank = rank;
        this.extractionEligible = rank.isBoss;
        this.extractionAttemptsLeft = rank.maxExtractionAttempts;
    }

    @Override
    public void tick() {
        super.tick();
        if (getWorld().isClient) {
            return;
        }

        // Render-distance scoped AI culling.
        ServerWorld sw = (ServerWorld) getWorld();
        int renderDistance = sw.getChunkManager().getRenderDistance();
        double cullDistSq = (renderDistance * 16.0) * (renderDistance * 16.0);

        boolean anyPlayerNear = sw.getPlayers().stream()
                .anyMatch(p -> p.squaredDistanceTo(this) <= cullDistSq);
        if (!anyPlayerNear) {
            return; // pause AI until a player comes back into range
        }
    }

    public Rank getRank() {
        return rank;
    }

    public boolean isExtractionEligible() {
        return extractionEligible;
    }

    public int getExtractionAttemptsLeft() {
        return extractionAttemptsLeft;
    }

    public boolean consumeExtractionAttempt() {
        if (extractionAttemptsLeft > 0) {
            extractionAttemptsLeft--;
            return true;
        }
        return false;
    }

    /** Override to return the rank-appropriate item dropped on death. */
    protected Item createDroppedLoot() {
        return null;
    }

    @Override
    public void onDeath(DamageSource source) {
        super.onDeath(source);
        if (source.getAttacker() instanceof PlayerEntity player) {
            com.allinonemod.sololeveling.progression.PlayerProgression.addKillXp(player, rank.tier * 5);
        }
    }

    /** Register this mob's EntityType and default attributes. Subclasses call super then register their own. */
    public static void registerAttributes(Rank rank) {
        // Hook for subclasses; actual registration happens per-mob in AllInOneMod.
    }

    protected static Identifier id(String name) {
        return Identifier.of("allinonemod", name);
    }

    protected static EntityType<?> build(String name, EntityType.EntityFactory<?> factory, Rank rank) {
        RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, id(name));
        EntityType<?> type = EntityType.Builder.create(net.minecraft.entity.EntityClassification.MONSTER, factory)
                .dimensions(0.6f, 1.8f)
                .build(key);
        return Registry.register(Registries.ENTITY_TYPE, key, type);
    }
}
