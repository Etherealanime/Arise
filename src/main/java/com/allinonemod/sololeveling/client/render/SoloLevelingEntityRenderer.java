package com.allinonemod.sololeveling.client.render;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.client.model.PlaceholderModel;
import com.allinonemod.sololeveling.entity.BloodRedIgrisEntity;
import com.allinonemod.sololeveling.entity.GoblinEntity;
import com.allinonemod.sololeveling.entity.KasakaVenomFangEntity;
import com.allinonemod.sololeveling.entity.LycanEntity;
import com.allinonemod.sololeveling.entity.ShadowCorpseEntity;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRenderDispatcher;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;
import net.minecraft.util.Identifier;

/**
 * Generic client renderer for Solo Leveling ranked mobs and the shadow corpse.
 * Each instance returns its own entity-specific texture so that goblin, lycan,
 * kasaka_venom_fang, blood_red_igris, and shadow_corpse each render with their
 * own skin instead of falling back to a shared placeholder.
 *
 * <p>Uses a no-op placeholder model so the game doesn't crash when an entity is
 * spawned; a teammate swaps in the Blender-exported model/texture per entity.
 */
public class SoloLevelingEntityRenderer<T extends Entity>
        extends EntityRenderer<T, EntityRenderState, PlaceholderModel<T>> {

    private static final Identifier GOBLIN_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/goblin.png");
    private static final Identifier LYCAN_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/lycan.png");
    private static final Identifier KASAKA_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/kasaka_venom_fang.png");
    private static final Identifier BLOOD_RED_IGRIS_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/blood_red_igris.png");
    private static final Identifier SHADOW_CORPSE_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/shadow_corpse.png");
    private static final Identifier PLACEHOLDER_TEXTURE =
            Identifier.of(AllInOneMod.MOD_ID, "textures/entity/placeholder.png");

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
        if (entity.getType() == AllInOneMod.GOBLIN) {
            return GOBLIN_TEXTURE;
        }
        if (entity.getType() == AllInOneMod.LYCAN) {
            return LYCAN_TEXTURE;
        }
        if (entity.getType() == AllInOneMod.KASAKA_VENOM_FANG) {
            return KASAKA_TEXTURE;
        }
        if (entity.getType() == AllInOneMod.BLOOD_RED_IGRIS) {
            return BLOOD_RED_IGRIS_TEXTURE;
        }
        if (entity.getType() == AllInOneMod.SHADOW_CORPSE) {
            return SHADOW_CORPSE_TEXTURE;
        }
        return PLACEHOLDER_TEXTURE;
    }
}
