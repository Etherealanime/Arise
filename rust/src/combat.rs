//! Rust-authoritative combat math: skill cooldowns/damage and boss phase
//! transition evaluation.
//!
//! Parity sources in `SoloLeveling_BP/scripts/`:
//! * `combat_skills.js` — `mutilate` (CD 80t, windup 10t, radius 6, damage
//!   `min(24, 8 + floor(level * 0.4))`, +4 XP/hit), `ruler` (CD 120t,
//!   windup 14t, radius 8, damage `floor(scale * 0.6)`, knockback
//!   `1.4 * (1 - kbr)` applied when `> 0.15`, +5 XP/hit) and `domain`
//!   (CD 240t, windup 20t, radius 10, speed+strength 200t amplifier 1).
//! * `story_manager.js` `sl:phase_transition` — HP < 30% triggers an
//!   idempotent phase-1 -> phase-2 transition (`sl:phase2` guard).
//!
//! Arise expands the skill roster beyond the three Bedrock skills with
//! `dagger_rush`, `shadow_exchange` and `bloodlust`; those three are
//! documented as Arise expansions (not Bedrock parity rows).
//!
//! Output contract: `arise.combat.v1` JSON via [`evaluate`].

use crate::dungeon::BOSS_PHASE_THRESHOLD;
use crate::shadow::{self, compute_role_aggro, round3, sanitize_non_negative};
use crate::{canonical_entity_id, CONTRACT_COMBAT};
use serde_json::{json, Value};

/// HP ratio threshold for phase 2 (strictly below 30%).
pub const BOSS_PHASE_HP_RATIO: f64 = BOSS_PHASE_THRESHOLD;
pub const MAX_TARGETS: i32 = 64;
pub const MAX_LEVEL: i32 = 10_000_000;
pub const MAX_COOLDOWN_REMAINING: i32 = 1_000_000;
/// Ruler's Authority only applies knockback when the scaled strength is
/// strictly greater than this threshold (`combat_skills.js`).
pub const RULER_KNOCKBACK_THRESHOLD: f64 = 0.15;
pub const RULER_KNOCKBACK_BASE: f64 = 1.4;

/// Static definition of one skill. Damage stays in [`SkillSpec::damage_per_target`]
/// because it depends on the player's level.
#[derive(Debug, Clone, PartialEq)]
pub struct SkillSpec {
    pub key: &'static str,
    pub display_name: &'static str,
    pub cooldown_ticks: i32,
    pub windup_ticks: i32,
    pub radius: f64,
    pub xp_per_hit: i32,
    pub knockback_base: f64,
    pub vertical_knockback: f64,
    pub dash_forward: f64,
    pub dash_up: f64,
    pub buff_duration_ticks: i32,
    pub buff_amplifier: i32,
    pub lifesteal: f64,
    pub telegraph_color: &'static str,
    pub effects: &'static [&'static str],
    pub tags: &'static [&'static str],
    /// `true` for Bedrock `combat_skills.js` parity skills.
    pub bedrock_parity: bool,
}

/// Ordered skill roster: Bedrock parity first, then Arise expansions.
pub const SKILLS: [SkillSpec; 6] = [
    SkillSpec {
        key: "mutilate",
        display_name: "Mutilate",
        cooldown_ticks: 80,
        windup_ticks: 10,
        radius: 6.0,
        xp_per_hit: 4,
        knockback_base: 0.0,
        vertical_knockback: 0.0,
        dash_forward: 1.1,
        dash_up: 0.18,
        buff_duration_ticks: 0,
        buff_amplifier: 0,
        lifesteal: 0.0,
        telegraph_color: "cyan",
        effects: &[],
        tags: &["dash", "aoe", "slash"],
        bedrock_parity: true,
    },
    SkillSpec {
        key: "ruler",
        display_name: "Ruler's Authority",
        cooldown_ticks: 120,
        windup_ticks: 14,
        radius: 8.0,
        xp_per_hit: 5,
        knockback_base: RULER_KNOCKBACK_BASE,
        vertical_knockback: 0.35,
        dash_forward: 0.0,
        dash_up: 0.0,
        buff_duration_ticks: 0,
        buff_amplifier: 0,
        lifesteal: 0.0,
        telegraph_color: "purple",
        effects: &[],
        tags: &["shockwave", "aoe", "knockback"],
        bedrock_parity: true,
    },
    SkillSpec {
        key: "domain",
        display_name: "Domain of the Monarch",
        cooldown_ticks: 240,
        windup_ticks: 20,
        radius: 10.0,
        xp_per_hit: 0,
        knockback_base: 0.0,
        vertical_knockback: 0.0,
        dash_forward: 0.0,
        dash_up: 0.0,
        buff_duration_ticks: 200,
        buff_amplifier: 1,
        lifesteal: 0.0,
        telegraph_color: "violet",
        effects: &["speed", "strength"],
        tags: &["buff", "aoe"],
        bedrock_parity: true,
    },
    SkillSpec {
        key: "dagger_rush",
        display_name: "Dagger Rush",
        cooldown_ticks: 100,
        windup_ticks: 8,
        radius: 5.0,
        xp_per_hit: 4,
        knockback_base: 0.6,
        vertical_knockback: 0.15,
        dash_forward: 1.25,
        dash_up: 0.2,
        buff_duration_ticks: 0,
        buff_amplifier: 0,
        lifesteal: 0.0,
        telegraph_color: "gold",
        effects: &[],
        tags: &["dash", "aoe", "slash"],
        bedrock_parity: false,
    },
    SkillSpec {
        key: "shadow_exchange",
        display_name: "Shadow Exchange",
        cooldown_ticks: 160,
        windup_ticks: 0,
        radius: 12.0,
        xp_per_hit: 0,
        knockback_base: 0.0,
        vertical_knockback: 0.0,
        dash_forward: 0.0,
        dash_up: 0.0,
        buff_duration_ticks: 0,
        buff_amplifier: 0,
        lifesteal: 0.0,
        telegraph_color: "black",
        effects: &[],
        tags: &["utility", "shadow"],
        bedrock_parity: false,
    },
    SkillSpec {
        key: "bloodlust",
        display_name: "Bloodlust",
        cooldown_ticks: 360,
        windup_ticks: 15,
        radius: 9.0,
        xp_per_hit: 6,
        knockback_base: 0.0,
        vertical_knockback: 0.0,
        dash_forward: 0.0,
        dash_up: 0.0,
        buff_duration_ticks: 0,
        buff_amplifier: 0,
        lifesteal: 0.15,
        telegraph_color: "red",
        effects: &[],
        tags: &["aoe", "lifesteal"],
        bedrock_parity: false,
    },
];

