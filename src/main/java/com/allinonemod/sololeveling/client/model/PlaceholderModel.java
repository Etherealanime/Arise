package com.allinonemod.sololeveling.client.model;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;

/**
 * Single no-op model used by all ranked mobs / shadows until Blender-exported
 * meshes are dropped in. Renders nothing (invisible placeholder).
 */
public class PlaceholderModel<T extends Entity> extends EntityModel<T> {
    public PlaceholderModel() {
        super();
    }

    @Override
    public void setAngles(T entity, float limbAngle, float limbDistance,
                          float animationProgress, float headYaw, float headPitch) {
    }

    @Override
    public void render(MatrixStack matrices, VertexConsumerProvider vertices,
                       int light, int overlay, float red, float green, float blue, float alpha) {
        // No geometry yet - Blender mesh goes here.
    }
}
