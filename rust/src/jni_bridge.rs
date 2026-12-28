//! JNI surface for the Java `com.arise.mod.nativebridge.NativeBridge`.
//!
//! Contract (`docs/CONTRACT.md`, `arise.jni.v1` / `arise.validator.v1`):
//! * Exactly 13 exports — one per `NativeBridge` native declaration.
//! * Every export wraps its body in `guarded(...)` (`std::panic::catch_unwind`).
//!   A Rust panic never unwinds across the JVM boundary; the export returns
//!   its documented fallback instead (`null` for strings, `-1` for scoring,
//!   `0`/`0.0`/`false` for numeric and boolean results).
//! * String-returning calls return `arise.*` JSON contracts or `null` when the
//!   JVM string itself could not be read.
//! * Invalid gameplay input is reported as a JSON error object
//!   (`{"contract": "...", "kind"/"op": "...", "ok": false, "error": "..."}`)
//!   or a sentinel (`-1` from `nativeScoreDungeonLayout`, `0` from XP
//!   lookups).
//!
//! Symbol names follow the Java package
//! `com.arise.mod.nativebridge.NativeBridge` and library `arise_core`
//! (`System.loadLibrary("arise_core")`).

use crate::{combat, dungeon, shadow, validator, xp, CONTRACT_JNI, CONTRACT_VERSION};
use jni::objects::{JByteArray, JClass, JString};
use jni::sys::{jboolean, jdouble, jint, jlong, jstring, JNI_FALSE, JNI_TRUE};
use jni::JNIEnv;
use serde_json::json;
use std::panic::{catch_unwind, AssertUnwindSafe};

const JNI_CONTRACT: &str = CONTRACT_JNI;

/// Run `body`, converting any panic into `fallback`.
fn guarded<T>(fallback: T, body: impl FnOnce() -> T) -> T {
    match catch_unwind(AssertUnwindSafe(body)) {
        Ok(value) => value,
        Err(_) => fallback,
    }
}

fn error_json(kind: &str, message: &str) -> String {
    json!({
        "contract": JNI_CONTRACT,
        "kind": kind,
        "ok": false,
        "error": message,
    })
    .to_string()
}

fn new_jstring(env: &mut JNIEnv<'_>, value: &str) -> jstring {
    match env.new_string(value) {
        Ok(string) => string.into_raw(),
        Err(_) => std::ptr::null_mut(),
    }
}

fn get_rust_string(env: &mut JNIEnv<'_>, value: &JString<'_>) -> Option<String> {
    env.get_string(value).ok().map(Into::into)
}

fn get_bytes(env: &mut JNIEnv<'_>, value: &JByteArray<'_>) -> Option<Vec<u8>> {
    let length = env.get_array_length(value).ok()?;
    if length <= 0 {
        return Some(Vec::new());
    }
    let mut buffer = vec![0i8; length as usize];
    env.get_byte_array_region(value, 0, &mut buffer).ok()?;
    Some(buffer.into_iter().map(|byte| byte as u8).collect())
}

// ---------------------------------------------------------------------------
// 1. nativeContractVersion
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeContractVersion<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        new_jstring(&mut env, CONTRACT_VERSION)
    })
}

// ---------------------------------------------------------------------------
// 2. nativeGenerateDungeonLayout -> arise.dungeon.v1 JSON
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeGenerateDungeonLayout<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    seed: jlong,
    tier: JString<'local>,
    width: jint,
    depth: jint,
    height: jint,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        let Some(tier_name) = get_rust_string(&mut env, &tier) else {
            return new_jstring(
                &mut env,
                &error_json("dungeon", "tier was not a valid Java string"),
            );
        };
        match dungeon::generate_layout(seed, &tier_name, width, depth, height) {
            Ok(layout) => new_jstring(&mut env, &dungeon::layout_to_json(&layout)),
            Err(message) => new_jstring(&mut env, &error_json("dungeon", &message)),
        }
    })
}

// ---------------------------------------------------------------------------
// 3. nativeScoreDungeonLayout -> 0..=100 or -1 on error
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeScoreDungeonLayout<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    layout_json: JString<'local>,
) -> jint {
    guarded(-1, || {
        let Some(text) = get_rust_string(&mut env, &layout_json) else {
            return -1;
        };
        dungeon::score_layout_json(&text).unwrap_or(-1)
    })
}

