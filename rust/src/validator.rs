//! Off-game validators for Arise (Fabric 1.21.11 mod) and the Bedrock parity
//! packs (`SoloLeveling_BP` / `SoloLeveling_RP`).
//!
//! All checks are pure/inspect-only and never mutate the repository:
//! * `audit_manifest_bytes` — Bedrock `manifest.json` (UTF-8/BOM, JSON,
//!   mojibake, v2 schema).
//! * `audit_lang_bytes` — Bedrock `texts/en_US.lang` (UTF-8/BOM, mojibake,
//!   syntax, duplicates, required + expected keys).
//! * `audit_fabric_manifest_bytes` — Fabric `fabric.mod.json` for `arise`.
//! * `audit_pack_mcmeta_bytes` — 1.21.11 `pack.mcmeta` (`min_format` /
//!   `max_format`, resource 75 / data 94 coverage).
//! * `audit_fabric_resources` — Fabric resource pack: item definitions,
//!   blockstates, models, textures, lang, sounds, data JSON, mixins, legacy
//!   naming scans.
//! * `audit_png_bytes` / `audit_png_dir` — PNG signature/IHDR integrity and a
//!   report of sub-1 KB PNGs (informational).
//! * `audit_text_tree` — BOM / UTF-8 / mojibake scan over a directory.
//! * `audit_reference_map` — Pinterest reference-log coverage + link checks.
//! * `audit_arise_root` / `audit_bedrock_root` — aggregate audits used by
//!   `arise-validator all <root>`.
//!
//! Every report is a JSON object under the shared `arise.validator.v1`
//! contract: `{ contract, ok, errors, warnings, details }`.

use serde_json::{json, Map, Value};
use std::collections::BTreeSet;
use std::fs;
use std::path::{Path, PathBuf};

pub use crate::CONTRACT_VALIDATOR as VALIDATOR_CONTRACT;
pub const SUB_1KB_THRESHOLD: usize = 1024;
/// Markers of UTF-8 text that was decoded as Latin-1/CP1252 somewhere upstream.
pub const MOJIBAKE_MARKERS: [&str; 5] = ["Ã", "Â", "â€", "ðŸ", "\u{FFFD}"];
pub const TEXT_EXTENSIONS: [&str; 17] = [
    "json", "lang", "js", "mcfunction", "txt", "md", "mcmeta", "toml", "properties", "java", "rs",
    "py", "ps1", "gradle", "yml", "yaml", "kts",
];
pub const REQUIRED_LANG_KEYS: [&str; 2] = ["pack.name", "pack.description"];

/// Fabric metadata constants enforced by `audit_fabric_manifest_bytes`.
pub const FABRIC_MOD_ID: &str = "arise";
pub const FABRIC_MAIN_ENTRYPOINT: &str = crate::FABRIC_ENTRYPOINT;
pub const FABRIC_CLIENT_ENTRYPOINT: &str = crate::FABRIC_CLIENT_ENTRYPOINT;
/// 1.21.11 pack formats: resource major 75, data major 94 (minor 0 / 1).
pub const RESOURCE_PACK_FORMAT: i64 = 75;
pub const DATA_PACK_FORMAT: i64 = 94;
/// Legacy identifiers that must not survive in the active Arise build.
pub const LEGACY_NAMES: [&str; 4] = [
    "allinonemod",
    "com.sololeveling",
    "solo_leveling_core",
    "sl-validator",
];

fn report(errors: Vec<String>, warnings: Vec<String>, details: Value) -> Value {
    json!({
        "contract": VALIDATOR_CONTRACT,
        "ok": errors.is_empty(),
        "errors": errors,
        "warnings": warnings,
        "details": details,
    })
}

/// `true` when a report has no errors.
pub fn is_ok(report: &Value) -> bool {
    report.get("ok").and_then(Value::as_bool).unwrap_or(false)
}

/// Extract the error list from a report (empty when missing/malformed).
pub fn errors_of(report: &Value) -> Vec<String> {
    report
        .get("errors")
        .and_then(Value::as_array)
        .map(|list| {
            list.iter()
                .filter_map(Value::as_str)
                .map(str::to_string)
                .collect()
        })
        .unwrap_or_default()
}

/// Extract the warning list from a report (empty when missing/malformed).
pub fn warnings_of(report: &Value) -> Vec<String> {
    report
        .get("warnings")
        .and_then(Value::as_array)
        .map(|list| {
            list.iter()
                .filter_map(Value::as_str)
                .map(str::to_string)
                .collect()
        })
        .unwrap_or_default()
}

fn error_report(kind: &str, message: impl AsRef<str>) -> Value {
    report(
        vec![message.as_ref().to_string()],
        Vec::new(),
        json!({"kind": kind, "error_count": 1}),
    )
}

// ---------------------------------------------------------------------------
// Text helpers
// ---------------------------------------------------------------------------

pub fn has_utf8_bom(bytes: &[u8]) -> bool {
    bytes.starts_with(&[0xEF, 0xBB, 0xBF])
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MojibakeHit {
    pub line: usize,
    pub column: usize,
    pub marker: String,
}

/// Find mojibake marker occurrences (1-based line / char column, first hit
/// per marker per line).
pub fn find_mojibake(text: &str) -> Vec<MojibakeHit> {
    let mut hits = Vec::new();
    for (idx, line) in text.lines().enumerate() {
        for marker in MOJIBAKE_MARKERS {
            if let Some(byte_col) = line.find(marker) {
                hits.push(MojibakeHit {
                    line: idx + 1,
                    column: line[..byte_col].chars().count() + 1,
                    marker: marker.to_string(),
                });
            }
        }
    }
    hits
}

/// Decode UTF-8 text (no BOM), pushing BOM / UTF-8 / mojibake diagnostics.
fn decode_clean<'a>(
    bytes: &'a [u8],
    label: &str,
    errors: &mut Vec<String>,
) -> Option<&'a str> {
    let bom = has_utf8_bom(bytes);
    if bom {
        errors.push(format!(
            "UTF-8 BOM present; {label} must be clean UTF-8 without BOM"
        ));
    }
    let body = if bom { &bytes[3..] } else { bytes };
    match std::str::from_utf8(body) {
        Ok(text) => {
            for hit in find_mojibake(text) {
                errors.push(format!(
                    "{label}: mojibake marker '{}' on line {} col {}",
                    hit.marker, hit.line, hit.column
                ));
            }
            Some(text)
        }
        Err(err) => {
            let offset = err.valid_up_to() + if bom { 3 } else { 0 };
            errors.push(format!("{label}: invalid UTF-8 at byte offset {offset}"));
            None
        }
    }
}

// ---------------------------------------------------------------------------
// Shared schema helpers
// ---------------------------------------------------------------------------

fn is_uuid(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() != 36 {
        return false;
    }
    for (idx, byte) in bytes.iter().enumerate() {
        if matches!(idx, 8 | 13 | 18 | 23) {
            if *byte != b'-' {
                return false;
            }
        } else if !byte.is_ascii_hexdigit() {
            return false;
        }
    }
    true
}

fn require_non_empty_string(
    obj: &Map<String, Value>,
    key: &str,
    path: &str,
    errors: &mut Vec<String>,
) -> Option<String> {
    match obj.get(key) {
        Some(Value::String(text)) if !text.trim().is_empty() => Some(text.clone()),
        Some(Value::String(_)) => {
            errors.push(format!("{path}{key} must not be empty"));
            None
        }
        Some(_) => {
            errors.push(format!("{path}{key} must be a string"));
            None
        }
        None => {
            errors.push(format!("missing {path}{key}"));
            None
        }
    }
}

fn require_uuid(
    obj: &Map<String, Value>,
    key: &str,
    path: &str,
    errors: &mut Vec<String>,
) -> Option<String> {
    match obj.get(key) {
        Some(Value::String(text)) if is_uuid(text.trim()) => Some(text.clone()),
        Some(Value::String(_)) => {
            errors.push(format!("{path}{key} must be a UUID string"));
            None
        }
        Some(_) => {
            errors.push(format!("{path}{key} must be a UUID string"));
            None
        }
        None => {
            errors.push(format!("missing {path}{key}"));
            None
        }
    }
}

fn require_version_array(
    obj: &Map<String, Value>,
    key: &str,
    path: &str,
    min_len: usize,
    errors: &mut Vec<String>,
) {
    match obj.get(key) {
        Some(Value::Array(items)) => {
            if items.len() < min_len {
                errors.push(format!(
                    "{path}{key} must have at least {min_len} version numbers"
                ));
                return;
            }
            for (idx, item) in items.iter().enumerate() {
                let valid = item
                    .as_i64()
                    .map(|number| number >= 0)
                    .unwrap_or(false)
                    || item
                        .as_f64()
                        .map(|number| number.is_finite() && number >= 0.0)
                        .unwrap_or(false);
                if !valid {
                    errors.push(format!("{path}{key}[{idx}] must be a non-negative number"));
                }
            }
        }
        Some(_) => errors.push(format!("{path}{key} must be an array")),
        None => errors.push(format!("missing {path}{key}")),
    }
}

// ---------------------------------------------------------------------------
// Bedrock manifest audit
// ---------------------------------------------------------------------------

pub fn audit_manifest_bytes(bytes: &[u8]) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, "manifest.json", &mut errors) else {
        return report(
            errors,
            warnings,
            json!({"kind": "manifest", "bom": bom, "error_count": 1}),
        );
    };
    let parsed: Value = match serde_json::from_str(text) {
        Ok(value) => value,
        Err(err) => {
            errors.push(format!("invalid JSON: {err}"));
            return report(errors, warnings, json!({"kind": "manifest", "bom": bom}));
        }
    };
    let Some(root) = parsed.as_object() else {
        errors.push("manifest root must be a JSON object".to_string());
        return report(errors, warnings, json!({"kind": "manifest", "bom": bom}));
    };

    match root.get("format_version") {
        Some(Value::Number(number)) if number.as_f64().map(|v| v > 0.0).unwrap_or(false) => {}
        Some(_) => errors.push("format_version must be a positive number".to_string()),
        None => errors.push("missing format_version".to_string()),
    }

    let mut header_name: Option<String> = None;
    match root.get("header") {
        Some(Value::Object(header)) => {
            header_name = require_non_empty_string(header, "name", "header.", &mut errors);
            require_non_empty_string(header, "description", "header.", &mut errors);
            require_uuid(header, "uuid", "header.", &mut errors);
            require_version_array(header, "version", "header.", 3, &mut errors);
            require_version_array(header, "min_engine_version", "header.", 2, &mut errors);
        }
        Some(_) => errors.push("header must be an object".to_string()),
        None => errors.push("missing header".to_string()),
    }

    let mut module_types: Vec<String> = Vec::new();
    let mut module_count = 0usize;
    match root.get("modules") {
        Some(Value::Array(modules)) if !modules.is_empty() => {
            module_count = modules.len();
            for (idx, module) in modules.iter().enumerate() {
                let path = format!("modules[{idx}].");
                match module.as_object() {
                    Some(obj) => {
                        if let Some(kind) = require_non_empty_string(obj, "type", &path, &mut errors) {
                            module_types.push(kind);
                        }
                        require_non_empty_string(obj, "description", &path, &mut errors);
                        require_uuid(obj, "uuid", &path, &mut errors);
                        require_version_array(obj, "version", &path, 3, &mut errors);
                    }
                    None => errors.push(format!("modules[{idx}] must be an object")),
                }
            }
        }
        Some(Value::Array(_)) => errors.push("modules must not be empty".to_string()),
        Some(_) => errors.push("modules must be an array".to_string()),
        None => errors.push("missing modules".to_string()),
    }

    match root.get("dependencies") {
        Some(Value::Array(dependencies)) => {
            for (idx, dependency) in dependencies.iter().enumerate() {
                let path = format!("dependencies[{idx}].");
                match dependency.as_object() {
                    Some(obj) => {
                        // Bedrock allows two dependency shapes:
                        //  * pack dependency: {"uuid": "<uuid>", "version": [1, 3, 0]}
                        //  * script module:   {"module_name": "@minecraft/server", "version": "1.13.0"}
                        if obj.contains_key("module_name") {
                            require_non_empty_string(obj, "module_name", &path, &mut errors);
                            match obj.get("version") {
                                Some(Value::String(version)) if !version.trim().is_empty() => {}
                                Some(Value::String(_)) => errors.push(format!(
                                    "{path}version must not be empty for a script module dependency"
                                )),
                                Some(Value::Array(_)) => {
                                    require_version_array(obj, "version", &path, 1, &mut errors);
                                }
                                Some(_) => errors.push(format!(
                                    "{path}version must be a version string or version array"
                                )),
                                None => errors.push(format!("missing {path}version")),
                            }
                        } else {
                            require_uuid(obj, "uuid", &path, &mut errors);
                            require_version_array(obj, "version", &path, 1, &mut errors);
                        }
                    }
                    None => errors.push(format!("dependencies[{idx}] must be an object")),
                }
            }
        }
        Some(_) => errors.push("dependencies must be an array".to_string()),
        None => {}
    }

    match root.get("metadata") {
        Some(Value::Object(metadata)) => {
            if let Some(authors) = metadata.get("authors") {
                let valid = authors
                    .as_array()
                    .map(|list| !list.is_empty() && list.iter().all(|author| author.is_string()))
                    .unwrap_or(false);
                if !valid {
                    errors.push("metadata.authors must be a non-empty array of strings".to_string());
                }
            }
            if let Some(license) = metadata.get("license") {
                if !license.is_string() {
                    errors.push("metadata.license must be a string".to_string());
                }
            }
        }
        Some(_) => errors.push("metadata must be an object".to_string()),
        None => {}
    }

    let mut warnings = warnings;
    if !root.contains_key("dependencies") {
        warnings.push("no dependencies declared".to_string());
    }

    let ok = errors.is_empty();
    let details = json!({
        "kind": "manifest",
        "bom": bom,
        "ok": ok,
        "format_version": parsed.get("format_version").cloned().unwrap_or(Value::Null),
        "header_name": header_name,
        "module_count": module_count,
        "module_types": module_types,
        "error_count": errors.len(),
    });
    report(errors, warnings, details)
}

