package com.arise.mod.registry;

import com.arise.mod.AriseMod;
import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.minecraft.block.Block;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Arise item registry: gate block items, dungeon keys, hunter weapons and
 * system consumables/tools. Every entry has a matching 1.21.11 item
 * definition ({@code assets/arise/items/<name>.json}), model and language key.
 */
public final class AriseItems {
    private static final Map<String, Item> ALL = new LinkedHashMap<>();

    private AriseItems() {
    }

    public static void register() {
        // Gate block items (translation keys use the block.* prefix).
        for (String gate : AriseBlocks.GATES.keySet()) {
            registerBlockItem(gate, AriseBlocks.GATES.get(gate));
        }

        // Dungeon keys (E-S rank).
        for (String tier : new String[] {"e", "d", "c", "b", "a", "s"}) {
            register("dungeon_key_" + tier, new Item.Settings().maxCount(16).rarity(net.minecraft.util.Rarity.UNCOMMON));
        }

        // Hunter weapons.
        register("kasaka_fang", weapon(1450));
        register("knight_killer", weapon(1200));
        register("baruka_dagger", weapon(900));
        register("demon_king_daggers", weapon(2000));
        register("demon_king_longsword", weapon(2200));
        register("kamish_wrath", weapon(2500));
        register("igris_greatsword", weapon(2400));
        register("broken_hunter_dagger", weapon(250));

        // System tools and consumables.
        register("sprint_tracker_ring", new Item.Settings().maxCount(1));
        register("training_mat", new Item.Settings().maxCount(1));
        register("system_tablet", new Item.Settings().maxCount(1).fireproof());
        register("mana_potion", new Item.Settings().maxCount(16));
        register("system_backpack", new Item.Settings().maxCount(1));
        register("orb_of_avarice", new Item.Settings().maxCount(1).fireproof());
        register("instant_dungeon_key", new Item.Settings().maxCount(16));
        register("elixir_of_life", new Item.Settings().maxCount(8).fireproof());
        register("pov_toggle", new Item.Settings().maxCount(1));
    }

    private static Item.Settings weapon(int durability) {
        return new Item.Settings().maxCount(1).maxDamage(durability).fireproof();
    }

    private static Item register(String name, Item.Settings settings) {
        Identifier id = Identifier.of(AriseMod.MOD_ID, name);
        RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
        Item item = new Item(settings.registryKey(key));
        Registry.register(Registries.ITEM, key, item);
        ALL.put(name, item);
        return item;
    }

    private static Item registerBlockItem(String name, Block block) {
        Identifier id = Identifier.of(AriseMod.MOD_ID, name);
        RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
        Item item = new BlockItem(block, new Item.Settings().useBlockPrefixedTranslationKey().registryKey(key));
        Registry.register(Registries.ITEM, key, item);
        ALL.put(name, item);
        return item;
    }

    /**
     * Add every Arise item to the vanilla creative tabs. In Yarn 1.21.11 the
     * {@code ItemGroups} registry keys are private, so the vanilla keys are
     * rebuilt from {@code RegistryKeys.ITEM_GROUP} + {@code minecraft:<path>}.
     */
    public static void registerCreativeEntries() {
        RegistryKey<ItemGroup> combat = RegistryKey.of(RegistryKeys.ITEM_GROUP, Identifier.ofVanilla("combat"));
        ItemGroupEvents.modifyEntriesEvent(combat).register(entries -> {
            for (String name : new String[] {
                    "kasaka_fang", "knight_killer", "baruka_dagger", "demon_king_daggers",
                    "demon_king_longsword", "kamish_wrath", "igris_greatsword", "broken_hunter_dagger"
            }) {
                entries.add(ALL.get(name));
            }
        });
        RegistryKey<ItemGroup> ingredients = RegistryKey.of(RegistryKeys.ITEM_GROUP, Identifier.ofVanilla("ingredients"));
        ItemGroupEvents.modifyEntriesEvent(ingredients).register(entries -> {
            for (String name : new String[] {
                    "dungeon_key_e", "dungeon_key_d", "dungeon_key_c", "dungeon_key_b", "dungeon_key_a", "dungeon_key_s",
                    "instant_dungeon_key", "orb_of_avarice", "elixir_of_life", "mana_potion"
            }) {
                entries.add(ALL.get(name));
            }
        });
        RegistryKey<ItemGroup> functional = RegistryKey.of(RegistryKeys.ITEM_GROUP, Identifier.ofVanilla("functional_blocks"));
        ItemGroupEvents.modifyEntriesEvent(functional).register(entries -> {
            for (String gate : AriseBlocks.GATES.keySet()) {
                entries.add(ALL.get(gate));
            }
            for (String name : new String[] {
                    "system_tablet", "training_mat", "system_backpack", "pov_toggle", "sprint_tracker_ring"
            }) {
                entries.add(ALL.get(name));
            }
        });
    }

    public static Item get(String name) {
        return ALL.get(name);
    }

    public static Map<String, Item> all() {
        return Collections.unmodifiableMap(ALL);
    }
}
