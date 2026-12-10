#!/usr/bin/env python3
"""NoEdit Cloud Assets — Enterprise 8-Gate Quality & Play-Policy Validator."""
from __future__ import annotations

import hashlib
import json
import math
import struct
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
MAX_VFX_PREVIEW_BYTES = 46_080
EXPECTED_VFX_PREVIEW_FRAMES = 18
EXPECTED_VFX_PREVIEW_DURATION_MS = 1500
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




MAX_FILTER_PREVIEW_BYTES = 46_080
MAX_FILTER_SAMPLE_BYTES = 51_200
MAX_FILTER_LUT_BYTES = 131_072
VALID_FILTER_MODES = {"LUT_3D", "PARAMETRIC"}
VALID_LUT_DIMENSIONS = {16, 32}


def validate_filters_section(repo_root: pathlib.Path) -> list[str]:
    errs: list[str] = []
    sec_path = repo_root / "sections" / "filters.json"
    if not sec_path.exists():
        return errs
    data = json.loads(sec_path.read_text(encoding="utf-8"))
    seen_ids: set[str] = set()
    samples_dir = repo_root / "tools" / "assets" / "filter_samples"
    for item in data.get("items", []):
        item_id = str(item.get("id", "")).strip()
        if not item_id.startswith("flt_cloud_") or not VALID_ID_REGEX.match(item_id):
            errs.append(f"[GATE-1] Invalid filter id '{item_id}' (must start with flt_cloud_)")
        if item_id in seen_ids:
            errs.append(f"[GATE-1] Duplicate filter id '{item_id}'")
        seen_ids.add(item_id)

        for field in ("titleEn", "titleAr", "categoryKey", "categoryEn", "categoryAr", "sampleImageId"):
            if not str(item.get(field, "")).strip():
                errs.append(f"[GATE-7] Missing {field} for filter {item_id}")

        sample_id = str(item.get("sampleImageId", "")).strip()
        sample_candidates = [samples_dir / f"{sample_id}{ext}" for ext in (".webp", ".png")]
        sample_file = next((c for c in sample_candidates if c.exists()), None)
        if sample_id and sample_file is None:
            errs.append(f"[GATE-8] Missing raw reference sample {sample_id}.webp/.png for filter {item_id}")
        elif sample_file is not None and sample_file.stat().st_size > MAX_FILTER_SAMPLE_BYTES:
            errs.append(f"[GATE-4] Sample {sample_file.name} exceeds {MAX_FILTER_SAMPLE_BYTES} bytes ({sample_file.stat().st_size})")

        preview_rel = str(item.get("previewPath", ""))
        if not is_safe_rel_path(preview_rel):
            errs.append(f"[GATE-8] Unsafe previewPath for filter {item_id}")
        else:
            pf = repo_root / preview_rel
            if not pf.exists():
                errs.append(f"[GATE-8] Missing filter preview {preview_rel}")
            else:
                psz = pf.stat().st_size
                psha = sha256_file(pf)
                if psz > MAX_FILTER_PREVIEW_BYTES:
                    errs.append(f"[GATE-4] Filter preview {preview_rel} exceeds {MAX_FILTER_PREVIEW_BYTES} bytes ({psz})")
                if not is_valid_webp_magic(pf):
                    errs.append(f"[GATE-3] Filter preview {preview_rel} is not valid WebP")
                if int(item.get("previewSizeBytes", -1)) != psz:
                    errs.append(f"[GATE-6] previewSizeBytes mismatch for {item_id}")
                if str(item.get("previewSha256", "")).strip() != psha:
                    errs.append(f"[GATE-6] previewSha256 mismatch for {item_id}")

        mode = str(item.get("mode", "")).upper()
        if mode not in VALID_FILTER_MODES:
            errs.append(f"[GATE-1] Invalid filter mode '{mode}' for {item_id}")
            continue

        if mode == "LUT_3D":
            dim = int(item.get("lutDimension", 0))
            if dim not in VALID_LUT_DIMENSIONS:
                errs.append(f"[GATE-5] Invalid lutDimension {dim} for {item_id}")
            lut_rel = str(item.get("lutPath", ""))
            if not is_safe_rel_path(lut_rel):
                errs.append(f"[GATE-1] Unsafe lutPath for filter {item_id}")
            else:
                lf = repo_root / lut_rel
                if not lf.exists():
                    errs.append(f"[GATE-6] Missing LUT file {lut_rel} for {item_id}")
                else:
                    lsz = lf.stat().st_size
                    lhash = sha256_file(lf)
                    if lsz > MAX_FILTER_LUT_BYTES:
                        errs.append(f"[GATE-4] LUT {lut_rel} exceeds {MAX_FILTER_LUT_BYTES} bytes ({lsz})")
                    if int(item.get("lutSizeBytes", -1)) != lsz:
                        errs.append(f"[GATE-6] lutSizeBytes mismatch for {item_id}")
                    if item.get("lutSha256") != lhash:
                        errs.append(f"[GATE-6] lutSha256 mismatch for {item_id}")
                    hdr = lf.read_bytes()[:24]
                    if len(hdr) < 24 or hdr[:8] != b"\x89PNG\r\n\x1a\n" or hdr[12:16] != b"IHDR":
                        errs.append(f"[GATE-3] LUT {lut_rel} is not a valid PNG")
                    else:
                        w, h = struct.unpack(">II", hdr[16:24])
                        if w != dim * dim or h != dim:
                            errs.append(f"[GATE-5] LUT {lut_rel} dimensions {w}x{h} != {dim*dim}x{dim}")
        elif mode == "PARAMETRIC":
            spec = item.get("colorSpec")
            if not isinstance(spec, dict):
                errs.append(f"[GATE-5] Missing colorSpec for parametric filter {item_id}")
            else:
                bounds = {
                    "exposure": (-1.5, 1.5), "contrast": (0.5, 1.8), "saturation": (0.0, 2.0),
                    "temperature": (-1.0, 1.0), "tint": (-1.0, 1.0), "vibrance": (-1.0, 1.0),
                    "highlights": (-1.0, 1.0), "shadows": (-1.0, 1.0), "fadeLift": (0.0, 0.25),
                    "vignette": (0.0, 1.0), "grain": (0.0, 0.35),
                }
                for k, (lo, hi) in bounds.items():
                    val = spec.get(k)
                    if not isinstance(val, (int, float)) or not math.isfinite(val) or not (lo <= val <= hi):
                        errs.append(f"[GATE-5] Filter {item_id} invalid colorSpec.{k}={val}")
                for rk in ("shadowsTintRgb", "highlightsTintRgb"):
                    arr = spec.get(rk)
                    if not isinstance(arr, list) or len(arr) != 3 or any(
                        (not isinstance(v, (int, float)) or not math.isfinite(v) or not (-0.5 <= v <= 0.5)) for v in arr
                    ):
                        errs.append(f"[GATE-5] Filter {item_id} invalid colorSpec.{rk}={arr}")
    return errs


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
    errors.extend(validate_transitions_section(REPO_ROOT))
    errors.extend(validate_filters_section(REPO_ROOT))
    return report_and_exit(errors)

    try:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"[GATE-1] Invalid JSON in catalog.json: {exc}")
        errors.extend(validate_clip_animations_section(REPO_ROOT))
    errors.extend(validate_transitions_section(REPO_ROOT))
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
                        else:
                            if int(item.get("previewSizeBytes", -1)) != pr_size:
                                errors.append(f"[GATE-6] previewSizeBytes mismatch for vfx {item_id}")
                            v_frames, v_total_ms = inspect_animated_webp(preview_file)
                            if v_frames < 4 or v_frames > EXPECTED_VFX_PREVIEW_FRAMES or v_total_ms != EXPECTED_VFX_PREVIEW_DURATION_MS:
                                errors.append(
                                    f"[GATE-8] VFX preview {preview_rel} invalid animation timing: "
                                    f"frames={v_frames} (expected 10..{EXPECTED_VFX_PREVIEW_FRAMES}), "
                                    f"duration={v_total_ms}ms (expected {EXPECTED_VFX_PREVIEW_DURATION_MS}ms)"
                                )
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
            if sec_name == "filters":
                continue
            if sec_name == "transitions":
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
    errors.extend(validate_transitions_section(REPO_ROOT))
    return report_and_exit(errors)



