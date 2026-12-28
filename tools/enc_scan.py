#!/usr/bin/env python3
"""
enc_scan.py — Scan text trees for encoding problems (BOM / mojibake / invalid UTF-8).

Scans a directory tree (default: repo root) for text-like files and reports:
  * UTF-8 BOM at file start
  * invalid UTF-8 bytes
  * mojibake markers: \u00c3 \u00c2 \u00e2\u20ac \u00f0\u0178 \uFFFD

Skips:
  * build output: .git, build, .gradle, run, rust/target, __pycache__, .idea, .vscode
  * the tools/ directory itself: the validators intentionally contain MOJIBAKE
    detector constants; do not scan them (they are the detectors, not content that
    can be "corrupted")
  * binary extensions: images, audio, compiled classes/natives, blender, archives

Exit codes: 0 clean, 1 findings, 2 usage.
Run: PYTHONIOENCODING=utf-8 python tools/enc_scan.py [root]
"""
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]
TEXT_EXTS = {
    ".md", ".json", ".txt", ".toml", ".properties", ".gradle", ".java", ".rs",
    ".js", ".py", ".ps1", ".html", ".css", ".yaml", ".yml", ".xml", ".mcfunction",
    ".lang", ".gitignore",
}
SKIP_EXTS = {
    # images / audio
    ".png", ".ogg", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga",
    # compiled / native / archives
    ".class", ".jar", ".dll", ".so", ".dylib", ".exe", ".bin", ".o", ".exp",
    ".lib", ".pdb", ".a",
    # 3D / blender
    ".blend", ".blend1", ".glb", ".zip", ".gz", ".xz",
    # rust metadata
    ".rmeta",
}
SKIP_DIRS = {
    ".git", "build", ".gradle", "run", "rust/target", "__pycache__", ".idea", ".vscode",
}

# The validators themselves intentionally embed MOJIBAKE detector constants; do not
# scan them (they are the detectors, not content that can be "corrupted").
SKIP_PREFIX_DIRS = {"tools"}
SKIP_FILES = {"rust/src/validator.rs"}  # contains the intentional mojibake detector list


def should_skip(path, root):
    try:
        rel = path.relative_to(root)
    except ValueError:
        return True
    parts = rel.parts
    # skip any path segment in SKIP_DIRS (e.g. rust/target anywhere)
    if any(part in SKIP_DIRS for part in parts):
        return True
    # skip top-level tools/ directory
    if len(parts) > 0 and parts[0] in SKIP_PREFIX_DIRS:
        return True
    # skip individual detector files that intentionally embed mojibake literals
    if rel.as_posix() in SKIP_FILES:
        return True
    if path.suffix.lower() in SKIP_EXTS:
        return True
    return False


def scan(root):
    findings = []
    scanned = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if should_skip(path, root):
            continue
        # heuristic: skip very large files (>2 MB)
        try:
            if path.stat().st_size > 2_000_000:
                continue
        except OSError:
            continue
        raw = path.read_bytes()
        scanned += 1
        rel = path.relative_to(root).as_posix()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            findings.append(f"{rel}: invalid UTF-8 bytes")
            continue
        if raw[:3] == b"\xef\xbb\xbf":
            findings.append(f"{rel}: UTF-8 BOM")
        moji = [m for m in MOJIBAKE if m in text]
        if moji:
            findings.append(f"{rel}: mojibake markers {moji}")
    return scanned, findings


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    if not root.is_dir():
        print(f"ERROR: not a directory: {root}")
        return 2
    scanned, findings = scan(root)
    if findings:
        print(f"enc_scan: FAIL ({scanned} files scanned, {len(findings)} findings)")
        for f in findings:
            print(f"  FINDING {f}")
        return 1
    print(f"enc_scan: OK ({scanned} text files scanned, no BOM/invalid UTF-8/mojibake)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
