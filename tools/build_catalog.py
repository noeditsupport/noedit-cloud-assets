#!/usr/bin/env python3
"""NoEdit Cloud Assets — Deterministic Catalog Compiler (Zero External Dependencies)."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_PATH = REPO_ROOT / "catalog.json"
SECTIONS_DIR = REPO_ROOT / "sections"
MANAGED_SECTIONS = ("fonts", "templates", "animations", "vfx", "clip_animations", "filters", "transitions")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: pathlib.Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: pathlib.Path, data: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build() -> int:
    if not CATALOG_PATH.exists():
        print(f"ERROR: Missing {CATALOG_PATH}", file=sys.stderr)
        return 1

    catalog = load_json(CATALOG_PATH)
    old_sections = catalog.get("sections", {})
    new_sections: dict[str, Any] = {}
    any_section_changed = False

    for section_name in MANAGED_SECTIONS:
        sec_path = SECTIONS_DIR / f"{section_name}.json"
        if not sec_path.exists():
            continue

        sec_data = load_json(sec_path)
        items = sec_data.get("items", [])

        for item in items:
            payload_rel = item.get("payloadPath")
            if payload_rel:
                payload_file = REPO_ROOT / payload_rel
                if not payload_file.exists():
                    print(f"ERROR: Missing payload file: {payload_rel}", file=sys.stderr)
                    return 1
                item["payloadSizeBytes"] = payload_file.stat().st_size
                item["payloadSha256"] = sha256_file(payload_file)

            shader_rel = item.get("shaderPath")
            if shader_rel:
                shader_file = REPO_ROOT / shader_rel
                if not shader_file.exists():
                    print(f"ERROR: Missing shader file: {shader_rel}", file=sys.stderr)
                    return 1
                item["shaderSizeBytes"] = shader_file.stat().st_size
                item["shaderSha256"] = sha256_file(shader_file)
            lut_rel = item.get("lutPath")
            if lut_rel:
                lut_file = REPO_ROOT / lut_rel
                if not lut_file.exists():
                    print(f"ERROR: Missing LUT file: {lut_rel}", file=sys.stderr)
                    return 1
                item["lutSizeBytes"] = lut_file.stat().st_size
                item["lutSha256"] = sha256_file(lut_file)
            preview_rel = item.get("previewPath")
            if preview_rel:
                preview_file = REPO_ROOT / preview_rel
                if preview_file.exists():
                    item["previewSizeBytes"] = preview_file.stat().st_size
                    if "previewSha256" in item:
                        item["previewSha256"] = sha256_file(preview_file)
                else:
                    print(f"ERROR: Missing preview file: {preview_rel}", file=sys.stderr)
                    return 1

        prev_meta = old_sections.get(section_name, {})
        prev_version = int(prev_meta.get("version", sec_data.get("version", 1)))
        sec_data["section"] = section_name
        sec_data["version"] = prev_version
        write_json(sec_path, sec_data)

        new_sec_hash = sha256_file(sec_path)
        if prev_meta.get("sha256") and prev_meta.get("sha256") != new_sec_hash:
            sec_data["version"] = prev_version + 1
            write_json(sec_path, sec_data)
            new_sec_hash = sha256_file(sec_path)
            any_section_changed = True
        elif not prev_meta.get("sha256"):
            any_section_changed = True

        new_sections[section_name] = {
            "version": int(sec_data["version"]),
            "path": f"sections/{section_name}.json",
            "sha256": new_sec_hash,
            "sizeBytes": sec_path.stat().st_size,
            "itemCount": len(items),
        }

    catalog["sections"] = new_sections
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    if any_section_changed:
        today_base = int(now_utc.strftime("%Y%m%d01"))
        current_ver = int(catalog.get("catalogVersion", 0))
        catalog["catalogVersion"] = max(today_base, current_ver + 1)
    catalog["generatedAtUtc"] = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    write_json(CATALOG_PATH, catalog)
    print(f"OK: Built catalogVersion={catalog['catalogVersion']} ({len(new_sections)} sections).")
    return 0


if __name__ == "__main__":
    sys.exit(build())