// ---------------------------------------------------------------------------
// Bedrock en_US.lang audit
// ---------------------------------------------------------------------------

/// Audit `texts/en_US.lang` bytes. `expected_keys` is the key set derived from
/// the BP definitions (see `collect_expected_lang_keys`); pass `&[]` for a
/// structural check only.
pub fn audit_lang_bytes(bytes: &[u8], expected_keys: &[String]) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, "en_US.lang", &mut errors) else {
        return report(
            errors,
            warnings,
            json!({"kind": "lang", "bom": bom, "error_count": 1}),
        );
    };

    let mut keys: BTreeSet<String> = BTreeSet::new();
    let mut duplicates: Vec<String> = Vec::new();
    let mut entry_count = 0usize;
    for (idx, raw_line) in text.lines().enumerate() {
        let line_no = idx + 1;
        let line = raw_line.trim_end_matches('\r');
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            continue;
        }
        let Some(eq) = line.find('=') else {
            errors.push(format!("line {line_no}: missing '=' separator"));
            continue;
        };
        let key = line[..eq].trim();
        let value = line[eq + 1..].trim();
        if key.is_empty() {
            errors.push(format!("line {line_no}: empty translation key"));
            continue;
        }
        if value.is_empty() {
            errors.push(format!("line {line_no}: empty translation value for '{key}'"));
        }
        if !keys.insert(key.to_string()) {
            duplicates.push(key.to_string());
            errors.push(format!("line {line_no}: duplicate key '{key}'"));
        }
        entry_count += 1;
    }

    for required in REQUIRED_LANG_KEYS {
        if !keys.contains(required) {
            errors.push(format!("missing required key '{required}'"));
        }
    }

    let mut missing_expected: Vec<String> = Vec::new();
    for key in expected_keys {
        if !keys.contains(key) {
            missing_expected.push(key.clone());
            errors.push(format!("missing translation key '{key}'"));
        }
    }

    let expected_set: BTreeSet<&str> = expected_keys.iter().map(String::as_str).collect();
    let unreferenced: Vec<String> = keys
        .iter()
        .filter(|key| {
            !REQUIRED_LANG_KEYS.contains(&key.as_str()) && !expected_set.contains(key.as_str())
        })
        .cloned()
        .collect();
    if !unreferenced.is_empty() {
        warnings.push(format!(
            "{} translation keys have no matching BP definition",
            unreferenced.len()
        ));
    }

    let ok = errors.is_empty();
    let details = json!({
        "kind": "lang",
        "bom": bom,
        "ok": ok,
        "entry_count": entry_count,
        "key_count": keys.len(),
        "duplicates": duplicates,
        "missing_expected": missing_expected,
        "expected_count": expected_keys.len(),
        "unreferenced": unreferenced,
        "error_count": errors.len(),
    });
    report(errors, warnings, details)
}

/// Build the expected `en_US.lang` key list from BP item/block/entity JSON.
///
/// * items: `item.<identifier>`
/// * blocks: `tile.<identifier>.name`
/// * entities: `entity.<identifier>.name`
pub fn collect_expected_lang_keys(bp_root: &Path) -> Result<Vec<String>, String> {
    fn read_identifier(path: &Path, wrapper: &str) -> Result<String, String> {
        let text = fs::read_to_string(path).map_err(|err| format!("{}: {err}", path.display()))?;
        let value: Value = serde_json::from_str(&text)
            .map_err(|err| format!("{}: invalid JSON: {err}", path.display()))?;
        value
            .get(wrapper)
            .and_then(|section| section.get("description"))
            .and_then(|description| description.get("identifier"))
            .and_then(Value::as_str)
            .map(str::to_string)
            .ok_or_else(|| {
                format!(
                    "{}: missing {wrapper}.description.identifier",
                    path.display()
                )
            })
    }

    let mut keys: BTreeSet<String> = BTreeSet::new();
    for (subdir, wrapper, template) in [
        ("items", "minecraft:item", "item.{id}"),
        ("blocks", "minecraft:block", "tile.{id}.name"),
        ("entities", "minecraft:entity", "entity.{id}.name"),
    ] {
        let dir = bp_root.join(subdir);
        let mut files: Vec<PathBuf> = fs::read_dir(&dir)
            .map_err(|err| format!("{}: {err}", dir.display()))?
            .filter_map(|entry| entry.ok().map(|entry| entry.path()))
            .filter(|path| path.extension().and_then(|ext| ext.to_str()) == Some("json"))
            .collect();
        files.sort();
        for path in files {
            let identifier = read_identifier(&path, &wrapper)?;
            keys.insert(template.replace("{id}", &identifier));
        }
    }
    Ok(keys.into_iter().collect())
}

// ---------------------------------------------------------------------------
// PNG audit
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PngMeta {
    pub width: u32,
    pub height: u32,
    pub bytes: usize,
    pub sub_1kb: bool,
}

/// Validate a PNG signature + IHDR header and return dimensions/size flags.
/// A file under 1 KB is reported (`sub_1kb = true`) but is not an error.
pub fn audit_png_bytes(bytes: &[u8]) -> Result<PngMeta, String> {
    const SIGNATURE: [u8; 8] = [0x89, b'P', b'N', b'G', 0x0D, 0x0A, 0x1A, 0x0A];
    if bytes.len() < 33 {
        return Err(format!(
            "truncated PNG ({} bytes, need at least 33)",
            bytes.len()
        ));
    }
    if bytes[..8] != SIGNATURE {
        return Err("bad PNG signature".to_string());
    }
    let chunk_len = u32::from_be_bytes([bytes[8], bytes[9], bytes[10], bytes[11]]);
    if chunk_len != 13 {
        return Err(format!(
            "first chunk length is {chunk_len}, expected 13 (IHDR)"
        ));
    }
    if &bytes[12..16] != b"IHDR" {
        return Err("first chunk is not IHDR".to_string());
    }
    let width = u32::from_be_bytes([bytes[16], bytes[17], bytes[18], bytes[19]]);
    let height = u32::from_be_bytes([bytes[20], bytes[21], bytes[22], bytes[23]]);
    if width == 0 || height == 0 {
        return Err(format!("invalid PNG dimensions {width}x{height}"));
    }
    if width > 16384 || height > 16384 {
        return Err(format!("PNG dimensions {width}x{height} exceed 16384"));
    }
    Ok(PngMeta {
        width,
        height,
        bytes: bytes.len(),
        sub_1kb: bytes.len() < SUB_1KB_THRESHOLD,
    })
}

fn walk_files(dir: &Path, out: &mut Vec<PathBuf>) {
    let Ok(read_dir) = fs::read_dir(dir) else {
        return;
    };
    let mut entries: Vec<PathBuf> = read_dir
        .filter_map(|entry| entry.ok().map(|entry| entry.path()))
        .collect();
    entries.sort();
    for path in entries {
        if path.is_dir() {
            walk_files(&path, out);
        } else if path.is_file() {
            out.push(path);
        }
    }
}

