package com.allinonemod.sololeveling.client;

import com.allinonemod.sololeveling.entity.IgrisEntity;
import net.minecraft.client.render.entity.state.EntityRenderState;

/**
 * Client-side render state for Igris.
 *
 * <p>Holds the ARISE! phase and progress copied from the server entity each tick so the
 * client renderer can pose the model without reaching across the logical sides. This keeps
 * the render path cleanly separated from the entity logic.
 */
public class IgrisRenderState extends EntityRenderState {
    public IgrisEntity.ArisePhase arisePhase = IgrisEntity.ArisePhase.IDLE;
    public float ariseProgress = 0.0f;
}
