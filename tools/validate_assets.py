#!/usr/bin/env python3
"""NoEdit Cloud Assets — Enterprise 8-Gate Quality & Play-Policy Validator."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG_PATH = REPO_ROOT / "catalog.json"
FORBIDDEN_EXTENSIONS = {".dex", ".jar", ".apk", ".aab", ".so", ".exe", ".dll", ".sh", ".bat", ".py"}
VALID_ID_REGEX = re.compile(r"^[A-Za-z0-9_]+$")
VALID_HEX_REGEX = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")

MAX_FONT_BYTES = 2_500_000
MAX_TEMPLATE_JSON_BYTES = 32_768
MAX_ANIMATION_ITEM_BYTES = 2_048
MAX_STATIC_PREVIEW_BYTES = 15_360
MAX_VFX_SHADER_BYTES = 16_384
MAX_VFX_SHADER_LINES = 400
MAX_VFX_PREVIEW_BYTES = 25_600
VALID_VFX_PARAM_KEYS = {"intensity", "speed", "param3", "param4"}
FORBIDDEN_GLSL_TOKENS = (
    "#version", "#extension", "#pragma", "discard", "while(", "while (",
    "do {", "do{", "dFdx", "dFdy", "fwidth", "texture2DLod", "texture2DGrad", "gl_FragDepth",
)
REQUIRED_GLSL_TOKENS = ("precision", "uTexSampler", "vTexCoords", "void main", "gl_FragColor")
FOR_HEADER_RE = re.compile(r"\bfor\s*\(([^;]*);([^;]*);([^)]*)\)")
LOOP_BOUND_RE = re.compile(r"[<>]=?\s*(\d+)")
TEX2D_RE = re.compile(r"\btexture2D\s*\(")

BUILTIN_FONT_IDS = {
    "DEFAULT", "DEFAULT_BOLD", "ROBOTO", "ROBOTO_BOLD", "POPPINS", "POPPINS_BOLD",
    "MONTSERRAT", "MONTSERRAT_BOLD", "OSWALD", "OSWALD_BOLD", "CAIRO", "CAIRO_BOLD",
    "TAJAWAL", "TAJAWAL_BOLD", "LALEZAR", "ALMARAI", "ALMARAI_BOLD",
    "ALEXANDRIA", "ALEXANDRIA_BOLD", "BEIRUTI", "BEIRUTI_BOLD", "BEBAS_NEUE",
    "CINZEL", "CINZEL_BOLD", "LEMONADA", "LEMONADA_BOLD", "MICHROMA",
    "ORIGINAL_SURFER", "REEM_KUFI_INK",
    "CLOUD_AMIRI", "CLOUD_AMIRI_BOLD", "CLOUD_AREF_RUQAA", "CLOUD_AREF_RUQAA_BOLD",
    "CLOUD_EL_MESSIRI", "CLOUD_CHANGA", "CLOUD_READEX_PRO", "CLOUD_KUFAM",
    "CLOUD_NOTO_KUFI_ARABIC", "CLOUD_RAKKAS", "CLOUD_MARHEY", "CLOUD_VEXA_HARMATTAN",
    "CLOUD_HARMATTAN_BOLD", "CLOUD_LATEEF", "CLOUD_LATEEF_BOLD", "CLOUD_VIBES",
    "CLOUD_ANTON", "CLOUD_PACIFICO", "CLOUD_LOBSTER", "CLOUD_PERMANENT_MARKER",
    "CLOUD_RIGHTEOUS", "CLOUD_BANGERS", "CLOUD_ABRIL_FATFACE", "CLOUD_DANCING_SCRIPT",
    "CLOUD_PLAYFAIR", "CLOUD_RUBIK", "CLOUD_ORBITRON",
}

BUILTIN_IN_OUT_ANIMS = {
    "fade", "wipe_left", "zoom_in", "zoom_out", "pop", "shrink",
    "slide_up", "slide_right", "spin", "drop",
    "typewriter", "karaoke", "wave", "elastic_bounce", "blur_in", "glitch",
}
BUILTIN_LOOP_ANIMS = {"fade", "pulse", "float", "heartbeat", "neon_flicker", "shake", "pendulum", "wave"}

VALID_TEMPLATE_CATEGORIES = {"ALL", "CAPTIONS", "TITLES", "SOCIAL", "NEON", "BADGES"}
VALID_FONT_CATEGORIES = {"ARABIC", "ENGLISH"}
VALID_BG_SHAPES = {"RECTANGLE", "PILL", "PER_LINE_ROUNDED", "SPEECH_BUBBLE", "RIBBON"}
VALID_ANIM_ROLES = {"IN", "OUT", "LOOP"}
VALID_ANIM_CURVES = {"LINEAR", "EASE_OUT_CUBIC", "EASE_OUT_BACK", "SPRING_DAMPED", "BOUNCE", "SINE_WAVE"}
VALID_CLIP_ANIM_ROLES = {"IN", "OUT", "COMBO"}
VALID_CLIP_ANIM_CURVES = {
    "linear", "ease_out_cubic", "ease_in_cubic", "ease_in_out_cubic",
    "ease_out_expo", "ease_out_back", "ease_out_elastic", "spring_bounce",
}
MAX_CLIP_ANIM_ITEM_BYTES = 2_048



def validate_clip_animations_section(repo_root: pathlib.Path) -> list[str]:
    errs: list[str] = []
    sec_path = repo_root / "sections" / "clip_animations.json"
    if not sec_path.exists():
        return errs
    data = json.loads(sec_path.read_text(encoding="utf-8"))
    seen_ids: set[str] = set()
    for item in data.get("items", []):
        item_id = str(item.get("id", "")).strip()
        if not item_id.startswith("anim_cloud_") or not VALID_ID_REGEX.match(item_id):
            errs.append(f"[GATE-1] Invalid clip_animation id '{item_id}' (must start with anim_cloud_)")
        if item_id in seen_ids:
            errs.append(f"[GATE-1] Duplicate clip_animation id '{item_id}'")
        seen_ids.add(item_id)
        item_bytes = len(json.dumps(item, ensure_ascii=False).encode("utf-8"))
        if item_bytes > MAX_CLIP_ANIM_ITEM_BYTES:
            errs.append(f"[GATE-4] Clip animation {item_id} exceeds {MAX_CLIP_ANIM_ITEM_BYTES} bytes ({item_bytes})")
        role = str(item.get("role", "")).upper()
        if role not in VALID_CLIP_ANIM_ROLES:
            errs.append(f"[GATE-1] Invalid clip_animation role '{role}' for {item_id}")
        for field in ("titleEn", "titleAr", "categoryEn", "categoryAr"):
            if not str(item.get(field, "")).strip():
                errs.append(f"[GATE-7] Missing {field} for clip_animation {item_id}")
        spec = item.get("spec")
        if not isinstance(spec, dict):
            errs.append(f"[GATE-5] Missing spec for clip_animation {item_id}")
            continue
        curve = str(spec.get("curve", "ease_out_cubic")).strip().lower()
        if curve not in VALID_CLIP_ANIM_CURVES:
            errs.append(f"[GATE-5] Invalid curve '{curve}' for clip_animation {item_id}")
        wipe_mode = int(spec.get("wipeMode", 0))
        if not (0 <= wipe_mode <= 7):
            errs.append(f"[GATE-5] Invalid wipeMode {wipe_mode} for clip_animation {item_id}")
        edge_mode = int(spec.get("edgeMode", 0))
        if not (0 <= edge_mode <= 2):
            errs.append(f"[GATE-5] Invalid edgeMode {edge_mode} for clip_animation {item_id}")
        for af in ("alphaFrom", "alphaTo"):
            av = float(spec.get(af, 1.0))
            if not (0.0 <= av <= 1.0):
                errs.append(f"[GATE-5] Invalid {af}={av} for clip_animation {item_id}")
        fp = float(spec.get("flashPeak", 0.0))
        if not (0.0 <= fp <= 0.9):
            errs.append(f"[GATE-5] Invalid flashPeak={fp} for clip_animation {item_id}")
    return errs

def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_valid_font_magic(path: pathlib.Path) -> bool:
    if path.stat().st_size < 4096:
        return False
    header = path.read_bytes()[:4]
    return header in (b"\x00\x01\x00\x00", b"OTTO", b"true")


def is_valid_webp_magic(path: pathlib.Path) -> bool:
    data = path.read_bytes()[:12]
    return len(data) == 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def validate_glsl_source(source: str, item_id: str) -> list[str]:
    errs: list[str] = []
    raw = source.encode("utf-8")
    if not raw or len(raw) > MAX_VFX_SHADER_BYTES:
        errs.append(f"[GATE-4] GLSL {item_id} size out of bounds ({len(raw)} bytes)")
    if "\x00" in source:
        errs.append(f"[GATE-2] GLSL {item_id} contains null bytes")
    if len(source.splitlines()) > MAX_VFX_SHADER_LINES:
        errs.append(f"[GATE-4] GLSL {item_id} exceeds {MAX_VFX_SHADER_LINES} lines")
    stripped = re.sub(r"/\*[\s\S]*?\*/", " ", source)
    stripped = re.sub(r"//.*", " ", stripped)
    for req in REQUIRED_GLSL_TOKENS:
        if req not in stripped:
            errs.append(f"[GATE-5] GLSL {item_id} missing contract symbol '{req}'")
    for tok in FORBIDDEN_GLSL_TOKENS:
        if tok in stripped:
            errs.append(f"[GATE-2] GLSL {item_id} contains forbidden token '{tok}'")
    tex_calls = len(TEX2D_RE.findall(stripped))
    if tex_calls > 24:
        errs.append(f"[GATE-4] GLSL {item_id} exceeds 24 texture2D calls ({tex_calls})")
    for_matches = list(FOR_HEADER_RE.finditer(stripped))
    if len(for_matches) > 3:
        errs.append(f"[GATE-4] GLSL {item_id} exceeds 3 for-loops ({len(for_matches)})")
    for m in for_matches:
        cond = m.group(2)
        bm = LOOP_BOUND_RE.search(cond)
        if not bm or int(bm.group(1)) > 32:
            errs.append(f"[GATE-2] GLSL {item_id} unsafe for-loop condition '{cond}'")
    if stripped.count("{") != stripped.count("}") or stripped.count("(") != stripped.count(")"):
        errs.append(f"[GATE-5] GLSL {item_id} unbalanced braces/parens")
    return errs


def is_safe_rel_path(rel: str) -> bool:
    if not rel or rel.startswith("/") or ".." in pathlib.PurePosixPath(rel).parts:
        return False
    return True


def validate() -> int:
    errors: list[str] = []

    assets_dir = REPO_ROOT / "assets"
    if assets_dir.exists():
        for f in assets_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in FORBIDDEN_EXTENSIONS:
                errors.append(f"[GATE-2 DCL VIOLATION] Forbidden file in assets/: {f.relative_to(REPO_ROOT)}")

    if not CATALOG_PATH.exists():
        errors.append("[GATE-1] Missing root catalog.json")
        errors.extend(validate_clip_animations_section(REPO_ROOT))
    return report_and_exit(errors)

    try:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"[GATE-1] Invalid JSON in catalog.json: {exc}")
        errors.extend(validate_clip_animations_section(REPO_ROOT))
    return report_and_exit(errors)

    for req_key in ("schemaVersion", "catalogVersion", "minEngineVersion", "cdnBaseUrl", "sections"):
        if req_key not in catalog:
            errors.append(f"[GATE-1] catalog.json missing required field: {req_key}")

    if not str(catalog.get("cdnBaseUrl", "")).startswith("https://cdn.jsdelivr.net/gh/"):
        errors.append("[GATE-1] cdnBaseUrl must start with https://cdn.jsdelivr.net/gh/")

    sections: dict[str, Any] = catalog.get("sections", {})
    known_font_ids = set(BUILTIN_FONT_IDS)
    known_in_anims = set(BUILTIN_IN_OUT_ANIMS)
    known_out_anims = set(BUILTIN_IN_OUT_ANIMS)
    known_loop_anims = set(BUILTIN_LOOP_ANIMS)
    loaded_sections: dict[str, dict[str, Any]] = {}

    for sec_name, meta in sections.items():
        rel_path = meta.get("path", "")
        if not is_safe_rel_path(rel_path):
            errors.append(f"[GATE-1] Unsafe section path for {sec_name}: {rel_path}")
            continue
        sec_file = REPO_ROOT / rel_path
        if not sec_file.exists():
            errors.append(f"[GATE-6] Missing section file: {rel_path}")
            continue
        actual_hash = sha256_file(sec_file)
        actual_size = sec_file.stat().st_size
        if meta.get("sha256") != actual_hash:
            errors.append(f"[GATE-6] SHA-256 mismatch for {rel_path}")
        if int(meta.get("sizeBytes", -1)) != actual_size:
            errors.append(f"[GATE-6] sizeBytes mismatch for {rel_path}")
        try:
            sec_json = json.loads(sec_file.read_text(encoding="utf-8"))
            loaded_sections[sec_name] = sec_json
        except Exception as exc:
            errors.append(f"[GATE-1] Invalid JSON in {rel_path}: {exc}")
            continue

        if sec_name == "fonts":
            for item in sec_json.get("items", []):
                if item.get("id"):
                    known_font_ids.add(str(item["id"]).upper())
        elif sec_name == "animations":
            for item in sec_json.get("items", []):
                role = str(item.get("role", "")).upper()
                atype = str(item.get("type", "")).lower()
                if role == "IN" and atype:
                    known_in_anims.add(atype)
                elif role == "OUT" and atype:
                    known_out_anims.add(atype)
                elif role == "LOOP" and atype:
                    known_loop_anims.add(atype)

    for sec_name, sec_json in loaded_sections.items():
        seen_ids: set[str] = set()
        items = sec_json.get("items", [])
        expected_count = int(sections[sec_name].get("itemCount", -1))
        if len(items) != expected_count:
            errors.append(f"[GATE-1] itemCount mismatch in {sec_name}: meta={expected_count}, actual={len(items)}")

        for item in items:
            item_id = str(item.get("id", ""))
            if not VALID_ID_REGEX.match(item_id):
                errors.append(f"[GATE-1] Invalid ID '{item_id}' in {sec_name}")
            if item_id in seen_ids:
                errors.append(f"[GATE-1] Duplicate ID '{item_id}' in {sec_name}")
            seen_ids.add(item_id)

            if sec_name == "vfx":
                if not str(item.get("titleEn", "")).strip() or not str(item.get("titleAr", "")).strip():
                    errors.append(f"[GATE-7] Missing titleEn/titleAr for vfx {item_id}")
                if not str(item.get("category", "")).strip():
                    errors.append(f"[GATE-1] Missing category for vfx {item_id}")
                shader_rel = str(item.get("shaderPath", ""))
                if not is_safe_rel_path(shader_rel):
                    errors.append(f"[GATE-1] Unsafe shaderPath for {item_id}")
                else:
                    shader_file = REPO_ROOT / shader_rel
                    if not shader_file.exists():
                        errors.append(f"[GATE-6] Missing shader file {shader_rel} for {item_id}")
                    else:
                        s_size = shader_file.stat().st_size
                        s_hash = sha256_file(shader_file)
                        if int(item.get("shaderSizeBytes", -1)) != s_size:
                            errors.append(f"[GATE-6] shaderSizeBytes mismatch for {item_id}")
                        if item.get("shaderSha256") != s_hash:
                            errors.append(f"[GATE-6] shaderSha256 mismatch for {item_id}")
                        errors.extend(validate_glsl_source(shader_file.read_text(encoding="utf-8"), item_id))
                preview_rel = str(item.get("previewPath", ""))
                if not is_safe_rel_path(preview_rel):
                    errors.append(f"[GATE-8] Unsafe previewPath for {item_id}")
                else:
                    preview_file = REPO_ROOT / preview_rel
                    if not preview_file.exists():
                        errors.append(f"[GATE-8] Missing preview file {preview_rel} for {item_id}")
                    else:
                        pr_size = preview_file.stat().st_size
                        if pr_size > MAX_VFX_PREVIEW_BYTES:
                            errors.append(f"[GATE-4] VFX preview {preview_rel} exceeds {MAX_VFX_PREVIEW_BYTES} bytes ({pr_size})")
                        if not is_valid_webp_magic(preview_file):
                            errors.append(f"[GATE-3] VFX preview {preview_rel} is not valid WebP")
                sliders = item.get("sliders", [])
                if not isinstance(sliders, list) or not (1 <= len(sliders) <= 4):
                    errors.append(f"[GATE-5] VFX {item_id} must declare 1..4 sliders")
                else:
                    for sl in sliders:
                        pk = sl.get("paramKey")
                        mn = float(sl.get("min", 0.0))
                        mx = float(sl.get("max", 1.0))
                        dv = float(sl.get("defaultValue", 0.5))
                        if pk not in VALID_VFX_PARAM_KEYS:
                            errors.append(f"[GATE-5] VFX {item_id} invalid slider paramKey '{pk}'")
                        if not (mn < mx and mn <= dv <= mx):
                            errors.append(f"[GATE-5] VFX {item_id} invalid slider range/default for '{pk}'")
                continue
            if sec_name == "clip_animations":
                continue
            if sec_name == "animations":
                item_bytes = len(json.dumps(item, ensure_ascii=False).encode("utf-8"))
                if item_bytes > MAX_ANIMATION_ITEM_BYTES:
                    errors.append(f"[GATE-4] Animation {item_id} exceeds {MAX_ANIMATION_ITEM_BYTES} bytes ({item_bytes})")
                if str(item.get("role", "")).upper() not in VALID_ANIM_ROLES:
                    errors.append(f"[GATE-1] Invalid animation role for {item_id}")
                if not str(item.get("titleEn", "")).strip() or not str(item.get("titleAr", "")).strip():
                    errors.append(f"[GATE-7] Missing titleEn/titleAr for animation {item_id}")
                spec = item.get("spec")
                if not isinstance(spec, dict):
                    errors.append(f"[GATE-5] Missing spec object for animation {item_id}")
                elif str(spec.get("curve", "")).upper() not in VALID_ANIM_CURVES:
                    errors.append(f"[GATE-5] Invalid curve '{spec.get('curve')}' for animation {item_id}")
                continue

            payload_rel = str(item.get("payloadPath", ""))
            if not is_safe_rel_path(payload_rel):
                errors.append(f"[GATE-1] Unsafe payloadPath for {item_id}")
                continue
            payload_file = REPO_ROOT / payload_rel
            if not payload_file.exists():
                errors.append(f"[GATE-6] Missing payload file {payload_rel} for {item_id}")
                continue
            p_size = payload_file.stat().st_size
            p_hash = sha256_file(payload_file)
            if int(item.get("payloadSizeBytes", -1)) != p_size:
                errors.append(f"[GATE-6] payloadSizeBytes mismatch for {item_id}")
            if item.get("payloadSha256") != p_hash:
                errors.append(f"[GATE-6] payloadSha256 mismatch for {item_id}")

            if sec_name == "fonts":
                if not str(item.get("displayName", "")).strip():
                    errors.append(f"[GATE-7] Empty displayName for font {item_id}")
                if item.get("category") not in VALID_FONT_CATEGORIES:
                    errors.append(f"[GATE-1] Invalid font category for {item_id}")
                if p_size > MAX_FONT_BYTES:
                    errors.append(f"[GATE-4] Font {item_id} exceeds {MAX_FONT_BYTES} bytes ({p_size})")
                if not is_valid_font_magic(payload_file):
                    errors.append(f"[GATE-3] Invalid TTF/OTF magic bytes for font {item_id}")

            elif sec_name == "templates":
                if not str(item.get("titleEn", "")).strip() or not str(item.get("titleAr", "")).strip():
                    errors.append(f"[GATE-7] Missing titleEn/titleAr for template {item_id}")
                if item.get("category") not in VALID_TEMPLATE_CATEGORIES:
                    errors.append(f"[GATE-1] Invalid template category for {item_id}")
                if p_size > MAX_TEMPLATE_JSON_BYTES:
                    errors.append(f"[GATE-4] Template JSON {item_id} exceeds {MAX_TEMPLATE_JSON_BYTES} bytes")
                preview_rel = item.get("previewPath")
                if preview_rel:
                    if not is_safe_rel_path(preview_rel):
                        errors.append(f"[GATE-8] Unsafe previewPath for {item_id}")
                    else:
                        preview_file = REPO_ROOT / preview_rel
                        if not preview_file.exists():
                            errors.append(f"[GATE-8] Missing preview file {preview_rel} for {item_id}")
                        else:
                            pr_size = preview_file.stat().st_size
                            if pr_size > MAX_STATIC_PREVIEW_BYTES:
                                errors.append(f"[GATE-4] Preview {preview_rel} exceeds 15 KB ({pr_size} bytes)")
                            if not is_valid_webp_magic(preview_file):
                                errors.append(f"[GATE-3] Preview {preview_rel} is not a valid WebP")
                try:
                    tpl_payload = json.loads(payload_file.read_text(encoding="utf-8"))
                    font_ref = str(tpl_payload.get("fontFamily", "")).upper()
                    if font_ref not in known_font_ids:
                        errors.append(f"[GATE-8] Template {item_id} references unknown fontFamily '{font_ref}'")
                    bg_shape = tpl_payload.get("background", {}).get("shape", "RECTANGLE")
                    if bg_shape not in VALID_BG_SHAPES:
                        errors.append(f"[GATE-5] Template {item_id} invalid background shape '{bg_shape}'")
                    solid_hex = tpl_payload.get("fillStyle", {}).get("solidColorHex", "#FFFFFFFF")
                    if not VALID_HEX_REGEX.match(str(solid_hex)):
                        errors.append(f"[GATE-5] Template {item_id} invalid solidColorHex '{solid_hex}'")
                    anim_cfg = tpl_payload.get("animationConfig")
                    if isinstance(anim_cfg, dict):
                        in_t = anim_cfg.get("inType")
                        out_t = anim_cfg.get("outType")
                        loop_t = anim_cfg.get("loopType")
                        if in_t and str(in_t).lower() not in known_in_anims:
                            errors.append(f"[GATE-8] Template {item_id} references unknown inType '{in_t}'")
                        if out_t and str(out_t).lower() not in known_out_anims:
                            errors.append(f"[GATE-8] Template {item_id} references unknown outType '{out_t}'")
                        if loop_t and str(loop_t).lower() not in known_loop_anims:
                            errors.append(f"[GATE-8] Template {item_id} references unknown loopType '{loop_t}'")
                except Exception as exc:
                    errors.append(f"[GATE-5] Failed parsing template payload {payload_rel}: {exc}")

    errors.extend(validate_clip_animations_section(REPO_ROOT))
    return report_and_exit(errors)


def report_and_exit(errors: list[str]) -> int:
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("VALIDATION PASSED: All 8 Enterprise & Google Play Policy Gates succeeded.")
    return 0


if __name__ == "__main__":
    sys.exit(validate())
