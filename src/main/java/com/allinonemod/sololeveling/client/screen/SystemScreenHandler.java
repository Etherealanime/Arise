package com.allinonemod.sololeveling.client.screen;

import com.allinonemod.AllInOneMod;
import net.fabricmc.fabric.api.client.screenhandler.v1.ScreenHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.ScreenHandlerContext;
import net.minecraft.screen.ScreenHandlerType;
import net.minecraft.util.Identifier;

/**
 * Screen handler for the Jinwoo's System tablet UI.
 *
 * <p>Registered on the client only. The server-side inventory (backpack slots,
 * shadow army list) is stubbed; a teammate should bind real slots here.
 */
public class SystemScreenHandler extends ScreenHandler {
    public static final ScreenHandlerType<SystemScreenHandler> TYPE =
            ScreenHandlerRegistry.registerSimple(new Identifier(AllInOneMod.MOD_ID, "system_tablet"),
                    SystemScreenHandler::new);

    public SystemScreenHandler(int syncId, ScreenHandlerContext context) {
        super(TYPE, syncId);
        // TODO: add player inventory + backpack/shadow-army slots.
    }

    @Override
    public boolean canUse(PlayerEntity player) {
        return true;
    }
}
