# Friend Handoff — `Arise` (feat/arise-1.21.11-rust)

**Repo:** `https://github.com/Etherealanime/Arise`  
**Branch:** `feat/arise-1.21.11-rust`  
**Base:** `main` (`13d1a93`)  
**Pack:** Fabric 1.21.11 mod + Rust engine (`arise_core` cdylib + `arise-validator` CLI)  
**Bedrock reference:** `C:\Users\Satyam Kumar\AllInOne_Bedrock` (read-only; never modify `PeakHorizon_*` / `SuperBoats_*`)

---

## Status

- Branch `feat/arise-1.21.11-rust` created from `origin/feat/solo-leveling-build` (`e39886d`).
- All legacy `allinonemod`/`sololeveling`/1.20.2/Java 17 references removed from the active build.
- `gradle.properties`, `build.gradle`, `settings.gradle`, `fabric.mod.json`, mixins, `pack.mcmeta` updated to `arise` / Java 21 / 1.21.11.
- Rust engine complete and green: `cargo test --offline` 51 passed / 0 failed; `cargo build --release --offline` built `arise_core.dll` + `arise-validator.exe`.
- Java 21 Fabric shell compiles: `gradle compileJava --offline` BUILD SUCCESSFUL.
- `gradle build --offline` BUILD SUCCESSFUL (after one online run to populate remapJar cache); `arise_core.dll` bundled into `natives/windows-x86_64/`.
- `arise-validator.exe fabric .` → EXIT=0; `arise-validator.exe all .` → EXIT=0.
- `arise-validator.exe all "<AllInOne_Bedrock>"` → EXIT=0 (scripts=20, Bedrock parity).
- `.\scripts\check-java.ps1` → EXIT=0 (196 loaded + 30 degraded JNI checks).
- `git status` clean; 0 diffs in `PeakHorizon_*`/`SuperBoats_*`.

---

## Build environment (this PC)

- JDK 21: `C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot`
- Gradle 9.9.4: `C:\gradle\gradle-9.9.4\bin\gradle.bat` (wrapper generated: `gradlew`)
- Loom 1.14.10, Yarn 1.21.11, Fabric API `0.135.1+1.21.11`, Fabric Loader `0.16.10`
- Loom caches populated → `--offline` builds work.

### Build commands

```powershell
$env:JAVA_HOME="C:\Users\Satyam Kumar\AppData\Local\Programs\Microsoft\jdk-21.0.13.103-hotspot"
$env:Path="$env:JAVA_HOME\bin;$env:Path"

./gradlew compileJava --offline
./gradlew build --offline
cd rust; cargo build --release --offline; cargo test --offline
.\rust\target\release\arise-validator.exe all .
.\scripts\check-java.ps1
```

**Offline build blocker:** first `gradle build --offline` before any online run fails `remapJar`
(LWJGL natives jars not in cache). Run `gradle build` online once, then `--offline` works.
`gradle compileJava --offline` always works.

---

## Branch / PR workflow

Coordinate with Shivam/Pancham via feature branches/PRs; no cross-PC writes.

```powershell
# Push the feature branch:
git push origin feat/arise-1.21.11-rust

# Open a PR against `main` on GitHub. PR body: files changed, parity map,
# Java 21 vs Rust ownership (13 JNI exports + catch_unwind), Pinterest asset plan,
# optimization notes, build/test/Loom status, branch/PR link.

# Before merging confirm:
git status                          # clean
git diff origin/main -- PeakHorizon_* SuperBoats_*   # empty (0 diffs)
```

---

## What was verified

| Check | Result |
|-------|--------|
| `cargo test --offline` | 51 passed, 0 failed |
| `cargo build --release --offline` | `arise_core.dll` + `arise-validator.exe` |
| `gradle compileJava --offline` | BUILD SUCCESSFUL |
| `gradle build --offline` | BUILD SUCCESSFUL (after one online run) |
| `arise-validator.exe fabric .` | EXIT=0 |
| `arise-validator.exe all .` | EXIT=0 |
| `arise-validator.exe all "<AllInOne_Bedrock>"` | EXIT=0, scripts=20 |
| `scripts/check-java.ps1` | EXIT=0 (loaded + degraded) |
| `git status` / PeakHorizon & SuperBoats diffs | clean / 0 diffs |

---

## Docs

- `docs/PARITY_MAP.md` — all 20 Bedrock `SoloLeveling_BP/scripts/` → Arise mapping.
- `docs/CONTRACT.md` — `arise.*` contract spec (jni, xp, dungeon, combat, validator).
- `docs/OPTIMIZATION.md` — 8 GB RAM laptop notes.
- `rust/README.md` — Rust engine build + JNI surface.
- `HANDOFF_NOTES.md` — Bedrock-only verification commands (no F3, `/data get`, `/tellraw`, `/functions loot_tables:list`).
- `PINTEREST_REFS.md` + `assets/pinterest_refs/` — Pinterest-only asset plan (27 queries, 669 pins, 51 assets, 17 stubs, 16 sub-1 KB).
