//! Shadow Army cap, aggro tables, boss→shadow mapping and damage math.
//!
//! Mirrors the Bedrock rules in `SoloLeveling_BP/scripts/shadow_legion.js`:
//! base cap is 4; owning the Arise cap upgrade raises it to 6. Dedicated
//! `sl:shadow_*` commanders are the only valid summons; hostile bosses can
//! never be summoned directly.

use crate::canonical_entity_id;

pub const DEFAULT_SHADOW_CAP: i32 = 4;
pub const UPGRADED_SHADOW_CAP: i32 = 6;
pub const AGGRO_PER_SHADOW: f64 = 0.12;
pub const AGGRO_DISTANCE_FALLOFF: f64 = 0.10;
pub const AGGRO_COMMANDER_BONUS_CAP: f64 = 2.0;
pub const SHADOW_DAMAGE_PER_SHADOW: f64 = 0.08;
pub const SHADOW_FAMILY_TAG: &str = "sl_shadow_minion";
/// Bedrock prefix used for canonical parity ids (`sl:shadow_*`).
pub const SHADOW_PREFIX: &str = "sl:";
pub const DEFAULT_SHADOW_ENTITY: &str = "sl:shadow_soldier";

/// Dedicated shadow commanders (`shadow_legion.js` `SHADOW_ENTITY`).
pub const SHADOW_ENTITY: [(&str, &str); 4] = [
    ("soldier", "sl:shadow_soldier"),
    ("igris", "sl:shadow_igris"),
    ("tusk", "sl:shadow_tusk"),
    ("beru", "sl:shadow_beru"),
];

/// Fallen boss → shadow commander (`shadow_legion.js` `BOSS_TO_SHADOW`).
/// Unknown or non-boss targets default to `sl:shadow_soldier` (`ariseFrom`).
pub const BOSS_TO_SHADOW: [(&str, &str); 16] = [
    ("sl:igris", "sl:shadow_igris"),
    ("sl:beru", "sl:shadow_beru"),
    ("sl:tusk", "sl:shadow_tusk"),
    ("sl:kasaka", "sl:shadow_soldier"),
    ("sl:baruka", "sl:shadow_soldier"),
    ("sl:statue_of_god", "sl:shadow_soldier"),
    ("sl:architect", "sl:shadow_soldier"),
    ("sl:baran", "sl:shadow_soldier"),
    ("sl:sillad", "sl:shadow_soldier"),
    ("sl:rakan", "sl:shadow_soldier"),
    ("sl:cerberus", "sl:shadow_soldier"),
    ("sl:kang_taeshik", "sl:shadow_soldier"),
    ("sl:goto_ryuji", "sl:shadow_soldier"),
    ("sl:thomas_andre", "sl:shadow_soldier"),
    ("sl:itarim_avatar", "sl:shadow_soldier"),
    ("sl:antares_ender_dragon", "sl:shadow_soldier"),
];

/// Legacy `/scriptevent sl:arise` aliases (`shadow_legion.js` `SHADOW_ALIASES`).
pub const SHADOW_ALIASES: [(&str, &str); 2] = [
    ("tank", "sl:shadow_soldier"),
    ("iron", "sl:shadow_soldier"),
];

/// Aggro weight table per shadow commander (Rust-authoritative; Java never
/// hardcodes these values). `soldier` is the baseline 1.0.
pub const AGGRO_TABLE: [(&str, &str, f64); 4] = [
    ("soldier", "sl:shadow_soldier", 1.0),
    ("igris", "sl:shadow_igris", 1.35),
    ("tusk", "sl:shadow_tusk", 1.15),
    ("beru", "sl:shadow_beru", 1.50),
];

/// Clamp `value` to a finite non-negative number (NaN / ±inf / negative -> 0.0).
#[inline]
pub(crate) fn sanitize_non_negative(value: f64) -> f64 {
    if value.is_finite() {
        value.max(0.0)
    } else {
        0.0
    }
}

/// Clamp `value` to a finite number inside `0.0..=max` (NaN / ±inf -> 0.0).
#[inline]
fn sanitize_clamped(value: f64, max: f64) -> f64 {
    if value.is_finite() {
        value.clamp(0.0, max)
    } else {
        0.0
    }
}

/// Round to 3 decimal places for HUD/display formatting only.
#[inline]
pub fn round3(value: f64) -> f64 {
    (value * 1000.0).round() / 1000.0
}

/// Per-player active shadow cap (4 base, 6 with the Arise cap upgrade).
#[inline]
pub const fn compute_shadow_cap(has_cap_upgrade: bool) -> i32 {
    if has_cap_upgrade {
        UPGRADED_SHADOW_CAP
    } else {
        DEFAULT_SHADOW_CAP
    }
}