// ---------------------------------------------------------------------------
// 4. nativeShadowCap -> 4 base / 6 upgraded
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowCap<'local>(
    _env: JNIEnv<'local>,
    _class: JClass<'local>,
    upgrades: jint,
) -> jint {
    guarded(shadow::DEFAULT_SHADOW_CAP, || {
        // Java passes the owned-upgrade count; any value >= 1 means the
        // Arise cap upgrade is owned, matching shadow_legion.js setShadowCap.
        shadow::compute_shadow_cap(upgrades >= 1)
    })
}

// ---------------------------------------------------------------------------
// 5. nativeCanSummonShadow -> boolean gate
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeCanSummonShadow<'local>(
    _env: JNIEnv<'local>,
    _class: JClass<'local>,
    current_shadows: jint,
    upgrades: jint,
) -> jboolean {
    guarded(JNI_FALSE, || {
        if shadow::can_summon_shadow(current_shadows, upgrades >= 1) {
            JNI_TRUE
        } else {
            JNI_FALSE
        }
    })
}

// ---------------------------------------------------------------------------
// 6. nativeShadowAggro -> pack aggro formula
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowAggro<'local>(
    _env: JNIEnv<'local>,
    _class: JClass<'local>,
    base_aggro: jdouble,
    distance: jdouble,
    shadow_count: jint,
    commander_bonus: jdouble,
) -> jdouble {
    guarded(0.0, || {
        shadow::compute_shadow_aggro(base_aggro, distance, shadow_count, commander_bonus)
    })
}

// ---------------------------------------------------------------------------
// 7. nativeShadowDamageMultiplier -> 1 + 0.08 * shadows
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowDamageMultiplier<'local>(
    _env: JNIEnv<'local>,
    _class: JClass<'local>,
    shadow_count: jint,
) -> jdouble {
    guarded(1.0, || shadow::shadow_damage_multiplier(shadow_count))
}

// ---------------------------------------------------------------------------
// 8. nativeXpThreshold -> max(1, level) * 150
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeXpThreshold<'local>(
    _env: JNIEnv<'local>,
    _class: JClass<'local>,
    level: jint,
) -> jint {
    guarded(xp::XP_PER_LEVEL_STEP as jint, || {
        xp::xp_threshold(level).clamp(0, i32::MAX as i64) as jint
    })
}

// ---------------------------------------------------------------------------
// 9. nativeXpForEntity -> boss XP or 0
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeXpForEntity<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    entity_id: JString<'local>,
) -> jint {
    guarded(0, || {
        let Some(id) = get_rust_string(&mut env, &entity_id) else {
            return 0;
        };
        xp::xp_for_entity(&id).unwrap_or(0)
    })
}

// ---------------------------------------------------------------------------
// 10. nativeApplyXpGain -> arise.xp.v1 JSON
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeApplyXpGain<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    level: jint,
    xp: jint,
    amount: jint,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        let gain = xp::apply_xp(level, i64::from(xp), i64::from(amount));
        new_jstring(&mut env, &gain.to_json())
    })
}

// ---------------------------------------------------------------------------
// 11. nativeAuditText(kind, content) -> arise.validator.v1 report JSON
//
// Replaces the predecessor nativeAuditManifest + nativeAuditLang pair with
// one kind-dispatched export so the 13-export budget can also cover
// nativeEvaluateCombat.
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeAuditText<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    kind: JString<'local>,
    content: JString<'local>,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        let Some(kind_text) = get_rust_string(&mut env, &kind) else {
            return new_jstring(
                &mut env,
                &error_json("audit_text", "kind was not a valid Java string"),
            );
        };
        let Some(content_text) = get_rust_string(&mut env, &content) else {
            return new_jstring(
                &mut env,
                &error_json("audit_text", "content was not a valid Java string"),
            );
        };
        let report = validator::audit_text_by_kind(&kind_text, content_text.as_bytes());
        new_jstring(&mut env, &report.to_string())
    })
}

// ---------------------------------------------------------------------------
// 12. nativePngMeta -> arise.validator.v1 PNG meta JSON
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativePngMeta<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    png_bytes: JByteArray<'local>,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        let Some(bytes) = get_bytes(&mut env, &png_bytes) else {
            return new_jstring(
                &mut env,
                &error_json("png", "PNG byte array was null or unreadable"),
            );
        };
        match validator::audit_png_bytes(&bytes) {
            Ok(meta) => {
                let payload = json!({
                    "contract": validator::VALIDATOR_CONTRACT,
                    "kind": "png",
                    "ok": true,
                    "width": meta.width,
                    "height": meta.height,
                    "bytes": meta.bytes,
                    "sub_1kb": meta.sub_1kb,
                });
                new_jstring(&mut env, &payload.to_string())
            }
            Err(message) => new_jstring(
                &mut env,
                &json!({
                    "contract": validator::VALIDATOR_CONTRACT,
                    "kind": "png",
                    "ok": false,
                    "error": message,
                })
                .to_string(),
            ),
        }
    })
}

