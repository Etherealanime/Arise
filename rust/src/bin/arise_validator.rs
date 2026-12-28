//! `arise-validator` - off-game validator CLI for the Arise Fabric 1.21.11 mod
//! and the Bedrock parity packs (`SoloLeveling_BP` / `SoloLeveling_RP`).
//!
//! Commands:
//!   arise-validator all [root]                autodetect Arise checkout or Bedrock workspace
//!   arise-validator fabric [root]             Fabric 1.21.11 metadata + resources + Java hygiene
//!   arise-validator manifest <manifest.json>  Bedrock manifest(s)
//!   arise-validator lang <file> [--bp DIR]    Bedrock en_US.lang (or JSON lang with --json)
//!   arise-validator png <dir> [--json]        PNG header integrity + sub-1 KB report
//!   arise-validator refs [root]               assets/pinterest_refs coverage + link audit
//!   arise-validator --version | --help
//!
//! Exit codes: 0 = no errors, 1 = validation errors, 2 = usage error.
//! Reports use the `arise.validator.v1` JSON contract.

use arise_core::validator::{
    audit_arise_root, audit_bedrock_root, audit_fabric_resources, audit_lang_bytes,
    audit_manifest_bytes, audit_png_dir, audit_reference_map, audit_text_by_kind, collect_expected_lang_keys,
    errors_of, is_ok, warnings_of, VALIDATOR_CONTRACT,
};
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    std::process::exit(run(&args));
}

fn run(args: &[String]) -> i32 {
    let Some(command) = args.first().map(String::as_str) else {
        print_usage();
        return 2;
    };
    match command {
        "--version" | "-V" | "version" => {
            println!(
                "arise-validator {} (crate {}, contract {}, validator {})",
                env!("CARGO_PKG_VERSION"),
                arise_core::NATIVE_LIBRARY_NAME,
                arise_core::CONTRACT_VERSION,
                VALIDATOR_CONTRACT
            );
            0
        }
        "--help" | "-h" | "help" => {
            print_usage();
            0
        }
        "all" => cmd_all(root_arg(args, 1)),
        "fabric" => cmd_fabric(root_arg(args, 1)),
        "manifest" => cmd_manifest(&args[1..]),
        "lang" => cmd_lang(&args[1..]),
        "png" => cmd_png(root_arg(args, 1), args.iter().any(|arg| arg == "--json")),
        "refs" => cmd_refs(root_arg(args, 1)),
        other => {
            eprintln!("unknown command '{other}'");
            print_usage();
            2
        }
    }
}

