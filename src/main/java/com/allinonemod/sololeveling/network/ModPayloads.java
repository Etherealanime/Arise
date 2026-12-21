package com.allinonemod.sololeveling.network;

import com.allinonemod.AllInOneMod;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import java.util.UUID;

/**
 * Registry of all Solo Leveling client-to-server (C2S) custom payloads.
 *
 * <p>Payloads are registered on both sides (client and server) during mod init
 * via {@link #registerC2s(PayloadTypeRegistry)}. Server-side handlers live in
 * {@link PacketHandlers}; client-side send helpers live in {@link ClientNetwork}.
 *
 * <p>Note: if {@code RegistryByteBuf#writeUuid/readUuid} or
 * {@code PacketCodec} anonymous implementations are unavailable in a specific
 * Fabric API patch, replace with {@code PacketCodec.tuple(...)} /
 * {@code PacketCodecs.uuid()}.
 */
public final class ModPayloads {
    private ModPayloads() {
    }

    /** T key — open the System Tablet screen. No payload data. */
    public record OpenTabletPayload() implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<OpenTabletPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "open_tablet"));
        public static final PacketCodec<RegistryByteBuf, OpenTabletPayload> CODEC = new PacketCodec<RegistryByteBuf, OpenTabletPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, OpenTabletPayload value) {
                // no data to write
            }

            @Override
            public OpenTabletPayload decode(RegistryByteBuf buf) {
                return new OpenTabletPayload();
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /** G key — summon or dismiss a shadow by UUID. */
    public record SummonShadowPayload(UUID shadowUuid) implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<SummonShadowPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "summon_shadow"));
        public static final PacketCodec<RegistryByteBuf, SummonShadowPayload> CODEC = new PacketCodec<RegistryByteBuf, SummonShadowPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, SummonShadowPayload value) {
                buf.writeUuid(value.shadowUuid());
            }

            @Override
            public SummonShadowPayload decode(RegistryByteBuf buf) {
                return new SummonShadowPayload(buf.readUuid());
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /** H key — attempt Shadow Extraction on a nearby ShadowCorpseEntity. */
    public record ExtractShadowPayload(int corpseX, int corpseY, int corpseZ) implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<ExtractShadowPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "extract_shadow"));
        public static final PacketCodec<RegistryByteBuf, ExtractShadowPayload> CODEC = new PacketCodec<RegistryByteBuf, ExtractShadowPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, ExtractShadowPayload value) {
                buf.writeInt(value.corpseX());
                buf.writeInt(value.corpseY());
                buf.writeInt(value.corpseZ());
            }

            @Override
            public ExtractShadowPayload decode(RegistryByteBuf buf) {
                return new ExtractShadowPayload(buf.readInt(), buf.readInt(), buf.readInt());
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /** System Screen — allocate one unspent stat point to a stat index (0=STR..4=PER). */
    public record AllocateStatPayload(int statIndex) implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<AllocateStatPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "allocate_stat"));
        public static final PacketCodec<RegistryByteBuf, AllocateStatPayload> CODEC = new PacketCodec<RegistryByteBuf, AllocateStatPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, AllocateStatPayload value) {
                buf.writeInt(value.statIndex());
            }

            @Override
            public AllocateStatPayload decode(RegistryByteBuf buf) {
                return new AllocateStatPayload(buf.readInt());
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /** Register all C2S payload types. Call once from mod init. */
    public static void registerC2s(PayloadTypeRegistry<?> registry) {
        OpenTabletPayload.register(registry);
        SummonShadowPayload.register(registry);
        ExtractShadowPayload.register(registry);
        AllocateStatPayload.register(registry);
    }
}