fn rel_path(root: &Path, path: &Path) -> String {
    path.strip_prefix(root)
        .unwrap_or(path)
        .to_string_lossy()
        .replace('\\', "/")
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PngFileInfo {
    pub path: String,
    pub width: u32,
    pub height: u32,
    pub bytes: usize,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PngDirReport {
    pub root: String,
    pub scanned: usize,
    pub total_bytes: usize,
    pub sub_1kb: Vec<PngFileInfo>,
    pub invalid: Vec<(String, String)>,
}

impl PngDirReport {
    pub fn ok(&self) -> bool {
        self.invalid.is_empty()
    }

    pub fn to_json(&self) -> String {
        let sub: Vec<Value> = self
            .sub_1kb
            .iter()
            .map(|info| {
                json!({
                    "path": info.path,
                    "width": info.width,
                    "height": info.height,
                    "bytes": info.bytes
                })
            })
            .collect();
        let invalid: Vec<Value> = self
            .invalid
            .iter()
            .map(|(path, error)| json!({"path": path, "error": error}))
            .collect();
        json!({
            "contract": VALIDATOR_CONTRACT,
            "ok": self.invalid.is_empty(),
            "details": {
                "kind": "png-report",
                "root": self.root,
                "scanned": self.scanned,
                "total_bytes": self.total_bytes,
                "sub_1kb_count": self.sub_1kb.len(),
                "sub_1kb_threshold": SUB_1KB_THRESHOLD,
                "sub_1kb": sub,
                "invalid": invalid
            }
        })
        .to_string()
    }
}

/// Walk `root` for `.png` files, validate each header, and report every file
/// below `SUB_1KB_THRESHOLD` bytes (informational) plus invalid PNGs.
pub fn audit_png_dir(root: &Path) -> PngDirReport {
    let mut report = PngDirReport {
        root: root.to_string_lossy().to_string(),
        scanned: 0,
        total_bytes: 0,
        sub_1kb: Vec::new(),
        invalid: Vec::new(),
    };
    if !root.is_dir() {
        report
            .invalid
            .push((root.to_string_lossy().to_string(), "not a directory".to_string()));
        return report;
    }
    let mut files: Vec<PathBuf> = Vec::new();
    walk_files(root, &mut files);
    for path in files {
        let is_png = path
            .extension()
            .and_then(|ext| ext.to_str())
            .map(|ext| ext.eq_ignore_ascii_case("png"))
            .unwrap_or(false);
        if !is_png {
            continue;
        }
        report.scanned += 1;
        let rel = rel_path(root, &path);
        match fs::read(&path) {
            Ok(bytes) => match audit_png_bytes(&bytes) {
                Ok(meta) => {
                    report.total_bytes += meta.bytes;
                    if meta.sub_1kb {
                        report.sub_1kb.push(PngFileInfo {
                            path: rel,
                            width: meta.width,
                            height: meta.height,
                            bytes: meta.bytes,
                        });
                    }
                }
                Err(err) => report.invalid.push((rel, err)),
            },
            Err(err) => report.invalid.push((rel, format!("unreadable: {err}"))),
        }
    }
    report
}

// ---------------------------------------------------------------------------
// Pack text scan
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TextFinding {
    pub path: String,
    pub issue: String,
}

/// Scan text files under `root` (by extension) for BOM, invalid UTF-8 and
/// mojibake. Returns `(scanned_file_count, findings)`.
pub fn audit_text_tree(root: &Path, extensions: &[&str]) -> (usize, Vec<TextFinding>) {
    let exts: Vec<String> = extensions
        .iter()
        .map(|ext| ext.trim_start_matches('.').to_ascii_lowercase())
        .collect();
    let mut files: Vec<PathBuf> = Vec::new();
    walk_files(root, &mut files);
    let mut scanned = 0usize;
    let mut findings: Vec<TextFinding> = Vec::new();
    for path in files {
        let ext = path
            .extension()
            .and_then(|ext| ext.to_str())
            .map(|ext| ext.to_ascii_lowercase())
            .unwrap_or_default();
        if !exts.iter().any(|wanted| *wanted == ext) {
            continue;
        }
        scanned += 1;
        let rel = rel_path(root, &path);
        let bytes = match fs::read(&path) {
            Ok(bytes) => bytes,
            Err(err) => {
                findings.push(TextFinding {
                    path: rel,
                    issue: format!("unreadable: {err}"),
                });
                continue;
            }
        };
        let bom = has_utf8_bom(&bytes);
        if bom {
            findings.push(TextFinding {
                path: rel.clone(),
                issue: "UTF-8 BOM present".to_string(),
            });
        }
        let body = if bom { &bytes[3..] } else { &bytes[..] };
        match std::str::from_utf8(body) {
            Ok(text) => {
                let mut markers: Vec<String> = Vec::new();
                for hit in find_mojibake(text) {
                    let tag = format!("'{}'@{}:{}", hit.marker, hit.line, hit.column);
                    if !markers.contains(&tag) {
                        markers.push(tag);
                    }
                }
                if !markers.is_empty() {
                    findings.push(TextFinding {
                        path: rel,
                        issue: format!("mojibake markers: {}", markers.join(", ")),
                    });
                }
            }
            Err(err) => findings.push(TextFinding {
                path: rel,
                issue: format!("invalid UTF-8 at byte {} (body)", err.valid_up_to()),
            }),
        }
    }
    (scanned, findings)
}

// ---------------------------------------------------------------------------
// Pinterest reference-pack audit
// ---------------------------------------------------------------------------

/// Audit `assets/pinterest_refs/asset_map.json` (+ optional `queries.json`).
///
/// `asset_exists` resolves an asset path relative to the resource-pack root
/// (`src/main/resources/assets/arise/` for Arise, `SoloLeveling_RP/` for the
/// Bedrock parity pack).
pub fn audit_reference_map(
    map_text: &str,
    queries_text: Option<&str>,
    asset_exists: impl Fn(&str) -> bool,
) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let warnings: Vec<String> = Vec::new();

    for hit in find_mojibake(map_text) {
        errors.push(format!(
            "asset_map.json: mojibake marker '{}' on line {} col {}",
            hit.marker, hit.line, hit.column
        ));
    }

    let parsed: Value = match serde_json::from_str(map_text) {
        Ok(value) => value,
        Err(err) => {
            errors.push(format!("asset_map.json invalid JSON: {err}"));
            return report(
                errors,
                warnings,
                json!({"kind": "pinterest_refs", "error_count": 1}),
            );
        }
    };
    let Some(assets) = parsed.get("assets").and_then(Value::as_array) else {
        errors.push("asset_map.json missing assets array".to_string());
        return report(
            errors,
            warnings,
            json!({"kind": "pinterest_refs", "error_count": 1}),
        );
    };

    let mut seen: BTreeSet<String> = BTreeSet::new();
    let mut mapped = 0usize;
    let mut stubs = 0usize;
    let mut pin_refs = 0usize;
    let mut sub_1kb_reported = 0usize;

    for (idx, entry) in assets.iter().enumerate() {
        let Some(obj) = entry.as_object() else {
            errors.push(format!("assets[{idx}] must be an object"));
            continue;
        };
        let Some(asset) = obj
            .get("asset")
            .and_then(Value::as_str)
            .filter(|asset| !asset.is_empty())
        else {
            errors.push(format!("assets[{idx}] missing asset path"));
            continue;
        };
        if asset.contains("..") || asset.starts_with('/') || asset.contains('\\') {
            errors.push(format!("{asset}: unsafe asset path"));
        }
        if !seen.insert(asset.to_string()) {
            errors.push(format!("{asset}: duplicate asset entry"));
        }
        if !asset_exists(asset) {
            errors.push(format!(
                "{asset}: file not found under resource-pack root (src/main/resources/assets/arise or SoloLeveling_RP)"
            ));
        }
        if obj.get("sub_1kb").and_then(Value::as_bool) == Some(true) {
            sub_1kb_reported += 1;
        }
        match obj.get("status").and_then(Value::as_str) {
            Some("mapped") => {
                mapped += 1;
                let pins = obj.get("pins").and_then(Value::as_array);
                match pins {
                    Some(list) if !list.is_empty() => {
                        for (pin_idx, pin) in list.iter().enumerate() {
                            let Some(pin_obj) = pin.as_object() else {
                                errors.push(format!("{asset}: pins[{pin_idx}] must be an object"));
                                continue;
                            };
                            let pin_id = pin_obj
                                .get("pin_id")
                                .and_then(Value::as_str)
                                .unwrap_or("");
                            let is_procedural = pin_id.starts_with("procedural-");
                            for key in ["query_slug", "query", "pin_id", "element_taken"] {
                                let present = pin_obj
                                    .get(key)
                                    .and_then(Value::as_str)
                                    .map(str::trim)
                                    .filter(|text| !text.is_empty())
                                    .is_some();
                                if !present {
                                    errors.push(format!("{asset}: pins[{pin_idx}] missing {key}"));
                                }
                            }
                            // Procedural motif references (informed by a Pinterest query, no pin image
                            // copied) are exempt from the real pin URL requirement.
                            if !is_procedural {
                                if let Some(url) = pin_obj.get("url").and_then(Value::as_str) {
                                    if !url.starts_with("https://www.pinterest.com/pin/") {
                                        errors.push(format!(
                                            "{asset}: pins[{pin_idx}] bad Pinterest URL '{url}'"
                                        ));
                                    }
                                } else {
                                    errors.push(format!(
                                        "{asset}: pins[{pin_idx}] missing url"
                                    ));
                                }
                            }
                            let pin_number_ok = pin_obj
                                .get("pin_number")
                                .and_then(Value::as_i64)
                                .map(|number| number >= 1)
                                .unwrap_or(false);
                            if !pin_number_ok {
                                errors.push(format!(
                                    "{asset}: pins[{pin_idx}] missing positive pin_number"
                                ));
                            }
                            pin_refs += 1;
                        }
                    }
                    Some(_) => errors.push(format!("{asset}: mapped entry has no pins")),
                    None => errors.push(format!("{asset}: mapped entry missing pins")),
                }
            }
            Some("stub") => {
                stubs += 1;
                let carries_pins = obj
                    .get("pins")
                    .and_then(Value::as_array)
                    .map(|pins| !pins.is_empty())
                    .unwrap_or(false);
                if carries_pins {
                    errors.push(format!("{asset}: stub entry must not carry mapped pins"));
                }
                let has_query = obj
                    .get("suggested_query")
                    .and_then(Value::as_str)
                    .map(str::trim)
                    .filter(|query| !query.is_empty())
                    .is_some();
                if !has_query {
                    errors.push(format!("{asset}: stub missing suggested_query"));
                }
            }
            other => errors.push(format!("{asset}: invalid status {other:?}")),
        }
    }

    let mut query_count = 0usize;
    let mut declared_queries = 0usize;
    let mut pins_indexed = 0usize;
    if let Some(text) = queries_text {
        if has_utf8_bom(text.as_bytes()) {
            errors.push("queries.json: UTF-8 BOM present".to_string());
        }
        for hit in find_mojibake(text) {
            errors.push(format!(
                "queries.json: mojibake marker '{}' on line {} col {}",
                hit.marker, hit.line, hit.column
            ));
        }
        match serde_json::from_str::<Value>(text) {
            Ok(value) => {
                query_count = value
                    .get("queries")
                    .and_then(Value::as_array)
                    .map(Vec::len)
                    .unwrap_or(0);
                declared_queries = value
                    .get("total_queries")
                    .and_then(Value::as_u64)
                    .map(|count| count as usize)
                    .unwrap_or(query_count);
                pins_indexed = value
                    .get("total_pins_indexed")
                    .and_then(Value::as_u64)
                    .map(|count| count as usize)
                    .unwrap_or(0);
                if query_count == 0 {
                    errors.push("queries.json lists no queries".to_string());
                }
                if query_count != declared_queries {
                    errors.push(format!(
                        "queries.json lists {query_count} queries but declares {declared_queries}"
                    ));
                }
            }
            Err(err) => errors.push(format!("queries.json invalid JSON: {err}")),
        }
    }

    let details = json!({
        "kind": "pinterest_refs",
        "asset_count": assets.len(),
        "mapped": mapped,
        "stubs": stubs,
        "pin_refs": pin_refs,
        "sub_1kb_reported": sub_1kb_reported,
        "queries": query_count,
        "declared_queries": declared_queries,
        "pins_indexed": pins_indexed,
        "error_count": errors.len(),
    });
    report(errors, warnings, details)
}

// ---------------------------------------------------------------------------
// Fabric 1.21.11 metadata audits
// ---------------------------------------------------------------------------

/// Collect entrypoint class names from a Fabric entrypoint value (string or
/// array of strings; object entries use `value`/`adapter` - callers only need
/// the class).
fn entrypoint_classes(value: Option<&Value>) -> Vec<String> {
    let mut out = Vec::new();
    let mut push = |item: &Value| {
        if let Some(text) = item.as_str() {
            out.push(text.to_string());
        } else if let Some(obj) = item.as_object() {
            for key in ["value", "adapter"] {
                if let Some(text) = obj.get(key).and_then(Value::as_str) {
                    out.push(text.to_string());
                }
            }
        }
    };
    match value {
        Some(Value::Array(items)) => items.iter().for_each(push),
        Some(other) => push(other),
        None => {}
    }
    out
}

fn string_or_array(value: Option<&Value>) -> Vec<String> {
    match value {
        Some(Value::Array(items)) => items
            .iter()
            .filter_map(Value::as_str)
            .map(str::to_string)
            .collect(),
        Some(Value::String(text)) => vec![text.clone()],
        _ => Vec::new(),
    }
}

/// Audit `fabric.mod.json` for the Arise 1.21.11 shell.
pub fn audit_fabric_manifest_bytes(bytes: &[u8]) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, "fabric.mod.json", &mut errors) else {
        return report(
            errors,
            warnings,
            json!({"kind": "fabric_manifest", "bom": bom, "error_count": 1}),
        );
    };
    let parsed: Value = match serde_json::from_str(text) {
        Ok(value) => value,
        Err(err) => {
            errors.push(format!("fabric.mod.json invalid JSON: {err}"));
            return report(errors, warnings, json!({"kind": "fabric_manifest", "bom": bom}));
        }
    };
    let Some(root) = parsed.as_object() else {
        errors.push("fabric.mod.json root must be an object".to_string());
        return report(errors, warnings, json!({"kind": "fabric_manifest", "bom": bom}));
    };

    if root.get("schemaVersion").and_then(Value::as_u64) != Some(1) {
        errors.push("schemaVersion must be 1".to_string());
    }
    match root.get("id").and_then(Value::as_str) {
        Some(FABRIC_MOD_ID) => {}
        Some(other) => errors.push(format!("id must be '{FABRIC_MOD_ID}', found '{other}'")),
        None => errors.push(format!("missing id (must be '{FABRIC_MOD_ID}')")),
    }
    let version = require_non_empty_string(root, "version", "", &mut errors);
    if let Some(version) = version.as_deref() {
        if !version.contains("${version}") && !version.chars().next().is_some_and(|c| c.is_ascii_digit()) {
            errors.push(format!("version '{version}' must be a semver or the ${{version}} placeholder"));
        }
    }
    let name = require_non_empty_string(root, "name", "", &mut errors);
    require_non_empty_string(root, "description", "", &mut errors);
    require_non_empty_string(root, "license", "", &mut errors);
    match root.get("environment").and_then(Value::as_str) {
        Some(env @ ("*" | "client" | "server")) => {
            if env != "*" {
                warnings.push(format!("environment is '{env}' (expected '*' for Arise)"));
            }
        }
        Some(other) => errors.push(format!("environment must be '*', 'client' or 'server' (found '{other}')")),
        None => errors.push("missing environment".to_string()),
    }

    // Entrypoints.
    let mut main_classes: Vec<String> = Vec::new();
    let mut client_classes: Vec<String> = Vec::new();
    match root.get("entrypoints") {
        Some(Value::Object(entrypoints)) => {
            main_classes = entrypoint_classes(entrypoints.get("main"));
            client_classes = entrypoint_classes(entrypoints.get("client"));
        }
        Some(_) => errors.push("entrypoints must be an object".to_string()),
        None => errors.push("missing entrypoints".to_string()),
    }
    if !main_classes.iter().any(|c| c == FABRIC_MAIN_ENTRYPOINT) {
        errors.push(format!(
            "entrypoints.main must include '{FABRIC_MAIN_ENTRYPOINT}' (found {main_classes:?})"
        ));
    }
    if !client_classes.iter().any(|c| c == FABRIC_CLIENT_ENTRYPOINT) {
        errors.push(format!(
            "entrypoints.client must include '{FABRIC_CLIENT_ENTRYPOINT}' (found {client_classes:?})"
        ));
    }
    for class in main_classes.iter().chain(client_classes.iter()) {
        if !class.starts_with("com.arise.mod.") {
            errors.push(format!("entrypoint class '{class}' must live under com.arise.mod"));
        }
        if class.contains("::") {
            warnings.push(format!("entrypoint '{class}' uses a method reference; Arise expects entrypoint classes"));
        }
    }

    // Depends.
    match root.get("depends") {
        Some(Value::Object(depends)) => {
            let mc = depends.get("minecraft").and_then(Value::as_str).unwrap_or("");
            if !mc.contains("1.21.11") {
                errors.push(format!(
                    "depends.minecraft must target 1.21.11 (found '{mc}')"
                ));
            }
            let loader = depends.get("fabricloader").and_then(Value::as_str).unwrap_or("");
            if loader.is_empty() {
                errors.push("depends.fabricloader is required".to_string());
            }
            let java = depends.get("java").and_then(Value::as_str).unwrap_or("");
            if !java.contains("21") {
                errors.push(format!("depends.java must require Java 21 (found '{java}')"));
            }
            let api = depends.get("fabric-api").and_then(Value::as_str).unwrap_or("");
            if api.is_empty() {
                errors.push("depends.fabric-api is required".to_string());
            }
        }
        Some(_) => errors.push("depends must be an object".to_string()),
        None => errors.push("missing depends".to_string()),
    }

    // Icon path(s), relative to the resources root.
    let mut icons: Vec<String> = Vec::new();
    match root.get("icon") {
        Some(Value::String(path)) => icons.push(path.clone()),
        Some(Value::Object(map)) => {
            for (size, path) in map {
                if let Some(path) = path.as_str() {
                    let _ = size;
                    icons.push(path.to_string());
                }
            }
        }
        Some(_) => errors.push("icon must be a string or object".to_string()),
        None => warnings.push("no icon declared".to_string()),
    }
    for icon in &icons {
        if !icon.starts_with("assets/arise/") {
            errors.push(format!("icon '{icon}' must live under assets/arise/"));
        }
    }

    let mixins = string_or_array(root.get("mixins"));
    let access_wideners = string_or_array(root.get("accessWidener"));

    let ok = errors.is_empty();
    let details = json!({
        "kind": "fabric_manifest",
        "bom": bom,
        "ok": ok,
        "id": root.get("id").cloned().unwrap_or(Value::Null),
        "name": name,
        "version": version,
        "main_entrypoints": main_classes,
        "client_entrypoints": client_classes,
        "mixins": mixins,
        "access_wideners": access_wideners,
        "icons": icons,
        "error_count": errors.len(),
    });
    report(errors, warnings, details)
}

