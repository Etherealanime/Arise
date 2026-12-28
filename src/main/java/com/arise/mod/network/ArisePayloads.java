package com.arise.mod.network;

import com.arise.mod.AriseMod;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;

/**
 * Minimal custom payloads between the client shell and the server shell.
 * Both are tiny fixed-shape records encoded with primitive reads/writes; no
 * world state travels in bulk and no JSON is sent over the wire.
 */
public final class ArisePayloads {
    private ArisePayloads() {
    }

    /** Client → server intent: {@code action} = {@code skill}, {@code summon} or {@code sync}. */
    public record ActionPayload(String action, String arg) implements CustomPayload {
        public static final CustomPayload.Id<ActionPayload> ID =
                new CustomPayload.Id<>(AriseMod.id("action"));

        public static final PacketCodec<RegistryByteBuf, ActionPayload> CODEC =
                new PacketCodec<RegistryByteBuf, ActionPayload>() {
                    @Override
                    public ActionPayload decode(RegistryByteBuf buf) {
                        return new ActionPayload(buf.readString(24), buf.readString(64));
                    }

                    @Override
                    public void encode(RegistryByteBuf buf, ActionPayload value) {
                        buf.writeString(value.action() == null ? "" : value.action(), 24);
                        buf.writeString(value.arg() == null ? "" : value.arg(), 64);
                    }
                };

        @Override
        public CustomPayload.Id<? extends CustomPayload> getId() {
            return ID;
        }
    }

    /**
     * Server → client HUD snapshot. Sent only when progression, shadows or
     * cooldowns change (never per tick).
     */
    public record SyncStatePayload(
            int level,
            int xp,
            int threshold,
            int upgrades,
            int shadows,
            int shadowCap,
            int mana,
            int maxMana,
            boolean nativeLoaded,
            String nativeStatus,
            String cooldowns) implements CustomPayload {

        public static final CustomPayload.Id<SyncStatePayload> ID =
                new CustomPayload.Id<>(AriseMod.id("sync_state"));

        public static final PacketCodec<RegistryByteBuf, SyncStatePayload> CODEC =
                new PacketCodec<RegistryByteBuf, SyncStatePayload>() {
                    @Override
                    public SyncStatePayload decode(RegistryByteBuf buf) {
                        return new SyncStatePayload(
                                buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(),
                                buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(),
                                buf.readBoolean(), buf.readString(200), buf.readString(128));
                    }

                    @Override
                    public void encode(RegistryByteBuf buf, SyncStatePayload value) {
                        buf.writeInt(value.level());
                        buf.writeInt(value.xp());
                        buf.writeInt(value.threshold());
                        buf.writeInt(value.upgrades());
                        buf.writeInt(value.shadows());
                        buf.writeInt(value.shadowCap());
                        buf.writeInt(value.mana());
                        buf.writeInt(value.maxMana());
                        buf.writeBoolean(value.nativeLoaded());
                        buf.writeString(trim(value.nativeStatus(), 200), 200);
                        buf.writeString(trim(value.cooldowns(), 128), 128);
                    }
                };

        private static String trim(String text, int max) {
            if (text == null) {
                return "";
            }
            return text.length() <= max ? text : text.substring(0, max);
        }

        @Override
        public CustomPayload.Id<? extends CustomPayload> getId() {
            return ID;
        }
    }
}
