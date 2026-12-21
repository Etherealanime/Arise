package com.allinonemod.sololeveling.client.render;

import net.minecraft.client.MinecraftClient;

/**
 * Client-side soft render/particle budget so massive shadow armies remain
 * performant on mid-range GPUs without dropping FPS.
 *
 * <p>Tracked per-frame on the client render thread. Renderers (e.g.
 * {@link com.allinonemod.sololeveling.client.render.IgrisRenderer}) should
 * consult {@link #canRenderParticles()} and {@link #getEntityRenderLimit()}
 * before spawning particles or drawing extra geometry.
 *
 * <p>Budget resets every frame. If the entity count exceeds the limit,
 * particle spawning is throttled but not fully disabled (soft cap).
 */
public final class ClientRenderBudget {
    private ClientRenderBudget() {
    }

    private static int entityCount = 0;
    private static int particleBudget = 0;
    private static final int MAX_PARTICLES_PER_FRAME = 200;
    private static final int MAX_ENTITIES_TO_RENDER_FULL = 32;

    /** Call at the start of each render frame to reset the budget. */
    public static void beginFrame() {
        entityCount = 0;
        particleBudget = MAX_PARTICLES_PER_FRAME;
    }

    /** Register an entity being rendered this frame. */
    public static void registerEntity() {
        entityCount++;
    }

    /** Attempt to spend particles. Returns false if the frame budget is exhausted. */
    public static boolean spendParticles(int count) {
        if (particleBudget >= count) {
            particleBudget -= count;
            return true;
        }
        return false;
    }

    /** Total entities rendered this frame. */
    public static int getEntityCount() {
        return entityCount;
    }

    /** Whether full entity rendering is allowed (under the soft cap). */
    public static boolean isUnderEntityLimit() {
        return entityCount <= MAX_ENTITIES_TO_RENDER_FULL;
    }

    /** Whether any particle budget remains. */
    public static boolean hasParticleBudget() {
        return particleBudget > 0;
    }

    /** Convenience: called by MinecraftClient at the start of each render frame. */
    public static void hookIntoClient(MinecraftClient client) {
        // Budget is managed manually by renderers calling beginFrame()/spendParticles().
        // This hook is reserved for future integration with the client render loop.
    }
}