/// Normalise a user-supplied skill name (`"Ruler's Authority"`, `"MUTILATE"`,
/// `"dagger-rush"` -> canonical key). Returns `None` for unknown skills.
pub fn resolve_skill_key(input: &str) -> Option<&'static str> {
    let raw = input.trim().to_ascii_lowercase();
    if raw.is_empty() {
        return None;
    }
    let normalised: String = raw
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() { c } else { '_' })
        .collect();
    let collapsed = normalised
        .split('_')
        .filter(|part| !part.is_empty())
        .collect::<Vec<_>>()
        .join("_");
    for spec in &SKILLS {
        if spec.key == collapsed || spec.key == raw {
            return Some(spec.key);
        }
    }
    match collapsed.as_str() {
        "ruler_s_authority" | "rulers_authority" => Some("ruler"),
        "domain_of_the_monarch" => Some("domain"),
        "shadow_swap" | "shadow_exchange_skill" => Some("shadow_exchange"),
        _ => None,
    }
}

/// Look up a skill spec by key/alias.
pub fn skill_spec(key: &str) -> Option<&'static SkillSpec> {
    let resolved = resolve_skill_key(key)?;
    SKILLS.iter().find(|spec| spec.key == resolved)
}

/// Bedrock `combat_skills.js` Mutilate scale damage:
/// `min(24, 8 + floor(level * 0.4))`.
#[inline]
pub fn mutilate_damage(level: i32) -> i32 {
    let lv = level.clamp(1, MAX_LEVEL) as f64;
    (8.0 + (lv * 0.4).floor()).min(24.0) as i32
}

/// Bedrock Ruler's Authority damage: `floor(scaleDmg * 0.6)`.
#[inline]
pub fn ruler_damage(level: i32) -> i32 {
    ((mutilate_damage(level) as f64) * 0.6).floor() as i32
}

/// Damage per target for a skill at `level` (0 for utility/buff skills).
pub fn skill_damage(key: &str, level: i32) -> Option<i32> {
    match resolve_skill_key(key)? {
        "mutilate" => Some(mutilate_damage(level)),
        "ruler" => Some(ruler_damage(level)),
        "domain" | "shadow_exchange" => Some(0),
        "dagger_rush" => {
            let lv = level.clamp(1, MAX_LEVEL) as f64;
            Some((10.0 + (lv * 0.5).floor()).min(30.0) as i32)
        }
        "bloodlust" => {
            let lv = level.clamp(1, MAX_LEVEL) as f64;
            Some((12.0 + (lv * 0.6).floor()).min(36.0) as i32)
        }
        _ => None,
    }
}

/// Knockback strength after target knockback resistance: `base * (1 - kbr)`.
/// `kbr` is clamped to `0..=1`.
pub fn knockback_strength(base: f64, knockback_resistance: f64) -> f64 {
    let kbr = if knockback_resistance.is_finite() {
        knockback_resistance.clamp(0.0, 1.0)
    } else {
        1.0
    };
    sanitize_non_negative(base) * (1.0 - kbr)
}

