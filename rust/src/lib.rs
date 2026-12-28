//! Arise native core (`arise_core`).
//!
//! Boundaries (see `docs/CONTRACT.md`):
//! * [`dungeon`] / [`shadow`] / [`xp`] / [`combat`] — pure, deterministic
//!   gameplay math owned by Rust. Java never re-implements these formulas.
//! * [`jni_bridge`] — the only JNI surface (13 exports, one per Java
//!   `NativeBridge` native method); every export wraps its body in
//!   `catch_unwind` so a Rust panic can never unwind across the JVM boundary.
//! * [`validator`] — off-game checks for Bedrock parity manifests/lang/packs,
//!   the Fabric 1.21.11 resource pack layout, UTF-8 hygiene, sub-1 KB PNG
//!   reports and the Pinterest-only reference log. Used by `arise-validator`.
//!
//! The Bedrock packs (`SoloLeveling_BP` / `SoloLeveling_RP`) remain standalone
//! and are never modified by this crate.

pub mod combat;
pub mod dungeon;
pub mod jni_bridge;
pub mod shadow;
pub mod validator;
pub mod xp;

/// Version of the Java <-> Rust contract documented in `docs/CONTRACT.md`.
pub const CONTRACT_VERSION: &str = "1.0.0";

/// Base name passed to `System.loadLibrary` on the Java side.
pub const NATIVE_LIBRARY_NAME: &str = "arise_core";

/// Fabric mod id, Java package and entrypoints (kept in sync with
/// `fabric.mod.json` and enforced by `validator::audit_fabric_manifest_bytes`).
pub const MOD_ID: &str = "arise";
pub const JAVA_PACKAGE: &str = "com.arise.mod";
pub const FABRIC_ENTRYPOINT: &str = "com.arise.mod.AriseMod";
pub const FABRIC_CLIENT_ENTRYPOINT: &str = "com.arise.mod.client.AriseClient";

/// JSON contract identifiers. Keep in sync with `docs/CONTRACT.md` and the
/// Python/Rust cross-checkers.
pub const CONTRACT_DUNGEON: &str = "arise.dungeon.v1";
pub const CONTRACT_XP: &str = "arise.xp.v1";
pub const CONTRACT_COMBAT: &str = "arise.combat.v1";
pub const CONTRACT_VALIDATOR: &str = "arise.validator.v1";
pub const CONTRACT_JNI: &str = "arise.jni.v1";

/// Bedrock packs namespace entities/items with `sl:`; the Fabric mod uses
/// `arise:`. Both prefixes are accepted at every Rust lookup boundary and are
/// canonicalised to the Bedrock `sl:` spelling used by parity tables.
pub const BEDROCK_PREFIX: &str = "sl:";
pub const FABRIC_PREFIX: &str = "arise:";

/// Canonicalise an entity/item id for parity-table lookups.
///
/// * trims surrounding whitespace
/// * maps `arise:<rest>` -> `sl:<rest>` so Fabric identifiers resolve against
///   the Bedrock parity tables
/// * leaves every other string untouched (vanilla `minecraft:` ids, shorthands
///   like `igris`, etc.)
#[inline]
pub fn canonical_entity_id(raw: &str) -> String {
    let trimmed = raw.trim();
    if let Some(rest) = trimmed.strip_prefix(FABRIC_PREFIX) {
        format!("{BEDROCK_PREFIX}{rest}")
    } else {
        trimmed.to_string()
    }
}

#[cfg(test)]
mod contract_tests {
    use super::*;

    #[test]
    fn contract_constants_are_stable() {
        assert_eq!(CONTRACT_VERSION, "1.0.0");
        assert_eq!(NATIVE_LIBRARY_NAME, "arise_core");
        assert_eq!(CONTRACT_DUNGEON, "arise.dungeon.v1");
        assert_eq!(CONTRACT_XP, "arise.xp.v1");
        assert_eq!(CONTRACT_COMBAT, "arise.combat.v1");
        assert_eq!(CONTRACT_VALIDATOR, "arise.validator.v1");
        assert_eq!(CONTRACT_JNI, "arise.jni.v1");
    }

    #[test]
    fn fabric_and_bedrock_ids_canonicalise_to_the_same_key() {
        assert_eq!(canonical_entity_id("arise:igris"), "sl:igris");
        assert_eq!(canonical_entity_id("  sl:igris "), "sl:igris");
        assert_eq!(canonical_entity_id("sl:igris"), "sl:igris");
        assert_eq!(canonical_entity_id("minecraft:zombie"), "minecraft:zombie");
        assert_eq!(canonical_entity_id(""), "");
    }
}