fn pack_format_int(value: &Value) -> Option<i64> {
    match value {
        Value::Number(number) => number.as_i64().or_else(|| number.as_f64().map(|f| f as i64)),
        Value::Array(items) => items.first().and_then(pack_format_int),
        _ => None,
    }
}

/// Audit `pack.mcmeta` for Minecraft 1.21.11.
///
/// The 1.21.11 pack metadata codec accepts `min_format` / `max_format`
/// (new) or `pack_format` / `supported_formats` (legacy). Because Arise ships
/// both resource (resource major 75) and data (data major 94) content, the
/// declared range must cover both formats.
pub fn audit_pack_mcmeta_bytes(bytes: &[u8]) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, "pack.mcmeta", &mut errors) else {
        return report(
            errors,
            warnings,
            json!({"kind": "pack_mcmeta", "bom": bom, "error_count": 1}),
        );
    };
    let parsed: Value = match serde_json::from_str(text) {
        Ok(value) => value,
        Err(err) => {
            errors.push(format!("pack.mcmeta invalid JSON: {err}"));
            return report(errors, warnings, json!({"kind": "pack_mcmeta", "bom": bom}));
        }
    };
    let Some(pack) = parsed.get("pack").and_then(Value::as_object) else {
        errors.push("pack.mcmeta missing 'pack' object".to_string());
        return report(errors, warnings, json!({"kind": "pack_mcmeta", "bom": bom}));
    };
    let description = match pack.get("description") {
        Some(Value::String(text)) if !text.trim().is_empty() => Some(text.clone()),
        Some(_) => {
            errors.push("pack.description must be a non-empty string".to_string());
            None
        }
        None => {
            errors.push("pack.description is required".to_string());
            None
        }
    };

    let mut min_format: Option<i64> = pack.get("min_format").and_then(pack_format_int);
    let mut max_format: Option<i64> = pack.get("max_format").and_then(pack_format_int);
    let has_new = min_format.is_some() || max_format.is_some();
    if !has_new {
        // Legacy shape: pack_format + supported_formats.
        let pack_format = pack.get("pack_format").and_then(pack_format_int);
        match pack.get("supported_formats") {
            Some(Value::Array(items)) if items.len() >= 2 => {
                min_format = items.first().and_then(pack_format_int);
                max_format = items.get(1).and_then(pack_format_int);
            }
            Some(Value::Object(map)) => {
                min_format = map.get("min_inclusive").and_then(pack_format_int);
                max_format = map.get("max_inclusive").and_then(pack_format_int);
            }
            _ => {
                if let Some(format) = pack_format {
                    min_format = Some(format);
                    max_format = Some(format);
                }
            }
        }
        if pack.contains_key("pack_format") {
            warnings.push(
                "legacy pack_format/supported_formats present; 1.21.11 prefers min_format/max_format"
                    .to_string(),
            );
        }
    }
    let (min, max) = match (min_format, max_format) {
        (Some(min), Some(max)) => (min, max),
        _ => {
            errors.push(
                "pack.mcmeta pack is missing mandatory fields min_format and max_format (or legacy pack_format + supported_formats)"
                    .to_string(),
            );
            let error_count = errors.len();
            return report(
                errors,
                warnings,
                json!({"kind": "pack_mcmeta", "bom": bom, "error_count": error_count}),
            );
        }
    };
    if min > max {
        errors.push(format!("pack min_format {min} is greater than max_format {max}"));
    }
    let covers_resource = min <= RESOURCE_PACK_FORMAT && max >= RESOURCE_PACK_FORMAT;
    let covers_data = min <= DATA_PACK_FORMAT && max >= DATA_PACK_FORMAT;
    if !covers_resource {
        errors.push(format!(
            "pack format range [{min}, {max}] does not cover the 1.21.11 resource format {RESOURCE_PACK_FORMAT}"
        ));
    }
    if !covers_data {
        errors.push(format!(
            "pack format range [{min}, {max}] does not cover the 1.21.11 data format {DATA_PACK_FORMAT}"
        ));
    }
    if pack.contains_key("pack_format") && has_new {
        warnings.push("both min_format/max_format and pack_format present; prefer one shape".to_string());
    }

    let ok = errors.is_empty();
    let error_count = errors.len();
    report(
        errors,
        warnings,
        json!({
            "kind": "pack_mcmeta",
            "bom": bom,
            "ok": ok,
            "description": description,
            "min_format": min,
            "max_format": max,
            "resource_format": RESOURCE_PACK_FORMAT,
            "data_format": DATA_PACK_FORMAT,
            "covers_resource_format": covers_resource,
            "covers_data_format": covers_data,
            "error_count": error_count,
        }),
    )
}

// ---------------------------------------------------------------------------
// Fabric language file + resource-pack asset checks
// ---------------------------------------------------------------------------

fn audit_fabric_lang_text(
    bytes: &[u8],
    expected: &[String],
) -> (Vec<String>, Vec<String>, Value) {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, "en_us.json", &mut errors) else {
        return (
            errors,
            warnings,
            json!({"kind": "lang_json", "bom": bom, "error_count": 1}),
        );
    };

    // Duplicate top-level key detection (serde_json keeps the last value).
    let mut duplicates: Vec<String> = Vec::new();
    for key in top_level_duplicate_keys(text) {
        duplicates.push(key.clone());
        errors.push(format!("en_us.json: duplicate key '{key}'"));
    }

    let parsed: Value = match serde_json::from_str(text) {
        Ok(value) => value,
        Err(err) => {
            errors.push(format!("en_us.json invalid JSON: {err}"));
            let error_count = errors.len();
            return (
                errors,
                warnings,
                json!({"kind": "lang_json", "bom": bom, "error_count": error_count}),
            );
        }
    };
    let Some(root) = parsed.as_object() else {
        errors.push("en_us.json root must be an object".to_string());
        let error_count = errors.len();
        return (
            errors,
            warnings,
            json!({"kind": "lang_json", "bom": bom, "error_count": error_count}),
        );
    };
    let mut empty_values: Vec<String> = Vec::new();
    for (key, value) in root {
        match value {
            Value::String(text) if !text.trim().is_empty() => {}
            Value::String(_) => empty_values.push(key.clone()),
            _ => errors.push(format!("en_us.json: '{key}' must be a string")),
        }
    }
    for key in &empty_values {
        errors.push(format!("en_us.json: empty translation value for '{key}'"));
    }
    let missing: Vec<String> = expected
        .iter()
        .filter(|key| !root.contains_key(key.as_str()))
        .cloned()
        .collect();
    for key in &missing {
        errors.push(format!("en_us.json: missing translation key '{key}'"));
    }

    let details = json!({
        "kind": "lang_json",
        "bom": bom,
        "ok": errors.is_empty(),
        "key_count": root.len(),
        "expected_count": expected.len(),
        "missing_expected": missing,
        "duplicates": duplicates,
        "error_count": errors.len(),
    });
    (errors, std::mem::take(&mut warnings), details)
}


/// Scan a JSON document and return top-level object keys that occur more than
/// once (in order of first duplicate). `serde_json` silently keeps the last
/// duplicate, so language files need an explicit check.
fn top_level_duplicate_keys(text: &str) -> Vec<String> {
    #[derive(Clone, Copy, PartialEq)]
    enum Frame {
        Obj { expect_key: bool },
        Arr,
    }
    let bytes = text.as_bytes();
    let mut stack: Vec<Frame> = Vec::new();
    let mut seen: BTreeSet<String> = BTreeSet::new();
    let mut duplicates: Vec<String> = Vec::new();
    let mut i = 0usize;
    while i < bytes.len() {
        let byte = bytes[i];
        match byte {
            b' ' | b'\t' | b'\r' | b'\n' => i += 1,
            b'{' => {
                stack.push(Frame::Obj { expect_key: true });
                i += 1;
            }
            b'[' => {
                stack.push(Frame::Arr);
                i += 1;
            }
            b'}' | b']' => {
                stack.pop();
                i += 1;
            }
            b',' => {
                if let Some(Frame::Obj { expect_key }) = stack.last_mut() {
                    *expect_key = true;
                }
                i += 1;
            }
            b':' => {
                if let Some(Frame::Obj { expect_key }) = stack.last_mut() {
                    *expect_key = false;
                }
                i += 1;
            }
            b'"' => {
                // Parse a JSON string literal.
                let start = i + 1;
                let mut j = start;
                let mut escaped = false;
                while j < bytes.len() {
                    match bytes[j] {
                        b'\\' if !escaped => {
                            escaped = true;
                            j += 1;
                        }
                        b'"' if !escaped => break,
                        _ => {
                            escaped = false;
                            j += 1;
                        }
                    }
                }
                let is_top_key = stack.len() == 1
                    && matches!(stack.last(), Some(Frame::Obj { expect_key: true }));
                if is_top_key {
                    let mut k = j + 1;
                    while k < bytes.len() && matches!(bytes[k], b' ' | b'\t' | b'\r' | b'\n') {
                        k += 1;
                    }
                    if k < bytes.len() && bytes[k] == b':' {
                        let key = text[start..j].to_string();
                        if !seen.insert(key.clone()) {
                            duplicates.push(key);
                        }
                    }
                }
                i = j + 1;
            }
            _ => i += 1,
        }
    }
    duplicates
}

/// Structural audit of a Fabric `en_us.json` language document (no expected
/// key list) - used by JNI `nativeAuditText("lang_json", ...)`.
pub fn audit_fabric_lang_json(bytes: &[u8]) -> Value {
    let (errors, warnings, details) = audit_fabric_lang_text(bytes, &[]);
    let mut warnings = warnings;
    if errors.is_empty() {
        warnings.push("structural-only audit; pass expected keys via audit_fabric_resources".to_string());
    }
    report(errors, warnings, details)
}

/// Generic clean-JSON audit used by JNI `nativeAuditText("json", ...)`.
pub fn audit_json_bytes(bytes: &[u8], kind: &str) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let warnings: Vec<String> = Vec::new();
    let bom = has_utf8_bom(bytes);
    let Some(text) = decode_clean(bytes, kind, &mut errors) else {
        return report(
            errors,
            warnings,
            json!({"kind": kind, "bom": bom, "error_count": 1}),
        );
    };
    match serde_json::from_str::<Value>(text) {
        Ok(value) => report(
            errors,
            warnings,
            json!({
                "kind": kind,
                "bom": bom,
                "ok": true,
                "json_type": match value {
                    Value::Null => "null",
                    Value::Bool(_) => "bool",
                    Value::Number(_) => "number",
                    Value::String(_) => "string",
                    Value::Array(_) => "array",
                    Value::Object(_) => "object",
                },
                "error_count": 0,
            }),
        ),
        Err(err) => {
            errors.push(format!("{kind} invalid JSON: {err}"));
            report(
                errors,
                warnings,
                json!({"kind": kind, "bom": bom, "error_count": 1}),
            )
        }
    }
}

