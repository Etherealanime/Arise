package com.allinonemod.sololeveling.network;

import com.allinonemod.AllInOneMod;
import com.allinonemod.sololeveling.rank.Rank;
import com.allinonemod.sololeveling.shadow.ShadowEntry;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Registry of all Solo Leveling custom payloads (C2S and S2C).
 *
 * <p>Codecs for C2S payloads are registered via {@link #registerC2s(PayloadTypeRegistry)}
 * using {@code PayloadTypeRegistry.playC2S()}. Codecs for S2C payloads are
 * registered via {@link #registerS2s(PayloadTypeRegistry)} using
 * {@code PayloadTypeRegistry.playS2C()}. Both must be called on both logical
 * sides so each side can encode or decode the payloads it needs to handle.
 *
 * <p>All registrations must happen exactly once per side to avoid
 * "Duplicate payload type registered" errors.
 */
public final class ModPayloads {
    private ModPayloads() {
    }

    /* =====================================================================
     * C2S payloads (client → server)
     * ===================================================================== */

    /** T key — open the System Tablet screen. No payload data. */
    public record OpenTabletPayload() implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<OpenTabletPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "open_tablet"));
        public static final PacketCodec<RegistryByteBuf, OpenTabletPayload> CODEC = new PacketCodec<RegistryByteBuf, OpenTabletPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, OpenTabletPayload value) {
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

    /* =====================================================================
     * S2C payloads (server → client) — state sync
     * ===================================================================== */

    /**
     * Syncs the player's progression state from server to client so
     * {@link com.allinonemod.sololeveling.client.screen.SystemScreen} never
     * shows stale or server-only values.
     */
    public record SyncPlayerStatePayload(
            int level,
            long xp,
            int mana,
            int maxMana,
            int fatigue,
            int str, int agi, int vit, int int_, int per,
            int unspent
    ) implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<SyncPlayerStatePayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "sync_player_state"));
        public static final PacketCodec<RegistryByteBuf, SyncPlayerStatePayload> CODEC = new PacketCodec<RegistryByteBuf, SyncPlayerStatePayload>() {
            @Override
            public void encode(RegistryByteBuf buf, SyncPlayerStatePayload value) {
                buf.writeInt(value.level());
                buf.writeLong(value.xp());
                buf.writeInt(value.mana());
                buf.writeInt(value.maxMana());
                buf.writeInt(value.fatigue());
                buf.writeInt(value.str());
                buf.writeInt(value.agi());
                buf.writeInt(value.vit());
                buf.writeInt(value.int_());
                buf.writeInt(value.per());
                buf.writeInt(value.unspent());
            }

            @Override
            public SyncPlayerStatePayload decode(RegistryByteBuf buf) {
                return new SyncPlayerStatePayload(
                        buf.readInt(), buf.readLong(), buf.readInt(), buf.readInt(), buf.readInt(),
                        buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(),
                        buf.readInt()
                );
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /**
     * Syncs a single shadow army entry from server to client.
     * Sent when shadows are added, summoned/dismissed, or leveled.
     */
    public record SyncShadowEntryPayload(
            UUID uuid,
            String entityType,
            String rank,
            int level,
            int xp,
            int maxHealth,
            int attackDamage,
            boolean summoned
    ) implements CustomPayload {
        /** Convert this payload into a common {@link ShadowEntry}. */
        public ShadowEntry toShadowEntry() {
            return new ShadowEntry(
                    uuid,
                    entityType,
                    Rank.valueOf(rank),
                    level,
                    xp,
                    maxHealth,
                    attackDamage,
                    summoned
            );
        }
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<SyncShadowEntryPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "sync_shadow_entry"));
        public static final PacketCodec<RegistryByteBuf, SyncShadowEntryPayload> CODEC = new PacketCodec<RegistryByteBuf, SyncShadowEntryPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, SyncShadowEntryPayload value) {
                buf.writeUuid(value.uuid());
                buf.writeString(value.entityType());
                buf.writeString(value.rank());
                buf.writeInt(value.level());
                buf.writeInt(value.xp());
                buf.writeInt(value.maxHealth());
                buf.writeInt(value.attackDamage());
                buf.writeBoolean(value.summoned());
            }

            @Override
            public SyncShadowEntryPayload decode(RegistryByteBuf buf) {
                return new SyncShadowEntryPayload(
                        buf.readUuid(), buf.readString(), buf.readString(),
                        buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(), buf.readBoolean()
                );
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /** Clears the client-side shadow army before a full resync. */
    public record SyncShadowArmyClearPayload() implements CustomPayload {
        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<SyncShadowArmyClearPayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "sync_shadow_army_clear"));
        public static final PacketCodec<RegistryByteBuf, SyncShadowArmyClearPayload> CODEC = new PacketCodec<RegistryByteBuf, SyncShadowArmyClearPayload>() {
            @Override
            public void encode(RegistryByteBuf buf, SyncShadowArmyClearPayload value) {
            }

            @Override
            public SyncShadowArmyClearPayload decode(RegistryByteBuf buf) {
                return new SyncShadowArmyClearPayload();
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /**
     * A pageable batch of shadow army entries. Sent in sequence so massive
     * armies don't saturate a single packet. Pages arrive in order; the final
     * page has {@code isFinal == true}.
     */
    public record SyncShadowArmyPagePayload(
            int pageIndex,
            int totalPages,
            boolean isFinal,
            java.util.List<ShadowEntryPayload> entries
    ) implements CustomPayload {
        public record ShadowEntryPayload(
                UUID uuid,
                String entityType,
                String rank,
                int level,
                int xp,
                int maxHealth,
                int attackDamage,
                boolean summoned
        ) {
            public ShadowEntry toShadowEntry() {
                return new ShadowEntry(
                        uuid, entityType, Rank.valueOf(rank),
                        level, xp, maxHealth, attackDamage, summoned
                );
            }
        }

        public static final net.fabricmc.fabric.api.networking.v1.PayloadType<SyncShadowArmyPagePayload> ID =
                new net.fabricmc.fabric.api.networking.v1.PayloadType<>(Identifier.of(AllInOneMod.MOD_ID, "sync_shadow_army_page"));

        public static final PacketCodec<RegistryByteBuf, SyncShadowArmyPagePayload> CODEC = new PacketCodec<RegistryByteBuf, SyncShadowArmyPagePayload>() {
            @Override
            public void encode(RegistryByteBuf buf, SyncShadowArmyPagePayload value) {
                buf.writeInt(value.pageIndex());
                buf.writeInt(value.totalPages());
                buf.writeBoolean(value.isFinal());
                buf.writeInt(value.entries().size());
                for (ShadowEntryPayload e : value.entries()) {
                    buf.writeUuid(e.uuid());
                    buf.writeString(e.entityType());
                    buf.writeString(e.rank());
                    buf.writeInt(e.level());
                    buf.writeInt(e.xp());
                    buf.writeInt(e.maxHealth());
                    buf.writeInt(e.attackDamage());
                    buf.writeBoolean(e.summoned());
                }
            }

            @Override
            public SyncShadowArmyPagePayload decode(RegistryByteBuf buf) {
                int pageIndex = buf.readInt();
                int totalPages = buf.readInt();
                boolean isFinal = buf.readBoolean();
                int count = buf.readInt();
                java.util.List<ShadowEntryPayload> entries = new java.util.ArrayList<>(count);
                for (int i = 0; i < count; i++) {
                    entries.add(new ShadowEntryPayload(
                            buf.readUuid(), buf.readString(), buf.readString(),
                            buf.readInt(), buf.readInt(), buf.readInt(), buf.readInt(), buf.readBoolean()
                    ));
                }
                return new SyncShadowArmyPagePayload(pageIndex, totalPages, isFinal, entries);
            }
        };

        public static void register(PayloadTypeRegistry<?> registry) {
            registry.register(ID, CODEC);
        }
    }

    /* =====================================================================
     * Registration entry points
     * ===================================================================== */

    /** Register all C2S payload codecs. Call once per side. */
    public static void registerC2s(PayloadTypeRegistry<?> registry) {
        OpenTabletPayload.register(registry);
        SummonShadowPayload.register(registry);
        ExtractShadowPayload.register(registry);
        AllocateStatPayload.register(registry);
    }

    /** Register all S2C payload codecs. Call once per side. */
    public static void registerS2s(PayloadTypeRegistry<?> registry) {
        SyncPlayerStatePayload.register(registry);
        SyncShadowEntryPayload.register(registry);
        SyncShadowArmyClearPayload.register(registry);
        SyncShadowArmyPagePayload.register(registry);
    }
}
