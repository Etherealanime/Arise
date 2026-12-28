package com.arise.mod;

import com.arise.mod.command.AriseCommands;
import com.arise.mod.event.AriseServerEvents;
import com.arise.mod.network.AriseNetworking;
import com.arise.mod.nativebridge.NativeBridge;
import com.arise.mod.registry.AriseAttachments;
import com.arise.mod.registry.AriseBlocks;
import com.arise.mod.registry.AriseEntities;
import com.arise.mod.registry.AriseItems;
import net.fabricmc.api.ModInitializer;
import net.minecraft.util.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Arise main entrypoint (Fabric 1.21.11, Java 21).
 *
 * <p>Java is a thin, high-FPS shell: it registers blocks/items/entities,
 * forwards gameplay requests to the Rust engine ({@code arise_core}, 13 JNI
 * exports) and renders the synced HUD state. All authoritative math lives in
 * Rust - see {@link NativeBridge} and {@code docs/CONTRACT.md}.
 */
public final class AriseMod implements ModInitializer {
    /** Fabric mod id, resource namespace and native library prefix. */
    public static final String MOD_ID = "arise";
    /** Contract version shared by Rust ({@code CONTRACT_VERSION}) and Java. */
    public static final String CONTRACT_VERSION = "1.0.0";
    /** Bedrock parity prefix used in Rust tables. */
    public static final String BEDROCK_PREFIX = "sl:";
    /** Fabric namespace prefix. */
    public static final String FABRIC_PREFIX = "arise:";

    private static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    /** Namespaced identifier under {@code arise:}. */
    public static Identifier id(String path) {
        return Identifier.of(MOD_ID, path);
    }

    /** Shared mod logger. */
    public static Logger logger() {
        return LOGGER;
    }

    @Override
    public void onInitialize() {
        boolean nativeLoaded = NativeBridge.ensureLoaded();
        if (nativeLoaded) {
            LOGGER.info("[arise] {}", NativeBridge.loadMessage());
        } else {
            LOGGER.warn("[arise] {} (expected library '{}', contract {}) - gameplay math stays disabled in degraded mode",
                    NativeBridge.loadMessage(), NativeBridge.LIBRARY_NAME, NativeBridge.CONTRACT_VERSION);
        }

        AriseBlocks.register();
        AriseItems.register();
        AriseEntities.register();
        AriseAttachments.register();
        AriseNetworking.registerPayloadTypes();
        AriseNetworking.registerServerHandlers();
        AriseItems.registerCreativeEntries();
        AriseServerEvents.register();
        AriseCommands.register();

        LOGGER.info("[arise] initialized: blocks={} items={} bosses={} shadows={} mobs={} native={}",
                AriseBlocks.gates().size(),
                AriseItems.all().size(),
                AriseEntities.bossTypes().size(),
                AriseEntities.shadowTypes().size(),
                AriseEntities.mobTypes().size(),
                nativeLoaded);
    }
}
