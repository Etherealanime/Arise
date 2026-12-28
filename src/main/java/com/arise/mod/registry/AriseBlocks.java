package com.arise.mod.registry;

import com.arise.mod.AriseMod;
import com.arise.mod.block.DungeonGateBlock;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/** Dungeon Gate blocks ({@code e_gate} .. {@code s_gate}). */
public final class AriseBlocks {
    public static final Map<String, DungeonGateBlock> GATES = new LinkedHashMap<>();

    private AriseBlocks() {
    }

    public static void register() {
        registerGate("e_gate", "E");
        registerGate("d_gate", "D");
        registerGate("c_gate", "C");
        registerGate("b_gate", "B");
        registerGate("a_gate", "A");
        registerGate("s_gate", "S");
    }

    private static DungeonGateBlock registerGate(String name, String tier) {
        Identifier id = Identifier.of(AriseMod.MOD_ID, name);
        RegistryKey<Block> key = RegistryKey.of(RegistryKeys.BLOCK, id);
        AbstractBlock.Settings settings = AbstractBlock.Settings.create()
                .strength(3.0f, 1200.0f)
                .luminance(state -> 9)
                .registryKey(key);
        DungeonGateBlock block = new DungeonGateBlock(settings, tier);
        Registry.register(Registries.BLOCK, key, block);
        GATES.put(name, block);
        return block;
    }

    public static Map<String, DungeonGateBlock> gates() {
        return Collections.unmodifiableMap(GATES);
    }
}
