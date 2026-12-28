package com.arise.mod.nativebridge;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

/**
 * Dependency-free JNI smoke test for the Arise native bridge (13 exports).
 *
 * <p>Compiled by {@code scripts/check-java.ps1} against only
 * {@code NativeBridge.java} + {@code NativeJson.java} (no Minecraft/Loom on
 * the classpath) and run in two modes:
 *
 * <ul>
 *   <li>default: with {@code -Djava.library.path=rust/target/release} so the
 *       real {@code arise_core} library is loaded and all 13 exports are
 *       exercised with golden values;</li>
 *   <li>{@code --degraded}: without the native library on the path, proving
 *       every wrapper falls back gracefully (no exception, neutral values,
 *       {@code arise.jni.v1} error JSON).</li>
 * </ul>
 */
public final class NativeBridgeSmokeTest {
    private static int checks;

    private NativeBridgeSmokeTest() {
    }

    private static void check(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
        checks++;
    }

    private static void checkEquals(Object expected, Object actual, String label) {
        if (expected == null ? actual != null : !expected.equals(actual)) {
            throw new AssertionError(label + ": expected " + expected + " but got " + actual);
        }
        checks++;
    }

    private static double round3(double value) {
        return Math.round(value * 1000.0) / 1000.0;
    }

    private static byte[] fakePng(int width, int height, int totalLength) {
        byte[] bytes = new byte[Math.max(33, totalLength)];
        byte[] signature = {(byte) 0x89, 'P', 'N', 'G', 0x0D, 0x0A, 0x1A, 0x0A};
        System.arraycopy(signature, 0, bytes, 0, 8);
        bytes[8] = 0;
        bytes[9] = 0;
        bytes[10] = 0;
        bytes[11] = 13;
        bytes[12] = 'I';
        bytes[13] = 'H';
        bytes[14] = 'D';
        bytes[15] = 'R';
        bytes[16] = (byte) (width >>> 24);
        bytes[17] = (byte) (width >>> 16);
        bytes[18] = (byte) (width >>> 8);
        bytes[19] = (byte) width;
        bytes[20] = (byte) (height >>> 24);
        bytes[21] = (byte) (height >>> 16);
        bytes[22] = (byte) (height >>> 8);
        bytes[23] = (byte) height;
        bytes[24] = 8;
        bytes[25] = 6;
        return bytes;
    }

    public static void main(String[] args) {
        boolean degraded = args.length > 0 && "--degraded".equals(args[0]);
        if (degraded) {
            runDegradedMode();
        } else {
            runLoadedMode();
        }
    }

    // ------------------------------------------------------------------
    // Loaded mode: all 13 native exports + golden parity values
    // ------------------------------------------------------------------