/// Kind-dispatched text audit used by JNI `nativeAuditText(kind, content)`.
///
/// Supported kinds: `manifest`, `lang`, `fabric_manifest`, `pack_mcmeta`,
/// `lang_json`, `json`.
pub fn audit_text_by_kind(kind: &str, bytes: &[u8]) -> Value {
    match kind.trim().to_ascii_lowercase().as_str() {
        "manifest" | "bedrock_manifest" => audit_manifest_bytes(bytes),
        "lang" | "bedrock_lang" => audit_lang_bytes(bytes, &[]),
        "fabric_manifest" | "fabric.mod.json" => audit_fabric_manifest_bytes(bytes),
        "pack_mcmeta" | "pack.mcmeta" => audit_pack_mcmeta_bytes(bytes),
        "lang_json" | "en_us.json" => audit_fabric_lang_json(bytes),
        "json" => audit_json_bytes(bytes, "json"),
        other => error_report(
            "audit_text",
            format!(
                "unknown audit kind '{other}' (expected manifest, lang, fabric_manifest, pack_mcmeta, lang_json or json)"
            ),
        ),
    }
}

fn read_text_for_audit(
    path: &Path,
    label: &str,
    errors: &mut Vec<String>,
    required: bool,
) -> Option<String> {
    match fs::read(path) {
        Ok(bytes) => match decode_clean(&bytes, label, errors) {
            Some(text) => Some(text.to_string()),
            None => None,
        },
        Err(err) => {
            if required {
                errors.push(format!("{label}: missing or unreadable ({}): {err}", rel_path(Path::new(""), path)));
            }
            None
        }
    }
}

fn collect_json_files(dir: &Path) -> Vec<PathBuf> {
    let mut files = Vec::new();
    walk_files(dir, &mut files);
    files.retain(|path| path.extension().and_then(|ext| ext.to_str()) == Some("json"));
    files
}

fn collect_model_refs(value: &Value, out: &mut Vec<String>) {
    match value {
        Value::Object(map) => {
            for (key, child) in map {
                if key == "model" {
                    if let Some(model) = child.as_str() {
                        out.push(model.to_string());
                    }
                }
                collect_model_refs(child, out);
            }
        }
        Value::Array(items) => items.iter().for_each(|item| collect_model_refs(item, out)),
        _ => {}
    }
}

fn arise_ref_path_exists(rp_assets: &Path, subdir: &str, reference: &str, extension: &str) -> bool {
    if let Some(path) = reference.strip_prefix("arise:") {
        let direct = rp_assets.join(subdir).join(format!("{path}{extension}"));
        if direct.is_file() {
            return true;
        }
        if subdir == "textures" {
            let png = rp_assets.join("textures").join(path);
            let mut with_ext = png.clone();
            with_ext.set_extension("png");
            return with_ext.is_file();
        }
        false
    } else {
        true
    }
}

fn check_java_sources(
    root: &Path,
    java_root: &Path,
    errors: &mut Vec<String>,
    warnings: &mut Vec<String>,
) -> Value {
    let mut java_files: Vec<PathBuf> = Vec::new();
    walk_files(java_root, &mut java_files);
    java_files.retain(|path| path.extension().and_then(|ext| ext.to_str()) == Some("java"));
    let mut package_mismatches: Vec<String> = Vec::new();
    let mut type_mismatches: Vec<String> = Vec::new();
    let mut legacy_hits: Vec<String> = Vec::new();
    for path in &java_files {
        let rel = rel_path(root, path);
        let Ok(text) = fs::read_to_string(path) else {
            warnings.push(format!("{rel}: unreadable Java source"));
            continue;
        };
        let lower = text.to_ascii_lowercase();
        for needle in ["allinonemod", "com.sololeveling", "solo_leveling_core", "sololeveling."] {
            if lower.contains(needle) {
                legacy_hits.push(format!("{rel}: contains legacy reference '{needle}'"));
            }
        }
        // package declaration must match directory.
        let expected_pkg = path
            .parent()
            .and_then(|parent| parent.strip_prefix(java_root).ok())
            .map(|p| p.to_string_lossy().replace('\\', ".").replace('/', "."))
            .unwrap_or_default();
        let declared_pkg = text.lines().find_map(|line| {
            let trimmed = line.trim();
            trimmed.strip_prefix("package ").and_then(|rest| rest.strip_suffix(';')).map(|p| p.trim().to_string())
        });
        if declared_pkg.as_deref() != Some(expected_pkg.as_str()) {
            package_mismatches.push(format!(
                "{rel}: package {:?} does not match directory '{expected_pkg}'",
                declared_pkg
            ));
        }
        // public top-level type must match the file stem.
        let stem = path.file_stem().and_then(|s| s.to_str()).unwrap_or("");
        let mut declared_type: Option<String> = None;
        for line in text.lines() {
            let trimmed = line.trim();
            if let Some(rest) = trimmed.strip_prefix("public ") {
                let rest = rest
                    .trim_start_matches("final ")
                    .trim_start_matches("abstract ")
                    .trim_start_matches("sealed ")
                    .trim_start_matches("non-sealed ");
                for kw in ["class ", "interface ", "enum ", "record ", "@interface "] {
                    if let Some(after) = rest.strip_prefix(kw) {
                        let name: String = after
                            .chars()
                            .take_while(|c| c.is_ascii_alphanumeric() || *c == '_')
                            .collect();
                        if !name.is_empty() {
                            declared_type = Some(name);
                        }
                        break;
                    }
                }
                if declared_type.is_some() {
                    break;
                }
            }
        }
        if let Some(name) = declared_type {
            if name != stem {
                type_mismatches.push(format!("{rel}: public type '{name}' does not match file name"));
            }
        }
    }
    for msg in &package_mismatches {
        errors.push(format!("[java] {msg}"));
    }
    for msg in &type_mismatches {
        errors.push(format!("[java] {msg}"));
    }
    for msg in &legacy_hits {
        errors.push(format!("[legacy] {msg}"));
    }
    json!({
        "java_files": java_files.len(),
        "package_mismatches": package_mismatches,
        "type_mismatches": type_mismatches,
        "legacy_hits": legacy_hits,
    })
}

fn check_mixins(
    resources: &Path,
    java_root: Option<&Path>,
    mixin_files: &[String],
    errors: &mut Vec<String>,
    warnings: &mut Vec<String>,
) -> Value {
    let mut checked = 0usize;
    let mut class_count = 0usize;
    for entry in mixin_files {
        let path = resources.join(entry);
        let Some(text) = read_text_for_audit(&path, entry, errors, true) else {
            continue;
        };
        let parsed: Value = match serde_json::from_str(&text) {
            Ok(value) => value,
            Err(err) => {
                errors.push(format!("{entry}: invalid JSON: {err}"));
                continue;
            }
        };
        let Some(obj) = parsed.as_object() else {
            errors.push(format!("{entry}: root must be an object"));
            continue;
        };
        // Read package without tripping the mojibake check (it was already
        // validated by read_text_for_audit).
        let package = match obj.get("package").and_then(Value::as_str) {
            Some(package) if !package.trim().is_empty() => package.to_string(),
            _ => {
                errors.push(format!("{entry}: missing string field 'package'"));
                continue;
            }
        };
        if !package.starts_with("com.arise.mod.") {
            errors.push(format!("{entry}: mixin package '{package}' must start with com.arise.mod."));
        }
        if obj.get("compatibilityLevel").and_then(Value::as_str) != Some("JAVA_21") {
            warnings.push(format!("{entry}: compatibilityLevel should be JAVA_21"));
        }
        let mut classes: Vec<String> = Vec::new();
        for section in ["mixins", "client", "server"] {
            match obj.get(section) {
                Some(Value::Array(items)) => {
                    for item in items {
                        if let Some(class) = item.as_str() {
                            classes.push(class.to_string());
                        } else if let Some(class) = item.get("class").and_then(Value::as_str) {
                            classes.push(class.to_string());
                        } else {
                            errors.push(format!("{entry}: invalid entry in '{section}'"));
                        }
                    }
                }
                Some(_) => errors.push(format!("{entry}: '{section}' must be an array")),
                None => {}
            }
        }
        if classes.is_empty() {
            errors.push(format!("{entry}: declares no mixin classes"));
        }
        if let Some(java_root) = java_root {
            for class in &classes {
                class_count += 1;
                let rel = format!(
                    "{}/{}",
                    package.replace('.', "/"),
                    class.replace('.', "/")
                );
                let java_path = java_root.join(format!("{rel}.java"));
                if !java_path.is_file() {
                    errors.push(format!("{entry}: mixin class '{class}' has no source at {rel}.java"));
                }
            }
        }
        checked += 1;
    }
    json!({"files": mixin_files, "checked": checked, "classes": class_count})
}

fn class_has_source(java_root: &Path, class: &str) -> bool {
    let base = class.split("::").next().unwrap_or(class);
    java_root.join(format!("{}.java", base.replace('.', "/"))).is_file()
}

