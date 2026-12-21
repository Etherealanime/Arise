package com.allinonemod.sololeveling.shadow;

import com.allinonemod.sololeveling.rank.Rank;
import com.allinonemod.sololeveling.entity.IgrisEntity;
import net.minecraft.util.Identifier;

import java.util.UUID;

/**
 * Serialisable record of a single extracted shadow in the player's army.
 *
 * <p>Kept intentionally small so it can be persisted to NBT without Blender
 * assets. The visual mesh/texture is supplied separately by the client render
 * layer (stubbed until the Blender-exported model is dropped in).
 */
public record ShadowEntry(
        UUID uuid,
        String entityType,   // registry name, e.g. "allinonemod:igris"
        Rank rank,
        int level,
        int xp,
        int maxHealth,
        int attackDamage,
        boolean summoned
) {
    public static ShadowEntry newShadow(String entityType, Rank rank) {
        return new ShadowEntry(
                java.util.UUID.randomUUID(),
                entityType,
                rank,
                1,
                0,
                rank.baseHealth(),
                Math.max(1, (int) (4.0 * rank.healthMultiplier)),
                false
        );
    }

    public Identifier typeId() {
        return Identifier.of(entityType);
    }
}