/// Whether one more shadow may be summoned given `current_shadows`.
#[inline]
pub fn can_summon_shadow(current_shadows: i32, has_cap_upgrade: bool) -> bool {
    current_shadows.max(0) < compute_shadow_cap(has_cap_upgrade)
}

/// Aggro pulled by a shadow pack:
/// `base * (1 + 0.12 * shadows) / (1 + 0.10 * distance) + commander_bonus`.
///
/// Non-finite inputs become 0; `shadow_count` clamps to `0..=UPGRADED_SHADOW_CAP`;
/// `commander_bonus` clamps to `0..=AGGRO_COMMANDER_BONUS_CAP`.
pub fn compute_shadow_aggro(
    base_aggro: f64,
    distance: f64,
    shadow_count: i32,
    commander_bonus: f64,
) -> f64 {
    let base = sanitize_non_negative(base_aggro);
    let dist = sanitize_non_negative(distance);
    let shadows = shadow_count.clamp(0, UPGRADED_SHADOW_CAP) as f64;
    let bonus = sanitize_clamped(commander_bonus, AGGRO_COMMANDER_BONUS_CAP);

    base * (1.0 + AGGRO_PER_SHADOW * shadows) / (1.0 + AGGRO_DISTANCE_FALLOFF * dist) + bonus
}

/// Damage multiplier applied to shadow minions: `1 + 0.08 * shadows`.
pub fn shadow_damage_multiplier(shadow_count: i32) -> f64 {
    let shadows = shadow_count.clamp(0, UPGRADED_SHADOW_CAP) as f64;
    1.0 + SHADOW_DAMAGE_PER_SHADOW * shadows
}

/// Resolve a role key (`soldier`, `igris`, `tusk`, `beru`) or canonical id
/// (`sl:shadow_igris`, `arise:shadow_igris`, `sl_shadow_igris`) to the
/// table role key. Unknown roles fall back to `"soldier"`.
pub fn normalize_role(role: &str) -> &'static str {
    let raw = role.trim().to_ascii_lowercase();
    let stripped = raw
        .strip_prefix("sl:shadow_")
        .or_else(|| raw.strip_prefix("arise:shadow_"))
        .or_else(|| raw.strip_prefix("shadow_"))
        .unwrap_or(raw.as_str());
    for (key, _, _) in AGGRO_TABLE {
        if stripped == key {
            return key;
        }
    }
    "soldier"
}

/// Aggro weight for a shadow role (unknown roles use the soldier baseline 1.0).
pub fn aggro_weight_for(role: &str) -> f64 {
    let key = normalize_role(role);
    AGGRO_TABLE
        .iter()
        .find(|(name, _, _)| *name == key)
        .map(|(_, _, weight)| *weight)
        .unwrap_or(1.0)
}

/// Shadow commander entity id for a role (unknown roles -> `sl:shadow_soldier`).
pub fn shadow_entity_for_role(role: &str) -> &'static str {
    let key = normalize_role(role);
    AGGRO_TABLE
        .iter()
        .find(|(name, _, _)| *name == key)
        .map(|(_, id, _)| *id)
        .unwrap_or(DEFAULT_SHADOW_ENTITY)
}

/// Aggro pulled by a typed shadow commander: applies the role weight from
/// [`AGGRO_TABLE`] to the base aggro before the shared pack formula.
pub fn compute_role_aggro(
    role: &str,
    base_aggro: f64,
    distance: f64,
    shadow_count: i32,
    commander_bonus: f64,
) -> f64 {
    compute_shadow_aggro(
        sanitize_non_negative(base_aggro) * aggro_weight_for(role),
        distance,
        shadow_count,
        commander_bonus,
    )
}

/// `true` when `value` is one of the four whitelisted `sl:shadow_*` ids.
pub fn is_dedicated_shadow(value: &str) -> bool {
    let raw = value.trim();
    SHADOW_ENTITY.iter().any(|(_, id)| *id == raw)
}

