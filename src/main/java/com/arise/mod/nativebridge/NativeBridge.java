package com.arise.mod.nativebridge;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Locale;

/**
 * Pure-JDK bridge to the Rust engine {@code arise_core} (13 JNI exports).
 *
 * <p>This class deliberately has no Minecraft, Fabric or Gson imports so it
 * can be compiled and smoke-tested standalone against the release DLL with
 * only a JDK 21 (see {@code tools/jni_smoke/NativeBridgeSmokeTest.java}).
 *
 * <p>All authoritative gameplay math lives in Rust: shadow caps and aggro,
 * dungeon layout/wave/tier math, XP thresholds and boss XP tables, skill
 * cooldown/damage formulas, boss HP&lt;30% phase transition and validator
 * audits. Java only marshals values, caches parsed results and renders.
 *
 * <p>Every native export is wrapped in {@code std::panic::catch_unwind} on the
 * Rust side. On the Java side every wrapper tolerates a missing or mismatched
 * library: {@link #isLoaded()} is {@code false}, {@link #loadMessage()}
 * explains why, numeric calls return neutral fallbacks and JSON calls return
 * an {@code arise.jni.v1} error object instead of throwing.
 */
public final class NativeBridge {
    /** Native library name mapped to {@code arise_core.dll}/{@code libarise_core.so}. */
    public static final String LIBRARY_NAME = "arise_core";
    /** Contract version expected from {@code nativeContractVersion}. */
    public static final String CONTRACT_VERSION = "1.0.0";
    /** Number of JNI exports declared below (and in {@code rust/src/jni_bridge.rs}). */
    public static final int EXPECTED_NATIVE_METHODS = 13;

    // Neutral degraded fallbacks used only when the native library is absent
    // or failed its contract check. They never claim capability.
    public static final int FALLBACK_SHADOW_CAP = 0;
    public static final double FALLBACK_AGGRO = 0.0;
    public static final double FALLBACK_DAMAGE_MULTIPLIER = 1.0;
    public static final int FALLBACK_XP_THRESHOLD = 0;
    public static final int FALLBACK_XP_FOR_ENTITY = 0;
    public static final int FALLBACK_SCORE = -1;

    private static final Object LOAD_LOCK = new Object();
    private static volatile boolean loadAttempted;
    private static volatile boolean loaded;
    private static volatile String loadMessage = "native library not loaded yet (run ensureLoaded)";
    private static volatile String contractVersion;

    static {
        // Best-effort eager load so the first gameplay call does not pay the
        // library lookup; failures are captured and never thrown.
        ensureLoaded();
    }

    private NativeBridge() {
    }

    // ------------------------------------------------------------------
    // JNI surface: exactly 13 exports (keep in sync with jni_bridge.rs).
    // ------------------------------------------------------------------

    private static native String nativeContractVersion();

    private static native String nativeGenerateDungeonLayout(
            long seed, String tier, int width, int depth, int height);

    private static native int nativeScoreDungeonLayout(String layoutJson);

    private static native int nativeShadowCap(int upgrades);

    private static native boolean nativeCanSummonShadow(int currentShadows, int upgrades);

    private static native double nativeShadowAggro(
            double baseAggro, double distance, int shadowCount, double commanderBonus);

    private static native double nativeShadowDamageMultiplier(int shadowCount);

    private static native int nativeXpThreshold(int level);

    private static native int nativeXpForEntity(String entityId);

    private static native String nativeApplyXpGain(int level, int xp, int amount);

    private static native String nativeAuditText(String kind, String content);

    private static native String nativePngMeta(byte[] pngBytes);

    private static native String nativeEvaluateCombat(String operation, String payloadJson);

    // ------------------------------------------------------------------
    // Loading and diagnostics
    // ------------------------------------------------------------------

    /**
     * Load {@code arise_core} once and verify its contract version. Never
     * throws; the outcome is exposed through {@link #isLoaded()} and
     * {@link #loadMessage()}.
     */
    public static boolean ensureLoaded() {
        if (loadAttempted) {
            return loaded;
        }
        synchronized (LOAD_LOCK) {
            if (loadAttempted) {
                return loaded;
            }
            loadAttempted = true;
            try {
                System.loadLibrary(LIBRARY_NAME);
            } catch (Throwable directError) {
                // Fallback for mod jars: Loom/processResources bundles the native
                // under natives/<os>-<arch>/; extract it to a temp file and load.
                try {
                    loadBundledNative();
                } catch (Throwable bundledError) {
                    loaded = false;
                    loadMessage = "missing native library '" + LIBRARY_NAME + "' ("
                            + describeLoadError(bundledError) + "; direct load: "
                            + describeLoadError(directError)
                            + "); Arise runs in degraded mode";
                    return false;
                }
            }
            try {
                String reported = nativeContractVersion();
                if (reported == null) {
                    loaded = false;
                    loadMessage = "native library loaded but nativeContractVersion returned null";
                    return false;
                }
                if (!CONTRACT_VERSION.equals(reported)) {
                    loaded = false;
                    contractVersion = reported;
                    loadMessage = "native contract mismatch: expected " + CONTRACT_VERSION
                            + ", library reports " + reported + "; Arise runs in degraded mode";
                    return false;
                }
                contractVersion = reported;
                loaded = true;
                loadMessage = "native library '" + LIBRARY_NAME + "' contract " + reported + " loaded";
            } catch (Throwable error) {
                loaded = false;
                loadMessage = "native library loaded but contract check failed ("
                        + error.getClass().getSimpleName()
                        + (error.getMessage() != null ? ": " + error.getMessage() : "")
                        + ")";
            }
            return loaded;
        }
    }