/// Evaluate a skill activation.
///
/// * `cooldown_remaining_ticks > 0` -> `ready = false`, the cast is refused
///   (`total_damage = 0`, `xp_gain = 0`), and the remaining time is echoed
///   (rounded to 1 decimal second, matching Bedrock's `.toFixed(1)` display).
/// * `targets` clamps to `0..=MAX_TARGETS`, `level` to `1..=MAX_LEVEL`.
pub fn skill_math(
    skill: &str,
    level: i32,
    cooldown_remaining_ticks: i32,
    targets: i32,
    knockback_resistance: f64,
) -> Result<Value, String> {
    let spec = skill_spec(skill).ok_or_else(|| format!("unknown skill '{skill}'"))?;
    let level = level.clamp(1, MAX_LEVEL);
    let remaining = cooldown_remaining_ticks.clamp(0, MAX_COOLDOWN_REMAINING);
    let ready = remaining == 0;
    let target_count = targets.clamp(0, MAX_TARGETS);
    let damage = skill_damage(spec.key, level).unwrap_or(0);
    let kbr = if knockback_resistance.is_finite() {
        knockback_resistance.clamp(0.0, 1.0)
    } else {
        1.0
    };
    let kb_raw = knockback_strength(spec.knockback_base, kbr);
    // Ruler's Authority refuses low knockback pushes (`> 0.15`); the Arise
    // expansions use the same threshold so knockback-immunes are unaffected.
    let kb_applies = ready
        && spec.knockback_base > 0.0
        && kb_raw > RULER_KNOCKBACK_THRESHOLD
        && target_count > 0;
    let kb_strength = if spec.knockback_base > 0.0 && kb_raw > RULER_KNOCKBACK_THRESHOLD {
        round3(kb_raw)
    } else {
        0.0
    };
    let total_damage = if ready {
        i64::from(damage) * i64::from(target_count)
    } else {
        0
    };
    let xp_gain = if ready {
        i64::from(spec.xp_per_hit) * i64::from(target_count)
    } else {
        0
    };
    let cooldown_seconds = (remaining as f64 / 20.0 * 10.0).round() / 10.0;

    let effects: Vec<Value> = spec
        .effects
        .iter()
        .map(|effect| {
            json!({
                "id": effect,
                "duration_ticks": spec.buff_duration_ticks,
                "amplifier": spec.buff_amplifier,
                "show_particles": false
            })
        })
        .collect();
    let tags: Vec<Value> = spec.tags.iter().map(|tag| json!(tag)).collect();

    Ok(json!({
        "skill": spec.key,
        "display_name": spec.display_name,
        "bedrock_parity": spec.bedrock_parity,
        "level": level,
        "ready": ready,
        "cooldown_ticks": spec.cooldown_ticks,
        "cooldown_remaining_ticks": remaining,
        "cooldown_seconds": cooldown_seconds,
        "windup_ticks": spec.windup_ticks,
        "radius": spec.radius,
        "targets": target_count,
        "damage_per_target": damage,
        "total_damage": total_damage,
        "xp_per_hit": spec.xp_per_hit,
        "xp_gain": xp_gain,
        "knockback": {
            "base": spec.knockback_base,
            "resistance": kbr,
            "strength": kb_strength,
            "threshold": RULER_KNOCKBACK_THRESHOLD,
            "applies": kb_applies,
            "vertical": spec.vertical_knockback
        },
        "dash": {
            "forward": spec.dash_forward,
            "up": spec.dash_up
        },
        "effects": effects,
        "buff_duration_ticks": spec.buff_duration_ticks,
        "buff_amplifier": spec.buff_amplifier,
        "lifesteal": spec.lifesteal,
        "telegraph_color": spec.telegraph_color,
        "tags": tags
    }))
}

