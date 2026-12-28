package com.arise.mod.client.render;

import com.arise.mod.AriseMod;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.MobEntityRenderer;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.model.EntityModelLayer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.util.Identifier;

/**
 * One shared humanoid renderer for every Arise mob, boss and shadow. It
 * reuses the vanilla 64x64 biped model layout registered under
 * {@link #LAYER} and selects the Bedrock-ported original texture by entity
 * path ({@code textures/entity/<path>.png}). One renderer instance per
 * entity type keeps texture lookup to a field read.
 */
public class AriseHumanoidRenderer<T extends MobEntity>
        extends MobEntityRenderer<T, BipedEntityRenderState, BipedEntityModel<BipedEntityRenderState>> {
    /** Custom model layer so the vanilla player layer is never mutated. */
    public static final EntityModelLayer LAYER = new EntityModelLayer(AriseMod.id("arise_humanoid"), "main");

    private final Identifier texture;

    public AriseHumanoidRenderer(EntityRendererFactory.Context context, String entityPath) {
        super(context, new BipedEntityModel<>(context.getPart(LAYER)), 0.5f);
        this.texture = AriseMod.id("textures/entity/" + entityPath + ".png");
    }

    @Override
    public BipedEntityRenderState createRenderState() {
        return new BipedEntityRenderState();
    }

    @Override
    public void updateRenderState(T entity, BipedEntityRenderState state, float delta) {
        super.updateRenderState(entity, state, delta);
        BipedEntityRenderer.updateBipedRenderState(entity, state, delta, this.itemModelResolver);
    }

    @Override
    public Identifier getTexture(BipedEntityRenderState state) {
        return this.texture;
    }
}
