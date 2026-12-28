package com.arise.mod.client.hud;

import com.arise.mod.network.ArisePayloads;
import com.arise.mod.progress.PlayerProgress;

/**
 * Client-side cache of the last {@code SyncStatePayload} received from the
 * server. The HUD reads only these plain fields, so rendering allocates
 * nothing beyond the strings it draws. Cooldown counters tick down locally
 * between syncs (one integer decrement per skill per client tick).
 */
public final class ClientState {
    private static final ClientState INSTANCE = new ClientState();
    private static final int SKILL_COUNT = PlayerProgress.SKILL_KEYS.length;

    private volatile boolean synced;
    private volatile int level = 1;
    private volatile int xp;
    private volatile int threshold;
    private volatile int upgrades;
    private volatile int shadows;
    private volatile int shadowCap;
    private volatile int mana;
    private volatile int maxMana;
    private volatile boolean nativeLoaded = true;
    private volatile String nativeStatus = "";
    private final int[] cooldowns = new int[SKILL_COUNT];

    private ClientState() {
    }

    public static ClientState get() {
        return INSTANCE;
    }

    /** Apply a server snapshot (called on the client thread). */
    public void update(ArisePayloads.SyncStatePayload payload) {
        this.level = Math.max(1, payload.level());
        this.xp = Math.max(0, payload.xp());
        this.threshold = Math.max(0, payload.threshold());
        this.upgrades = Math.max(0, payload.upgrades());
        this.shadows = Math.max(0, payload.shadows());
        this.shadowCap = Math.max(0, payload.shadowCap());
        this.mana = Math.max(0, payload.mana());
        this.maxMana = Math.max(0, payload.maxMana());
        this.nativeLoaded = payload.nativeLoaded();
        this.nativeStatus = payload.nativeStatus() == null ? "" : payload.nativeStatus();
        String raw = payload.cooldowns() == null ? "" : payload.cooldowns();
        String[] parts = raw.split(",");
        for (int i = 0; i < SKILL_COUNT; i++) {
            int value = 0;
            if (i < parts.length) {
                try {
                    value = Math.max(0, Integer.parseInt(parts[i].trim()));
                } catch (NumberFormatException ignored) {
                    value = 0;
                }
            }
            this.cooldowns[i] = value;
        }
        this.synced = true;
    }

    /** Advance local cooldown prediction by one client tick. */
    public void tick() {
        for (int i = 0; i < SKILL_COUNT; i++) {
            int value = this.cooldowns[i];
            if (value > 0) {
                this.cooldowns[i] = value - 1;
            }
        }
    }

    public boolean isSynced() {
        return this.synced;
    }

    public int level() {
        return this.level;
    }

    public int xp() {
        return this.xp;
    }

    public int threshold() {
        return this.threshold;
    }

    public int upgrades() {
        return this.upgrades;
    }

    public int shadows() {
        return this.shadows;
    }

    public int shadowCap() {
        return this.shadowCap;
    }

    public int mana() {
        return this.mana;
    }

    public int maxMana() {
        return this.maxMana;
    }

    public boolean nativeLoaded() {
        return this.nativeLoaded;
    }

    public String nativeStatus() {
        return this.nativeStatus;
    }

    public int cooldownTicks(int index) {
        return index >= 0 && index < SKILL_COUNT ? this.cooldowns[index] : 0;
    }

    public static int skillCount() {
        return SKILL_COUNT;
    }
}