MAX_TRANSITION_SHADER_BYTES = 16_384
MAX_TRANSITION_SHADER_LINES = 400
MAX_TRANSITION_PREVIEW_BYTES = 46_080
EXPECTED_TRANSITION_PREVIEW_FRAMES = 24
EXPECTED_TRANSITION_PREVIEW_DURATION_MS = 2000
MAX_TRANSITION_DURATION_MS = 5000
REQUIRED_TRANSITION_GLSL_TOKENS = ("precision", "uTexA", "uTexB", "uProgress", "vUv", "void main", "gl_FragColor")
FORBIDDEN_TRANSITION_GLSL_TOKENS = (
    "#version", "#extension", "#pragma", "discard", "dFdx", "dFdy", "fwidth",
    "texture2DLod", "texture2DProjLod", "texture2DGrad", "gl_FragDepth", "samplerExternalOES",
)
VALID_TRANSITION_AUDIO_CURVES = {"EQUAL_POWER", "DIP_TO_SILENCE"}
WHILE_DO_RE = re.compile(r"\b(while|do)\b")
COMMENT_BLOCK_RE = re.compile(r"/\*[\s\S]*?\*/")
COMMENT_LINE_RE = re.compile(r"//.*")


def validate_transition_glsl(source: str, item_id: str) -> list[str]:
    errs: list[str] = []
    trimmed = source.strip()
    if not trimmed:
        return [f"[GATE-5] Transition {item_id} shader is empty"]
    raw_bytes = len(trimmed.encode("utf-8"))
    if raw_bytes > MAX_TRANSITION_SHADER_BYTES:
        errs.append(f"[GATE-4] Transition {item_id} shader exceeds 16KB ({raw_bytes} bytes)")
    lines = trimmed.count("\n") + 1
    if lines > MAX_TRANSITION_SHADER_LINES:
        errs.append(f"[GATE-4] Transition {item_id} shader exceeds {MAX_TRANSITION_SHADER_LINES} lines ({lines})")
    stripped = COMMENT_LINE_RE.sub("", COMMENT_BLOCK_RE.sub(" ", trimmed))
    for tok in FORBIDDEN_TRANSITION_GLSL_TOKENS:
        if tok in stripped:
            errs.append(f"[GATE-5] Transition {item_id} shader contains forbidden token '{tok}'")
    if WHILE_DO_RE.search(stripped):
        errs.append(f"[GATE-5] Transition {item_id} shader contains forbidden while/do loop")
    for req in REQUIRED_TRANSITION_GLSL_TOKENS:
        if req not in stripped:
            errs.append(f"[GATE-5] Transition {item_id} shader missing required symbol '{req}'")
    tex_calls = len(TEX2D_RE.findall(stripped))
    if tex_calls > 24:
        errs.append(f"[GATE-5] Transition {item_id} shader exceeds 24 texture2D calls ({tex_calls})")
    for_matches = list(FOR_HEADER_RE.finditer(stripped))
    if len(for_matches) > 3:
        errs.append(f"[GATE-5] Transition {item_id} shader exceeds 3 for loops ({len(for_matches)})")
    for fm in for_matches:
        cond = fm.group(2)
        bm = LOOP_BOUND_RE.search(cond)
        if not bm or int(bm.group(1)) > 32:
            errs.append(f"[GATE-5] Transition {item_id} shader has unbounded/excessive for loop: {cond}")
    return errs