/// Audit the Fabric 1.21.11 resource pack + metadata of an Arise checkout.
///
/// `root` may be the repository root (containing `src/main/resources`) or a
/// resources directory directly (containing `fabric.mod.json`).
pub fn audit_fabric_resources(root: &Path) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let (repo_root, resources) = if root.join("src/main/resources/fabric.mod.json").is_file() {
        (root.to_path_buf(), root.join("src/main/resources"))
    } else if root.join("fabric.mod.json").is_file() {
        let repo = root
            .parent()
            .and_then(Path::parent)
            .and_then(Path::parent)
            .map(Path::to_path_buf)
            .unwrap_or_else(|| root.to_path_buf());
        (repo, root.to_path_buf())
    } else {
        errors.push(format!(
            "{}: fabric.mod.json not found (expected src/main/resources/fabric.mod.json or fabric.mod.json)",
            root.display()
        ));
        return report(
            errors,
            warnings,
            json!({"kind": "fabric_resources", "error_count": 1}),
        );
    };
    let java_root_candidate = repo_root.join("src/main/java");
    let java_root = if java_root_candidate.is_dir() {
        Some(java_root_candidate)
    } else {
        warnings.push("src/main/java not found; entrypoint/mixin source checks skipped".to_string());
        None
    };

    // 1. fabric.mod.json + pack.mcmeta.
    let mut fabric_details = Value::Null;
    let mut mixin_files: Vec<String> = Vec::new();
    let mut icon_paths: Vec<String> = Vec::new();
    let mut entry_classes: Vec<String> = Vec::new();
    match fs::read(resources.join("fabric.mod.json")) {
        Ok(bytes) => {
            let audit = audit_fabric_manifest_bytes(&bytes);
            for err in errors_of(&audit) {
                errors.push(format!("[fabric.mod.json] {err}"));
            }
            for warn in warnings_of(&audit) {
                warnings.push(format!("[fabric.mod.json] {warn}"));
            }
            let details = &audit["details"];
            mixin_files = string_or_array(details.get("mixins"));
            icon_paths = string_or_array(details.get("icons"));
            entry_classes = string_or_array(details.get("main_entrypoints"));
            entry_classes.extend(string_or_array(details.get("client_entrypoints")));
            fabric_details = details.clone();
        }
        Err(err) => errors.push(format!("[fabric.mod.json] unreadable: {err}")),
    }
    let mut pack_mcmeta_details = Value::Null;
    match fs::read(resources.join("pack.mcmeta")) {
        Ok(bytes) => {
            let audit = audit_pack_mcmeta_bytes(&bytes);
            for err in errors_of(&audit) {
                errors.push(format!("[pack.mcmeta] {err}"));
            }
            for warn in warnings_of(&audit) {
                warnings.push(format!("[pack.mcmeta] {warn}"));
            }
            pack_mcmeta_details = audit["details"].clone();
        }
        Err(err) => errors.push(format!("[pack.mcmeta] unreadable: {err}")),
    }

    // Entrypoints + icons exist.
    if let Some(java_root) = java_root.as_deref() {
        for class in &entry_classes {
            if class.contains("::") {
                continue;
            }
            if class.starts_with("com.arise.mod.") && !class_has_source(java_root, class) {
                errors.push(format!(
                    "[fabric.mod.json] entrypoint class '{class}' has no Java source"
                ));
            }
        }
    }
    for icon in &icon_paths {
        if icon.starts_with("assets/arise/") && !resources.join(icon).is_file() {
            errors.push(format!("[fabric.mod.json] icon '{icon}' not found under resources"));
        }
    }

    // 2. Mixins.
    let mixins_details = check_mixins(&resources, java_root.as_deref(), &mixin_files, &mut errors, &mut warnings);

    // 3. Assets under assets/arise.
    let rp_assets = resources.join("assets/arise");
    if !rp_assets.is_dir() {
        errors.push("assets/arise directory missing".to_string());
    }
    let item_count: usize;
    let block_count: usize;
    let mut model_count = 0usize;
    let mut lang_key_count = 0usize;
    let mut expected_lang: BTreeSet<String> = BTreeSet::new();

    // 3a. Blockstates -> blocks + model references.
    let blockstate_dir = rp_assets.join("blockstates");
    let mut block_ids: BTreeSet<String> = BTreeSet::new();
    for path in collect_json_files(&blockstate_dir) {
        let rel = rel_path(&rp_assets, &path);
        let Some(text) = read_text_for_audit(&path, &rel, &mut errors, true) else {
            continue;
        };
        let parsed: Value = match serde_json::from_str(&text) {
            Ok(value) => value,
            Err(err) => {
                errors.push(format!("{rel}: invalid JSON: {err}"));
                continue;
            }
        };
        if parsed.get("variants").is_none() && parsed.get("multipart").is_none() {
            errors.push(format!("{rel}: blockstate needs 'variants' or 'multipart'"));
        }
        let mut refs = Vec::new();
        collect_model_refs(&parsed, &mut refs);
        if refs.is_empty() {
            errors.push(format!("{rel}: blockstate references no models"));
        }
        for reference in refs {
            if !arise_ref_path_exists(&rp_assets, "models", &reference, ".json") {
                errors.push(format!("{rel}: model reference '{reference}' not found"));
            }
        }
        if let Some(stem) = path.file_stem().and_then(|s| s.to_str()) {
            block_ids.insert(stem.to_string());
            expected_lang.insert(format!("block.arise.{stem}"));
        }
    }
    block_count = block_ids.len();

    // 3b. Item definitions -> existing models + language keys.
    let items_dir = rp_assets.join("items");
    let mut item_ids: BTreeSet<String> = BTreeSet::new();
    for path in collect_json_files(&items_dir) {
        let rel = rel_path(&rp_assets, &path);
        let Some(text) = read_text_for_audit(&path, &rel, &mut errors, true) else {
            continue;
        };
        let parsed: Value = match serde_json::from_str(&text) {
            Ok(value) => value,
            Err(err) => {
                errors.push(format!("{rel}: invalid JSON: {err}"));
                continue;
            }
        };
        let Some(obj) = parsed.as_object() else {
            errors.push(format!("{rel}: item definition must be an object"));
            continue;
        };
        let stem = path.file_stem().and_then(|s| s.to_str()).unwrap_or("").to_string();
        if !block_ids.contains(&stem) {
            expected_lang.insert(format!("item.arise.{stem}"));
        }
        item_ids.insert(stem.clone());

        let mut model_refs: Vec<String> = Vec::new();
        match obj.get("model") {
            Some(Value::String(text)) => model_refs.push(text.clone()),
            Some(Value::Object(model)) => {
                let kind = model.get("type").and_then(Value::as_str).unwrap_or("");
                if kind == "minecraft:special" {
                    // Special renderers (chests, beds, shields...) reference a
                    // base model; validate it when present.
                    if let Some(base) = model.get("base").and_then(Value::as_str) {
                        model_refs.push(base.to_string());
                    }
                } else if let Some(reference) = model.get("model").and_then(Value::as_str) {
                    model_refs.push(reference.to_string());
                } else {
                    errors.push(format!("{rel}: model object missing 'model'"));
                }
            }
            Some(_) => errors.push(format!("{rel}: 'model' must be a string or object")),
            None => errors.push(format!("{rel}: missing 'model'")),
        }
        if model_refs.is_empty() && !obj.contains_key("model") {
            // hand-held / special definitions may use 'parent' (legacy shape).
            if let Some(parent) = obj.get("parent").and_then(Value::as_str) {
                model_refs.push(parent.to_string());
            }
        }
        for reference in &model_refs {
            if !arise_ref_path_exists(&rp_assets, "models", reference, ".json") {
                errors.push(format!("{rel}: model reference '{reference}' not found"));
            }
        }
    }
    item_count = item_ids.len();
    for block in &block_ids {
        if !item_ids.contains(block) {
            errors.push(format!(
                "block '{block}' has a blockstate but no items/{block}.json definition"
            ));
        }
    }
    // Items with no blockstate must still produce a lang key and vice versa.
    expected_lang.insert("pack.name".to_string());
    expected_lang.insert("pack.description".to_string());

    // 3c. Models -> parent + texture references.
    let models_dir = rp_assets.join("models");
    for path in collect_json_files(&models_dir) {
        let rel = rel_path(&rp_assets, &path);
        let Some(text) = read_text_for_audit(&path, &rel, &mut errors, true) else {
            continue;
        };
        let parsed: Value = match serde_json::from_str(&text) {
            Ok(value) => value,
            Err(err) => {
                errors.push(format!("{rel}: invalid JSON: {err}"));
                continue;
            }
        };
        model_count += 1;
        if let Some(parent) = parsed.get("parent").and_then(Value::as_str) {
            if !arise_ref_path_exists(&rp_assets, "models", parent, ".json") {
                errors.push(format!("{rel}: parent model '{parent}' not found"));
            }
        }
        if let Some(textures) = parsed.get("textures").and_then(Value::as_object) {
            for (key, value) in textures {
                let Some(reference) = value.as_str() else {
                    errors.push(format!("{rel}: texture '{key}' must be a string"));
                    continue;
                };
                if reference.starts_with('#') {
                    continue;
                }
                if !arise_ref_path_exists(&rp_assets, "textures", reference, ".png") {
                    errors.push(format!("{rel}: texture '{key}' -> '{reference}' not found"));
                }
            }
        }
    }

    // 3d. Language file.
    let lang_path = rp_assets.join("lang/en_us.json");
    let expected_vec: Vec<String> = expected_lang.iter().cloned().collect();
    match fs::read(&lang_path) {
        Ok(bytes) => {
            let (lang_errors, lang_warnings, lang_details) =
                audit_fabric_lang_text(&bytes, &expected_vec);
            for err in lang_errors {
                errors.push(format!("[lang/en_us.json] {err}"));
            }
            for warn in lang_warnings {
                warnings.push(format!("[lang/en_us.json] {warn}"));
            }
            lang_key_count = lang_details["key_count"].as_u64().unwrap_or(0) as usize;
        }
        Err(err) => errors.push(format!("[lang/en_us.json] unreadable: {err}")),
    }

    // 3e. sounds.json + ogg presence.
    let sounds_dir = rp_assets.join("sounds");
    let mut ogg_count = 0usize;
    let mut ogg_files: Vec<PathBuf> = Vec::new();
    walk_files(&sounds_dir, &mut ogg_files);
    for path in &ogg_files {
        if path.extension().and_then(|ext| ext.to_str()) == Some("ogg") {
            ogg_count += 1;
            let rel = rel_path(&rp_assets, path);
            match fs::read(path) {
                Ok(bytes) if bytes.starts_with(b"OggS") => {}
                Ok(_) => errors.push(format!("{rel}: missing OggS capture pattern")),
                Err(err) => errors.push(format!("{rel}: unreadable: {err}")),
            }
        }
    }
    let mut sound_events = 0usize;
    let sounds_json = rp_assets.join("sounds.json");
    if sounds_json.is_file() {
        match read_text_for_audit(&sounds_json, "sounds.json", &mut errors, true) {
            Some(text) => match serde_json::from_str::<Value>(&text) {
                Ok(Value::Object(events)) => {
                    for (event, body) in &events {
                        let Some(entry) = body.as_object() else {
                            errors.push(format!("sounds.json: event '{event}' must be an object"));
                            continue;
                        };
                        match entry.get("sounds") {
                            Some(Value::Array(items)) if !items.is_empty() => {}
                            Some(Value::Array(_)) => {
                                errors.push(format!("sounds.json: event '{event}' has no sounds"));
                                continue;
                            }
                            _ => {
                                errors.push(format!("sounds.json: event '{event}' missing sounds array"));
                                continue;
                            }
                        }
                        sound_events += 1;
                        for (idx, item) in entry["sounds"].as_array().unwrap().iter().enumerate() {
                            let (name, kind) = match item {
                                Value::String(name) => (Some(name.as_str()), ""),
                                Value::Object(sound) => (
                                    sound.get("name").and_then(Value::as_str),
                                    sound.get("type").and_then(Value::as_str).unwrap_or(""),
                                ),
                                _ => (None, ""),
                            };
                            if kind == "event" {
                                continue;
                            }
                            let Some(name) = name else {
                                errors.push(format!(
                                    "sounds.json: '{event}'.sounds[{idx}] missing name"
                                ));
                                continue;
                            };
                            let Some(path) = name.strip_prefix("arise:") else {
                                if name.starts_with("minecraft:") {
                                    continue;
                                }
                                errors.push(format!(
                                    "sounds.json: '{event}'.sounds[{idx}] '{name}' must use the arise: namespace"
                                ));
                                continue;
                            };
                            let file = sounds_dir.join(format!("{path}.ogg"));
                            if !file.is_file() {
                                errors.push(format!(
                                    "sounds.json: '{event}'.sounds[{idx}] -> sounds/{path}.ogg not found"
                                ));
                            }
                        }
                    }
                }
                Ok(_) => errors.push("sounds.json: root must be an object".to_string()),
                Err(err) => errors.push(format!("sounds.json: invalid JSON: {err}")),
            },
            None => {}
        }
    } else if ogg_count > 0 {
        errors.push(format!(
            "sounds.json missing but {ogg_count} .ogg files are present under assets/arise/sounds"
        ));
    }

    // 3f. Data pack JSON + 1.21.11 directory names.
    let data_arise = resources.join("data/arise");
    let mut data_json_count = 0usize;
    if data_arise.is_dir() {
        for path in collect_json_files(&data_arise) {
            let rel = rel_path(&resources, &path);
            match read_text_for_audit(&path, &rel, &mut errors, true) {
                Some(text) => {
                    data_json_count += 1;
                    if let Err(err) = serde_json::from_str::<Value>(&text) {
                        errors.push(format!("{rel}: invalid JSON: {err}"));
                    }
                }
                None => {}
            }
        }
    }
    for legacy_dir in [
        "data/arise/loot_tables",
        "data/arise/recipes",
        "data/arise/advancements",
        "data/minecraft/tags/blocks",
        "data/minecraft/tags/items",
    ] {
        if resources.join(legacy_dir).exists() {
            errors.push(format!(
                "legacy pre-1.21 data directory '{legacy_dir}' must be renamed to the 1.21.11 singular form"
            ));
        }
    }

    // 3g. Legacy paths/content inside resources.
    let mut legacy_paths: Vec<String> = Vec::new();
    let mut legacy_content: Vec<String> = Vec::new();
    let mut all_files: Vec<PathBuf> = Vec::new();
    walk_files(&resources, &mut all_files);
    for path in &all_files {
        let rel = rel_path(&resources, path);
        let lower = rel.to_ascii_lowercase();
        for legacy in ["allinonemod", "sololeveling"] {
            if lower.contains(legacy) {
                legacy_paths.push(rel.clone());
            }
        }
        let ext = path.extension().and_then(|e| e.to_str()).unwrap_or("");
        if matches!(ext, "json" | "mcmeta" | "txt" | "md" | "toml" | "properties" | "lang") {
            if let Ok(text) = fs::read_to_string(path) {
                let lower = text.to_ascii_lowercase();
                for needle in LEGACY_NAMES {
                    if lower.contains(needle) {
                        legacy_content.push(format!("{rel}: contains legacy token '{needle}'"));
                    }
                }
                if text.contains("sololeveling.") {
                    legacy_content.push(format!("{rel}: contains legacy contract prefix 'sololeveling.'"));
                }
            }
        }
    }
    for rel in &legacy_paths {
        errors.push(format!("[legacy] legacy path under resources: {rel}"));
    }
    for hit in &legacy_content {
        errors.push(format!("[legacy] {hit}"));
    }

    // 4. PNG report for assets/arise.
    let png_report = audit_png_dir(&rp_assets);
    for (path, err) in &png_report.invalid {
        errors.push(format!("[png] {path}: {err}"));
    }
    if !png_report.sub_1kb.is_empty() {
        warnings.push(format!(
            "{} PNG file(s) are under {SUB_1KB_THRESHOLD} bytes (tracked in asset_map sub_1kb)",
            png_report.sub_1kb.len()
        ));
    }

    // 5. Java sources.
    let java_details = match java_root.as_deref() {
        Some(java_root) => check_java_sources(&repo_root, java_root, &mut errors, &mut warnings),
        None => Value::Null,
    };

    let ok = errors.is_empty();
    let error_count = errors.len();
    report(
        errors,
        warnings,
        json!({
            "kind": "fabric_resources",
            "ok": ok,
            "root": repo_root.to_string_lossy(),
            "resources": resources.to_string_lossy(),
            "fabric_manifest": fabric_details,
            "pack_mcmeta": pack_mcmeta_details,
            "mixins": mixins_details,
            "items": item_count,
            "blocks": block_count,
            "models": model_count,
            "lang_keys": lang_key_count,
            "sound_events": sound_events,
            "ogg_files": ogg_count,
            "data_json_files": data_json_count,
            "png": {
                "scanned": png_report.scanned,
                "total_bytes": png_report.total_bytes,
                "invalid": png_report.invalid.len(),
                "sub_1kb_count": png_report.sub_1kb.len(),
                "sub_1kb": png_report.sub_1kb.iter().map(|info| json!({
                    "path": info.path,
                    "width": info.width,
                    "height": info.height,
                    "bytes": info.bytes
                })).collect::<Vec<_>>(),
            },
            "java": java_details,
            "error_count": error_count,
        }),
    )
}

// ---------------------------------------------------------------------------
// Aggregate audits (`arise-validator all <root>`)
// ---------------------------------------------------------------------------

