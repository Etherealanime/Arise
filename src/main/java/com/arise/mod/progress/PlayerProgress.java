package com.arise.mod.progress;

import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.nativebridge.NativeJson;
import com.arise.mod.registry.AriseAttachments;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.nbt.NbtCompound;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * Thin view over the persistent {@link AriseAttachments#PLAYER_PROGRESS} NBT
 * compound. Stores raw progression values only; XP thresholds, level-ups,
 * shadow caps and cooldown math are computed by the Rust engine through
 * {@link NativeBridge} and never duplicated on the Java side.
 */
public final class PlayerProgress {
    /** Skill keys mirrored from {@code rust/src/combat.rs} (cooldown sync order). */
    public static final String[] SKILL_KEYS = {
            "mutilate", "ruler", "domain", "dagger_rush", "shadow_exchange", "bloodlust"
    };
    public static final int BASE_MANA = 100;
    public static final int MANA_PER_LEVEL = 10;

    private static final String KEY_LEVEL = "level";
    private static final String KEY_XP = "xp";
    private static final String KEY_UPGRADES = "upgrades";
    private static final String KEY_MANA = "mana";
    private static final String KEY_COOLDOWNS = "cooldowns";
    private static final String KEY_ROSTER = "roster";

    private final NbtCompound nbt;

    private PlayerProgress(NbtCompound nbt) {
        this.nbt = nbt;
    }

    /** Resolve (or create) the persistent progress view for {@code player}. */
    public static PlayerProgress of(PlayerEntity player) {
        NbtCompound tag = player.getAttachedOrCreate(AriseAttachments.PLAYER_PROGRESS, NbtCompound::new);
        return new PlayerProgress(tag);
    }

    public int level() {
        return Math.max(1, this.nbt.getInt(KEY_LEVEL, 1));
    }

    public int xp() {
        return Math.max(0, this.nbt.getInt(KEY_XP, 0));
    }

    /** Number of Shadow Monarch upgrades owned (0 = cap 4, 1+ = cap 6). */
    public int upgrades() {
        return Math.max(0, this.nbt.getInt(KEY_UPGRADES, 0));
    }

    public void setUpgrades(int upgrades) {
        this.nbt.putInt(KEY_UPGRADES, Math.max(0, upgrades));
    }

    public int mana() {
        return Math.max(0, this.nbt.getInt(KEY_MANA, BASE_MANA));
    }

    public int maxMana() {
        return BASE_MANA + (this.level() - 1) * MANA_PER_LEVEL;
    }

    public void refillMana() {
        this.nbt.putInt(KEY_MANA, this.maxMana());
    }

    /** XP needed for the next level, computed by Rust ({@code arise.xp.v1}). */
    public int threshold() {
        return NativeBridge.xpThreshold(this.level());
    }

    /** Shadow cap for the owned upgrades, computed by Rust (4 default, 6 upgraded). */
    public int shadowCap() {
        return NativeBridge.shadowCap(this.upgrades());
    }

    /** Whether another shadow may be summoned, computed by Rust. */
    public boolean canSummonShadow(int currentShadows) {
        return NativeBridge.canSummonShadow(currentShadows, this.upgrades());
    }

    /**
     * Apply an XP amount using the Rust leveling curve. Returns {@code true}
     * when at least one level was gained. In degraded mode (native library
     * missing/mismatched) the gain is ignored rather than guessing a curve.
     */
    public boolean applyXp(int amount) {
        if (amount <= 0) {
            return false;
        }
        Map<String, Object> result = NativeJson.parseObject(
                NativeBridge.applyXpGain(this.level(), this.xp(), amount));
        if (!"arise.xp.v1".equals(NativeJson.getString(result, "contract", ""))) {
            return false;
        }
        int newLevel = Math.max(1, NativeJson.getInt(result, "level", this.level()));
        int newXp = Math.max(0, NativeJson.getInt(result, "xp", this.xp()));
        int levelsGained = Math.max(0, NativeJson.getInt(result, "levels_gained", 0));
        this.nbt.putInt(KEY_LEVEL, newLevel);
        this.nbt.putInt(KEY_XP, newXp);
        return levelsGained > 0;
    }

    /** Remaining cooldown ticks for a canonical skill key at server tick {@code now}. */
    public int cooldownRemaining(String skillKey, int now) {
        int readyAt = this.nbt.getCompound(KEY_COOLDOWNS)
                .map(compound -> compound.getInt(skillKey, 0))
                .orElse(0);
        return Math.max(0, readyAt - now);
    }

    /** Store the tick at which {@code skillKey} becomes ready again. */
    public void setCooldownReadyAt(String skillKey, int readyAt) {
        NbtCompound cooldowns = this.nbt.getCompound(KEY_COOLDOWNS).orElseGet(NbtCompound::new);
        cooldowns.putInt(skillKey, readyAt);
        this.nbt.put(KEY_COOLDOWNS, cooldowns);
    }

    /** Extracted canonical shadow ids ({@code sl:shadow_*}) in extraction order. */
    public List<String> roster() {
        String raw = this.nbt.getString(KEY_ROSTER, "");
        if (raw.isEmpty()) {
            return Collections.emptyList();
        }
        String[] parts = raw.split(",");
        List<String> out = new ArrayList<>(parts.length);
        for (String part : parts) {
            String trimmed = part.trim();
            if (!trimmed.isEmpty()) {
                out.add(trimmed);
            }
        }
        return out;
    }

    /** Add a canonical shadow id to the roster; returns {@code true} if it was new. */
    public boolean addShadow(String canonicalShadowId) {
        if (canonicalShadowId == null || canonicalShadowId.isEmpty()) {
            return false;
        }
        List<String> current = this.roster();
        if (current.contains(canonicalShadowId)) {
            return false;
        }
        current.add(canonicalShadowId);
        this.nbt.putString(KEY_ROSTER, String.join(",", current));
        return true;
    }
}
