# All-in-One Mod — Fabric 1.21.11 (Java 21)

Combines **all 3 projects into one single Fabric `1.21.11` mod**:
1. **Solo Leveling:** `kasaka_fang`, `training_mat`, `sprint_tracker_ring`, `system_tablet` (Status Window + Sneak to **ARISE! Shadow Commander Igris**), `[SYSTEM]` Leveling HUD & passive buffs.
2. **Modern Minecraft:** Tiered Jetpacks (`copper` → `iron` → `gold` → `netherite` → `star` **Mach Unit** with `km/h | M | ALT | OVERDRIVE` HUD + cloud/end-rod vapor cone + smooth glide landing), Fuel items (`Blaze Powder`, `Magma Block`, `Nether Star`), Tiered Night Vision Caps, Iron Man Leggings & Boots + `[JARVIS]` HUD, and `boat_paddle`.
3. **Peak Horizon:** Embedded `data/minecraft/dimension_type/overworld.json` raising Overworld build height all the way to **`Y = 960`** (`min_y: -64, height: 1024`) — **no separate datapack required!**

## How to Build & Play
1. Install **Java 21 (JDK)** and **Gradle** (or open this folder in IntelliJ IDEA).
2. Run inside this folder:
   ```bash
   gradle build
   ```
3. Copy `build/libs/all-in-one-fabric-1.21.11-1.0.0.jar` AND **Fabric API (`1.21.11`)** into `.minecraft/mods/`.
4. Launch Minecraft **`1.21.11`** with **Fabric Loader**!