// ---------------------------------------------------------------------------
// 13. nativeEvaluateCombat(operation, payloadJson) -> arise.combat.v1 JSON
// ---------------------------------------------------------------------------
#[unsafe(no_mangle)]
pub extern "system" fn Java_com_arise_mod_nativebridge_NativeBridge_nativeEvaluateCombat<'local>(
    mut env: JNIEnv<'local>,
    _class: JClass<'local>,
    operation: JString<'local>,
    payload_json: JString<'local>,
) -> jstring {
    guarded(std::ptr::null_mut(), || {
        let Some(op_text) = get_rust_string(&mut env, &operation) else {
            return new_jstring(
                &mut env,
                &combat::evaluate("", ""),
            );
        };
        let Some(payload_text) = get_rust_string(&mut env, &payload_json) else {
            return new_jstring(
                &mut env,
                &json!({
                    "contract": crate::CONTRACT_COMBAT,
                    "op": op_text,
                    "ok": false,
                    "error": "combat payload was not a valid Java string",
                })
                .to_string(),
            );
        };
        new_jstring(&mut env, &combat::evaluate(&op_text, &payload_text))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn guarded_converts_panics_to_fallback() {
        assert_eq!(
            guarded(-1, || -> i32 { panic!("simulated native panic") }),
            -1
        );
        assert_eq!(guarded(7, || 7 + 1), 8);
        let fallback: jstring = std::ptr::null_mut();
        let result = guarded(fallback, || -> jstring { panic!("boom") });
        assert!(result.is_null());
    }

    #[test]
    fn error_json_is_machine_readable() {
        let value: serde_json::Value =
            serde_json::from_str(&error_json("dungeon", "unknown tier")).unwrap();
        assert_eq!(value["contract"], "arise.jni.v1");
        assert_eq!(value["kind"], "dungeon");
        assert_eq!(value["ok"], false);
        assert_eq!(value["error"], "unknown tier");
    }

    #[test]
    fn exactly_thirteen_guarded_exports_match_java_native_declarations() {
        // Keep this list in sync with NativeBridge.java; the JNI smoke test
        // compiles against the release DLL and would fail with
        // UnsatisfiedLinkError if a symbol drifted.
        let expected = [
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeContractVersion",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeGenerateDungeonLayout",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeScoreDungeonLayout",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowCap",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeCanSummonShadow",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowAggro",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeShadowDamageMultiplier",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeXpThreshold",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeXpForEntity",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeApplyXpGain",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeAuditText",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativePngMeta",
            "Java_com_arise_mod_nativebridge_NativeBridge_nativeEvaluateCombat",
        ];
        assert_eq!(expected.len(), 13);
        let source = include_str!("jni_bridge.rs");
        for symbol in expected {
            assert!(
                source.contains(&format!("pub extern \"system\" fn {symbol}")),
                "missing JNI export {symbol}"
            );
        }
        // No stale predecessor symbols and no fourteenth export.
        let export_count = source
            .matches("pub extern \"system\" fn Java_com_arise_mod_nativebridge_NativeBridge_")
            .count();
        assert_eq!(export_count, 13, "NativeBridge must expose exactly 13 JNI exports");
        let legacy_prefix = format!("Java_com_{}_{}", "sololeveling", "hybrid");
        assert!(!source.contains(&legacy_prefix));
        for forbidden in ["nativeAuditManifest", "nativeAuditLang"] {
            assert!(!source.contains(&format!("fn Java_com_arise_mod_nativebridge_NativeBridge_{forbidden}")));
        }
    }

    #[test]
    fn guarded_exports_all_use_catch_unwind_wrapper() {
        // Every export signature is immediately followed by `guarded(...)`.
        let source = include_str!("jni_bridge.rs");
        let marker = "pub extern \"system\" fn Java_com_arise_mod_nativebridge_NativeBridge_";
        let mut cursor = 0usize;
        let mut checked = 0usize;
        while let Some(pos) = source[cursor..].find(marker) {
            let start = cursor + pos;
            // Find the opening brace of the function body.
            let brace = source[start..].find('{').map(|i| start + i);
            let Some(brace) = brace else { break };
            let body_start = &source[brace + 1..];
            let body_trimmed = body_start.trim_start();
            assert!(
                body_trimmed.starts_with("guarded("),
                "export at byte {start} is not wrapped in guarded(...)"
            );
            checked += 1;
            cursor = brace + 1;
        }
        assert_eq!(checked, 13);
    }
}