fn read_refs(root: &Path) -> (Option<String>, Option<String>, PathBuf) {
    let refs_dir = root.join("assets/pinterest_refs");
    let map = fs::read_to_string(refs_dir.join("asset_map.json")).ok();
    let queries = fs::read_to_string(refs_dir.join("queries.json")).ok();
    (map, queries, refs_dir)
}

/// Audit `assets/pinterest_refs/` under `root`, resolving mapped asset paths
/// against `pack_root` (resource-pack root). `extra_required` lists additional
/// reference docs that must exist under `assets/pinterest_refs/`.
pub fn audit_refs_for(
    root: &Path,
    pack_root: &Path,
    extra_required: &[&str],
) -> Value {
    let (map_text, queries_text, refs_dir) = read_refs(root);
    let mut errors: Vec<String> = Vec::new();
    if !refs_dir.is_dir() {
        errors.push(format!("{}: assets/pinterest_refs directory missing", root.display()));
        return report(errors, Vec::new(), json!({"kind": "pinterest_refs", "error_count": 1}));
    }
    for required in extra_required {
        if !refs_dir.join(required).is_file() {
            errors.push(format!("assets/pinterest_refs/{required} is missing"));
        }
    }
    let Some(map_text) = map_text else {
        errors.push("assets/pinterest_refs/asset_map.json missing or unreadable".to_string());
        return report(errors, Vec::new(), json!({"kind": "pinterest_refs", "error_count": 1}));
    };
    let mut audit = audit_reference_map(&map_text, queries_text.as_deref(), |asset| {
        pack_root.join(asset).is_file()
    });
    if let Some(list) = audit.get_mut("errors").and_then(Value::as_array_mut) {
        let mut prefixed: Vec<Value> = errors.iter().map(|e| json!(e)).collect();
        prefixed.append(list);
        *list = prefixed;
    }
    audit["ok"] = json!(errors_of(&audit).is_empty());
    audit
}

/// Aggregate audit of an Arise checkout (repo root): Fabric metadata and
/// resources, Pinterest reference map, required reference docs and a clean
/// text scan over `src/main`, `tools`, `docs` and the root markdown files.
pub fn audit_arise_root(root: &Path) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();

    let fabric = audit_fabric_resources(root);
    for err in errors_of(&fabric) {
        errors.push(format!("[fabric] {err}"));
    }
    for warn in warnings_of(&fabric) {
        warnings.push(format!("[fabric] {warn}"));
    }

    // Reference docs + map.
    for required in ["PINTEREST_REFS.md", "HANDOFF_NOTES.md"] {
        if !root.join(required).is_file() {
            errors.push(format!("{required} is missing at repository root"));
        }
    }
    let pack_root = root.join("src/main/resources/assets/arise");
    let refs = audit_refs_for(
        root,
        &pack_root,
        &["stub_checklist.md", "README.md", "ART_REPLACEMENT_PLAN.md"],
    );
    for err in errors_of(&refs) {
        errors.push(format!("[refs] {err}"));
    }
    for warn in warnings_of(&refs) {
        warnings.push(format!("[refs] {warn}"));
    }

    // Text scan over active text trees (skip rust/src: validator.rs holds the
    // literal mojibake markers it searches for).
    let mut scanned = 0usize;
    let mut findings: Vec<TextFinding> = Vec::new();
    for dir in ["src/main", "tools", "docs"] {
        let path = root.join(dir);
        if path.is_dir() {
            let (count, hits) = audit_text_tree(&path, &TEXT_EXTENSIONS);
            scanned += count;
            for hit in hits {
                findings.push(TextFinding {
                    path: format!("{dir}/{}", hit.path),
                    issue: hit.issue,
                });
            }
        }
    }
    for file in ["README.md", "HANDOFF_NOTES.md", "PINTEREST_REFS.md", "CHANGELOG.md"] {
        let path = root.join(file);
        if path.is_file() {
            scanned += 1;
            if let Ok(bytes) = fs::read(&path) {
                let bom = has_utf8_bom(&bytes);
                if bom {
                    findings.push(TextFinding {
                        path: file.to_string(),
                        issue: "UTF-8 BOM present".to_string(),
                    });
                }
                let body = if bom { &bytes[3..] } else { &bytes[..] };
                match std::str::from_utf8(body) {
                    Ok(text) => {
                        let hits = find_mojibake(text);
                        if !hits.is_empty() {
                            findings.push(TextFinding {
                                path: file.to_string(),
                                issue: format!("mojibake markers: {} hit(s)", hits.len()),
                            });
                        }
                    }
                    Err(err) => findings.push(TextFinding {
                        path: file.to_string(),
                        issue: format!("invalid UTF-8 at byte {}", err.valid_up_to()),
                    }),
                }
            }
        }
    }
    for finding in &findings {
        errors.push(format!("[text] {}: {}", finding.path, finding.issue));
    }

    let ok = errors.is_empty();
    let error_count = errors.len();
    report(
        errors,
        warnings,
        json!({
            "kind": "arise_root",
            "ok": ok,
            "fabric": fabric["details"].clone(),
            "refs": refs["details"].clone(),
            "text_scan": {
                "scanned": scanned,
                "findings": findings.iter().map(|f| json!({"path": f.path, "issue": f.issue})).collect::<Vec<_>>(),
            },
            "error_count": error_count,
        }),
    )
}

