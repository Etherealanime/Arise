package com.allinonemod.sololeveling.client.render;

import com.allinonemod.sololeveling.client.IgrisRenderState;
import com.allinonemod.sololeveling.client.model.IgrisModel;
import com.allinonemod.sololeveling.entity.IgrisEntity;
import com.allinonemod.AllInOneMod;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRenderDispatcher;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;

/**
 * Renderer for Shadow Commander Igris.
 *
 * <p>Client-only: only instantiated by {@link com.allinonemod.sololeveling.client.SoloLevelingClient}.
 * Uses the Fabric 1.21.11 {@code EntityRenderer<Entity, RenderState, Model>} pipeline so the
 * ARISE! phase is copied into a client render state each tick and the model is posed from that
 * state during render.
 *
 * <p>Render code is cleanly separated from the entity: {@link IgrisModel} is the only place the
 * Blender-exported mesh/texture needs to be wired in. Until then the renderer uses a placeholder
 * texture and the model renders nothing (stub).
 *
 * <p>Uses {@link ClientRenderBudget} for soft particle culling when massive armies are on screen.
 */
public class IgrisRenderer extends EntityRenderer<IgrisEntity, IgrisRenderState, IgrisModel<IgrisEntity>> {

    private static final Identifier PLACEHOLDER_TEXTURE = Identifier.of(AllInOneMod.MOD_ID, "textures/entity/igris.png");

    public IgrisRenderer(EntityRenderDispatcher dispatcher) {
        super(dispatcher, new IgrisModel<>(), 0.5f);
    }

    @Override
    public IgrisRenderState createRenderState() {
        return new IgrisRenderState();
    }

    @Override
    public void updateRenderState(IgrisEntity entity, IgrisRenderState state, float tickDelta) {
        super.updateRenderState(entity, state, tickDelta);
        state.arisePhase = entity.getArisePhase();
        state.ariseProgress = entity.getAriseProgress();
    }

    @Override
    public void render(IgrisRenderState state, MatrixStack matrices, VertexConsumerProvider vertexConsumers, int light) {
        ClientRenderBudget.registerEntity();

        // Pose the model from the synced ARISE! state before rendering.
        this.getModel().applyArisePose(state.arisePhase, state.ariseProgress);
        super.render(state, matrices, vertexConsumers, light);
    }

    @Override
    public Identifier getTexture(IgrisEntity entity) {
        // TODO: point this at the Blender-exported texture once solo_leveling_showcase is baked.
        return PLACEHOLDER_TEXTURE;
    }
}