fn root_arg(args: &[String], index: usize) -> PathBuf {
    args.get(index)
        .filter(|arg| !arg.starts_with("--"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

fn print_usage() {
    println!(
        "arise-validator - off-game validators for Arise (Fabric 1.21.11) and SoloLeveling Bedrock parity packs\n\
         \n\
         USAGE:\n\
         \x20 arise-validator all [root]                autodetect Arise checkout or Bedrock workspace\n\
         \x20 arise-validator fabric [root]             Fabric metadata + resources + asset/lang/model/PNG + Java checks\n\
         \x20 arise-validator manifest <manifest.json>  one or more Bedrock manifests\n\
         \x20 arise-validator lang <file> [--bp DIR]    Bedrock en_US.lang; --bp derives expected keys from BP JSON\n\
         \x20 arise-validator png <dir> [--json]        PNG header integrity + sub-1 KB report\n\
         \x20 arise-validator refs [root]               assets/pinterest_refs coverage + link audit\n\
         \x20 arise-validator --version | --help\n\
         \n\
         Reports use the {VALIDATOR_CONTRACT} JSON contract.\n\
         Exit codes: 0 = no errors, 1 = validation errors, 2 = usage error."
    );
}

fn print_errors_and_warnings(report: &Value) {
    for error in errors_of(report) {
        println!("  ERROR   {error}");
    }
    for warning in warnings_of(report) {
        println!("  warning {warning}");
    }
}

fn read_bytes(label: &str, path: &Path) -> Option<Vec<u8>> {
    match fs::read(path) {
        Ok(bytes) => Some(bytes),
        Err(err) => {
            println!("[FAIL] {label}: cannot read {}: {err}", path.display());
            None
        }
    }
}

fn cmd_all(root: PathBuf) -> i32 {
    if root.join("src/main/resources/fabric.mod.json").is_file() {
        let report = audit_arise_root(&root);
        let details = &report["details"];
        let fabric = &details["fabric"];
        let refs = &details["refs"];
        let png = &fabric["png"];
        println!("[mode] arise (Fabric 1.21.11 + Rust native core) root={}", root.display());
        println!(
            "[fabric] items={} blocks={} models={} lang_keys={} sound_events={} ogg_files={} data_json={}",
            fabric["items"], fabric["blocks"], fabric["models"], fabric["lang_keys"],
            fabric["sound_events"], fabric["ogg_files"], fabric["data_json_files"]
        );
        println!(
            "[png] scanned={} total_bytes={} invalid={} sub_1kb={}",
            png["scanned"], png["total_bytes"], png["invalid"], png["sub_1kb_count"]
        );
        println!(
            "[refs] assets={} mapped={} stubs={} pin_refs={} sub_1kb_reported={} queries={} pins_indexed={}",
            refs["asset_count"], refs["mapped"], refs["stubs"], refs["pin_refs"],
            refs["sub_1kb_reported"], refs["queries"], refs["pins_indexed"]
        );
        println!(
            "[text] scanned={} findings={}",
            details["text_scan"]["scanned"],
            details["text_scan"]["findings"].as_array().map(Vec::len).unwrap_or(0)
        );
        print_errors_and_warnings(&report);
        if is_ok(&report) {
            println!("[PASS] Arise root audit clean ({} warning(s))", warnings_of(&report).len());
            0
        } else {
            println!("[FAIL] Arise root audit: {} error(s)", errors_of(&report).len());
            1
        }
    } else if root.join("SoloLeveling_BP").is_dir() || root.join("SoloLeveling_RP").is_dir() {
        let report = audit_bedrock_root(&root);
        let details = &report["details"];
        let refs = &details["refs"];
        let png = &details["png"];
        println!("[mode] bedrock parity workspace (read-only) root={}", root.display());
        println!("[scripts] SoloLeveling_BP/scripts/*.js = {}", details["scripts"]);
        println!(
            "[png] scanned={} total_bytes={} invalid={} sub_1kb={}",
            png["scanned"], png["total_bytes"], png["invalid"], png["sub_1kb_count"]
        );
        println!(
            "[refs] assets={} mapped={} stubs={} pin_refs={} sub_1kb_reported={} queries={} pins_indexed={}",
            refs["asset_count"], refs["mapped"], refs["stubs"], refs["pin_refs"],
            refs["sub_1kb_reported"], refs["queries"], refs["pins_indexed"]
        );
        println!(
            "[text] scanned={} findings={}",
            details["text_scan"]["scanned"],
            details["text_scan"]["findings"].as_array().map(Vec::len).unwrap_or(0)
        );
        print_errors_and_warnings(&report);
        if is_ok(&report) {
            println!("[PASS] Bedrock workspace audit clean ({} warning(s))", warnings_of(&report).len());
            0
        } else {
            println!("[FAIL] Bedrock workspace audit: {} error(s)", errors_of(&report).len());
            1
        }
    } else if root.join("assets/pinterest_refs/asset_map.json").is_file() {
        cmd_refs(root)
    } else {
        println!(
            "[FAIL] {}: neither an Arise checkout (src/main/resources/fabric.mod.json) nor a Bedrock workspace (SoloLeveling_BP / SoloLeveling_RP)",
            root.display()
        );
        1
    }
}

fn cmd_fabric(root: PathBuf) -> i32 {
    let report = audit_fabric_resources(&root);
    if is_ok(&report) {
        let details = &report["details"];
        println!(
            "[ok] fabric resources root={} items={} blocks={} models={} lang_keys={} sound_events={} png_scanned={} sub_1kb={}",
            details["root"], details["items"], details["blocks"], details["models"],
            details["lang_keys"], details["sound_events"], details["png"]["scanned"], details["png"]["sub_1kb_count"]
        );
    } else {
        println!("[FAIL] fabric resources root={}:", root.display());
    }
    print_errors_and_warnings(&report);
    if is_ok(&report) { 0 } else { 1 }
}

fn cmd_manifest(args: &[String]) -> i32 {
    if args.is_empty() {
        eprintln!("manifest needs at least one path");
        return 2;
    }
    let mut failed = 0usize;
    for arg in args {
        let path = PathBuf::from(arg);
        let Some(bytes) = read_bytes("manifest", &path) else {
            failed += 1;
            continue;
        };
        let report = audit_manifest_bytes(&bytes);
        if is_ok(&report) {
            println!(
                "[ok] {} format_version={} module_count={} warnings={}",
                path.display(),
                report["details"]["format_version"],
                report["details"]["module_count"],
                warnings_of(&report).len()
            );
        } else {
            println!("[FAIL] {}:", path.display());
            print_errors_and_warnings(&report);
            failed += 1;
        }
    }
    if failed == 0 { 0 } else { 1 }
}

fn cmd_lang(args: &[String]) -> i32 {
    let mut path: Option<PathBuf> = None;
    let mut bp_root: Option<PathBuf> = None;
    let mut as_json = false;
    let mut idx = 0usize;
    while idx < args.len() {
        match args[idx].as_str() {
            "--bp" => {
                idx += 1;
                bp_root = args.get(idx).map(PathBuf::from);
            }
            "--json" => as_json = true,
            other => path = Some(PathBuf::from(other)),
        }
        idx += 1;
    }
    let Some(path) = path else {
        eprintln!("lang needs a language file path");
        return 2;
    };
    let Some(bytes) = read_bytes("lang", &path) else {
        return 1;
    };
    if as_json {
        let report = audit_text_by_kind("lang_json", &bytes);
        println!("{}", report);
        return if is_ok(&report) { 0 } else { 1 };
    }
    let expected = match bp_root {
        Some(bp) => match collect_expected_lang_keys(&bp) {
            Ok(keys) => keys,
            Err(err) => {
                eprintln!("lang: cannot derive expected keys from {}: {err}", bp.display());
                return 2;
            }
        },
        None => Vec::new(),
    };
    let report = audit_lang_bytes(&bytes, &expected);
    if is_ok(&report) {
        println!(
            "[ok] {} entries={} keys={} expected={} warnings={}",
            path.display(),
            report["details"]["entry_count"],
            report["details"]["key_count"],
            report["details"]["expected_count"],
            warnings_of(&report).len()
        );
        0
    } else {
        println!("[FAIL] {}:", path.display());
        print_errors_and_warnings(&report);
        1
    }
}

fn cmd_png(root: PathBuf, as_json: bool) -> i32 {
    let report = audit_png_dir(&root);
    if as_json {
        println!("{}", report.to_json());
    } else {
        println!(
            "[png] root={} scanned={} total_bytes={} invalid={} sub_1kb={}",
            root.display(),
            report.scanned,
            report.total_bytes,
            report.invalid.len(),
            report.sub_1kb.len()
        );
        for info in &report.sub_1kb {
            println!("  sub-1kb {} ({}x{}, {} bytes)", info.path, info.width, info.height, info.bytes);
        }
    }
    if report.ok() { 0 } else { 1 }
}

fn cmd_refs(root: PathBuf) -> i32 {
    let refs_dir = root.join("assets/pinterest_refs");
    let map_path = refs_dir.join("asset_map.json");
    let Some(map_text) = fs::read_to_string(&map_path).ok() else {
        println!("[FAIL] cannot read {}", map_path.display());
        return 1;
    };
    let queries_text = fs::read_to_string(refs_dir.join("queries.json")).ok();
    let pack_root = if root.join("src/main/resources/assets/arise").is_dir() {
        root.join("src/main/resources/assets/arise")
    } else {
        root.join("SoloLeveling_RP")
    };
    let map_for_closure = map_text.clone();
    let _ = map_for_closure;
    let report = audit_reference_map(&map_text, queries_text.as_deref(), |asset| {
        pack_root.join(asset).is_file()
    });
    let details = &report["details"];
    println!(
        "[refs] assets={} mapped={} stubs={} pin_refs={} sub_1kb_reported={} queries={} declared_queries={} pins_indexed={}",
        details["asset_count"], details["mapped"], details["stubs"], details["pin_refs"],
        details["sub_1kb_reported"], details["queries"], details["declared_queries"], details["pins_indexed"]
    );
    print_errors_and_warnings(&report);
    if is_ok(&report) {
        println!("[PASS] Pinterest reference map clean (pack_root={})", pack_root.display());
        0
    } else {
        println!("[FAIL] Pinterest reference map: {} error(s)", errors_of(&report).len());
        1
    }
}