    /** Whether the native library is loaded and passed its contract check. */
    public static boolean isLoaded() {
        if (!loadAttempted) {
            ensureLoaded();
        }
        return loaded;
    }

    /** Human-readable load/diagnostic message for logs and the HUD. */
    public static String loadMessage() {
        if (!loadAttempted) {
            ensureLoaded();
        }
        return loadMessage;
    }

    /** Contract reported by the native library, or {@code null} when unknown. */
    public static String contractVersion() {
        return isLoaded() ? contractVersion : null;
    }

    /** Count of native methods declared on this class (self-check helper). */
    public static int declaredNativeMethodCount() {
        int count = 0;
        for (java.lang.reflect.Method method : NativeBridge.class.getDeclaredMethods()) {
            if (java.lang.reflect.Modifier.isNative(method.getModifiers())) {
                count++;
            }
        }
        return count;
    }

    // ------------------------------------------------------------------
    // Typed wrappers (graceful fallbacks, never throw)
    // ------------------------------------------------------------------

    /** Generate a deterministic dungeon layout ({@code arise.dungeon.v1} JSON). */
    public static String generateDungeonLayout(long seed, String tier, int width, int depth, int height) {
        if (!isLoaded()) {
            return unavailableJson("dungeon", "native library unavailable: " + loadMessage);
        }
        try {
            String result = nativeGenerateDungeonLayout(seed, tier == null ? "" : tier, width, depth, height);
            return result != null ? result : unavailableJson("dungeon", "native returned null");
        } catch (Throwable error) {
            return unavailableJson("dungeon", describe(error));
        }
    }

    /** Score a layout JSON against connectivity/room heuristics; {@code -1} on failure. */
    public static int scoreDungeonLayout(String layoutJson) {
        if (!isLoaded() || layoutJson == null) {
            return FALLBACK_SCORE;
        }
        try {
            return nativeScoreDungeonLayout(layoutJson);
        } catch (Throwable error) {
            return FALLBACK_SCORE;
        }
    }

    /** Shadow cap for the given owned-upgrade count (4 default, 6 with upgrade). */
    public static int shadowCap(int upgrades) {
        if (!isLoaded()) {
            return FALLBACK_SHADOW_CAP;
        }
        try {
            return nativeShadowCap(upgrades);
        } catch (Throwable error) {
            return FALLBACK_SHADOW_CAP;
        }
    }

    /** Whether another shadow may be summoned right now. */
    public static boolean canSummonShadow(int currentShadows, int upgrades) {
        if (!isLoaded()) {
            return false;
        }
        try {
            return nativeCanSummonShadow(currentShadows, upgrades);
        } catch (Throwable error) {
            return false;
        }
    }

    /** Shadow aggro score from the Bedrock parity table/formula. */
    public static double shadowAggro(double baseAggro, double distance, int shadowCount, double commanderBonus) {
        if (!isLoaded()) {
            return FALLBACK_AGGRO;
        }
        try {
            return nativeShadowAggro(baseAggro, distance, shadowCount, commanderBonus);
        } catch (Throwable error) {
            return FALLBACK_AGGRO;
        }
    }

    /** Shadow damage multiplier for an active shadow count. */
    public static double shadowDamageMultiplier(int shadowCount) {
        if (!isLoaded()) {
            return FALLBACK_DAMAGE_MULTIPLIER;
        }
        try {
            return nativeShadowDamageMultiplier(shadowCount);
        } catch (Throwable error) {
            return FALLBACK_DAMAGE_MULTIPLIER;
        }
    }

    /** XP needed to advance from {@code level} to {@code level + 1} ({@code max(1, level) * 150}). */
    public static int xpThreshold(int level) {
        if (!isLoaded()) {
            return FALLBACK_XP_THRESHOLD;
        }
        try {
            return nativeXpThreshold(level);
        } catch (Throwable error) {
            return FALLBACK_XP_THRESHOLD;
        }
    }

    /**
     * Boss XP reward for a Bedrock or Arise entity id ({@code sl:igris} /
     * {@code arise:igris}); {@code 0} when unmapped or unavailable.
     */
    public static int xpForEntity(String entityId) {
        if (!isLoaded() || entityId == null) {
            return FALLBACK_XP_FOR_ENTITY;
        }
        try {
            return nativeXpForEntity(entityId);
        } catch (Throwable error) {
            return FALLBACK_XP_FOR_ENTITY;
        }
    }