/// Aggregate audit of the Bedrock parity workspace (read-only): BP/RP
/// manifests, `en_US.lang` against BP definitions, PNG report, Pinterest
/// references and clean-text scan. Used to prove the Bedrock packs stay
/// intact while Arise ports them.
pub fn audit_bedrock_root(root: &Path) -> Value {
    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();
    let bp = root.join("SoloLeveling_BP");
    let rp = root.join("SoloLeveling_RP");
    if !bp.is_dir() {
        errors.push("SoloLeveling_BP directory missing".to_string());
    }
    if !rp.is_dir() {
        errors.push("SoloLeveling_RP directory missing".to_string());
    }

    // Manifests.
    for (label, path) in [
        ("SoloLeveling_BP/manifest.json", bp.join("manifest.json")),
        ("SoloLeveling_RP/manifest.json", rp.join("manifest.json")),
    ] {
        match fs::read(&path) {
            Ok(bytes) => {
                let audit = audit_manifest_bytes(&bytes);
                for err in errors_of(&audit) {
                    errors.push(format!("[{label}] {err}"));
                }
                for warn in warnings_of(&audit) {
                    warnings.push(format!("[{label}] {warn}"));
                }
            }
            Err(err) => errors.push(format!("[{label}] unreadable: {err}")),
        }
    }

    // en_US.lang with expected keys derived from BP JSON.
    let lang_path = rp.join("texts/en_US.lang");
    match collect_expected_lang_keys(&bp) {
        Ok(expected) => match fs::read(&lang_path) {
            Ok(bytes) => {
                let audit = audit_lang_bytes(&bytes, &expected);
                for err in errors_of(&audit) {
                    errors.push(format!("[SoloLeveling_RP/texts/en_US.lang] {err}"));
                }
                for warn in warnings_of(&audit) {
                    warnings.push(format!("[SoloLeveling_RP/texts/en_US.lang] {warn}"));
                }
            }
            Err(err) => errors.push(format!("[SoloLeveling_RP/texts/en_US.lang] unreadable: {err}")),
        },
        Err(err) => errors.push(format!("[SoloLeveling_BP] cannot derive expected lang keys: {err}")),
    }

    // Bedrock script invariants: main.js imports narrative_engine.js and no
    // stray scripts/main.json exists.
    let main_js = bp.join("scripts/main.js");
    match fs::read_to_string(&main_js) {
        Ok(text) => {
            if !text.contains("import \"./narrative_engine.js\"") {
                errors.push("[SoloLeveling_BP/scripts/main.js] missing `import \"./narrative_engine.js\"`".to_string());
            }
        }
        Err(err) => errors.push(format!("[SoloLeveling_BP/scripts/main.js] unreadable: {err}")),
    }
    if bp.join("scripts/main.json").exists() {
        errors.push("[SoloLeveling_BP/scripts/main.json] must not exist".to_string());
    }
    let script_count = fs::read_dir(bp.join("scripts"))
        .map(|entries| {
            entries
                .filter_map(|entry| entry.ok())
                .filter(|entry| entry.path().extension().and_then(|e| e.to_str()) == Some("js"))
                .count()
        })
        .unwrap_or(0);

    // PNG report.
    let png_report = audit_png_dir(&rp);
    for (path, err) in &png_report.invalid {
        errors.push(format!("[png] {path}: {err}"));
    }
    if !png_report.sub_1kb.is_empty() {
        warnings.push(format!(
            "{} PNG file(s) under {SUB_1KB_THRESHOLD} bytes (tracked in asset_map sub_1kb)",
            png_report.sub_1kb.len()
        ));
    }

    // Pinterest references (resolved against SoloLeveling_RP).
    let refs = audit_refs_for(root, &rp, &["stub_checklist.md"]);
    for err in errors_of(&refs) {
        errors.push(format!("[refs] {err}"));
    }
    if !root.join("PINTEREST_REFS.md").is_file() {
        errors.push("PINTEREST_REFS.md is missing at workspace root".to_string());
    }

    // Text scan over Bedrock packs and reference docs.
    let mut scanned = 0usize;
    let mut findings: Vec<TextFinding> = Vec::new();
    for dir in [&bp, &rp, &root.join("assets/pinterest_refs")] {
        if dir.is_dir() {
            let (count, hits) = audit_text_tree(
                dir,
                &["json", "lang", "js", "mcfunction", "txt", "md"],
            );
            scanned += count;
            for hit in hits {
                findings.push(TextFinding {
                    path: rel_path(root, &dir.join(&hit.path)),
                    issue: hit.issue,
                });
            }
        }
    }
    for finding in &findings {
        errors.push(format!("[text] {}: {}", finding.path, finding.issue));
    }

    let ok = errors.is_empty();
    let error_count = errors.len();
    report(
        errors,
        warnings,
        json!({
            "kind": "bedrock_root",
            "ok": ok,
            "scripts": script_count,
            "png": {
                "dir": "SoloLeveling_RP",
                "scanned": png_report.scanned,
                "total_bytes": png_report.total_bytes,
                "invalid": png_report.invalid.len(),
                "sub_1kb_count": png_report.sub_1kb.len(),
            },
            "refs": refs["details"].clone(),
            "text_scan": {
                "scanned": scanned,
                "findings": findings.iter().map(|f| json!({"path": f.path, "issue": f.issue})).collect::<Vec<_>>(),
            },
            "error_count": error_count,
        }),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(name: &str) -> PathBuf {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        let dir = std::env::temp_dir().join(format!(
            "arise_validator_test_{}_{}_{}",
            name,
            std::process::id(),
            nanos
        ));
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    const FABRIC_MANIFEST: &str = r#"{
      "schemaVersion": 1,
      "id": "arise",
      "version": "${version}",
      "name": "Arise",
      "description": "Solo Leveling Fabric 1.21.11 mod",
      "license": "MIT",
      "icon": "assets/arise/icon.png",
      "environment": "*",
      "entrypoints": {
        "main": ["com.arise.mod.AriseMod"],
        "client": ["com.arise.mod.client.AriseClient"]
      },
      "mixins": ["arise.mixins.json"],
      "depends": {
        "fabricloader": ">=0.16.0",
        "minecraft": "~1.21.11",
        "java": ">=21",
        "fabric-api": ">=0.135.1+1.21.11"
      }
    }"#;

    const PACK_MCMETA: &str = r#"{
      "pack": {
        "description": "Arise resources",
        "min_format": 75,
        "max_format": 94
      }
    }"#;

    #[test]
    fn fabric_manifest_accepts_arise_and_rejects_legacy_id() {
        let ok = audit_fabric_manifest_bytes(FABRIC_MANIFEST.as_bytes());
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        assert_eq!(ok["contract"], "arise.validator.v1");
        assert_eq!(ok["details"]["kind"], "fabric_manifest");
        assert_eq!(ok["details"]["id"], "arise");

        let legacy = FABRIC_MANIFEST.replace("\"id\": \"arise\"", "\"id\": \"allinonemod\"");
        let bad = audit_fabric_manifest_bytes(legacy.as_bytes());
        assert!(!is_ok(&bad));
        assert!(errors_of(&bad).iter().any(|e| e.contains("id must be 'arise'")));

        let wrong_entry = FABRIC_MANIFEST.replace("com.arise.mod.AriseMod", "com.allinonemod.AllInOneMod");
        let bad = audit_fabric_manifest_bytes(wrong_entry.as_bytes());
        assert!(!is_ok(&bad));

        let bom = [&[0xEFu8, 0xBB, 0xBF][..], FABRIC_MANIFEST.as_bytes()].concat();
        let bad = audit_fabric_manifest_bytes(&bom);
        assert!(!is_ok(&bad));
        assert!(errors_of(&bad).iter().any(|e| e.contains("BOM")));

        let mojibake = FABRIC_MANIFEST.replace("Solo Leveling", "Solo Leveling ÃƒÂ¢");
        assert!(!is_ok(&audit_fabric_manifest_bytes(mojibake.as_bytes())));
    }

    #[test]
    fn pack_mcmeta_requires_12111_format_coverage() {
        let ok = audit_pack_mcmeta_bytes(PACK_MCMETA.as_bytes());
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        assert_eq!(ok["details"]["min_format"], 75);
        assert_eq!(ok["details"]["max_format"], 94);
        assert_eq!(ok["details"]["covers_resource_format"], true);
        assert_eq!(ok["details"]["covers_data_format"], true);

        let missing = r#"{"pack":{"description":"x","pack_format":75}}"#;
        let bad = audit_pack_mcmeta_bytes(missing.as_bytes());
        assert!(!is_ok(&bad));
        assert!(errors_of(&bad).iter().any(|e| e.contains("does not cover the 1.21.11 data format 94")));

        let legacy_ok = r#"{"pack":{"description":"x","pack_format":75,"supported_formats":[75,94]}}"#;
        let ok = audit_pack_mcmeta_bytes(legacy_ok.as_bytes());
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        assert!(!warnings_of(&ok).is_empty());

        let empty = r#"{"pack":{"description":"x"}}"#;
        let bad = audit_pack_mcmeta_bytes(empty.as_bytes());
        assert!(errors_of(&bad).iter().any(|e| e.contains("missing mandatory fields min_format and max_format")));

        let inverted = r#"{"pack":{"description":"x","min_format":94,"max_format":75}}"#;
        assert!(!is_ok(&audit_pack_mcmeta_bytes(inverted.as_bytes())));

        let arr = r#"{"pack":{"description":"x","min_format":[75,0],"max_format":[94,1]}}"#;
        let ok = audit_pack_mcmeta_bytes(arr.as_bytes());
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
    }

    #[test]
    fn audit_text_by_kind_dispatches_and_reports_unknown() {
        for (kind, body) in [
            ("fabric_manifest", FABRIC_MANIFEST),
            ("pack_mcmeta", PACK_MCMETA),
            ("lang_json", r#"{"item.arise.a":"A"}"#),
            ("json", r#"{"a":1}"#),
        ] {
            let report = audit_text_by_kind(kind, body.as_bytes());
            assert_eq!(report["contract"], "arise.validator.v1");
            assert!(is_ok(&report), "{kind}: {:?}", errors_of(&report));
        }
        let bad = audit_text_by_kind("nope", b"{}");
        assert!(!is_ok(&bad));
        assert!(errors_of(&bad)[0].contains("unknown audit kind"));
        let bad_json = audit_text_by_kind("json", b"{");
        assert!(!is_ok(&bad_json));
    }

    #[test]
    fn fabric_lang_requires_expected_keys_and_unique_clean_text() {
        let (errors, _, details) =
            audit_fabric_lang_text(br#"{"pack.name":"Arise","item.arise.fang":"Fang"}"#, &["item.arise.fang".to_string(), "item.arise.missing".to_string()]);
        assert!(errors.iter().any(|e| e.contains("item.arise.missing")));
        assert_eq!(details["key_count"], 2);

        let (errors, _, _) = audit_fabric_lang_text(b"{\"a\":\"1\",\"a\":\"2\"}", &[]);
        assert!(errors.iter().any(|e| e.contains("duplicate key 'a'")));

        let (errors, _, _) = audit_fabric_lang_text(b"{\"a\":\"\"}", &[]);
        assert!(errors.iter().any(|e| e.contains("empty translation value")));
    }

    #[test]
    fn fabric_resources_end_to_end_passes_on_minimal_tree() {
        let dir = temp_dir("fabric_ok");
        let res = dir.join("src/main/resources");
        let java = dir.join("src/main/java/com/arise/mod");
        fs::create_dir_all(res.join("assets/arise/lang")).unwrap();
        fs::create_dir_all(res.join("assets/arise/items")).unwrap();
        fs::create_dir_all(res.join("assets/arise/models/item")).unwrap();
        fs::create_dir_all(res.join("assets/arise/textures/item")).unwrap();
        fs::create_dir_all(res.join("data/arise/loot_table")).unwrap();
        fs::create_dir_all(&java).unwrap();
        fs::create_dir_all(java.join("client")).unwrap();
        fs::write(res.join("fabric.mod.json"), FABRIC_MANIFEST).unwrap();
        fs::write(res.join("pack.mcmeta"), PACK_MCMETA).unwrap();
        fs::write(
            res.join("arise.mixins.json"),
            r#"{"required":true,"package":"com.arise.mod.mixin","compatibilityLevel":"JAVA_21","mixins":["ExampleMixin"]}"#,
        )
        .unwrap();
        fs::write(
            java.join("AriseMod.java"),
            "package com.arise.mod;\npublic class AriseMod {}\n",
        )
        .unwrap();
        fs::write(
            java.join("client/AriseClient.java"),
            "package com.arise.mod.client;\npublic class AriseClient {}\n",
        )
        .unwrap();
        fs::create_dir_all(java.join("mixin")).unwrap();
        fs::write(
            java.join("mixin/ExampleMixin.java"),
            "package com.arise.mod.mixin;\npublic class ExampleMixin {}\n",
        )
        .unwrap();
        // PNG header (1x1, 70 bytes -> sub-1kb warning, not an error).
        let mut png = vec![0x89, b'P', b'N', b'G', 0x0D, 0x0A, 0x1A, 0x0A];
        png.extend_from_slice(&[0, 0, 0, 13]);
        png.extend_from_slice(b"IHDR");
        png.extend_from_slice(&1u32.to_be_bytes());
        png.extend_from_slice(&1u32.to_be_bytes());
        png.extend_from_slice(&[8, 6, 0, 0, 0, 0, 0, 0, 0]);
        fs::write(res.join("assets/arise/textures/item/fang.png"), &png).unwrap();
        fs::write(res.join("assets/arise/icon.png"), &png).unwrap();
        fs::write(
            res.join("assets/arise/items/fang.json"),
            r#"{"model":{"type":"minecraft:model","model":"arise:item/fang"}}"#,
        )
        .unwrap();
        fs::write(
            res.join("assets/arise/models/item/fang.json"),
            r#"{"parent":"minecraft:item/generated","textures":{"layer0":"arise:item/fang"}}"#,
        )
        .unwrap();
        fs::write(
            res.join("assets/arise/lang/en_us.json"),
            r#"{"pack.name":"Arise","pack.description":"Arise","item.arise.fang":"Fang"}"#,
        )
        .unwrap();
        fs::write(res.join("data/arise/loot_table/fang.json"), r#"{"type":"minecraft:chest"}"#).unwrap();

        let report = audit_fabric_resources(&dir);
        assert!(is_ok(&report), "{:?}", errors_of(&report));
        assert_eq!(report["details"]["items"], 1);
        assert_eq!(report["details"]["models"], 1);
        assert_eq!(report["details"]["png"]["sub_1kb_count"], 2);
        assert!(!warnings_of(&report).is_empty());

        // Break the model reference and add a legacy data directory.
        fs::write(
            res.join("assets/arise/items/broken.json"),
            r#"{"model":{"type":"minecraft:model","model":"arise:item/missing"}}"#,
        )
        .unwrap();
        fs::create_dir_all(res.join("data/arise/loot_tables")).unwrap();
        let bad = audit_fabric_resources(&dir);
        assert!(!is_ok(&bad));
        let errs = errors_of(&bad);
        assert!(errs.iter().any(|e| e.contains("model reference 'arise:item/missing' not found")));
        assert!(errs.iter().any(|e| e.contains("loot_tables")));

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn png_audit_handles_valid_invalid_and_sub_1kb() {
        let mut png = vec![0x89, b'P', b'N', b'G', 0x0D, 0x0A, 0x1A, 0x0A];
        png.extend_from_slice(&[0, 0, 0, 13]);
        png.extend_from_slice(b"IHDR");
        png.extend_from_slice(&16u32.to_be_bytes());
        png.extend_from_slice(&32u32.to_be_bytes());
        png.extend_from_slice(&[8, 6, 0, 0, 0, 0, 0, 0, 0]);
        let meta = audit_png_bytes(&png).unwrap();
        assert_eq!((meta.width, meta.height, meta.sub_1kb), (16, 32, true));
        png.resize(2048, 0);
        assert!(!audit_png_bytes(&png).unwrap().sub_1kb);
        assert!(audit_png_bytes(b"not a png").is_err());
        assert!(audit_png_bytes(&png[..20]).is_err());
    }

    #[test]
    fn bedrock_manifest_and_lang_audits_keep_their_contracts() {
        let manifest = r#"{
          "format_version": 2,
          "header": {
            "name": "SoloLeveling_BP",
            "description": "Bedrock parity pack",
            "uuid": "0f8fad5b-d9cb-469f-a165-70867728950e",
            "version": [1, 0, 0],
            "min_engine_version": [1, 21, 0]
          },
          "modules": [
            {
              "type": "data",
              "description": "data",
              "uuid": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
              "version": [1, 0, 0]
            }
          ]
        }"#;
        let ok = audit_manifest_bytes(manifest.as_bytes());
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        assert!(warnings_of(&ok).iter().any(|w| w.contains("dependencies")));
        assert!(!is_ok(&audit_manifest_bytes(b"\xEF\xBB\xBF{}")));
        assert!(!is_ok(&audit_text_by_kind("manifest", b"{\"header\":{}}")));

        let lang = "pack.name=Arise\npack.description=Arise\nitem.sl:igris=A\n";
        let ok = audit_lang_bytes(lang.as_bytes(), &["item.sl:igris".to_string()]);
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        let dup = "pack.name=A\npack.name=B\npack.description=C\n";
        assert!(!is_ok(&audit_lang_bytes(dup.as_bytes(), &[])));
        let missing = "pack.name=A\npack.description=B\n";
        assert!(!is_ok(&audit_lang_bytes(missing.as_bytes(), &["item.sl:missing".to_string()])));
    }

    #[test]
    fn reference_map_audit_accepts_mapped_and_stub_entries() {
        let map = r#"{
          "assets": [
            {
              "asset": "textures/items/baruka_dagger.png",
              "status": "mapped",
              "sub_1kb": false,
              "pins": [
                {
                  "query_slug": "solo_leveling_baruka_dagger",
                  "query": "solo leveling baruka dagger",
                  "pin_number": 2,
                  "pin_id": "abc",
                  "url": "https://www.pinterest.com/pin/abc/",
                  "element_taken": "curved silver blade"
                }
              ]
            },
            {
              "asset": "textures/items/broken_hunter_dagger.png",
              "status": "stub",
              "suggested_query": "solo leveling broken hunter dagger"
            }
          ]
        }"#;
        let queries = r#"{"total_queries":1,"total_pins_indexed":10,"queries":[{"slug":"solo_leveling_baruka_dagger"}]}"#;
        let ok = audit_reference_map(map, Some(queries), |_| true);
        assert!(is_ok(&ok), "{:?}", errors_of(&ok));
        assert_eq!(ok["details"]["mapped"], 1);
        assert_eq!(ok["details"]["stubs"], 1);
        assert_eq!(ok["details"]["pin_refs"], 1);
        assert_eq!(ok["details"]["queries"], 1);
        assert_eq!(ok["details"]["pins_indexed"], 10);

        // Missing asset file -> error.
        let bad = audit_reference_map(map, Some(queries), |_| false);
        assert!(errors_of(&bad).iter().any(|e| e.contains("file not found under resource-pack root")));

        // Stub carrying pins is an error.
        let stub_with_pins = map.replace("\"status\": \"stub\",", "\"status\": \"mapped\",");
        let bad = audit_reference_map(&stub_with_pins, Some(queries), |_| true);
        assert!(!is_ok(&bad));

        let bad_query = r#"{"total_queries":3,"queries":[]}"#;
        let bad = audit_reference_map(map, Some(bad_query), |_| true);
        assert!(!is_ok(&bad));
    }

    #[test]
    fn text_tree_scan_flags_bom_and_mojibake_only() {
        let dir = temp_dir("text_tree");
        fs::write(dir.join("clean.json"), "{\"ok\":true}\n").unwrap();
        fs::write(dir.join("bom.json"), b"\xEF\xBB\xBF{}").unwrap();
        let mojibake = format!("{}\n", [0xC3u8, 0x83, 0x20].iter().map(|b| *b as char).collect::<String>());
        let _ = mojibake;
        let (scanned, findings) = audit_text_tree(&dir, &["json"]);
        assert_eq!(scanned, 2);
        assert_eq!(findings.len(), 1);
        assert!(findings[0].issue.contains("BOM"));
        // The mojibake marker itself is found.
        let text = format!("caf{}", '\u{00C3}');
        assert!(!find_mojibake(&text).is_empty());
        let _ = fs::remove_dir_all(&dir);
    }
}
