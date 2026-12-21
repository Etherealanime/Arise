package com.allinonemod.sololeveling.client.state;

import com.allinonemod.sololeveling.shadow.ShadowEntry;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Client-side cache of synced player progression and shadow army state.
 *
 * <p>Populated by S2C payload handlers ({@link
 * com.allinonemod.sololeveling.network.client.ClientSyncHandler}) so
 * {@link com.allinonemod.sololeveling.client.screen.SystemScreen} can display
 * live values without reaching across logical sides to server-only maps.
 */
public final class ClientProgressionState {
    private ClientProgressionState() {
    }

    /** Per-player progression snapshot, keyed by UUID. */
    public record PlayerSnapshot(
            int level,
            long xp,
            int mana,
            int maxMana,
            int fatigue,
            int str, int agi, int vit, int int_, int per,
            int unspent
    ) {
        public int[] stats() {
            return new int[]{str, agi, vit, int_, per};
        }
    }

    private static final Map<UUID, PlayerSnapshot> PROGRESSION = new ConcurrentHashMap<>();
    private static final Map<UUID, List<ShadowEntry>> SHADOW_ARMY = new ConcurrentHashMap<>();

    /** Set the full player snapshot (sent on login and on any change). */
    public static void setPlayerSnapshot(UUID uuid, PlayerSnapshot snapshot) {
        PROGRESSION.put(uuid, snapshot);
    }

    /** Get the snapshot for the given UUID, or defaults if not yet synced. */
    public static PlayerSnapshot getPlayerSnapshot(UUID uuid) {
        return PROGRESSION.getOrDefault(uuid, new PlayerSnapshot(
                1, 0, 100, 100, 0, 0, 0, 0, 0, 0, 0
        ));
    }

    /** Replace the entire shadow army for a UUID (full resync on login). */
    public static void setShadowArmy(UUID uuid, List<ShadowEntry> army) {
        SHADOW_ARMY.put(uuid, new ArrayList<>(army));
    }

    /** Clear the shadow army for a UUID (precedes incremental entry syncs). */
    public static void clearShadowArmy(UUID uuid) {
        SHADOW_ARMY.remove(uuid);
    }

    /** Add or replace a single shadow entry (incremental sync). */
    public static void upsertShadowEntry(UUID playerUuid, ShadowEntry entry) {
        SHADOW_ARMY.computeIfAbsent(playerUuid, k -> new ArrayList<>());
        List<ShadowEntry> army = SHADOW_ARMY.get(playerUuid);
        for (int i = 0; i < army.size(); i++) {
            if (army.get(i).uuid().equals(entry.uuid())) {
                army.set(i, entry);
                return;
            }
        }
        army.add(entry);
    }

    /** Remove a shadow entry by UUID. */
    public static void removeShadowEntry(UUID playerUuid, UUID shadowUuid) {
        List<ShadowEntry> army = SHADOW_ARMY.get(playerUuid);
        if (army != null) {
            army.removeIf(e -> e.uuid().equals(shadowUuid));
        }
    }

    /** Get the shadow army for a UUID (unmodifiable copy). */
    public static List<ShadowEntry> getShadowArmy(UUID uuid) {
        List<ShadowEntry> army = SHADOW_ARMY.get(uuid);
        return army == null ? List.of() : List.copyOf(army);
    }
}