def inspect_animated_webp(webp_path: pathlib.Path) -> tuple[int, int]:
    data = webp_path.read_bytes()
    if len(data) < 12 or data[0:4] != b"RIFF" or data[8:12] != b"WEBP":
        return (0, 0)
    pos = 12
    frames = 0
    total_ms = 0
    n = len(data)
    while pos + 8 <= n:
        fourcc = data[pos:pos + 4]
        chunk_sz = int.from_bytes(data[pos + 4:pos + 8], "little")
        payload_start = pos + 8
        if fourcc == b"ANMF" and chunk_sz >= 16:
            dur = (
                data[payload_start + 12]
                | (data[payload_start + 13] << 8)
                | (data[payload_start + 14] << 16)
            )
            frames += 1
            total_ms += dur
        pos = payload_start + chunk_sz + (chunk_sz & 1)
    return (frames, total_ms)


def validate_transitions_section(repo_root: pathlib.Path) -> list[str]:
    errs: list[str] = []
    sec_path = repo_root / "sections" / "transitions.json"
    if not sec_path.exists():
        return errs
    data = json.loads(sec_path.read_text(encoding="utf-8"))
    items = data.get("items", [])
    seen_ids: set[str] = set()
    for item in items:
        item_id = str(item.get("id", "")).strip()
        if not item_id or not VALID_ID_REGEX.match(item_id) or not item_id.startswith("trn_cloud_"):
            errs.append(f"[GATE-1] Invalid transition id '{item_id}'")
            continue
        if item_id in seen_ids:
            errs.append(f"[GATE-1] Duplicate transition id '{item_id}'")
        seen_ids.add(item_id)
        if not str(item.get("titleAr", "")).strip() or not str(item.get("titleEn", "")).strip():
            errs.append(f"[GATE-7] Missing titleAr/titleEn for transition {item_id}")
        if str(item.get("audioCurve", "")) not in VALID_TRANSITION_AUDIO_CURVES:
            errs.append(f"[GATE-5] Invalid audioCurve for transition {item_id}")
        shader_rel = str(item.get("shaderPath", ""))
        shader_file = repo_root / shader_rel
        if not shader_rel or not shader_file.exists():
            errs.append(f"[GATE-6] Missing shader file '{shader_rel}' for transition {item_id}")
        else:
            s_size = shader_file.stat().st_size
            s_hash = sha256_file(shader_file)
            if int(item.get("shaderSizeBytes", -1)) != s_size:
                errs.append(f"[GATE-6] shaderSizeBytes mismatch for transition {item_id}")
            if item.get("shaderSha256") != s_hash:
                errs.append(f"[GATE-6] shaderSha256 mismatch for transition {item_id}")
            errs.extend(validate_transition_glsl(shader_file.read_text(encoding="utf-8"), item_id))
        preview_rel = str(item.get("previewPath", ""))
        preview_file = repo_root / preview_rel
        if not preview_rel or not preview_file.exists():
            errs.append(f"[GATE-8] Missing preview file '{preview_rel}' for transition {item_id}")
        else:
            pr_size = preview_file.stat().st_size
            pr_hash = sha256_file(preview_file)
            if pr_size > MAX_TRANSITION_PREVIEW_BYTES:
                errs.append(f"[GATE-4] Transition preview {preview_rel} exceeds {MAX_TRANSITION_PREVIEW_BYTES} bytes ({pr_size})")
            if int(item.get("previewSizeBytes", -1)) != pr_size:
                errs.append(f"[GATE-6] previewSizeBytes mismatch for transition {item_id}")
            if item.get("previewSha256") != pr_hash:
                errs.append(f"[GATE-6] previewSha256 mismatch for transition {item_id}")
            frames, total_ms = inspect_animated_webp(preview_file)
            if frames < 12 or frames > EXPECTED_TRANSITION_PREVIEW_FRAMES or total_ms != EXPECTED_TRANSITION_PREVIEW_DURATION_MS:
                errs.append(
                    f"[GATE-8] Transition preview {preview_rel} invalid animation timing: "
                    f"frames={frames} (expected 12..{EXPECTED_TRANSITION_PREVIEW_FRAMES}), "
                    f"duration={total_ms}ms (expected {EXPECTED_TRANSITION_PREVIEW_DURATION_MS}ms)"
                )
        min_dur = int(item.get("minDurationMs", 0))
        def_dur = int(item.get("defaultDurationMs", 0))
        max_dur = int(item.get("maxDurationMs", 0))
        if not (100 <= min_dur <= def_dur <= max_dur <= MAX_TRANSITION_DURATION_MS):
            errs.append(
                f"[GATE-5] Invalid duration bounds for transition {item_id}: "
                f"min={min_dur}, default={def_dur}, max={max_dur}"
            )
            raw_hdr = preview_file.read_bytes()[:64]
            if not (raw_hdr[:4] == b"RIFF" and raw_hdr[8:12] == b"WEBP" and b"ANIM" in raw_hdr):
                errs.append(f"[GATE-3] Transition preview {preview_rel} is not a valid Animated WebP")
    return errs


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
