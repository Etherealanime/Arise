package com.allinonemod.sololeveling.entity;

import com.allinonemod.sololeveling.rank.Rank;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Temporary "Shadow Corpse" extraction marker left in the world when a player
 * defeats an eligible ranked mob/boss.
 *
 * <p>It lingers for a short window, emits dark particles, and tracks how many
 * Shadow Extraction attempts remain. Interacting with it (system_tablet or
 * dedicated keybind) consumes an attempt and, on success, adds the shadow to
 * the player's {@link com.allinonemod.sololeveling.shadow.ShadowArmy}.
 */
public class ShadowCorpseEntity extends Entity {
    private static final Logger LOGGER = LoggerFactory.getLogger("allinonemod");
    private static final TrackedData<Integer> ATTEMPTS = DataTracker.registerData(
            ShadowCorpseEntity.class, TrackedDataHandlerRegistry.INTEGER);
    private static final TrackedData<String> RANK = DataTracker.registerData(
            ShadowCorpseEntity.class, TrackedDataHandlerRegistry.STRING);
    private static final TrackedData<String> SOURCE = DataTracker.registerData(
            ShadowCorpseEntity.class, TrackedDataHandlerRegistry.STRING);
    private static final TrackedData<String> OWNER = DataTracker.registerData(
            ShadowCorpseEntity.class, TrackedDataHandlerRegistry.STRING);

    private int ticksAlive;
    public static final int LIFETIME_TICKS = 600; // 30 seconds

    public ShadowCorpseEntity(EntityType<? extends Entity> type, World world) {
        super(type, world);
    }

    public void init(Rank rank, String sourceType, String ownerUuid) {
        this.dataTracker.set(ATTEMPTS, rank.maxExtractionAttempts);
        this.dataTracker.set(RANK, rank.name());
        this.dataTracker.set(SOURCE, sourceType);
        this.dataTracker.set(OWNER, ownerUuid);
    }

    @Override
    protected void initDataTracker(DataTracker.Builder builder) {
        builder.add(ATTEMPTS, 3);
        builder.add(RANK, "E");
        builder.add(SOURCE, "");
        builder.add(OWNER, "");
    }

    @Override
    public void tick() {
        super.tick();
        ticksAlive++;
        ServerWorld sw = (ServerWorld) getEntityWorld();
        // Dark extraction particles drift upward from the corpse.
        sw.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + 0.5, getZ(), 1, 0.1, 0.2, 0.1, 0.02);
        if (ticksAlive >= LIFETIME_TICKS) {
            discard();
        }
    }

    public int getAttemptsLeft() {
        return dataTracker.get(ATTEMPTS);
    }

    public boolean consumeAttempt() {
        int cur = dataTracker.get(ATTEMPTS);
        if (cur <= 0) return false;
        dataTracker.set(ATTEMPTS, cur - 1);
        return true;
    }

    public Rank getRank() {
        return Rank.valueOf(dataTracker.get(RANK));
    }

    public String getSourceType() {
        return dataTracker.get(SOURCE);
    }

    public String getOwnerUuid() {
        return dataTracker.get(OWNER);
    }

    @Override
    public void readCustomData(ReadView tag) {
        ticksAlive = tag.getInt("TicksAlive", 0);
        dataTracker.set(ATTEMPTS, tag.getInt("Attempts", rank.maxExtractionAttempts));
        dataTracker.set(RANK, tag.getString("Rank", "E"));
        dataTracker.set(SOURCE, tag.getString("Source", ""));
        dataTracker.set(OWNER, tag.getString("Owner", ""));
    }

    @Override
    public void writeCustomData(WriteView tag) {
        tag.putInt("TicksAlive", ticksAlive);
        tag.putInt("Attempts", dataTracker.get(ATTEMPTS));
        tag.putString("Rank", dataTracker.get(RANK));
        tag.putString("Source", dataTracker.get(SOURCE));
        tag.putString("Owner", dataTracker.get(OWNER));
    }

    /** Register this entity type. Call from AllInOneMod.onInitialize. */
    public static void register() {
        // EntityType is built and registered in AllInOneMod via the shared builder.
    }

    public static Identifier id() {
        return Identifier.of("allinonemod", "shadow_corpse");
    }
}
