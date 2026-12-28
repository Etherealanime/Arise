package com.arise.mod.registry;

import com.arise.mod.AriseMod;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.nbt.NbtCompound;

/**
 * Persistent per-player attachment holding Arise progression (level, XP,
 * upgrades, shadow roster and skill cooldown timestamps). Only values are
 * stored here; every derived number is computed by the Rust engine.
 */
public final class AriseAttachments {
    /** Persistent player progress; Fabric writes it into the player data file. */
    public static final AttachmentType<NbtCompound> PLAYER_PROGRESS = AttachmentRegistry.createPersistent(
            AriseMod.id("player_progress"), NbtCompound.CODEC);

    private AriseAttachments() {
    }

    /** Force class initialisation during mod startup. */
    public static void register() {
        // Referencing PLAYER_PROGRESS above triggers the static initialiser.
    }
}