    private static void runLoadedMode() {
        checkEquals(13, NativeBridge.declaredNativeMethodCount(), "declared native method count");
        checkEquals(13, NativeBridge.EXPECTED_NATIVE_METHODS, "expected native method count");

        // Export 1: nativeContractVersion (also drives ensureLoaded/contract check).
        check(NativeBridge.isLoaded(), "native library should load from java.library.path: " + NativeBridge.loadMessage());
        checkEquals("1.0.0", NativeBridge.contractVersion(), "contractVersion");
        check(NativeBridge.loadMessage().contains("arise_core"), "load message mentions arise_core: " + NativeBridge.loadMessage());

        // Export 2: nativeGenerateDungeonLayout + Export 3: nativeScoreDungeonLayout.
        String[] tiers = {"e_rank", "carthenon", "redgate", "demon_castle", "monarch"};
        String[] ranks = {"E", "C", "B", "A", "S"};
        for (int i = 0; i < tiers.length; i++) {
            String layout = NativeBridge.generateDungeonLayout(42L + i, tiers[i], 0, 0, 0);
            Map<String, Object> parsed = NativeJson.parseObject(layout);
            checkEquals("arise.dungeon.v1", NativeJson.getString(parsed, "contract", ""), "layout contract " + tiers[i]);
            checkEquals(tiers[i], NativeJson.getString(parsed, "tier", ""), "layout tier " + tiers[i]);
            checkEquals(ranks[i], NativeJson.getString(parsed, "rank", ""), "layout rank " + tiers[i]);
            check(!NativeJson.getList(parsed, "waves").isEmpty(), "layout waves present " + tiers[i]);
            check(NativeJson.getObject(parsed, "tier_math").containsKey("total_wave_xp"), "tier_math present " + tiers[i]);
            int score = NativeBridge.scoreDungeonLayout(layout);
            check(score >= 0 && score <= 100, "score should be 0..100 for " + tiers[i] + ", got " + score);
        }
        String layout = NativeBridge.generateDungeonLayout(42L, "monarch", 0, 0, 0);
        checkEquals(layout, NativeBridge.generateDungeonLayout(42L, "monarch", 0, 0, 0), "layout determinism");
        check(layout.contains("\"quality\""), "layout quality present");
        checkEquals(-1, NativeBridge.scoreDungeonLayout("not json"), "malformed layout scores -1");
        String unknownTier = NativeBridge.generateDungeonLayout(1L, "nope", 0, 0, 0);
        check(unknownTier.contains("unknown dungeon tier"), "unknown tier error JSON: " + unknownTier);

        // Export 4: nativeShadowCap.
        checkEquals(4, NativeBridge.shadowCap(0), "base shadow cap");
        checkEquals(4, NativeBridge.shadowCap(-3), "negative upgrades clamp to base cap");
        checkEquals(6, NativeBridge.shadowCap(1), "upgraded shadow cap");
        checkEquals(6, NativeBridge.shadowCap(5), "upgraded shadow cap saturates at 6");
        // Export 5: nativeCanSummonShadow.
        check(NativeBridge.canSummonShadow(0, 0), "first shadow allowed");
        check(NativeBridge.canSummonShadow(3, 0), "4th shadow allowed");
        check(!NativeBridge.canSummonShadow(4, 0), "5th shadow refused without upgrade");
        check(NativeBridge.canSummonShadow(5, 1), "6th shadow allowed with upgrade");
        check(!NativeBridge.canSummonShadow(6, 1), "7th shadow refused");
        // Export 6: nativeShadowAggro.
        checkEquals(16.694, round3(NativeBridge.shadowAggro(20.0, 8.0, 4, 0.25)), "aggro formula");
        checkEquals(2.0, round3(NativeBridge.shadowAggro(-50.0, -5.0, 99, 99.0)), "aggro sanitizing");
        checkEquals(34.4, round3(NativeBridge.shadowAggro(20.0, 0.0, 100, 0.0)), "aggro zero distance");
        // Export 7: nativeShadowDamageMultiplier.
        checkEquals(1.32, round3(NativeBridge.shadowDamageMultiplier(4)), "damage multiplier 4 shadows");
        checkEquals(1.48, round3(NativeBridge.shadowDamageMultiplier(99)), "damage multiplier clamp");
        checkEquals(1.0, round3(NativeBridge.shadowDamageMultiplier(-4)), "damage multiplier negative clamp");

        // Export 8: nativeXpThreshold.
        checkEquals(150, NativeBridge.xpThreshold(0), "xp threshold level 0 clamps to 1");
        checkEquals(150, NativeBridge.xpThreshold(1), "xp threshold level 1");
        checkEquals(300, NativeBridge.xpThreshold(2), "xp threshold level 2");
        checkEquals(1500, NativeBridge.xpThreshold(10), "xp threshold level 10");

        // Export 9: nativeXpForEntity — all 17 Bedrock boss_loot.js rows.
        String[] bossIds = {
                "sl:statue_of_god", "sl:kasaka", "sl:kang_taeshik", "sl:igris",
                "sl:baruka", "sl:baran", "sl:tusk", "sl:beru",
                "sl:architect", "sl:thomas_andre", "sl:itarim_avatar",
                "sl:antares_ender_dragon", "sl:cerberus", "sl:rakan",
                "sl:sillad", "sl:goto_ryuji", "sl:hwang_dongsoo",
        };
        int[] bossXp = {150, 200, 180, 350, 400, 500, 380, 600, 520, 600,
                750, 1000, 250, 450, 450, 350, 300};
        for (int i = 0; i < bossIds.length; i++) {
            checkEquals(bossXp[i], NativeBridge.xpForEntity(bossIds[i]), "boss xp " + bossIds[i]);
        }
        checkEquals(350, NativeBridge.xpForEntity("arise:igris"), "fabric alias xp arise:igris");
        checkEquals(0, NativeBridge.xpForEntity("sl:not_a_boss"), "unknown entity xp");
        checkEquals(0, NativeBridge.xpForEntity("sl:shadow_soldier"), "shadow minion xp");

        // Export 10: nativeApplyXpGain.
        Map<String, Object> gain = NativeJson.parseObject(NativeBridge.applyXpGain(1, 100, 250));
        checkEquals("arise.xp.v1", NativeJson.getString(gain, "contract", ""), "xp gain contract");
        checkEquals(2, NativeJson.getInt(gain, "level", -1), "xp gain level");
        checkEquals(200, NativeJson.getInt(gain, "xp", -1), "xp gain xp");
        checkEquals(1, NativeJson.getInt(gain, "levels_gained", -1), "xp gain levels_gained");
        checkEquals(300, NativeJson.getInt(gain, "threshold", -1), "xp gain threshold");
        checkEquals(100, NativeJson.getInt(gain, "remaining_to_next", -1), "xp gain remaining_to_next");
        checkEquals(350, NativeJson.getInt(gain, "total_xp", -1), "xp gain total_xp");
        Map<String, Object> chain = NativeJson.parseObject(NativeBridge.applyXpGain(1, 0, 900));
        checkEquals(4, NativeJson.getInt(chain, "level", -1), "xp chain level");
        checkEquals(0, NativeJson.getInt(chain, "xp", -1), "xp chain xp");
        checkEquals(3, NativeJson.getInt(chain, "levels_gained", -1), "xp chain levels_gained");
        Map<String, Object> sanitized = NativeJson.parseObject(NativeBridge.applyXpGain(0, -50, -25));
        checkEquals(1, NativeJson.getInt(sanitized, "level", -1), "xp sanitize level");
        checkEquals(0, NativeJson.getInt(sanitized, "xp", -1), "xp sanitize xp");
        checkEquals(0, NativeJson.getInt(sanitized, "levels_gained", -1), "xp sanitize levels_gained");

        // Export 11: nativeAuditText (kinds manifest, lang, fabric_manifest, pack_mcmeta, lang_json, json).
        Map<String, Object> jsonOk = NativeJson.parseObject(NativeBridge.auditText("json", "{\"a\":1}"));
        check(NativeJson.isOk(jsonOk), "audit json ok: " + jsonOk);
        Map<String, Object> jsonBad = NativeJson.parseObject(NativeBridge.auditText("json", "{bad"));
        check(!NativeJson.isOk(jsonBad), "audit json malformed rejected");
        Map<String, Object> wrongFabric = NativeJson.parseObject(NativeBridge.auditText("fabric_manifest",
                "{\"schemaVersion\":1,\"id\":\"wrong\",\"version\":\"1.0.0\"}"));
        check(!NativeJson.isOk(wrongFabric), "fabric manifest wrong id rejected");
        Map<String, Object> mcmeta = NativeJson.parseObject(NativeBridge.auditText("pack_mcmeta",
                "{\"pack\":{\"description\":\"Arise\",\"min_format\":75,\"max_format\":94}}"));
        check(NativeJson.isOk(mcmeta), "pack.mcmeta 1.21.11 formats accepted: " + mcmeta);
        Map<String, Object> langJson = NativeJson.parseObject(NativeBridge.auditText("lang_json",
                "{\"pack.name\":\"Arise\",\"pack.description\":\"Desc\",\"item.arise.test\":\"Test\"}"));
        check(NativeJson.isOk(langJson), "lang_json clean accepted: " + langJson);
        String cleanManifest = "{"
                + "\"format_version\":2,"
                + "\"header\":{\"name\":\"Pack\",\"description\":\"d\","
                + "\"uuid\":\"6fd761ac-6821-4c57-a661-80cb162c8f6a\",\"version\":[1,0,0],"
                + "\"min_engine_version\":[1,20,0]},"
                + "\"modules\":[{\"type\":\"resources\",\"description\":\"r\","
                + "\"uuid\":\"3c5b64a4-4f45-4cb9-938d-d6a67891af05\",\"version\":[1,0,0]}]"
                + "}";
        Map<String, Object> manifestOk = NativeJson.parseObject(NativeBridge.auditText("manifest", cleanManifest));
        check(NativeJson.isOk(manifestOk), "bedrock manifest clean accepted: " + manifestOk);
        Map<String, Object> manifestBom = NativeJson.parseObject(
                NativeBridge.auditText("manifest", ((char) 0xFEFF) + cleanManifest));
        check(!NativeJson.isOk(manifestBom), "bedrock manifest BOM rejected");
        Map<String, Object> langText = NativeJson.parseObject(NativeBridge.auditText("lang",
                "pack.name=Pack\npack.description=Desc\nitem.sl:test=Test\n"));
        check(NativeJson.isOk(langText), "bedrock lang clean accepted: " + langText);
        Map<String, Object> unknownAudit = NativeJson.parseObject(NativeBridge.auditText("nope", "x"));
        check(!NativeJson.isOk(unknownAudit), "unknown audit kind rejected");

        // Export 12: nativePngMeta.
        Map<String, Object> pngMeta = NativeJson.parseObject(NativeBridge.pngMeta(fakePng(64, 64, 740)));
        check(NativeJson.isOk(pngMeta), "png meta ok: " + pngMeta);
        checkEquals(64, NativeJson.getInt(pngMeta, "width", -1), "png width");
        checkEquals(64, NativeJson.getInt(pngMeta, "height", -1), "png height");
        check(NativeJson.getBoolean(pngMeta, "sub_1kb", false), "png sub_1kb flag");
        Map<String, Object> badPng = NativeJson.parseObject(
                NativeBridge.pngMeta("not a png".getBytes(StandardCharsets.US_ASCII)));
        check(!NativeJson.isOk(badPng), "bad png rejected");

        // Export 13: nativeEvaluateCombat — boss_phase / skill / shadow_from_boss / resolve_shadow / aggro.
        runCombatChecks();

        System.out.println("NativeBridge JNI smoke test OK (loaded mode): " + checks + " checks");
    }