/// Evaluate the idempotent boss HP<30% phase transition
/// (`story_manager.js` `sl:phase_transition` semantics).
///
/// * `phase2_flag` mirrors Bedrock's `sl:phase2 === "true"` dynamic property;
///   `phase >= 2` is treated the same way so callers can use either.
/// * A dead boss (`health <= 0`) never transitions.
/// * `health / max_health < 0.30` strictly (0.30 exactly does NOT transition).
pub fn boss_phase_math(
    boss: &str,
    health: f64,
    max_health: f64,
    phase: i32,
    phase2_flag: bool,
) -> Result<Value, String> {
    let boss_trimmed = boss.trim();
    if boss_trimmed.is_empty() {
        return Err("boss_phase requires a non-empty 'boss' id".to_string());
    }
    if !health.is_finite() || !max_health.is_finite() {
        return Err("boss_phase health and max_health must be finite numbers".to_string());
    }
    if max_health <= 0.0 {
        return Err("boss_phase max_health must be greater than zero".to_string());
    }
    let canonical_boss = canonical_entity_id(boss_trimmed);
    let ratio_raw = (health / max_health).clamp(0.0, 1.0);
    let is_alive = health > 0.0;
    let below_threshold = is_alive && ratio_raw < BOSS_PHASE_HP_RATIO;
    let already_phase2 = phase2_flag || phase >= 2;
    let current_phase = if already_phase2 { 2 } else { 1 };
    let should_transition = below_threshold && !already_phase2;
    let new_phase = if should_transition { 2 } else { current_phase };

    let actions = if should_transition {
        json!([
            {"type": "remove_component_group", "group": "sl:phase_1"},
            {"type": "add_component_group", "group": "sl:phase_2"},
            {"type": "set_phase", "phase": 2},
            {"type": "set_flag", "flag": "sl:phase2", "value": true}
        ])
    } else {
        json!([])
    };

    Ok(json!({
        "boss": canonical_boss,
        "health": health,
        "max_health": max_health,
        "hp_ratio": (ratio_raw * 1_000_000.0).round() / 1_000_000.0,
        "threshold": BOSS_PHASE_HP_RATIO,
        "is_alive": is_alive,
        "below_threshold": below_threshold,
        "phase2_flag": phase2_flag,
        "already_phase2": already_phase2,
        "current_phase": current_phase,
        "new_phase": new_phase,
        "should_transition": should_transition,
        "actions": actions
    }))
}

fn error_json(op: &str, message: &str) -> String {
    json!({
        "contract": CONTRACT_COMBAT,
        "op": op,
        "ok": false,
        "error": message
    })
    .to_string()
}

fn number_field(payload: &Value, key: &str, default: f64) -> Result<f64, String> {
    match payload.get(key) {
        None | Some(Value::Null) => Ok(default),
        Some(value) => value
            .as_f64()
            .ok_or_else(|| format!("field '{key}' must be a number")),
    }
}

fn int_field(payload: &Value, key: &str, default: i64) -> Result<i64, String> {
    match payload.get(key) {
        None | Some(Value::Null) => Ok(default),
        Some(value) => {
            if let Some(number) = value.as_i64() {
                Ok(number)
            } else if let Some(number) = value.as_f64() {
                if number.is_finite() {
                    Ok(number.round() as i64)
                } else {
                    Err(format!("field '{key}' must be a finite number"))
                }
            } else {
                Err(format!("field '{key}' must be an integer"))
            }
        }
    }
}

fn bool_or_string_flag(payload: &Value, key: &str) -> bool {
    match payload.get(key) {
        Some(Value::Bool(flag)) => *flag,
        Some(Value::String(text)) => text.eq_ignore_ascii_case("true"),
        _ => false,
    }
}