    /** Apply an XP gain ({@code arise.xp.v1} JSON result). */
    public static String applyXpGain(int level, int xp, int amount) {
        if (!isLoaded()) {
            return unavailableJson("xp", "native library unavailable: " + loadMessage);
        }
        try {
            String result = nativeApplyXpGain(level, xp, amount);
            return result != null ? result : unavailableJson("xp", "native returned null");
        } catch (Throwable error) {
            return unavailableJson("xp", describe(error));
        }
    }

    /**
     * Audit off-game text ({@code kind}: {@code manifest}, {@code lang},
     * {@code fabric_manifest}, {@code pack_mcmeta}, {@code lang_json},
     * {@code json}) returning {@code arise.validator.v1} JSON.
     */
    public static String auditText(String kind, String content) {
        if (!isLoaded()) {
            return unavailableJson("validator", "native library unavailable: " + loadMessage);
        }
        try {
            String result = nativeAuditText(kind == null ? "" : kind, content == null ? "" : content);
            return result != null ? result : unavailableJson("validator", "native returned null");
        } catch (Throwable error) {
            return unavailableJson("validator", describe(error));
        }
    }

    /** PNG metadata/pixel sanity audit as {@code arise.validator.v1} JSON. */
    public static String pngMeta(byte[] pngBytes) {
        if (!isLoaded()) {
            return unavailableJson("png", "native library unavailable: " + loadMessage);
        }
        try {
            String result = nativePngMeta(pngBytes == null ? new byte[0] : pngBytes);
            return result != null ? result : unavailableJson("png", "native returned null");
        } catch (Throwable error) {
            return unavailableJson("png", describe(error));
        }
    }

    /**
     * Evaluate an {@code arise.combat.v1} operation ({@code boss_phase},
     * {@code skill}, {@code shadow_from_boss}, {@code resolve_shadow},
     * {@code aggro}).
     */
    public static String evaluateCombat(String operation, String payloadJson) {
        if (!isLoaded()) {
            return unavailableJson("combat", "native library unavailable: " + loadMessage);
        }
        try {
            String result = nativeEvaluateCombat(
                    operation == null ? "" : operation,
                    payloadJson == null ? "{}" : payloadJson);
            return result != null ? result : unavailableJson("combat", "native returned null");
        } catch (Throwable error) {
            return unavailableJson("combat", describe(error));
        }
    }

    // ------------------------------------------------------------------
    // Internal helpers
    // ------------------------------------------------------------------

    /**
     * Load the native library bundled in the mod jar/resource set at
     * {@code /natives/<os>-<arch>/<mapped name>}. Uses a temp directory cleaned
     * up on JVM exit; never called more than once per JVM.
     */
    private static void loadBundledNative() throws Exception {
        String mapped = System.mapLibraryName(LIBRARY_NAME);
        String classifier = nativeClassifier();
        String[] candidates = {
                "/natives/" + classifier + "/" + mapped,
                "/natives/" + mapped,
                "/" + mapped
        };
        for (String resource : candidates) {
            try (InputStream in = NativeBridge.class.getResourceAsStream(resource)) {
                if (in == null) {
                    continue;
                }
                Path dir = Files.createTempDirectory("arise_core");
                Path target = dir.resolve(mapped);
                Files.copy(in, target, StandardCopyOption.REPLACE_EXISTING);
                target.toFile().deleteOnExit();
                dir.toFile().deleteOnExit();
                System.load(target.toAbsolutePath().toString());
                return;
            }
        }
        throw new UnsatisfiedLinkError("no bundled native for " + classifier + " (" + mapped + ") on classpath");
    }

    /** Classifier used by {@code build.gradle} for bundled native resources. */
    public static String nativeClassifier() {
        String os = System.getProperty("os.name", "").toLowerCase(Locale.ROOT);
        String arch = System.getProperty("os.arch", "").toLowerCase(Locale.ROOT);
        String osKey;
        if (os.contains("win")) {
            osKey = "windows";
        } else if (os.contains("mac")) {
            osKey = "macos";
        } else if (os.contains("linux")) {
            osKey = "linux";
        } else {
            osKey = os.replaceAll("[^a-z0-9]+", "_");
        }
        String archKey;
        if (arch.equals("amd64") || arch.equals("x86_64")) {
            archKey = "x86_64";
        } else if (arch.equals("aarch64") || arch.equals("arm64")) {
            archKey = "aarch64";
        } else {
            archKey = arch.replaceAll("[^a-z0-9]+", "_");
        }
        return osKey + "-" + archKey;
    }

    private static String describeLoadError(Throwable error) {
        return error.getClass().getSimpleName()
                + (error.getMessage() != null ? ": " + error.getMessage() : "");
    }

    private static String describe(Throwable error) {
        return "native call failed: " + error.getClass().getSimpleName()
                + (error.getMessage() != null ? ": " + error.getMessage() : "");
    }

    private static String unavailableJson(String kind, String message) {
        return "{\"contract\":\"arise.jni.v1\",\"kind\":\"" + NativeJson.escape(kind)
                + "\",\"ok\":false,\"error\":\"" + NativeJson.escape(message) + "\"}";
    }
}
