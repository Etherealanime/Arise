package com.allinonemod.sololeveling.client.render;

import com.allinonemod.sololeveling.client.model.PlaceholderModel;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRenderDispatcher;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;
import net.minecraft.util.Identifier;

/**
 * Generic client renderer for Solo Leveling entities that lack a custom model.
 * Uses a no-op placeholder model so the game doesn't crash when an entity is
 * spawned; a teammate swaps in the Blender-exported model/texture per entity.
 */
public class SoloLevelingEntityRenderer<T extends Entity>
        extends EntityRenderer<T, EntityRenderState, PlaceholderModel<T>> {

    private static final Identifier PLACEHOLDER_TEXTURE =
            Identifier.of("allinonemod", "textures/entity/placeholder.png");

    public SoloLevelingEntityRenderer(EntityRenderDispatcher dispatcher) {
        super(dispatcher, new PlaceholderModel<>(), 0.5f);
    }

    @Override
    public EntityRenderState createRenderState() {
        return new EntityRenderState();
    }

    @Override
    public void render(EntityRenderState state, MatrixStack matrices,
                       VertexConsumerProvider vertices, int light) {
        super.render(state, matrices, vertices, light);
    }

    @Override
    public Identifier getTexture(T entity) {
        return PLACEHOLDER_TEXTURE;
    }
}
