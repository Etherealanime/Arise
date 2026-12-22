## Description

Briefly describe the changes in this PR.

## Type of Change

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Checklist

- [ ] Asset JSON validation passes (`python scripts/check_assets.py`)
- [ ] All new items/blocks have matching `items/*.json`, `models/item/*.json`, and `lang/en_us.json` entries
- [ ] All new items/blocks are added to the Creative tab (`ItemGroupEvents.modifyItemGroup` in `AllInOneMod.java`)
- [ ] JDK 21 Gradle build compiles (`./gradlew compileJava --stacktrace`)
- [ ] No Modern Minecraft / Peak Horizon references remain in code or resources
- [ ] `fabric.mod.json`, `gradle.properties`, `README.md`, `FRIEND_HANDOFF.md` have consistent versions
- [ ] Dedicated-server safety verified (no client-only classes loaded on server)
- [ ] `main` branch not force-pushed; all work on feature branch

## Testing

- [ ] Tested with Fabric Loader + Fabric API `0.135.1+1.21.11` on Minecraft `1.21.11`
- [ ] Tested keybinds (T/G/H)
- [ ] Tested shadow summoning/despawning (unlimited)
- [ ] Tested render-distance culling/FPS
- [ ] Tested BackpackScreen (27-slot + player inventory UV alignment)
- [ ] Tested ManaPotionItem
- [ ] Tested kasaka_fang drop from Kasaka the Venom-Fanged
- [ ] Tested DungeonGateBlock entry → wave → boss clear → exit/cleanup

## Related Issues

Closes #