/// Resolve user input (shadow key, full `sl:shadow_*` id, Fabric
/// `arise:shadow_*` id, legacy alias, or fallen boss id) the way Bedrock
/// `resolveShadowEntity` does.
///
/// Returns `None` for anything that is not whitelisted so hostile boss ids
/// (`sl:igris`, `arise:beru`, ...) can never be summoned by mistake. Empty
/// input returns `fallback` (itself sanitised to a whitelisted shadow id).
pub fn resolve_shadow_entity(input: &str, fallback: &str) -> Option<&'static str> {
    let safe_fallback = if is_dedicated_shadow(fallback) {
        SHADOW_ENTITY
            .iter()
            .find(|(_, id)| *id == fallback)
            .map(|(_, id)| *id)
            .unwrap_or(DEFAULT_SHADOW_ENTITY)
    } else {
        DEFAULT_SHADOW_ENTITY
    };
    let raw = input.trim();
    if raw.is_empty() {
        return Some(safe_fallback);
    }
    let fabric_normalized = if let Some(rest) = raw.strip_prefix("arise:shadow_") {
        format!("sl:shadow_{rest}")
    } else {
        raw.to_string()
    };
    let candidate = fabric_normalized.as_str();
    if let Some((_, id)) = SHADOW_ENTITY.iter().find(|(_, id)| *id == candidate) {
        return Some(id);
    }
    if let Some((_, id)) = SHADOW_ENTITY.iter().find(|(key, _)| *key == candidate) {
        return Some(id);
    }
    if let Some((_, id)) = SHADOW_ALIASES.iter().find(|(alias, _)| *alias == candidate) {
        return Some(id);
    }
    let canonical = canonical_entity_id(candidate);
    if let Some((_, id)) = BOSS_TO_SHADOW.iter().find(|(boss, _)| *boss == canonical) {
        return Some(id);
    }
    None
}

/// `ariseFrom` semantics: map a fallen boss type id to the shadow that arises
/// from it, defaulting to `sl:shadow_soldier` for unknown/non-boss targets.
/// Accepts both `sl:` (Bedrock parity) and `arise:` (Fabric) prefixes.
pub fn shadow_for_boss(dead_type_id: &str) -> &'static str {
    let canonical = canonical_entity_id(dead_type_id);
    if canonical.is_empty() {
        return DEFAULT_SHADOW_ENTITY;
    }
    BOSS_TO_SHADOW
        .iter()
        .find(|(boss, _)| *boss == canonical)
        .map(|(_, shadow)| *shadow)
        .unwrap_or(DEFAULT_SHADOW_ENTITY)
}

