package com.allinonemod.sololeveling.shadow;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.network.ServerPlayerEntity;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * NBT serialisation helpers for {@link ShadowArmy}.
 *
 * <p>Wire these into {@code ServerPlayerEvents.LOGIN} (load) and
 * {@code ServerPlayerEvents.LOGOUT} (save) so shadows persist across sessions.
 */
public final class PlayerShadowData {
    private static final String NBT_SHADOWS = "SoloLevelingShadows";
    private static final String NBT_UUID = "Uuid";
    private static final String NBT_TYPE = "Type";
    private static final String NBT_RANK = "Rank";
    private static final String NBT_LEVEL = "Level";
    private static final String NBT_XP = "Xp";
    private static final String NBT_MAX_HEALTH = "MaxHealth";
    private static final String NBT_ATTACK = "AttackDamage";
    private static final String NBT_SUMMONED = "Summoned";

    private PlayerShadowData() {
    }

    public static void load(ServerPlayerEntity player, NbtCompound tag) {
        if (!tag.contains(NBT_SHADOWS)) {
            return;
        }
        List<ShadowEntry> army = ShadowArmy.getArmy(player);
        army.clear();
        var list = tag.getListOrEmpty(NBT_SHADOWS); // compound list
        for (int i = 0; i < list.size(); i++) {
            NbtCompound e = list.getCompound(i);
            long most = e.getLong(NBT_UUID + "Most", 0L);
            long least = e.getLong(NBT_UUID + "Least", 0L);
            java.util.UUID uuid = new java.util.UUID(most, least);
            Rank rank = Rank.valueOf(e.getString(NBT_RANK, "E"));
            army.add(new ShadowEntry(
                    uuid,
                    e.getString(NBT_TYPE, ""),
                    rank,
                    e.getInt(NBT_LEVEL, 1),
                    e.getInt(NBT_XP, 0),
                    e.getInt(NBT_MAX_HEALTH, rank.baseHealth()),
                    e.getInt(NBT_ATTACK, 4),
                    e.getBoolean(NBT_SUMMONED, false)
            ));
        }
    }

    public static void save(ServerPlayerEntity player, NbtCompound tag) {
        List<ShadowEntry> army = ShadowArmy.getArmy(player);
        var list = new net.minecraft.nbt.NbtList();
        for (ShadowEntry e : army) {
            NbtCompound c = new NbtCompound();
            c.putLong(NBT_UUID + "Most", e.uuid().getMostSignificantBits());
            c.putLong(NBT_UUID + "Least", e.uuid().getLeastSignificantBits());
            c.putString(NBT_TYPE, e.entityType());
            c.putString(NBT_RANK, e.rank().name());
            c.putInt(NBT_LEVEL, e.level());
            c.putInt(NBT_XP, e.xp());
            c.putInt(NBT_MAX_HEALTH, e.maxHealth());
            c.putInt(NBT_ATTACK, e.attackDamage());
            c.putBoolean(NBT_SUMMONED, e.summoned());
            list.add(c);
        }
        tag.put(NBT_SHADOWS, list);
    }
}
