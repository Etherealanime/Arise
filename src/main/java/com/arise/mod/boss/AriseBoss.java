package com.arise.mod.boss;

/**
 * Marker implemented by every Arise boss mob. Phase state is stored on the
 * entity; the decision of when to flip from phase 1 to phase 2 is made by the
 * Rust engine ({@code arise.combat.v1} op {@code boss_phase}) so the
 * Bedrock {@code sl:phase_transition} semantics (strict HP &lt; 30%, dead
 * bosses never transition, idempotent once phase 2) hold on Fabric too.
 */
public interface AriseBoss {
    /** Canonical Bedrock parity id, e.g. {@code sl:igris}. */
    String ariseBossId();

    /** Current phase: 1 or 2. */
    int arisePhase();

    /** Set the phase; phase 2 is terminal (idempotent). */
    void ariseSetPhase(int phase);
}
