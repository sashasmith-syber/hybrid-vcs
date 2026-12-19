#!/usr/bin/env python3
"""Validate manifest.json and build a deterministic runtime-only extension ZIP."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT_DIR = ROOT / "comet-browser-extension"

RUNTIME_FILES = [
    "manifest.json",
    "background.js",
    "content.js",
    "popup.html",
    "popup.js",
    "history.html",
    "history.js",
    "security.js",
    "icons/icon16.png",
    "icons/icon32.png",
    "icons/icon48.png",
    "icons/icon128.png",
]

FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def validate_manifest(ext_dir: Path = EXT_DIR) -> dict:
    """Validate extension manifest.json and required runtime files."""
    manifest_path = ext_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("manifest_version") != 3:
        raise ValueError("manifest_version must be 3")
    for field in ("name", "version", "description", "permissions", "host_permissions"):
        if not manifest.get(field):
            raise ValueError(f"Missing required manifest field: {field}")

    host_perms = manifest["host_permissions"]
    for bad in ("<all_urls>", "https://*/*", "http://*/*"):
        if bad in host_perms:
            raise ValueError(f"Broad host permission not allowed: {bad}")

    for rel in RUNTIME_FILES:
        if not (ext_dir / rel).is_file():
            raise FileNotFoundError(f"Missing runtime file: {rel}")

    return manifest


def build_extension_zip(output_dir: Path | None = None) -> Path:
    """Create a deterministic ZIP containing only runtime extension files."""
    manifest = validate_manifest(EXT_DIR)
    version = manifest["version"]
    out_dir = output_dir or (ROOT / "dist")
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"comet-browser-extension-{version}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in sorted(RUNTIME_FILES):
            src = EXT_DIR / rel
            info = zipfile.ZipInfo(filename=rel, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, src.read_bytes())

    return zip_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and package Comet Browser Extension.")
    parser.add_argument("--validate-only", action="store_true", help="Only validate manifest and files.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Output directory for ZIP.")
    args = parser.parse_args()

    manifest = validate_manifest(EXT_DIR)
    print(f"Manifest valid: {manifest['name']} v{manifest['version']}")
    if not args.validate_only:
        zip_path = build_extension_zip(args.output_dir)
        print(f"Packaged deterministic ZIP: {zip_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