/// Dispatch an `arise.combat.v1` operation and return the JSON response.
///
/// Supported operations:
/// * `boss_phase` — payload `{boss, health, max_health, phase?, phase2?}`
/// * `skill` — payload `{skill, level?, cooldown_remaining_ticks?, targets?, knockback_resistance?}`
/// * `shadow_from_boss` — payload `{entity}`
/// * `resolve_shadow` — payload `{input?, fallback?}`
/// * `aggro` — payload `{role?, base_aggro?, distance?, shadow_count?, commander_bonus?}`
///
/// Never panics; malformed JSON or invalid fields yield `{ok:false,error}`.
pub fn evaluate(op: &str, payload_json: &str) -> String {
    let op_key = op.trim().to_ascii_lowercase();
    if op_key.is_empty() {
        return error_json("", "operation must not be empty");
    }
    let payload: Value = match serde_json::from_str(payload_json) {
        Ok(value) => value,
        Err(err) => return error_json(&op_key, &format!("invalid payload json: {err}")),
    };
    if !payload.is_object() {
        return error_json(&op_key, "payload must be a JSON object");
    }

    let result: Result<Value, String> = match op_key.as_str() {
        "boss_phase" => {
            let boss = match payload.get("boss").and_then(Value::as_str) {
                Some(text) => text,
                None => return error_json(&op_key, "boss_phase payload missing string field 'boss'"),
            };
            let health = match number_field(&payload, "health", f64::NAN) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            let max_health = match number_field(&payload, "max_health", f64::NAN) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            let phase = match int_field(&payload, "phase", 1) {
                Ok(value) => value.clamp(i32::MIN as i64, i32::MAX as i64) as i32,
                Err(err) => return error_json(&op_key, &err),
            };
            let phase2_flag = bool_or_string_flag(&payload, "phase2")
                || bool_or_string_flag(&payload, "sl:phase2");
            boss_phase_math(boss, health, max_health, phase, phase2_flag)
        }
        "skill" => {
            let skill = match payload.get("skill").and_then(Value::as_str) {
                Some(text) => text,
                None => return error_json(&op_key, "skill payload missing string field 'skill'"),
            };
            let level = match int_field(&payload, "level", 1) {
                Ok(value) => value.clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32,
                Err(err) => return error_json(&op_key, &err),
            };
            let remaining = match int_field(&payload, "cooldown_remaining_ticks", 0) {
                Ok(value) => value.clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32,
                Err(err) => return error_json(&op_key, &err),
            };
            let targets = match int_field(&payload, "targets", 0) {
                Ok(value) => value.clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32,
                Err(err) => return error_json(&op_key, &err),
            };
            let kbr = match number_field(&payload, "knockback_resistance", 0.0) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            skill_math(skill, level, remaining, targets, kbr)
        }
        "shadow_from_boss" => {
            let entity = payload
                .get("entity")
                .and_then(Value::as_str)
                .unwrap_or("")
                .trim();
            let canonical = canonical_entity_id(entity);
            let shadow = shadow::shadow_for_boss(entity);
            Ok(json!({
                "entity": canonical,
                "shadow": shadow,
                "mapped": shadow::is_boss_mapped(entity)
            }))
        }
        "resolve_shadow" => {
            let input = payload.get("input").and_then(Value::as_str).unwrap_or("");
            let fallback = payload
                .get("fallback")
                .and_then(Value::as_str)
                .unwrap_or(shadow::DEFAULT_SHADOW_ENTITY);
            let resolved = shadow::resolve_shadow_entity(input, fallback);
            Ok(json!({
                "input": input,
                "shadow": resolved,
                "valid": resolved.is_some()
            }))
        }
        "aggro" => {
            let role = payload
                .get("role")
                .and_then(Value::as_str)
                .unwrap_or("soldier");
            let base = match number_field(&payload, "base_aggro", 0.0) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            let distance = match number_field(&payload, "distance", 0.0) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            let shadow_count = match int_field(&payload, "shadow_count", 0) {
                Ok(value) => value.clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32,
                Err(err) => return error_json(&op_key, &err),
            };
            let bonus = match number_field(&payload, "commander_bonus", 0.0) {
                Ok(value) => value,
                Err(err) => return error_json(&op_key, &err),
            };
            let aggro = compute_role_aggro(role, base, distance, shadow_count, bonus);
            Ok(json!({
                "role": shadow::normalize_role(role),
                "weight": shadow::aggro_weight_for(role),
                "shadow_entity": shadow::shadow_entity_for_role(role),
                "aggro": round3(aggro),
                "aggro_raw": aggro
            }))
        }
        other => Err(format!("unknown combat operation '{other}'")),
    };

    match result {
        Ok(mut value) => {
            if let Some(object) = value.as_object_mut() {
                object.insert("contract".to_string(), json!(CONTRACT_COMBAT));
                object.insert("op".to_string(), json!(op_key));
                object.insert("ok".to_string(), json!(true));
            }
            value.to_string()
        }
        Err(message) => error_json(&op_key, &message),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mutilate_and_ruler_match_bedrock_combat_skills_js() {
        // combat_skills.js: scaleDmg = Math.min(24, 8 + Math.floor(lv * 0.4))
        // ruler: Math.floor(scaleDmg * 0.6)
        let cases = [
            (1, 8, 4),
            (4, 9, 5),
            (5, 10, 6),
            (10, 12, 7),
            (25, 18, 10),
            (40, 24, 14),
            (50, 24, 14),
            (99, 24, 14),
        ];
        for (level, expected_scale, expected_ruler) in cases {
            assert_eq!(mutilate_damage(level), expected_scale, "mutilate lv {level}");
            assert_eq!(ruler_damage(level), expected_ruler, "ruler lv {level}");
            assert_eq!(skill_damage("mutilate", level), Some(expected_scale));
            assert_eq!(skill_damage("ruler", level), Some(expected_ruler));
        }
        // Clamps levels below 1 to level 1.
        assert_eq!(mutilate_damage(0), 8);
        assert_eq!(mutilate_damage(-50), 8);
        assert_eq!(mutilate_damage(100_000), 24);
    }

    #[test]
    fn bedrock_skill_specs_match_combat_skills_js() {
        let mutilate = skill_spec("mutilate").unwrap();
        assert_eq!(mutilate.display_name, "Mutilate");
        assert_eq!(mutilate.cooldown_ticks, 80);
        assert_eq!(mutilate.windup_ticks, 10);
        assert_eq!(mutilate.radius, 6.0);
        assert_eq!(mutilate.xp_per_hit, 4);
        assert_eq!(mutilate.dash_forward, 1.1);
        assert_eq!(mutilate.dash_up, 0.18);
        assert!(mutilate.bedrock_parity);

        let ruler = skill_spec("ruler").unwrap();
        assert_eq!(ruler.display_name, "Ruler's Authority");
        assert_eq!(ruler.cooldown_ticks, 120);
        assert_eq!(ruler.windup_ticks, 14);
        assert_eq!(ruler.radius, 8.0);
        assert_eq!(ruler.xp_per_hit, 5);
        assert_eq!(ruler.knockback_base, 1.4);
        assert_eq!(ruler.vertical_knockback, 0.35);
        assert!(ruler.bedrock_parity);

        let domain = skill_spec("domain").unwrap();
        assert_eq!(domain.display_name, "Domain of the Monarch");
        assert_eq!(domain.cooldown_ticks, 240);
        assert_eq!(domain.windup_ticks, 20);
        assert_eq!(domain.radius, 10.0);
        assert_eq!(domain.buff_duration_ticks, 200);
        assert_eq!(domain.buff_amplifier, 1);
        assert_eq!(domain.effects, &["speed", "strength"]);
        assert!(domain.bedrock_parity);

        assert_eq!(skill_damage("domain", 50), Some(0));
        assert!(resolve_skill_key("MUTILATE") == Some("mutilate"));
        assert!(resolve_skill_key("Ruler's Authority") == Some("ruler"));
        assert!(resolve_skill_key("domain of the monarch") == Some("domain"));
        assert!(resolve_skill_key("nope").is_none());
    }

    #[test]
    fn skill_roster_expands_beyond_bedrock_three() {
        let keys: Vec<&str> = SKILLS.iter().map(|spec| spec.key).collect();
        assert_eq!(
            keys,
            vec!["mutilate", "ruler", "domain", "dagger_rush", "shadow_exchange", "bloodlust"]
        );
        assert_eq!(SKILLS.iter().filter(|spec| spec.bedrock_parity).count(), 3);
        assert_eq!(SKILLS.iter().filter(|spec| !spec.bedrock_parity).count(), 3);

        // Arise expansions are deterministic and clamped.
        assert_eq!(skill_damage("dagger_rush", 1), Some(10));
        assert_eq!(skill_damage("dagger_rush", 40), Some(30));
        assert_eq!(skill_damage("dagger_rush", 100), Some(30));
        assert_eq!(skill_damage("bloodlust", 1), Some(12));
        assert_eq!(skill_damage("bloodlust", 40), Some(36));
        assert_eq!(skill_damage("bloodlust", 100), Some(36));
        assert_eq!(skill_damage("shadow_exchange", 50), Some(0));
        let bloodlust = skill_spec("bloodlust").unwrap();
        assert_eq!(bloodlust.cooldown_ticks, 360);
        assert_eq!(bloodlust.lifesteal, 0.15);
        let exchange = skill_spec("shadow_exchange").unwrap();
        assert_eq!(exchange.cooldown_ticks, 160);
        assert_eq!(exchange.windup_ticks, 0);
        assert!(exchange.tags.contains(&"shadow"));
    }

    #[test]
    fn mutilate_activation_matches_bedrock_hit_and_xp_math() {
        let value: Value =
            serde_json::from_str(&evaluate("skill", r#"{"skill":"mutilate","level":12,"targets":3}"#))
                .unwrap();
        assert_eq!(value["contract"], "arise.combat.v1");
        assert_eq!(value["op"], "skill");
        assert_eq!(value["ok"], true);
        assert_eq!(value["skill"], "mutilate");
        assert_eq!(value["ready"], true);
        assert_eq!(value["damage_per_target"], 12); // 8 + floor(4.8) = 12
        assert_eq!(value["total_damage"], 36);
        assert_eq!(value["xp_per_hit"], 4);
        assert_eq!(value["xp_gain"], 12);
        assert_eq!(value["cooldown_ticks"], 80);
        assert_eq!(value["knockback"]["applies"], false);
        assert_eq!(value["dash"]["forward"], 1.1);
    }

    #[test]
    fn ruler_knockback_respects_resistance_and_threshold() {
        // 1.4 * (1 - 0) = 1.4 > 0.15 -> applies
        let zero = skill_math("ruler", 25, 0, 2, 0.0).unwrap();
        assert_eq!(zero["damage_per_target"], 10);
        assert_eq!(zero["total_damage"], 20);
        assert_eq!(zero["xp_gain"], 10);
        assert_eq!(zero["knockback"]["strength"], 1.4);
        assert_eq!(zero["knockback"]["applies"], true);

        let half = skill_math("ruler", 25, 0, 1, 0.5).unwrap();
        assert_eq!(half["knockback"]["strength"], 0.7);
        assert_eq!(half["knockback"]["applies"], true);

        // 1.4 * (1 - 0.9) = 0.14 <= 0.15 -> knockback skipped, damage still hits
        let resistant = skill_math("ruler", 25, 0, 1, 0.9).unwrap();
        assert_eq!(resistant["knockback"]["strength"], 0.0);
        assert_eq!(resistant["knockback"]["applies"], false);
        assert_eq!(resistant["damage_per_target"], 10);

        // Resistance clamps to 0..=1.
        let immune = skill_math("ruler", 25, 0, 1, 5.0).unwrap();
        assert_eq!(immune["knockback"]["resistance"], 1.0);
        assert_eq!(immune["knockback"]["applies"], false);
    }

    #[test]
    fn cooldown_remaining_blocks_cast_like_bedrock_checkcooldown() {
        let value = skill_math("mutilate", 12, 40, 3, 0.0).unwrap();
        assert_eq!(value["ready"], false);
        assert_eq!(value["cooldown_remaining_ticks"], 40);
        assert_eq!(value["cooldown_seconds"], 2.0);
        assert_eq!(value["total_damage"], 0);
        assert_eq!(value["xp_gain"], 0);
        assert_eq!(value["knockback"]["applies"], false);
        // Negative remaining is clamped to ready.
        let ready = skill_math("mutilate", 12, -5, 1, 0.0).unwrap();
        assert_eq!(ready["ready"], true);
        assert_eq!(ready["cooldown_remaining_ticks"], 0);
    }

    #[test]
    fn domain_applies_speed_and_strength_for_200_ticks() {
        let value = skill_math("domain", 30, 0, 0, 0.0).unwrap();
        assert_eq!(value["damage_per_target"], 0);
        assert_eq!(value["total_damage"], 0);
        assert_eq!(value["xp_gain"], 0);
        assert_eq!(value["buff_duration_ticks"], 200);
        assert_eq!(value["buff_amplifier"], 1);
        let effects = value["effects"].as_array().unwrap();
        assert_eq!(effects.len(), 2);
        assert_eq!(effects[0]["id"], "speed");
        assert_eq!(effects[1]["id"], "strength");
        assert_eq!(effects[0]["duration_ticks"], 200);
        assert_eq!(effects[0]["amplifier"], 1);
        assert_eq!(effects[0]["show_particles"], false);
    }

    #[test]
    fn boss_phase_transitions_below_thirty_percent_and_is_idempotent() {
        // 299.9 / 1000 < 0.30 -> transition 1 -> 2 with full action list.
        let value = boss_phase_math("sl:baran", 299.9, 1000.0, 1, false).unwrap();
        assert_eq!(value["boss"], "sl:baran");
        assert_eq!(value["below_threshold"], true);
        assert_eq!(value["already_phase2"], false);
        assert_eq!(value["current_phase"], 1);
        assert_eq!(value["new_phase"], 2);
        assert_eq!(value["should_transition"], true);
        let actions = value["actions"].as_array().unwrap();
        assert_eq!(actions.len(), 4);
        assert_eq!(actions[0]["group"], "sl:phase_1");
        assert_eq!(actions[1]["group"], "sl:phase_2");
        assert_eq!(actions[3]["flag"], "sl:phase2");

        // Fabric namespace canonicalises to the Bedrock parity id.
        let fabric = boss_phase_math("arise:baran", 299.9, 1000.0, 1, false).unwrap();
        assert_eq!(fabric["boss"], "sl:baran");

        // Exactly 30% does NOT transition (strict `<`).
        let boundary = boss_phase_math("sl:baran", 300.0, 1000.0, 1, false).unwrap();
        assert_eq!(boundary["below_threshold"], false);
        assert_eq!(boundary["should_transition"], false);
        assert_eq!(boundary["new_phase"], 1);
        assert_eq!(boundary["actions"].as_array().unwrap().len(), 0);

        // Already phase 2 (sl:phase2 property) -> idempotent no-op even below 30%.
        let idempotent = boss_phase_math("sl:baran", 50.0, 1000.0, 1, true).unwrap();
        assert_eq!(idempotent["below_threshold"], true);
        assert_eq!(idempotent["already_phase2"], true);
        assert_eq!(idempotent["should_transition"], false);
        assert_eq!(idempotent["current_phase"], 2);
        assert_eq!(idempotent["new_phase"], 2);
        assert_eq!(idempotent["actions"].as_array().unwrap().len(), 0);

        // phase >= 2 also guards; string "true" flag is accepted too.
        let phase_guard = boss_phase_math("sl:baran", 50.0, 1000.0, 2, false).unwrap();
        assert_eq!(phase_guard["should_transition"], false);
        let via_evaluate: Value = serde_json::from_str(&evaluate(
            "boss_phase",
            r#"{"boss":"arise:baran","health":50,"max_health":1000,"phase":1,"phase2":"true"}"#,
        ))
        .unwrap();
        assert_eq!(via_evaluate["ok"], true);
        assert_eq!(via_evaluate["already_phase2"], true);
        assert_eq!(via_evaluate["should_transition"], false);
    }

    #[test]
    fn boss_phase_edge_cases_are_safe() {
        // Dead boss never transitions.
        let dead = boss_phase_math("sl:baran", 0.0, 1000.0, 1, false).unwrap();
        assert_eq!(dead["is_alive"], false);
        assert_eq!(dead["below_threshold"], false);
        assert_eq!(dead["should_transition"], false);

        // Error paths.
        assert!(boss_phase_math("", 100.0, 1000.0, 1, false).is_err());
        assert!(boss_phase_math("sl:baran", f64::NAN, 1000.0, 1, false).is_err());
        assert!(boss_phase_math("sl:baran", 100.0, 0.0, 1, false).is_err());
        assert!(boss_phase_math("sl:baran", 100.0, -5.0, 1, false).is_err());
        // Health above max clamps ratio to 1.0.
        let over = boss_phase_math("sl:baran", 5000.0, 1000.0, 1, false).unwrap();
        assert_eq!(over["hp_ratio"], 1.0);
        assert_eq!(over["below_threshold"], false);
        // Negative health -> dead.
        let negative = boss_phase_math("sl:baran", -20.0, 1000.0, 1, false).unwrap();
        assert_eq!(negative["is_alive"], false);
        assert_eq!(negative["hp_ratio"], 0.0);
    }

    #[test]
    fn evaluate_handles_errors_and_other_operations() {
        let bad_json: Value = serde_json::from_str(&evaluate("skill", "not json")).unwrap();
        assert_eq!(bad_json["contract"], "arise.combat.v1");
        assert_eq!(bad_json["ok"], false);
        assert!(bad_json["error"].as_str().unwrap().contains("invalid payload json"));

        let unknown: Value =
            serde_json::from_str(&evaluate("skill", r#"{"skill":"missing"}"#)).unwrap();
        assert_eq!(unknown["ok"], false);
        assert!(unknown["error"].as_str().unwrap().contains("unknown skill"));

        let bad_op: Value =
            serde_json::from_str(&evaluate("teleport", "{}")).unwrap();
        assert_eq!(bad_op["ok"], false);
        assert!(bad_op["error"].as_str().unwrap().contains("unknown combat operation"));

        let empty_op: Value = serde_json::from_str(&evaluate("  ", "{}")).unwrap();
        assert_eq!(empty_op["ok"], false);

        let missing_boss: Value = serde_json::from_str(&evaluate("boss_phase", "{}")).unwrap();
        assert_eq!(missing_boss["ok"], false);

        let non_object: Value = serde_json::from_str(&evaluate("skill", "[1,2]")).unwrap();
        assert_eq!(non_object["ok"], false);

        let from_boss: Value = serde_json::from_str(&evaluate(
            "shadow_from_boss",
            r#"{"entity":"arise:igris"}"#,
        ))
        .unwrap();
        assert_eq!(from_boss["ok"], true);
        assert_eq!(from_boss["entity"], "sl:igris");
        assert_eq!(from_boss["shadow"], "sl:shadow_igris");
        assert_eq!(from_boss["mapped"], true);

        let unmapped: Value = serde_json::from_str(&evaluate(
            "shadow_from_boss",
            r#"{"entity":"minecraft:zombie"}"#,
        ))
        .unwrap();
        assert_eq!(unmapped["shadow"], "sl:shadow_soldier");
        assert_eq!(unmapped["mapped"], false);

        let resolve: Value = serde_json::from_str(&evaluate(
            "resolve_shadow",
            r#"{"input":"minecraft:zombie"}"#,
        ))
        .unwrap();
        assert_eq!(resolve["valid"], false);
        assert!(resolve["shadow"].is_null());
        let resolve_boss: Value = serde_json::from_str(&evaluate(
            "resolve_shadow",
            r#"{"input":"sl:igris"}"#,
        ))
        .unwrap();
        assert_eq!(resolve_boss["valid"], true);
        assert_eq!(resolve_boss["shadow"], "sl:shadow_igris");

        let resolve_ok: Value = serde_json::from_str(&evaluate(
            "resolve_shadow",
            r#"{"input":"tusk"}"#,
        ))
        .unwrap();
        assert_eq!(resolve_ok["valid"], true);
        assert_eq!(resolve_ok["shadow"], "sl:shadow_tusk");
    }

    #[test]
    fn aggro_operation_uses_role_weights() {
        let value: Value = serde_json::from_str(&evaluate(
            "aggro",
            r#"{"role":"igris","base_aggro":20,"distance":8,"shadow_count":4,"commander_bonus":0.25}"#,
        ))
        .unwrap();
        assert_eq!(value["contract"], "arise.combat.v1");
        assert_eq!(value["op"], "aggro");
        assert_eq!(value["ok"], true);
        assert_eq!(value["role"], "igris");
        assert_eq!(value["weight"], 1.35);
        assert_eq!(value["shadow_entity"], "sl:shadow_igris");
        let expected = shadow::compute_shadow_aggro(20.0 * 1.35, 8.0, 4, 0.25);
        assert_eq!(value["aggro"], round3(expected));

        // Soldier row equals the golden predecessor pack formula.
        let soldier: Value = serde_json::from_str(&evaluate(
            "aggro",
            r#"{"role":"soldier","base_aggro":20,"distance":8,"shadow_count":4,"commander_bonus":0.25}"#,
        ))
        .unwrap();
        assert_eq!(soldier["aggro"], 16.694);
    }
}
