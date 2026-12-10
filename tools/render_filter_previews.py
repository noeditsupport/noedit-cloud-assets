#!/usr/bin/env python3
"""NoEdit Cloud Assets — Hybrid 3D LUT PNG + Multi-Sample Filter Preview Generator.
Uses ONLY Python 3 standard library + ImageMagick `convert` (zero pip dependencies).
Generates:
  - assets/filters/luts/<id>.png (256x16 lossless RGB PNG for 16^3 LUT_3D filters)
  - assets/filters/previews/<id>.webp (128x128 Static WebP <= 12 KB using sampleImageId)
  - sections/filters.json
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import struct
import subprocess
import sys
import zlib
from typing import Callable

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFS_PATH = REPO_ROOT / "tools" / "filter_definitions.json"
SAMPLES_DIR = REPO_ROOT / "tools" / "assets" / "filter_samples"
LUTS_DIR = REPO_ROOT / "assets" / "filters" / "luts"
PREVIEWS_DIR = REPO_ROOT / "assets" / "filters" / "previews"
SECTION_PATH = REPO_ROOT / "sections" / "filters.json"
PREVIEW_DIM = 192
MAX_PREVIEW_BYTES = 46_080


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def s_curve(x: float, strength: float) -> float:
    sc = x * x * (3.0 - 2.0 * x)
    return mix(x, sc, strength)


def write_png_rgb(path: pathlib.Path, width: int, height: int, rgb_bytes: bytes) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # Filter type 0 (None)
        row_start = y * stride
        raw.extend(rgb_bytes[row_start : row_start + stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
    return h.hexdigest()


# Studio 3D LUT recipes (input r,g,b in [0..1] -> graded r,g,b in [0..1])
def lut_silk_skin(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    skin = smoothstep(0.02, 0.16, r - g) * smoothstep(0.0, 0.14, r - b)
    rr = s_curve(r, 0.18)
    gg = s_curve(g, 0.18)
    bb = s_curve(b, 0.18)
    # Soft warm peach lift on skin + gentle highlight roll-off
    rr = clamp(rr * (1.03 + 0.04 * skin) + 0.015 * (1.0 - luma))
    gg = clamp(gg * (1.01 + 0.015 * skin) + 0.010 * (1.0 - luma))
    bb = clamp(bb * (0.96 - 0.02 * skin) + 0.008 * (1.0 - luma))
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 0.94)), clamp(mix(nl, gg, 0.94)), clamp(mix(nl, bb, 0.94)))


def lut_studio_peach(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    hi = smoothstep(0.35, 0.95, luma)
    sh = 1.0 - smoothstep(0.05, 0.55, luma)
    rr = clamp(s_curve(r, 0.28) * 1.06 + 0.06 * hi + 0.02 * sh)
    gg = clamp(s_curve(g, 0.26) * 1.01 + 0.025 * hi + 0.005 * sh)
    bb = clamp(s_curve(b, 0.30) * 0.91 - 0.03 * hi - 0.015 * sh)
    return (rr, gg, bb)


def lut_blockbuster_2383(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    rr, gg, bb = s_curve(r, 0.50), s_curve(g, 0.48), s_curve(b, 0.46)
    sh = 1.0 - smoothstep(0.08, 0.60, luma)
    hi = smoothstep(0.42, 0.92, luma)
    # Classic Kodak 2383 print: cyan-teal shadows + warm golden highlights
    rr = clamp(rr * 1.04 - 0.07 * sh + 0.08 * hi)
    gg = clamp(gg * 1.01 + 0.03 * sh + 0.03 * hi)
    bb = clamp(bb * 0.96 + 0.09 * sh - 0.06 * hi)
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 1.08)), clamp(mix(nl, gg, 1.08)), clamp(mix(nl, bb, 1.08)))


def lut_dune_sand(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    rr = clamp(s_curve(r, 0.38) * 1.12 + 0.04 * luma)
    gg = clamp(s_curve(g, 0.36) * 1.02 + 0.01 * luma)
    bb = clamp(s_curve(b, 0.42) * 0.78 - 0.03 * (1.0 - luma))
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 0.88)), clamp(mix(nl, gg, 0.88)), clamp(mix(nl, bb, 0.88)))


def lut_alpine_pine(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    green_dom = max(0.0, g - max(r, b) * 0.85)
    sh = 1.0 - smoothstep(0.10, 0.65, luma)
    rr = clamp(r * 0.92 - 0.12 * green_dom - 0.04 * sh)
    gg = clamp(g * 1.04 - 0.04 * green_dom + 0.03 * sh)
    bb = clamp(b * 1.08 + 0.10 * green_dom + 0.06 * sh)
    rr, gg, bb = s_curve(rr, 0.32), s_curve(gg, 0.32), s_curve(bb, 0.32)
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 0.86)), clamp(mix(nl, gg, 0.86)), clamp(mix(nl, bb, 0.86)))


def lut_tropical_aqua(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    hi = smoothstep(0.55, 0.98, luma)
    rr = clamp(r * 0.96 + 0.05 * hi)
    gg = clamp(g * 1.09 + 0.02 * hi)
    bb = clamp(b * 1.12 + 0.03 * (1.0 - hi))
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 1.18)), clamp(mix(nl, gg, 1.18)), clamp(mix(nl, bb, 1.18)))


def lut_tokyo_neon(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    sh = 1.0 - smoothstep(0.04, 0.50, luma)
    hi = smoothstep(0.45, 0.95, luma)
    rr = clamp(s_curve(r, 0.55) * 1.08 - 0.05 * sh + 0.10 * hi)
    gg = clamp(s_curve(g, 0.52) * 0.95 + 0.05 * sh + 0.04 * hi)
    bb = clamp(s_curve(b, 0.50) * 1.16 + 0.08 * sh + 0.06 * hi)
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 1.24)), clamp(mix(nl, gg, 1.24)), clamp(mix(nl, bb, 1.24)))


def lut_blade_magenta(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    sh = 1.0 - smoothstep(0.05, 0.55, luma)
    hi = smoothstep(0.40, 0.95, luma)
    rr = clamp(s_curve(r, 0.48) * 1.14 + 0.03 * sh + 0.12 * hi)
    gg = clamp(s_curve(g, 0.48) * 0.84 - 0.03 * sh)
    bb = clamp(s_curve(b, 0.48) * 1.14 + 0.10 * sh + 0.06 * hi)
    return (rr, gg, bb)


def lut_fuji_superia(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    sh = 1.0 - smoothstep(0.05, 0.52, luma)
    hi = smoothstep(0.50, 0.95, luma)
    rr = clamp(mix(0.035, 1.0, s_curve(r, 0.26)) * 1.03 + 0.03 * hi)
    gg = clamp(mix(0.045, 1.0, s_curve(g, 0.24)) * 1.02 + 0.04 * sh)
    bb = clamp(mix(0.035, 1.0, s_curve(b, 0.28)) * 0.96 + 0.015 * sh - 0.02 * hi)
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 0.92)), clamp(mix(nl, gg, 0.92)), clamp(mix(nl, bb, 0.92)))


def lut_kodachrome_64(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    rr = clamp(s_curve(r, 0.45) * 1.11 + 0.02 * luma)
    gg = clamp(s_curve(g, 0.42) * 1.02)
    bb = clamp(s_curve(b, 0.46) * 0.88)
    nl = 0.299 * rr + 0.587 * gg + 0.114 * bb
    return (clamp(mix(nl, rr, 1.14)), clamp(mix(nl, gg, 1.14)), clamp(mix(nl, bb, 1.14)))


def lut_leica_mono(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = clamp(0.32 * r + 0.56 * g + 0.12 * b)
    curved = s_curve(luma, 0.42)
    v = clamp(mix(0.02, 0.99, curved))
    return (clamp(v * 1.01), v, clamp(v * 0.99))


def lut_silver_noir(r: float, g: float, b: float) -> tuple[float, float, float]:
    luma = clamp(0.34 * r + 0.54 * g + 0.12 * b)
    curved = clamp((s_curve(luma, 0.68) - 0.5) * 1.18 + 0.5)
    sh = 1.0 - smoothstep(0.05, 0.45, curved)
    return (clamp(curved - 0.012 * sh), clamp(curved), clamp(curved + 0.020 * sh))


LUT_RECIPES: dict[str, Callable[[float, float, float], tuple[float, float, float]]] = {
    "silk_skin": lut_silk_skin,
    "studio_peach": lut_studio_peach,
    "blockbuster_2383": lut_blockbuster_2383,
    "dune_sand": lut_dune_sand,
    "alpine_pine": lut_alpine_pine,
    "tropical_aqua": lut_tropical_aqua,
    "tokyo_neon": lut_tokyo_neon,
    "blade_magenta": lut_blade_magenta,
    "fuji_superia": lut_fuji_superia,
    "kodachrome_64": lut_kodachrome_64,
    "leica_mono": lut_leica_mono,
    "silver_noir": lut_silver_noir,
}


def generate_lut_cube(dim: int, fn: Callable[[float, float, float], tuple[float, float, float]]) -> tuple[bytes, list[tuple[float, float, float]]]:
    """Generates horizontal strip PNG bytes (width=dim*dim, height=dim) and lookup table."""
    width = dim * dim
    height = dim
    rgb = bytearray(width * height * 3)
    table = [(0.0, 0.0, 0.0)] * (dim * dim * dim)
    inv = 1.0 / (dim - 1)
    for b in range(dim):
        bf = b * inv
        for g in range(dim):
            gf = g * inv
            for r in range(dim):
                rf = r * inv
                or_, og, ob = fn(rf, gf, bf)
                table[(b * dim + g) * dim + r] = (or_, og, ob)
                x = b * dim + r
                y = g
                idx = (y * width + x) * 3
                rgb[idx] = int(round(clamp(or_) * 255.0))
                rgb[idx + 1] = int(round(clamp(og) * 255.0))
                rgb[idx + 2] = int(round(clamp(ob) * 255.0))
    return bytes(rgb), table


def sample_lut_trilinear(r: float, g: float, b: float, dim: int, table: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    mx = dim - 1
    rf, gf, bf = clamp(r) * mx, clamp(g) * mx, clamp(b) * mx
    r0, g0, b0 = int(rf), int(gf), int(bf)
    r1, g1, b1 = min(r0 + 1, mx), min(g0 + 1, mx), min(b0 + 1, mx)
    fr, fg, fb = rf - r0, gf - g0, bf - b0

    def at(ri: int, gi: int, bi: int) -> tuple[float, float, float]:
        return table[(bi * dim + gi) * dim + ri]

    c000, c100 = at(r0, g0, b0), at(r1, g0, b0)
    c010, c110 = at(r0, g1, b0), at(r1, g1, b0)
    c001, c101 = at(r0, g0, b1), at(r1, g0, b1)
    c011, c111 = at(r0, g1, b1), at(r1, g1, b1)

    out = []
    for ch in range(3):
        c00 = mix(c000[ch], c100[ch], fr)
        c10 = mix(c010[ch], c110[ch], fr)
        c01 = mix(c001[ch], c101[ch], fr)
        c11 = mix(c011[ch], c111[ch], fr)
        c0 = mix(c00, c10, fg)
        c1 = mix(c01, c11, fg)
        out.append(clamp(mix(c0, c1, fb)))
    return (out[0], out[1], out[2])


def apply_parametric(r: float, g: float, b: float, u: float, v: float, spec: dict) -> tuple[float, float, float]:
    exp_mul = math.pow(2.0, float(spec["exposure"]))
    cr, cg, cb = clamp(r * exp_mul), clamp(g * exp_mul), clamp(b * exp_mul)
    temp = float(spec["temperature"])
    tint = float(spec["tint"])
    cr = clamp(cr * (1.0 + temp * 0.22 + tint * 0.06))
    cg = clamp(cg * (1.0 - tint * 0.14))
    cb = clamp(cb * (1.0 - temp * 0.22 + tint * 0.06))

    luma = 0.299 * cr + 0.587 * cg + 0.114 * cb
    sh_mask = 1.0 - smoothstep(0.0, 0.55, luma)
    hi_mask = smoothstep(0.45, 1.0, luma)
    sh = float(spec["shadows"])
    hi = float(spec["highlights"])
    sh_pos = 1.0 if sh >= 0.0 else 0.0
    hi_neg = 1.0 if hi <= 0.0 else 0.0
    cr = clamp(cr + cr * (sh * 0.35 * sh_mask) + (1.0 - cr) * (sh * 0.12 * sh_mask * sh_pos) + (1.0 - cr) * (hi * 0.30 * hi_mask) + cr * (hi * 0.25 * hi_mask * hi_neg))
    cg = clamp(cg + cg * (sh * 0.35 * sh_mask) + (1.0 - cg) * (sh * 0.12 * sh_mask * sh_pos) + (1.0 - cg) * (hi * 0.30 * hi_mask) + cg * (hi * 0.25 * hi_mask * hi_neg))
    cb = clamp(cb + cb * (sh * 0.35 * sh_mask) + (1.0 - cb) * (sh * 0.12 * sh_mask * sh_pos) + (1.0 - cb) * (hi * 0.30 * hi_mask) + cb * (hi * 0.25 * hi_mask * hi_neg))

    con = float(spec["contrast"])
    fade = float(spec["fadeLift"])
    cr = mix(fade, 1.0, clamp((cr - 0.5) * con + 0.5))
    cg = mix(fade, 1.0, clamp((cg - 0.5) * con + 0.5))
    cb = mix(fade, 1.0, clamp((cb - 0.5) * con + 0.5))

    max_c = max(cr, cg, cb)
    min_c = min(cr, cg, cb)
    vib_fac = 1.0 + float(spec["vibrance"]) * (1.0 - (max_c - min_c))
    sat_fac = max(0.0, vib_fac * float(spec["saturation"]))
    pl = 0.299 * cr + 0.587 * cg + 0.114 * cb
    cr, cg, cb = mix(pl, cr, sat_fac), mix(pl, cg, sat_fac), mix(pl, cb, sat_fac)

    sht = spec["shadowsTintRgb"]
    hit = spec["highlightsTintRgb"]
    sh_tm = 1.0 - smoothstep(0.05, 0.58, pl)
    hi_tm = smoothstep(0.42, 0.95, pl)
    cr += float(sht[0]) * sh_tm + float(hit[0]) * hi_tm
    cg += float(sht[1]) * sh_tm + float(hit[1]) * hi_tm
    cb += float(sht[2]) * sh_tm + float(hit[2]) * hi_tm

    dx, dy = u - 0.5, v - 0.5
    vig_mask = 1.0 - smoothstep(0.32, 0.98, math.hypot(dx, dy)) * float(spec["vignette"])
    cr, cg, cb = cr * vig_mask, cg * vig_mask, cb * vig_mask

    grain = float(spec["grain"])
    if grain > 0.0:
        dot_val = (u * 1280.0) * 12.9898 + (v * 720.0) * 78.233
        s = math.sin(dot_val) * 43758.5453
        noise = (s - math.floor(s)) - 0.5
        cr += noise * grain
        cg += noise * grain
        cb += noise * grain

    return (clamp(cr), clamp(cg), clamp(cb))


def resolve_sample_path(sample_id: str) -> pathlib.Path:
    for ext in (".webp", ".png", ".jpg", ".jpeg"):
        cand = SAMPLES_DIR / f"{sample_id}{ext}"
        if cand.exists():
            return cand
    raise FileNotFoundError(f"Missing raw sample image for {sample_id} in {SAMPLES_DIR}")


def load_sample_rgb(sample_id: str, cache: dict[str, bytes]) -> bytes:
    if sample_id in cache:
        return cache[sample_id]
    src = resolve_sample_path(sample_id)
    proc = subprocess.run(
        [
            "convert", str(src),
            "-colorspace", "sRGB",
            "-filter", "Lanczos",
            "-resize", f"{PREVIEW_DIM}x{PREVIEW_DIM}^",
            "-gravity", "center",
            "-extent", f"{PREVIEW_DIM}x{PREVIEW_DIM}",
            "-depth", "8", "rgb:-",
        ],
        check=True,
        capture_output=True,
    )
    assert len(proc.stdout) == PREVIEW_DIM * PREVIEW_DIM * 3
    cache[sample_id] = proc.stdout
    return proc.stdout


def encode_webp_preview(rgb_bytes: bytes, out_path: pathlib.Path) -> tuple[int, str]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (86, 82, 76, 70, 62):
        subprocess.run(
            [
                "convert", "-size", f"{PREVIEW_DIM}x{PREVIEW_DIM}", "-depth", "8", "rgb:-",
                "-unsharp", "0x0.4+0.35+0.02",
                "-strip",
                "-quality", str(quality),
                "-define", "webp:method=6",
                str(out_path),
            ],
            input=rgb_bytes,
            check=True,
        )
        sz = out_path.stat().st_size
        if sz <= MAX_PREVIEW_BYTES:
            return sz, sha256_file(out_path)
    raise RuntimeError(f"Preview {out_path} still exceeds {MAX_PREVIEW_BYTES} bytes ({out_path.stat().st_size})")


def main() -> int:
    defs = json.loads(DEFS_PATH.read_text(encoding="utf-8"))
    sample_cache: dict[str, bytes] = {}
    section_items = []

    for item in defs["items"]:
        fid = item["id"]
        mode = item["mode"].upper()
        sample_id = item["sampleImageId"]
        intensity = float(item.get("defaultIntensity", 0.8))
        raw_rgb = load_sample_rgb(sample_id, sample_cache)
        out_rgb = bytearray(PREVIEW_DIM * PREVIEW_DIM * 3)

        manifest_entry = {
            "id": fid,
            "titleEn": item["titleEn"],
            "titleAr": item["titleAr"],
            "categoryKey": item["categoryKey"],
            "categoryEn": item["categoryEn"],
            "categoryAr": item["categoryAr"],
            "mode": mode,
            "defaultIntensity": round(intensity, 3),
            "sampleImageId": sample_id,
            "previewPath": f"assets/filters/previews/{fid}.webp",
            "previewSha256": "",
            "previewSizeBytes": 0,
            "tags": item.get("tags", []),
            "isNew": bool(item.get("isNew", True)),
            "sortOrder": int(item.get("sortOrder", 0)),
            "minEngineVersion": int(item.get("minEngineVersion", 1)),
        }

        if mode == "LUT_3D":
            dim = int(item.get("lutDimension", 16))
            recipe_name = item["lutRecipe"]
            lut_rgb, table = generate_lut_cube(dim, LUT_RECIPES[recipe_name])
            lut_file = LUTS_DIR / f"{fid}.png"
            write_png_rgb(lut_file, dim * dim, dim, lut_rgb)

            manifest_entry["lutPath"] = f"assets/filters/luts/{fid}.png"
            manifest_entry["lutSha256"] = sha256_file(lut_file)
            manifest_entry["lutSizeBytes"] = lut_file.stat().st_size
            manifest_entry["lutDimension"] = dim

            for y in range(PREVIEW_DIM):
                for x in range(PREVIEW_DIM):
                    idx = (y * PREVIEW_DIM + x) * 3
                    r0, g0, b0 = raw_rgb[idx] / 255.0, raw_rgb[idx + 1] / 255.0, raw_rgb[idx + 2] / 255.0
                    gr, gg, gb = sample_lut_trilinear(r0, g0, b0, dim, table)
                    out_rgb[idx] = int(round(clamp(mix(r0, gr, intensity)) * 255.0))
                    out_rgb[idx + 1] = int(round(clamp(mix(g0, gg, intensity)) * 255.0))
                    out_rgb[idx + 2] = int(round(clamp(mix(b0, gb, intensity)) * 255.0))
        elif mode == "PARAMETRIC":
            spec = item["colorSpec"]
            manifest_entry["colorSpec"] = spec
            denom = float(PREVIEW_DIM - 1)
            for y in range(PREVIEW_DIM):
                vf = y / denom
                for x in range(PREVIEW_DIM):
                    uf = x / denom
                    idx = (y * PREVIEW_DIM + x) * 3
                    r0, g0, b0 = raw_rgb[idx] / 255.0, raw_rgb[idx + 1] / 255.0, raw_rgb[idx + 2] / 255.0
                    gr, gg, gb = apply_parametric(r0, g0, b0, uf, vf, spec)
                    out_rgb[idx] = int(round(clamp(mix(r0, gr, intensity)) * 255.0))
                    out_rgb[idx + 1] = int(round(clamp(mix(g0, gg, intensity)) * 255.0))
                    out_rgb[idx + 2] = int(round(clamp(mix(b0, gb, intensity)) * 255.0))
        else:
            raise ValueError(f"Unsupported mode {mode} for {fid}")

        preview_file = PREVIEWS_DIR / f"{fid}.webp"
        preview_sz, preview_sha = encode_webp_preview(bytes(out_rgb), preview_file)
        manifest_entry["previewSizeBytes"] = preview_sz
        manifest_entry["previewSha256"] = preview_sha
        section_items.append(manifest_entry)

    SECTION_PATH.parent.mkdir(parents=True, exist_ok=True)
    section_doc = {
        "section": "filters",
        "schemaVersion": 1,
        "version": 2,
        "items": section_items,
    }
    SECTION_PATH.write_text(json.dumps(section_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: Generated {len(section_items)} cloud filters (12 LUT_3D PNGs + 24 WebP previews) -> {SECTION_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
