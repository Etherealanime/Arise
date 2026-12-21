package com.allinonemod.sololeveling.client.model;

import com.allinonemod.sololeveling.client.IgrisRenderState;
import com.allinonemod.sololeveling.entity.IgrisEntity;
import com.allinonemod.sololeveling.entity.IgrisEntity.ArisePhase;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;

/**
 * Placeholder entity model for Shadow Commander Igris.
 *
 * <p>This is a <b>deliberate stub</b>. It currently renders nothing meaningful; it exists to
 * define where the Blender-exported mesh/texture will be wired in. When the final
 * {@code solo_leveling_showcase.glb / .blend} mesh is available, replace this class's {@link
 * #applyArisePose} and {@link #render} with the exported model parts and texture, then point
 * {@link IgrisRenderer#getTexture} at the exported texture.
 *
 * <p>Client-only: only instantiated by {@link com.allinonemod.sololeveling.client.SoloLevelingClient},
 * never on a dedicated server.
 */
public class IgrisModel extends EntityModel<IgrisEntity> {
    public IgrisModel() {
        super();
    }

    /**
     * Poses the model according to the current ARISE! phase and progress (0.0 - 1.0).
     *
     * <p>TODO: pose the Blender-exported ModelParts here. Example mapping:
     * <ul>
     *   <li>ANTICIPATION -> crouch the body, raise the arms</li>
     *   <li>COMMAND_SNAP -> sharp snap to attention</li>
     *   <li>DETONATION -> recoil backward</li>
     *   <li>SHADOW_EXTRACTION -> rise out of the shadow portal</li>
     *   <li>STABILIZATION -> settle into the idle guardian pose</li>
     * </ul>
     */
    public void applyArisePose(ArisePhase phase, float progress) {
        // No model parts yet - this is where the Blender-exported mesh gets posed.
        // Kept empty on purpose so no stub geometry is shipped in place of the real asset.
    }

    @Override
    public void setAngles(IgrisEntity entity, float limbAngle, float limbDistance,
                          float animationProgress, float headYaw, float headPitch) {
        // Drive the pose from the entity's ARISE! state (synced via IgrisRenderState).
        applyArisePose(entity.getArisePhase(), entity.getAriseProgress());
    }

    @Override
    public void render(MatrixStack matrices, VertexConsumerProvider vertexConsumers,
                       int light, int overlay, float red, float green, float blue, float alpha) {
        // TODO: render the Blender-exported mesh here (root part children + texture).
        // Currently a no-op stub so Igris is invisible until the .glb/.blend asset is dropped in.
    }
}
