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
        var list = tag.getList(NBT_SHADOWS, 10); // compound list
        for (int i = 0; i < list.size(); i++) {
            NbtCompound e = list.getCompound(i);
            Rank rank = Rank.valueOf(e.getString(NBT_RANK));
            army.add(new ShadowEntry(
                    e.getUuid(NBT_UUID),
                    e.getString(NBT_TYPE),
                    rank,
                    e.getInt(NBT_LEVEL),
                    e.getInt(NBT_XP),
                    e.getInt(NBT_MAX_HEALTH),
                    e.getInt(NBT_ATTACK),
                    e.getBoolean(NBT_SUMMONED)
            ));
        }
    }

    public static void save(ServerPlayerEntity player, NbtCompound tag) {
        List<ShadowEntry> army = ShadowArmy.getArmy(player);
        var list = new net.minecraft.nbt.NbtList();
        for (ShadowEntry e : army) {
            NbtCompound c = new NbtCompound();
            c.putUuid(NBT_UUID, e.uuid());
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