/// Whether `dead_type_id` has an explicit entry in [`BOSS_TO_SHADOW`].
pub fn is_boss_mapped(dead_type_id: &str) -> bool {
    let canonical = canonical_entity_id(dead_type_id);
    BOSS_TO_SHADOW.iter().any(|(boss, _)| *boss == canonical)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn assert_close(actual: f64, expected: f64) {
        assert!(
            (actual - expected).abs() < 1e-9,
            "expected {expected}, got {actual}"
        );
    }

    #[test]
    fn cap_matches_bedrock_shadow_legion_js() {
        // shadow_legion.js: DEFAULT_SHADOW_CAP = 4, UPGRADED_SHADOW_CAP = 6
        assert_eq!(DEFAULT_SHADOW_CAP, 4);
        assert_eq!(UPGRADED_SHADOW_CAP, 6);
        assert_eq!(compute_shadow_cap(false), DEFAULT_SHADOW_CAP);
        assert_eq!(compute_shadow_cap(true), UPGRADED_SHADOW_CAP);
    }

    #[test]
    fn summon_gate_matches_bedrock_cap() {
        // Bedrock summonShadow: refuse when current >= cap (4 base / 6 upgraded)
        assert!(can_summon_shadow(-3, false));
        assert!(can_summon_shadow(3, false));
        assert!(!can_summon_shadow(4, false));
        assert!(can_summon_shadow(5, true));
        assert!(!can_summon_shadow(6, true));
        assert!(!can_summon_shadow(99, false));
    }

    #[test]
    fn aggro_matches_bedrock_formula() {
        // base * (1 + 0.12 * shadows) / (1 + 0.10 * distance) + commander_bonus
        let base = compute_shadow_aggro(20.0, 8.0, 4, 0.25);
        assert_close(round3(base), 16.694);
        assert!(compute_shadow_aggro(20.0, 8.0, 6, 0.25) > base);
        assert!(compute_shadow_aggro(20.0, 20.0, 4, 0.25) < base);
        assert_close(compute_shadow_aggro(20.0, 0.0, 0, 0.0), 20.0);
    }

    #[test]
    fn aggro_sanitizes_bad_inputs_like_bedrock_guard() {
        assert_close(compute_shadow_aggro(f64::NAN, 5.0, 3, 1.0), 1.0);
        assert_close(compute_shadow_aggro(-50.0, -5.0, 99, 99.0), 2.0);
        assert_close(compute_shadow_aggro(10.0, f64::INFINITY, -3, f64::NAN), 10.0);
        assert_close(compute_shadow_aggro(20.0, 0.0, 100, 0.0), 34.4);
    }

    #[test]
    fn damage_multiplier_matches_bedrock() {
        // 1 + 0.08 * shadows, clamped 0..=6
        assert_close(shadow_damage_multiplier(0), 1.0);
        assert_close(shadow_damage_multiplier(4), 1.32);
        assert_close(shadow_damage_multiplier(99), 1.48);
        assert_close(shadow_damage_multiplier(-4), 1.0);
    }

    #[test]
    fn constants_match_shadow_legion_js_exports() {
        // Documented cross-check: Rust consts must equal shadow_legion.js exports.
        assert_eq!(DEFAULT_SHADOW_CAP, 4);
        assert_eq!(UPGRADED_SHADOW_CAP, 6);
        assert!((AGGRO_PER_SHADOW - 0.12).abs() < f64::EPSILON);
        assert!((AGGRO_DISTANCE_FALLOFF - 0.10).abs() < f64::EPSILON);
        assert!((AGGRO_COMMANDER_BONUS_CAP - 2.0).abs() < f64::EPSILON);
        assert!((SHADOW_DAMAGE_PER_SHADOW - 0.08).abs() < f64::EPSILON);
    }

    #[test]
    fn boss_to_shadow_table_mirrors_shadow_legion_js() {
        // shadow_legion.js BOSS_TO_SHADOW has 16 entries.
        assert_eq!(BOSS_TO_SHADOW.len(), 16);
        assert_eq!(shadow_for_boss("sl:igris"), "sl:shadow_igris");
        assert_eq!(shadow_for_boss("sl:beru"), "sl:shadow_beru");
        assert_eq!(shadow_for_boss("sl:tusk"), "sl:shadow_tusk");
        assert_eq!(shadow_for_boss("arise:igris"), "sl:shadow_igris");
        assert_eq!(shadow_for_boss("sl:baran"), "sl:shadow_soldier");
        assert_eq!(shadow_for_boss("minecraft:zombie"), "sl:shadow_soldier");
        assert_eq!(shadow_for_boss(""), "sl:shadow_soldier");
        assert!(is_boss_mapped("sl:antares_ender_dragon"));
        assert!(!is_boss_mapped("sl:shadow_soldier"));
    }

    #[test]
    fn resolve_shadow_entity_matches_bedrock_resolve_shadow_entity() {
        assert_eq!(resolve_shadow_entity("igris", ""), Some("sl:shadow_igris"));
        assert_eq!(resolve_shadow_entity("sl:shadow_beru", ""), Some("sl:shadow_beru"));
        assert_eq!(resolve_shadow_entity("arise:shadow_tusk", ""), Some("sl:shadow_tusk"));
        assert_eq!(resolve_shadow_entity("tank", ""), Some("sl:shadow_soldier"));
        assert_eq!(resolve_shadow_entity("iron", ""), Some("sl:shadow_soldier"));
        assert_eq!(resolve_shadow_entity("sl:baran", ""), Some("sl:shadow_soldier"));
        // Empty input keeps the fallback (default soldier).
        assert_eq!(resolve_shadow_entity("   ", ""), Some("sl:shadow_soldier"));
        assert_eq!(resolve_shadow_entity("", "sl:shadow_igris"), Some("sl:shadow_igris"));
        // Fallen boss ids map through BOSS_TO_SHADOW (same as Bedrock);
        // unknown ids return None so they can never be summoned.
        assert_eq!(resolve_shadow_entity("sl:igris", ""), Some("sl:shadow_igris"));
        assert_eq!(resolve_shadow_entity("arise:beru", ""), Some("sl:shadow_beru"));
        assert_eq!(resolve_shadow_entity("minecraft:zombie", ""), None);
        assert_eq!(resolve_shadow_entity("sl:baran", ""), Some("sl:shadow_soldier"));
        for (_, id) in SHADOW_ENTITY {
            assert!(is_dedicated_shadow(id));
        }
    }

    #[test]
    fn aggro_table_weights_are_stable() {
        assert_eq!(normalize_role("soldier"), "soldier");
        assert_eq!(normalize_role("sl:shadow_igris"), "igris");
        assert_eq!(normalize_role("arise:shadow_beru"), "beru");
        assert_eq!(normalize_role("unknown"), "soldier");
        assert_close(aggro_weight_for("igris"), 1.35);
        assert_close(aggro_weight_for("tusk"), 1.15);
        assert_close(aggro_weight_for("beru"), 1.50);
        assert_close(aggro_weight_for("soldier"), 1.0);
        assert_eq!(shadow_entity_for_role("igris"), "sl:shadow_igris");
        assert_eq!(shadow_entity_for_role("???"), "sl:shadow_soldier");

        // Role aggro = pack formula on (base * weight).
        let weighted = compute_role_aggro("igris", 20.0, 8.0, 4, 0.25);
        let manual = compute_shadow_aggro(20.0 * 1.35, 8.0, 4, 0.25);
        assert_close(weighted, manual);
        assert_close(
            compute_role_aggro("soldier", 20.0, 8.0, 4, 0.25),
            compute_shadow_aggro(20.0, 8.0, 4, 0.25),
        );
    }
}