    private static void runCombatChecks() {
        // boss_phase: strict HP < 30%, dead bosses never transition, phase 2 idempotent.
        Map<String, Object> at31 = combat("boss_phase", "{\"boss\":\"sl:baran\",\"health\":31,\"max_health\":100,\"phase\":1}");
        check(NativeJson.isOk(at31), "boss_phase ok: " + at31);
        checkEquals("arise.combat.v1", NativeJson.getString(at31, "contract", ""), "boss_phase contract");
        check(!NativeJson.getBoolean(at31, "should_transition", true), "31% must not transition");
        Map<String, Object> at30 = combat("boss_phase", "{\"boss\":\"sl:baran\",\"health\":30,\"max_health\":100,\"phase\":1}");
        check(!NativeJson.getBoolean(at30, "below_threshold", true), "exactly 30% is not below threshold");
        check(!NativeJson.getBoolean(at30, "should_transition", true), "exactly 30% must not transition");
        Map<String, Object> at29 = combat("boss_phase", "{\"boss\":\"sl:baran\",\"health\":29.9,\"max_health\":100,\"phase\":1}");
        check(NativeJson.getBoolean(at29, "should_transition", false), "29.9% transitions: " + at29);
        checkEquals(2, NativeJson.getInt(at29, "new_phase", -1), "new phase 2");
        checkEquals(4, NativeJson.getList(at29, "actions").size(), "four transition actions");
        Map<String, Object> dead = combat("boss_phase", "{\"boss\":\"sl:baran\",\"health\":0,\"max_health\":100,\"phase\":1}");
        check(!NativeJson.getBoolean(dead, "is_alive", true), "dead boss is_alive false");
        check(!NativeJson.getBoolean(dead, "should_transition", true), "dead boss never transitions");
        Map<String, Object> phase2 = combat("boss_phase", "{\"boss\":\"sl:baran\",\"health\":20,\"max_health\":100,\"phase\":2}");
        check(NativeJson.getBoolean(phase2, "already_phase2", false), "phase 2 idempotent: " + phase2);
        check(!NativeJson.getBoolean(phase2, "should_transition", true), "already phase 2 must not transition again");
        checkEquals(2, NativeJson.getInt(phase2, "new_phase", -1), "phase stays 2");
        Map<String, Object> flag = combat("boss_phase", "{\"boss\":\"arise:igris\",\"health\":10,\"max_health\":100,\"phase\":1,\"phase2\":true}");
        check(NativeJson.getBoolean(flag, "already_phase2", false), "phase2 flag guard");
        checkEquals("sl:igris", NativeJson.getString(flag, "boss", ""), "boss id canonicalised to sl:");
        Map<String, Object> badPhase = combat("boss_phase", "{\"health\":10,\"max_health\":100}");
        check(!NativeJson.isOk(badPhase), "boss_phase missing boss rejected: " + badPhase);

        // skill: Bedrock parity (mutilate/ruler/domain) + Arise expansions.
        Map<String, Object> mutilate = combat("skill",
                "{\"skill\":\"mutilate\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":2,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(mutilate), "mutilate ok: " + mutilate);
        check(NativeJson.getBoolean(mutilate, "ready", false), "mutilate ready");
        check(NativeJson.getBoolean(mutilate, "bedrock_parity", false), "mutilate bedrock parity flag");
        checkEquals("mutilate", NativeJson.getString(mutilate, "skill", ""), "mutilate canonical key");
        checkEquals(80, NativeJson.getInt(mutilate, "cooldown_ticks", -1), "mutilate cooldown");
        checkEquals(10, NativeJson.getInt(mutilate, "windup_ticks", -1), "mutilate windup");
        checkEquals(6.0, NativeJson.getDouble(mutilate, "radius", -1), "mutilate radius");
        checkEquals(12, NativeJson.getInt(mutilate, "damage_per_target", -1), "mutilate damage lv10");
        checkEquals(24, NativeJson.getInt(mutilate, "total_damage", -1), "mutilate total damage");
        checkEquals(8, NativeJson.getInt(mutilate, "xp_gain", -1), "mutilate xp gain (2 hits * 4)");
        checkEquals(1.1, NativeJson.getDouble(NativeJson.getObject(mutilate, "dash"), "forward", -1), "mutilate dash forward");
        checkEquals(0.18, NativeJson.getDouble(NativeJson.getObject(mutilate, "dash"), "up", -1), "mutilate dash up");

        Map<String, Object> ruler = combat("skill",
                "{\"skill\":\"ruler\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":1,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(ruler), "ruler ok: " + ruler);
        checkEquals(7, NativeJson.getInt(ruler, "damage_per_target", -1), "ruler damage lv10 = floor(12*0.6)");
        checkEquals(5, NativeJson.getInt(ruler, "xp_gain", -1), "ruler xp per hit");
        Map<String, Object> rulerKb = NativeJson.getObject(ruler, "knockback");
        check(NativeJson.getBoolean(rulerKb, "applies", false), "ruler knockback applies");
        checkEquals(1.4, NativeJson.getDouble(rulerKb, "strength", -1), "ruler knockback strength (kbr 0)");
        checkEquals(0.35, NativeJson.getDouble(rulerKb, "vertical", -1), "ruler knockback vertical");

        Map<String, Object> domain = combat("skill",
                "{\"skill\":\"Domain of the Monarch\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":0,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(domain), "domain alias ok: " + domain);
        checkEquals("domain", NativeJson.getString(domain, "skill", ""), "domain alias canonicalised");
        checkEquals(240, NativeJson.getInt(domain, "cooldown_ticks", -1), "domain cooldown");
        checkEquals(0, NativeJson.getInt(domain, "damage_per_target", -1), "domain deals no damage");
        checkEquals(200, NativeJson.getInt(domain, "buff_duration_ticks", -1), "domain buff duration");
        checkEquals(1, NativeJson.getInt(domain, "buff_amplifier", -1), "domain buff amplifier");
        List<Object> effects = NativeJson.getList(domain, "effects");
        checkEquals(2, effects.size(), "domain has two effects");
        boolean hasSpeed = false;
        boolean hasStrength = false;
        for (Object entry : effects) {
            if (entry instanceof Map<?, ?> map) {
                Object id = map.get("id");
                hasSpeed |= "speed".equals(id);
                hasStrength |= "strength".equals(id);
                checkEquals(Boolean.FALSE, map.get("show_particles"), "domain show_particles false");
            }
        }
        check(hasSpeed && hasStrength, "domain effects are speed + strength");

        Map<String, Object> cooldown = combat("skill",
                "{\"skill\":\"mutilate\",\"level\":10,\"cooldown_remaining_ticks\":40,\"targets\":3,\"knockback_resistance\":0.0}");
        check(!NativeJson.getBoolean(cooldown, "ready", true), "mutilate on cooldown not ready");
        checkEquals(0, NativeJson.getInt(cooldown, "total_damage", -1), "no damage while on cooldown");
        checkEquals(0, NativeJson.getInt(cooldown, "xp_gain", -1), "no xp while on cooldown");
        checkEquals(2.0, NativeJson.getDouble(cooldown, "cooldown_seconds", -1), "cooldown 40 ticks = 2.0s");

        Map<String, Object> rush = combat("skill",
                "{\"skill\":\"dagger-rush\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":1,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(rush), "dagger_rush ok: " + rush);
        checkEquals("dagger_rush", NativeJson.getString(rush, "skill", ""), "dagger-rush alias canonicalised");
        check(!NativeJson.getBoolean(rush, "bedrock_parity", true), "dagger_rush is Arise-only");
        checkEquals(100, NativeJson.getInt(rush, "cooldown_ticks", -1), "dagger_rush cooldown");
        checkEquals(15, NativeJson.getInt(rush, "damage_per_target", -1), "dagger_rush damage lv10");
        checkEquals(0.6, NativeJson.getDouble(NativeJson.getObject(rush, "knockback"), "strength", -1), "dagger_rush knockback");

        Map<String, Object> exchange = combat("skill",
                "{\"skill\":\"shadow_exchange\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":0,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(exchange), "shadow_exchange ok: " + exchange);
        checkEquals(160, NativeJson.getInt(exchange, "cooldown_ticks", -1), "shadow_exchange cooldown");
        checkEquals(0, NativeJson.getInt(exchange, "damage_per_target", -1), "shadow_exchange utility");
        checkEquals(12.0, NativeJson.getDouble(exchange, "radius", -1), "shadow_exchange radius");

        Map<String, Object> bloodlust = combat("skill",
                "{\"skill\":\"bloodlust\",\"level\":10,\"cooldown_remaining_ticks\":0,\"targets\":2,\"knockback_resistance\":0.0}");
        check(NativeJson.isOk(bloodlust), "bloodlust ok: " + bloodlust);
        checkEquals(360, NativeJson.getInt(bloodlust, "cooldown_ticks", -1), "bloodlust cooldown");
        checkEquals(18, NativeJson.getInt(bloodlust, "damage_per_target", -1), "bloodlust damage lv10");
        checkEquals(36, NativeJson.getInt(bloodlust, "total_damage", -1), "bloodlust total damage");
        checkEquals(0.15, NativeJson.getDouble(bloodlust, "lifesteal", -1), "bloodlust lifesteal");
        checkEquals(12, NativeJson.getInt(bloodlust, "xp_gain", -1), "bloodlust xp gain");

        Map<String, Object> badSkill = combat("skill", "{\"skill\":\"teleport_hax\",\"level\":1}");
        check(!NativeJson.isOk(badSkill), "unknown skill rejected: " + badSkill);

        // shadow_from_boss: 16 entry table with arise:/sl: canonicalisation.
        Map<String, Object> igris = combat("shadow_from_boss", "{\"entity\":\"sl:igris\"}");
        check(NativeJson.isOk(igris), "shadow_from_boss ok: " + igris);
        checkEquals("sl:shadow_igris", NativeJson.getString(igris, "shadow", ""), "igris -> shadow_igris");
        check(NativeJson.getBoolean(igris, "mapped", false), "igris mapped");
        Map<String, Object> beru = combat("shadow_from_boss", "{\"entity\":\"arise:beru\"}");
        checkEquals("sl:shadow_beru", NativeJson.getString(beru, "shadow", ""), "arise:beru -> shadow_beru");
        checkEquals("sl:beru", NativeJson.getString(beru, "entity", ""), "arise:beru canonical entity");
        Map<String, Object> unmapped = combat("shadow_from_boss", "{\"entity\":\"sl:goblin\"}");
        check(!NativeJson.getBoolean(unmapped, "mapped", true), "goblin has no explicit table entry");
        Map<String, Object> baran = combat("shadow_from_boss", "{\"entity\":\"sl:baran\"}");
        checkEquals("sl:shadow_soldier", NativeJson.getString(baran, "shadow", ""), "baran -> shadow_soldier");
        check(NativeJson.getBoolean(baran, "mapped", false), "baran mapped");

        // resolve_shadow: allowlist / aliases / boss ids / bogus refusal.
        Map<String, Object> empty = combat("resolve_shadow", "{\"input\":\"\",\"fallback\":\"sl:shadow_soldier\"}");
        check(NativeJson.getBoolean(empty, "valid", false), "empty resolves to fallback");
        checkEquals("sl:shadow_soldier", NativeJson.getString(empty, "shadow", ""), "empty -> shadow_soldier");
        Map<String, Object> tank = combat("resolve_shadow", "{\"input\":\"tank\"}");
        checkEquals("sl:shadow_soldier", NativeJson.getString(tank, "shadow", ""), "tank alias -> shadow_soldier");
        Map<String, Object> beruShadow = combat("resolve_shadow", "{\"input\":\"arise:shadow_beru\"}");
        checkEquals("sl:shadow_beru", NativeJson.getString(beruShadow, "shadow", ""), "arise:shadow_beru normalized");
        // Bedrock parity: aliases are bare keys ("tank"/"iron"); a namespaced
        // "sl:tank" is neither an allowed id, a SHADOW_ENTITY key, nor a boss id.
        Map<String, Object> tank2 = combat("resolve_shadow", "{\"input\":\"sl:tank\"}");
        check(!NativeJson.getBoolean(tank2, "valid", true), "sl:tank is not a Bedrock alias");
        check(tank2.containsKey("shadow") && tank2.get("shadow") == null, "sl:tank shadow is null");
        Map<String, Object> bogus = combat("resolve_shadow", "{\"input\":\"bogus\"}");
        check(!NativeJson.getBoolean(bogus, "valid", true), "bogus refused");
        check(bogus.containsKey("shadow") && bogus.get("shadow") == null, "bogus shadow is null");

        // aggro op: role table + formula identical to nativeShadowAggro.
        Map<String, Object> aggro = combat("aggro",
                "{\"role\":\"soldier\",\"base_aggro\":20,\"distance\":8,\"shadow_count\":4,\"commander_bonus\":0.25}");
        check(NativeJson.isOk(aggro), "aggro ok: " + aggro);
        checkEquals(16.694, NativeJson.getDouble(aggro, "aggro", -1), "aggro op matches golden formula");
        Map<String, Object> igrisAggro = combat("aggro", "{\"role\":\"igris\",\"base_aggro\":10,\"distance\":0,\"shadow_count\":0}");
        checkEquals(1.35, NativeJson.getDouble(igrisAggro, "weight", -1), "igris aggro weight");
        checkEquals("sl:shadow_igris", NativeJson.getString(igrisAggro, "shadow_entity", ""), "igris shadow entity");
        checkEquals(13.5, NativeJson.getDouble(igrisAggro, "aggro", -1), "igris aggro value");

        // Unknown ops + invalid payloads return structured error JSON (never throw).
        Map<String, Object> unknownOp = combat("no_such_op", "{}");
        check(!NativeJson.isOk(unknownOp), "unknown op rejected");
        checkEquals("arise.combat.v1", NativeJson.getString(unknownOp, "contract", ""), "error contract");
        checkEquals("no_such_op", NativeJson.getString(unknownOp, "op", ""), "error op echo");
        check(NativeJson.getString(unknownOp, "error", "").contains("unknown combat operation"), "error message: " + unknownOp);
        Map<String, Object> invalidPayload = combat("skill", "{not json");
        check(!NativeJson.isOk(invalidPayload), "invalid payload JSON rejected");
    }

