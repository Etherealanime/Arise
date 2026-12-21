package com.allinonemod.sololeveling.rank;

/**
 * Mob/boss rank. Drives health scaling, loot quality, extraction eligibility
 * and the number of Shadow Extraction attempts allowed per corpse.
 */
public enum Rank {
    E(1, 1.00f, 3, false),
    D(2, 1.25f, 3, false),
    C(3, 1.50f, 3, false),
    B(4, 1.75f, 3, false),
    A(5, 2.00f, 2, true),
    S(6, 2.50f, 2, true);

    public final int tier;
    public final float healthMultiplier;
    public final int maxExtractionAttempts;
    public final boolean isBoss;

    Rank(int tier, float healthMultiplier, int maxExtractionAttempts, boolean isBoss) {
        this.tier = tier;
        this.healthMultiplier = healthMultiplier;
        this.maxExtractionAttempts = maxExtractionAttempts;
        this.isBoss = isBoss;
    }

    public int baseHealth() {
        return switch (this) {
            case E -> 20;
            case D -> 35;
            case C -> 60;
            case B -> 100;
            case A -> 180;
            case S -> 320;
        };
    }
}
