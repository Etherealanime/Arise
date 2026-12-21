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
 * <p>The budget resets at the start of each render frame via {@link
 * #beginFrame()}. If the entity count exceeds the soft cap, full rendering is
 * throttled but not fully disabled. If the particle budget is exhausted,
 * {@link #spendParticles(int)} returns false and callers should skip particle
 * spawning for the remainder of the frame.
 */
public final class ClientRenderBudget {
    private ClientRenderBudget() {
    }

    private static int entityCount = 0;
    private static int particleBudget = 0;
    private static long lastFrameReset = -1L;
    private static final int MAX_PARTICLES_PER_FRAME = 200;
    private static final int MAX_ENTITIES_TO_RENDER_FULL = 32;

    /** Call at the start of each render frame to reset the budget.
     *  Uses MinecraftClient's frame counter so the budget resets once per
     *  frame regardless of how many client ticks occur between renders.
     */
    public static void beginFrame() {
        MinecraftClient client = MinecraftClient.getInstance();
        long frame = client != null ? client.getFrameCounter() : System.currentTimeMillis();
        if (frame != lastFrameReset) {
            entityCount = 0;
            particleBudget = MAX_PARTICLES_PER_FRAME;
            lastFrameReset = frame;
        }
    }

    /** Register an entity being rendered this frame. */
    public static void registerEntity() {
        entityCount++;
    }

    /** Attempt to spend particles. Returns false if the frame budget is exhausted. */
    public static boolean spendParticles(int count) {
        if (count <= 0) {
            return true;
        }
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
}