    private static Map<String, Object> combat(String op, String payload) {
        return NativeJson.parseObject(NativeBridge.evaluateCombat(op, payload));
    }

    // ------------------------------------------------------------------
    // Degraded mode: missing native library must never throw
    // ------------------------------------------------------------------

    private static void runDegradedMode() {
        checkEquals(13, NativeBridge.declaredNativeMethodCount(), "declared native method count");
        check(!NativeBridge.isLoaded(), "library should not load without java.library.path/classpath natives");
        check(NativeBridge.loadMessage().contains("missing native library"), "load message: " + NativeBridge.loadMessage());
        checkEquals(null, NativeBridge.contractVersion(), "contractVersion null in degraded mode");

        checkEquals(0, NativeBridge.shadowCap(0), "degraded shadowCap fallback");
        checkEquals(0, NativeBridge.shadowCap(3), "degraded shadowCap fallback (upgrades)");
        check(!NativeBridge.canSummonShadow(0, 0), "degraded canSummonShadow refuses");
        checkEquals(0.0, NativeBridge.shadowAggro(20.0, 8.0, 4, 0.25), "degraded aggro fallback");
        checkEquals(1.0, NativeBridge.shadowDamageMultiplier(4), "degraded damage multiplier fallback");
        checkEquals(0, NativeBridge.xpThreshold(5), "degraded xp threshold fallback");
        checkEquals(0, NativeBridge.xpForEntity("sl:igris"), "degraded boss xp fallback");
        checkEquals(-1, NativeBridge.scoreDungeonLayout("{}"), "degraded score fallback");

        String[] jsonCalls = {
                NativeBridge.generateDungeonLayout(1L, "monarch", 0, 0, 0),
                NativeBridge.applyXpGain(1, 0, 100),
                NativeBridge.auditText("json", "{}"),
                NativeBridge.pngMeta(new byte[0]),
                NativeBridge.evaluateCombat("skill", "{}"),
                NativeBridge.evaluateCombat("boss_phase", "{}"),
        };
        for (String json : jsonCalls) {
            Map<String, Object> parsed = NativeJson.parseObject(json);
            checkEquals("arise.jni.v1", NativeJson.getString(parsed, "contract", ""), "degraded error contract: " + json);
            check(!NativeJson.isOk(parsed), "degraded result reports ok=false: " + json);
            check(NativeJson.getString(parsed, "error", "").contains("degraded mode"), "degraded error message: " + json);
        }

        System.out.println("NativeBridge smoke test OK (degraded mode): " + checks + " checks");
    }
}
