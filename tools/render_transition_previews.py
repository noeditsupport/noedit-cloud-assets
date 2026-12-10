#!/usr/bin/env python3
"""
NoEdit Cloud Assets — Deterministic Cloud Transitions Preview Renderer & Manifest Generator.
Uses Python 3 stdlib + ImageMagick `convert` + `ffmpeg` (libwebp_anim).
Generates:
  - tools/assets/transition_samples/clip_a.png (128x128 neon night city)
  - tools/assets/transition_samples/clip_b.png (128x128 bright golden daylight landscape)
  - assets/transitions/previews/<id>.webp (18 frames, 128x128, 12fps, <= 25KB)
  - sections/transitions.json (15 transitions across 5 categories)
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import pathlib
import shutil
import subprocess
import tempfile
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "tools" / "assets" / "transition_samples"
SHADERS_DIR = REPO_ROOT / "assets" / "transitions" / "shaders"
PREVIEWS_DIR = REPO_ROOT / "assets" / "transitions" / "previews"
SECTION_PATH = REPO_ROOT / "sections" / "transitions.json"

SIZE = 128
MAX_WEBP_BYTES = 46_080  # 45 KB

TRANSITIONS: list[dict[str, Any]] = [
    # 1. Camera (3)
    {
        "id": "trn_cloud_whip_zoom_in",
        "titleAr": "تقريب خاطف",
        "titleEn": "Whip Zoom In",
        "categoryKey": "camera",
        "categoryAr": "كاميرا",
        "categoryEn": "Camera",
        "defaultDurationMs": 450,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_barrel_roll",
        "titleAr": "دوران عدسة",
        "titleEn": "Barrel Roll",
        "categoryKey": "camera",
        "categoryAr": "كاميرا",
        "categoryEn": "Camera",
        "defaultDurationMs": 550,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_camera_shake_cut",
        "titleAr": "اهتزاز سينمائي",
        "titleEn": "Camera Shake Cut",
        "categoryKey": "camera",
        "categoryAr": "كاميرا",
        "categoryEn": "Camera",
        "defaultDurationMs": 400,
        "audioCurve": "EQUAL_POWER",
    },
    # 2. Light & Flash (3)
    {
        "id": "trn_cloud_anamorphic_flare",
        "titleAr": "توهج أنامورفيك",
        "titleEn": "Anamorphic Flare",
        "categoryKey": "light_flash",
        "categoryAr": "ضوء ووميض",
        "categoryEn": "Light & Flash",
        "defaultDurationMs": 550,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_film_burn_warm",
        "titleAr": "احتراق فيلم",
        "titleEn": "Film Burn Warm",
        "categoryKey": "light_flash",
        "categoryAr": "ضوء ووميض",
        "categoryEn": "Light & Flash",
        "defaultDurationMs": 650,
        "audioCurve": "DIP_TO_SILENCE",
    },
    {
        "id": "trn_cloud_strobe_flash",
        "titleAr": "وميض ستروب",
        "titleEn": "Strobe Flash",
        "categoryKey": "light_flash",
        "categoryAr": "ضوء ووميض",
        "categoryEn": "Light & Flash",
        "defaultDurationMs": 450,
        "audioCurve": "EQUAL_POWER",
    },
    # 3. Glitch (3)
    {
        "id": "trn_cloud_cyber_slice",
        "titleAr": "تقطيع سايبر",
        "titleEn": "Cyber Slice",
        "categoryKey": "glitch",
        "categoryAr": "غليتش",
        "categoryEn": "Glitch",
        "defaultDurationMs": 450,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_vhs_tracking",
        "titleAr": "تتبع VHS",
        "titleEn": "VHS Tracking",
        "categoryKey": "glitch",
        "categoryAr": "غليتش",
        "categoryEn": "Glitch",
        "defaultDurationMs": 550,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_pixel_shatter",
        "titleAr": "تفتت بكسلي",
        "titleEn": "Pixel Shatter",
        "categoryKey": "glitch",
        "categoryAr": "غليتش",
        "categoryEn": "Glitch",
        "defaultDurationMs": 500,
        "audioCurve": "EQUAL_POWER",
    },
    # 4. Wipe & Shape (3)
    {
        "id": "trn_cloud_diagonal_slash",
        "titleAr": "قطع قطري",
        "titleEn": "Diagonal Slash",
        "categoryKey": "wipe_shape",
        "categoryAr": "مسح وأشكال",
        "categoryEn": "Wipe & Shape",
        "defaultDurationMs": 500,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_diamond_iris",
        "titleAr": "معيّن متوسع",
        "titleEn": "Diamond Iris",
        "categoryKey": "wipe_shape",
        "categoryAr": "مسح وأشكال",
        "categoryEn": "Wipe & Shape",
        "defaultDurationMs": 550,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_curtain_split",
        "titleAr": "انشقاق الستارة",
        "titleEn": "Curtain Split",
        "categoryKey": "wipe_shape",
        "categoryAr": "مسح وأشكال",
        "categoryEn": "Wipe & Shape",
        "defaultDurationMs": 550,
        "audioCurve": "EQUAL_POWER",
    },
    # 5. Blur & Motion (3)
    {
        "id": "trn_cloud_directional_blur_h",
        "titleAr": "تمويه أفقي",
        "titleEn": "Directional Blur",
        "categoryKey": "blur_motion",
        "categoryAr": "ضبابية وحركة",
        "categoryEn": "Blur & Motion",
        "defaultDurationMs": 450,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_swirl_vortex",
        "titleAr": "دوامة زمنية",
        "titleEn": "Swirl Vortex",
        "categoryKey": "blur_motion",
        "categoryAr": "ضبابية وحركة",
        "categoryEn": "Blur & Motion",
        "defaultDurationMs": 600,
        "audioCurve": "EQUAL_POWER",
    },
    {
        "id": "trn_cloud_dreamy_bokeh",
        "titleAr": "ذوبان حالم",
        "titleEn": "Dreamy Bokeh",
        "categoryKey": "blur_motion",
        "categoryAr": "ضبابية وحركة",
        "categoryEn": "Blur & Motion",
        "defaultDurationMs": 700,
        "audioCurve": "EQUAL_POWER",
    },
]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 0.0 if x < e0 else 1.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def mix3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def hash11(x: float) -> float:
    v = math.sin(x * 127.1 + 311.7) * 43758.5453
    return v - math.floor(v)


def hash21(x: float, y: float) -> float:
    v = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return v - math.floor(v)


def vnoise(x: float, y: float) -> float:
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = hash21(ix, iy)
    b = hash21(ix + 1, iy)
    c = hash21(ix, iy + 1)
    d = hash21(ix + 1, iy + 1)
    return mix(mix(a, b, fx), mix(c, d, fx), fy)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_ppm(path: pathlib.Path, pixels: list[tuple[float, float, float]]) -> None:
    buf = bytearray()
    for r, g, b in pixels:
        buf.append(int(clamp(r) * 255.0 + 0.5))
        buf.append(int(clamp(g) * 255.0 + 0.5))
        buf.append(int(clamp(b) * 255.0 + 0.5))
    header = f"P6\n{SIZE} {SIZE}\n255\n".encode("ascii")
    path.write_bytes(header + bytes(buf))


def generate_sample_clip_a() -> list[tuple[float, float, float]]:
    """Neon night urban scene: deep indigo/purple sky, cyan/magenta towers, warm amber street reflections."""
    out: list[tuple[float, float, float]] = []
    buildings = [
        (0.05, 0.22, 0.32),
        (0.24, 0.42, 0.20),
        (0.45, 0.62, 0.26),
        (0.65, 0.80, 0.16),
        (0.82, 0.96, 0.30),
    ]
    for y in range(SIZE):
        v = y / (SIZE - 1)
        for x in range(SIZE):
            u = x / (SIZE - 1)
            # Night sky gradient
            r = mix(0.06, 0.22, v)
            g = mix(0.04, 0.08, v)
            b = mix(0.18, 0.42, v)

            # Neon moon / billboard glow top-left
            dist_moon = math.hypot(u - 0.26, v - 0.22)
            glow = math.exp(-dist_moon * 5.2)
            r += 0.95 * glow
            g += 0.22 * glow
            b += 0.68 * glow

            # Horizon warm orange glow
            hz = math.exp(-abs(v - 0.72) * 9.0)
            r += 0.65 * hz
            g += 0.28 * hz
            b += 0.12 * hz

            # Skyline silhouette + lit windows
            for bx0, bx1, top_y in buildings:
                if bx0 <= u <= bx1 and top_y <= v <= 0.76:
                    r, g, b = 0.06, 0.05, 0.13
                    # Edge rim
                    if abs(u - bx0) < 0.014 or abs(u - bx1) < 0.014:
                        r, g, b = 0.12, 0.82, 0.98
                    else:
                        wx = int((u - bx0) * 48)
                        wy = int((v - top_y) * 48)
                        if wx % 2 == 1 and wy % 2 == 1 and hash21(wx + bx0 * 10, wy) > 0.35:
                            if hash21(wx, wy + 7) > 0.5:
                                r, g, b = 1.0, 0.78, 0.25
                            else:
                                r, g, b = 0.18, 0.92, 1.0
                    break

            # Wet road reflection below 0.76
            if v > 0.76:
                t = (v - 0.76) / 0.24
                r = mix(0.16, 0.06, t) + 0.55 * math.exp(-abs(u - 0.28) * 9.0)
                g = mix(0.08, 0.06, t) + 0.42 * math.exp(-abs(u - 0.72) * 8.0)
                b = mix(0.28, 0.14, t) + 0.62 * math.exp(-abs(u - 0.72) * 8.0)

            out.append((clamp(r), clamp(g), clamp(b)))
    return out


def generate_sample_clip_b() -> list[tuple[float, float, float]]:
    """Bright daylight coastal golden landscape: turquoise sky, golden sun, emerald hills & warm beach."""
    out: list[tuple[float, float, float]] = []
    for y in range(SIZE):
        v = y / (SIZE - 1)
        for x in range(SIZE):
            u = x / (SIZE - 1)
            # Bright turquoise-azure sky
            r = mix(0.18, 0.95, pow(v, 0.85))
            g = mix(0.76, 0.92, pow(v, 0.7))
            b = mix(0.96, 0.78, pow(v, 0.9))

            # Golden sun top-right
            d_sun = math.hypot(u - 0.74, v - 0.26)
            sun_core = smoothstep(0.14, 0.08, d_sun)
            sun_halo = math.exp(-d_sun * 4.0) * 0.65
            r += sun_core * 0.9 + sun_halo * 0.85
            g += sun_core * 0.85 + sun_halo * 0.65
            b += sun_core * 0.45 + sun_halo * 0.20

            # Rolling sunlit mountain ridge
            ridge1 = 0.56 + 0.08 * math.sin(u * 5.2 + 0.4) + 0.03 * math.cos(u * 13.0)
            ridge2 = 0.68 + 0.06 * math.sin(u * 4.4 + 2.2)
            if v >= ridge1:
                r, g, b = 0.14, 0.54, 0.46
                r += 0.18 * (1.0 - clamp((v - ridge1) * 6.0))
                g += 0.20 * (1.0 - clamp((v - ridge1) * 6.0))
            if v >= ridge2:
                # Golden sunlit meadow / warm water
                t = clamp((v - ridge2) / 0.32)
                r = mix(0.96, 0.86, t)
                g = mix(0.74, 0.48, t)
                b = mix(0.28, 0.18, t)
                # Specular water shimmer
                shimmer = 0.25 * math.exp(-abs(u - 0.74) * 5.0) * (0.5 + 0.5 * math.sin(v * 60.0))
                r += shimmer
                g += shimmer * 0.9
                b += shimmer * 0.5

            out.append((clamp(r), clamp(g), clamp(b)))
    return out


def sample(img: list[tuple[float, float, float]], u: float, v: float) -> tuple[float, float, float]:
    ux = clamp(u, 0.0, 1.0) * (SIZE - 1)
    vy = clamp(v, 0.0, 1.0) * (SIZE - 1)
    x0 = int(ux)
    y0 = int(vy)
    x1 = min(SIZE - 1, x0 + 1)
    y1 = min(SIZE - 1, y0 + 1)
    fx = ux - x0
    fy = vy - y0
    c00 = img[y0 * SIZE + x0]
    c10 = img[y0 * SIZE + x1]
    c01 = img[y1 * SIZE + x0]
    c11 = img[y1 * SIZE + x1]
    top = mix3(c00, c10, fx)
    bot = mix3(c01, c11, fx)
    return mix3(top, bot, fy)


def render_pixel(
    tid: str,
    u: float,
    v: float,
    p: float,
    img_a: list[tuple[float, float, float]],
    img_b: list[tuple[float, float, float]],
) -> tuple[float, float, float]:
    peak = math.sin(p * math.pi)
    if tid == "trn_cloud_whip_zoom_in":
        zoom_a = mix(1.0, 0.35, pow(p, 1.8))
        zoom_b = mix(2.2, 1.0, 1.0 - pow(1.0 - p, 2.2))
        dx, dy = u - 0.5, v - 0.5
        blur = peak * 0.12
        ca = [0.0, 0.0, 0.0]
        cb = [0.0, 0.0, 0.0]
        for i in range(4):
            t = (i / 3.0 - 0.5) * blur
            sa = sample(img_a, 0.5 + dx * zoom_a * (1.0 - t), 0.5 + dy * zoom_a * (1.0 - t))
            sb = sample(img_b, 0.5 + dx * zoom_b * (1.0 + t), 0.5 + dy * zoom_b * (1.0 + t))
            for k in range(3):
                ca[k] += sa[k] * 0.25
                cb[k] += sb[k] * 0.25
        return mix3((ca[0], ca[1], ca[2]), (cb[0], cb[1], cb[2]), smoothstep(0.32, 0.68, p))

    if tid == "trn_cloud_barrel_roll":
        e = 4 * p * p * p if p < 0.5 else 1.0 - pow(-2 * p + 2, 3) * 0.5
        ang_a = e * math.pi
        ang_b = (e - 1.0) * math.pi
        dx, dy = u - 0.5, v - 0.5
        barrel = 1.0 + peak * 0.45 * (dx * dx + dy * dy)
        bx, by = dx * barrel, dy * barrel
        ca_c, ca_s = math.cos(ang_a), math.sin(ang_a)
        cb_c, cb_s = math.cos(ang_b), math.sin(ang_b)
        sa = sample(img_a, bx * ca_c - by * ca_s + 0.5, bx * ca_s + by * ca_c + 0.5)
        sb = sample(img_b, bx * cb_c - by * cb_s + 0.5, bx * cb_s + by * cb_c + 0.5)
        return mix3(sa, sb, smoothstep(0.35, 0.65, p))

    if tid == "trn_cloud_camera_shake_cut":
        env = peak * peak
        sx = math.sin(p * 42.0) * 0.055 * env
        sy = math.cos(p * 37.0 + 1.2) * 0.04 * env
        off = 0.02 * env
        ru, rv = u + sx, v + sy
        sa = (sample(img_a, ru + off, rv)[0], sample(img_a, ru, rv)[1], sample(img_a, ru - off, rv)[2])
        sb = (sample(img_b, ru - off, rv)[0], sample(img_b, ru, rv)[1], sample(img_b, ru + off, rv)[2])
        return mix3(sa, sb, smoothstep(0.42, 0.58, p))

    if tid == "trn_cloud_anamorphic_flare":
        base = mix3(sample(img_a, u, v), sample(img_b, u, v), smoothstep(0.28, 0.72, p))
        sy = mix(0.2, 0.8, p)
        dy = abs(v - sy)
        dx = abs(u - 0.5)
        streak = math.exp(-dy * (20.0 - 12.0 * peak)) * math.exp(-dx * 1.4)
        core = math.exp(-dy * 42.0) * math.exp(-dx * 4.0)
        fr = clamp((0.22 * streak * 1.2 + core * 1.35 + peak * peak * 0.35) * peak)
        fg = clamp((0.74 * streak * 1.2 + core * 1.35 + peak * peak * 0.35) * peak)
        fb = clamp((0.98 * streak * 1.2 + core * 1.35 + peak * peak * 0.35) * peak)
        return (1.0 - (1.0 - base[0]) * (1.0 - fr), 1.0 - (1.0 - base[1]) * (1.0 - fg), 1.0 - (1.0 - base[2]) * (1.0 - fb))

    if tid == "trn_cloud_film_burn_warm":
        n = vnoise(u * 4.0 + p * 2.2, v * 4.0 - p * 1.4) * 0.65 + vnoise(u * 9.0 - p * 1.7, v * 9.0 + p * 2.5) * 0.35
        bm = smoothstep(0.18, 0.92, peak * 1.25 + n * 0.55 - 0.28)
        base = mix3(sample(img_a, u, v), sample(img_b, u, v), smoothstep(0.25, 0.75, p + (n - 0.5) * 0.25))
        fire = mix3((1.0, 0.42, 0.10), (1.0, 0.88, 0.48), clamp(n * 1.3))
        w = bm * peak * 1.15
        return (clamp(base[0] + fire[0] * w), clamp(base[1] + fire[1] * w), clamp(base[2] + fire[2] * w))

    if tid == "trn_cloud_strobe_flash":
        pulse = pow(abs(math.sin(p * math.pi * 3.0)), 2.2)
        flash = clamp(pulse * peak * 1.25)
        base = mix3(sample(img_a, u, v), sample(img_b, u, v), smoothstep(0.46, 0.54, p))
        return mix3(base, (1.0, 0.99, 0.96), flash * 0.85)

    if tid == "trn_cloud_cyber_slice":
        band = math.floor(v * 12.0)
        rnd = hash11(band + math.floor(p * 16.0) * 13.7)
        sh = (rnd - 0.5) * 0.28 * peak
        ch = 0.025 * peak
        sa = (sample(img_a, u + sh + ch, v)[0], sample(img_a, u + sh, v)[1], sample(img_a, u + sh - ch, v)[2])
        sb = (sample(img_b, u + sh - ch, v)[0], sample(img_b, u + sh, v)[1], sample(img_b, u + sh + ch, v)[2])
        use_b = 1.0 if p >= hash11(band * 3.17) else 0.0
        col = mix3(mix3(sa, sb, use_b), mix3(sa, sb, smoothstep(0.25, 0.75, p)), 0.35)
        edge = smoothstep(0.90, 1.0, abs(math.sin(v * 12.0 * math.pi))) * peak * 0.45
        return (col[0], clamp(col[1] + 0.92 * edge), clamp(col[2] + edge))

    if tid == "trn_cloud_vhs_tracking":
        bar_y = (1.0 - p * 1.35) % 1.0
        bar = math.exp(-abs(v - bar_y) * 14.0) * peak
        wob = math.sin(v * 48.0 + p * 30.0) * 0.015 * peak + bar * 0.09
        co = (0.015 + 0.03 * bar) * peak
        sa = (sample(img_a, u + wob + co, v)[0], sample(img_a, u + wob, v)[1], sample(img_a, u + wob - co, v)[2])
        sb = (sample(img_b, u + wob - co, v)[0], sample(img_b, u + wob, v)[1], sample(img_b, u + wob + co, v)[2])
        col = mix3(sa, sb, smoothstep(0.32, 0.68, p + (v - 0.5) * 0.18))
        scan = 1.0 - 0.14 * peak * (0.5 + 0.5 * math.sin(v * 120.0))
        snow = (hash21(int(u * 32), int(v * 32) + int(p * 12)) - 0.5) * 0.28 * bar
        return (clamp(col[0] * scan + snow), clamp(col[1] * scan + snow), clamp(col[2] * scan + snow))

    if tid == "trn_cloud_pixel_shatter":
        cells = mix(64.0, 9.0, pow(peak, 0.75))
        cx, cy = math.floor(u * cells), math.floor(v * cells)
        cu, cv = (cx + 0.5) / cells, (cy + 0.5) / cells
        su, sv = mix(u, cu, peak), mix(v, cv, peak)
        rnd = hash21(cx, cy)
        return mix3(sample(img_a, su, sv), sample(img_b, su, sv), smoothstep(rnd * 0.65, rnd * 0.65 + 0.35, p))

    if tid == "trn_cloud_diagonal_slash":
        coord = (u + v) * 0.5
        dist = coord - mix(-0.15, 1.15, p)
        mask_b = 1.0 - smoothstep(-0.025, 0.025, dist)
        base = mix3(sample(img_a, u, v), sample(img_b, u + 0.04 * (1.0 - p), v - 0.04 * (1.0 - p)), mask_b)
        glow = math.exp(-abs(dist) * 32.0) * peak
        return (clamp(base[0] + 0.85 * glow), clamp(base[1] + 0.55 * glow), clamp(base[2] + 1.0 * glow))

    if tid == "trn_cloud_diamond_iris":
        m = abs(u - 0.5) + abs(v - 0.5)
        rad = p * 1.08
        mask_b = 1.0 - smoothstep(rad - 0.045, rad + 0.02, m)
        base = mix3(sample(img_a, u, v), sample(img_b, u, v), mask_b)
        rim = math.exp(-abs(m - rad) * 34.0) * peak * 0.75
        return (clamp(base[0] + 0.85 * rim), clamp(base[1] + 0.92 * rim), clamp(base[2] + rim))

    if tid == "trn_cloud_curtain_split":
        ease = p * p * (3.0 - 2.0 * p)
        dx = abs(u - 0.5)
        gap = ease * 0.52
        cb = sample(img_b, (u - 0.5) * mix(0.92, 1.0, ease) + 0.5, (v - 0.5) * mix(0.92, 1.0, ease) + 0.5)
        sign = 1.0 if u < 0.5 else -1.0
        ca = sample(img_a, u + sign * gap, v)
        is_c = smoothstep(gap - 0.015, gap + 0.015, dx)
        sh = 1.0 - 0.35 * math.exp(-max(0.0, gap - dx) * 24.0) * (1.0 - is_c) * peak
        return mix3((cb[0] * sh, cb[1] * sh, cb[2] * sh), ca, is_c)

    if tid == "trn_cloud_directional_blur_h":
        ease = p * p * (3.0 - 2.0 * p)
        s_a = ease * 0.35
        s_b = (ease - 1.0) * 0.35
        span = 0.085 * peak
        ca = [0.0, 0.0, 0.0]
        cb = [0.0, 0.0, 0.0]
        for i in range(5):
            t = (i / 4.0 - 0.5) * span
            sa = sample(img_a, u + s_a + t, v)
            sb = sample(img_b, u + s_b + t, v)
            for k in range(3):
                ca[k] += sa[k] * 0.2
                cb[k] += sb[k] * 0.2
        return mix3((ca[0], ca[1], ca[2]), (cb[0], cb[1], cb[2]), smoothstep(0.22, 0.78, p))

    if tid == "trn_cloud_swirl_vortex":
        dx, dy = u - 0.5, v - 0.5
        r = math.hypot(dx, dy)
        tw = max(0.0, 1.0 - r * 1.25)
        ang = tw * tw * peak * 3.5
        ca_c, ca_s = math.cos(ang), math.sin(ang)
        sa = sample(img_a, dx * ca_c - dy * ca_s + 0.5, dx * ca_s + dy * ca_c + 0.5)
        sb = sample(img_b, dx * ca_c + dy * ca_s + 0.5, -dx * ca_s + dy * ca_c + 0.5)
        return mix3(sa, sb, smoothstep(0.25, 0.75, p))

    if tid == "trn_cloud_dreamy_bokeh":
        rad = 0.032 * peak
        ca = list(sample(img_a, u, v))
        cb = list(sample(img_b, u, v))
        for k in range(3):
            ca[k] *= 0.2
            cb[k] *= 0.2
        for i in range(6):
            ang = i * (math.pi * 2.0 / 6.0)
            ox, oy = math.cos(ang) * rad, math.sin(ang) * rad
            sa = sample(img_a, u + ox, v + oy)
            sb = sample(img_b, u + ox, v + oy)
            for k in range(3):
                ca[k] += sa[k] * (0.8 / 6.0) + max(sa[k] - 0.55, 0.0) ** 2 * 0.14 * peak
                cb[k] += sb[k] * (0.8 / 6.0) + max(sb[k] - 0.55, 0.0) ** 2 * 0.14 * peak
        return mix3((clamp(ca[0]), clamp(ca[1]), clamp(ca[2])), (clamp(cb[0]), clamp(cb[1]), clamp(cb[2])), smoothstep(0.18, 0.82, p))

    return mix3(sample(img_a, u, v), sample(img_b, u, v), p)


TRANSITION_SAMPLE_PAIRS: dict[str, tuple[str, str]] = {
    "trn_cloud_whip_zoom_in": ("filter_golden_hour", "filter_cold_atmosphere"),
    "trn_cloud_barrel_roll": ("filter_teal_orange", "filter_vibrant_pop"),
    "trn_cloud_camera_shake_cut": ("filter_danger", "filter_cool_matte"),
    "trn_cloud_anamorphic_flare": ("filter_vintage_film", "filter_old_cinema"),
    "trn_cloud_film_burn_warm": ("filter_sepia_nostalgia", "filter_bright_summer"),
    "trn_cloud_strobe_flash": ("filter_technicolor_2strip", "filter_dramatic_bw"),
    "trn_cloud_cyber_slice": ("filter_cyberpunk", "filter_teal_orange"),
    "trn_cloud_vhs_tracking": ("filter_vintage_90s", "filter_bleach_bypass"),
    "trn_cloud_pixel_shatter": ("filter_mystery", "filter_vibrant_pop"),
    "trn_cloud_diagonal_slash": ("filter_bright_summer", "filter_nordic_emerald"),
    "trn_cloud_diamond_iris": ("filter_comfort", "filter_isolation"),
    "trn_cloud_curtain_split": ("filter_kodak_portra", "filter_cold_atmosphere"),
    "trn_cloud_directional_blur_h": ("filter_kodak_portra", "filter_vibrant_pop"),
    "trn_cloud_swirl_vortex": ("filter_nordic_emerald", "filter_cyberpunk"),
    "trn_cloud_dreamy_bokeh": ("filter_golden_hour", "filter_vintage_film"),
}

FRAME_DURATIONS_MS: list[int] = [83] * 16 + [84] * 8  # Exact 2000ms (24 frames @ 12 fps)


def load_sample_png_rgb(png_path: pathlib.Path, tmp_dir: pathlib.Path) -> list[tuple[float, float, float]]:
    if not png_path.exists():
        raise FileNotFoundError(f"Missing transition sample photo: {png_path}")
    ppm_path = tmp_dir / f"{png_path.stem}.ppm"
    subprocess.run(
        [
            "convert",
            str(png_path),
            "-filter", "Lanczos",
            "-resize", f"{SIZE}x{SIZE}^",
            "-gravity", "center",
            "-extent", f"{SIZE}x{SIZE}",
            "-depth", "8",
            f"ppm:{ppm_path}",
        ],
        check=True,
    )
    raw = ppm_path.read_bytes()
    idx = 0
    tokens: list[bytes] = []
    n = len(raw)
    while len(tokens) < 4 and idx < n:
        while idx < n and raw[idx] in b" \t\r\n":
            idx += 1
        if idx < n and raw[idx] == ord("#"):
            while idx < n and raw[idx] != ord("\n"):
                idx += 1
            continue
        start = idx
        while idx < n and raw[idx] not in b" \t\r\n":
            idx += 1
        tokens.append(raw[start:idx])
    if len(tokens) < 4 or tokens[0] != b"P6":
        raise ValueError(f"Unexpected PPM header in {ppm_path}")
    idx += 1
    payload = raw[idx:]
    expected = SIZE * SIZE * 3
    if len(payload) < expected:
        raise ValueError(f"Truncated PPM payload in {ppm_path}: {len(payload)} < {expected}")
    inv = 1.0 / 255.0
    return [
        (payload[i] * inv, payload[i + 1] * inv, payload[i + 2] * inv)
        for i in range(0, expected, 3)
    ]


def enforce_exact_webp_frame_durations(webp_path: pathlib.Path, durations_ms: list[int]) -> None:
    target_total_ms = sum(durations_ms)
    data = bytearray(webp_path.read_bytes())
    if len(data) < 12 or data[0:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError(f"Not a valid RIFF/WEBP file: {webp_path}")
    pos = 12
    anmf_offsets: list[int] = []
    anmf_durs: list[int] = []
    n = len(data)
    while pos + 8 <= n:
        fourcc = bytes(data[pos:pos + 4])
        chunk_sz = int.from_bytes(data[pos + 4:pos + 8], "little")
        payload_start = pos + 8
        if fourcc == b"ANMF" and chunk_sz >= 16:
            dur = (
                data[payload_start + 12]
                | (data[payload_start + 13] << 8)
                | (data[payload_start + 14] << 16)
            )
            anmf_offsets.append(payload_start + 12)
            anmf_durs.append(dur)
        pos = payload_start + chunk_sz + (chunk_sz & 1)
    if len(anmf_offsets) < 12:
        raise RuntimeError(f"Too few ANMF frames in {webp_path}: {len(anmf_offsets)}")
    if len(anmf_offsets) == len(durations_ms):
        for off, dur in zip(anmf_offsets, durations_ms):
            data[off] = dur & 0xFF
            data[off + 1] = (dur >> 8) & 0xFF
            data[off + 2] = (dur >> 16) & 0xFF
    else:
        total = sum(anmf_durs)
        delta = target_total_ms - total
        if delta != 0:
            last_dur = max(1, anmf_durs[-1] + delta)
            off = anmf_offsets[-1]
            data[off] = last_dur & 0xFF
            data[off + 1] = (last_dur >> 8) & 0xFF
            data[off + 2] = (last_dur >> 16) & 0xFF
    webp_path.write_bytes(bytes(data))


def encode_animated_webp(frames_dir: pathlib.Path, out_webp: pathlib.Path) -> int:
    for q in (80, 76, 72, 66, 60, 52, 46, 38, 32, 26):
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-framerate",
                "12",
                "-i",
                str(frames_dir / "frame_%02d.ppm"),
                "-c:v",
                "libwebp_anim",
                "-loop",
                "0",
                "-lossless",
                "0",
                "-q:v",
                str(q),
                "-compression_level",
                "6",
                "-pix_fmt",
                "yuv420p",
                str(out_webp),
            ],
            check=True,
        )
        enforce_exact_webp_frame_durations(out_webp, FRAME_DURATIONS_MS)
        sz = out_webp.stat().st_size
        if sz <= MAX_WEBP_BYTES:
            return sz
    raise RuntimeError(f"Preview {out_webp.name} exceeded {MAX_WEBP_BYTES} bytes ({out_webp.stat().st_size})")


def main() -> int:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        sample_cache: dict[str, list[tuple[float, float, float]]] = {}

        def get_sample(stem: str) -> list[tuple[float, float, float]]:
            if stem not in sample_cache:
                sample_cache[stem] = load_sample_png_rgb(SAMPLES_DIR / f"{stem}.png", tmp_path)
            return sample_cache[stem]

        manifest_items: list[dict[str, Any]] = []
        # Exact 24-frame (2.000s @ 12fps) schedule:
        #   0..2  (3 frames, 0.25s): hold Clip A (p=0.0)
        #   3..16 (14 frames, 1.17s): smoothstep transition A -> B
        #   17..20 (4 frames, 0.33s): hold Clip B (p=1.0)
        #   21..23 (3 frames, 0.25s): seamless return dissolve B -> A
        for idx, trn in enumerate(TRANSITIONS, start=1):
            tid = trn["id"]
            shader_file = SHADERS_DIR / f"{tid}.glsl"
            if not shader_file.exists():
                raise FileNotFoundError(f"Missing transition shader: {shader_file}")

            sample_a_name, sample_b_name = TRANSITION_SAMPLE_PAIRS.get(
                tid, ("filter_golden_hour", "filter_cold_atmosphere")
            )
            img_a = get_sample(sample_a_name)
            img_b = get_sample(sample_b_name)

            fdir = tmp_path / tid
            fdir.mkdir(parents=True, exist_ok=True)

            def tag_hold_frame(base_img: list[tuple[float, float, float]], salt: int) -> list[tuple[float, float, float]]:
                out = list(base_img)
                r0, g0, b0 = out[0]
                delta = (salt % 5) * (2.0 / 255.0)
                out[0] = (clamp(r0 + delta if r0 < 0.5 else r0 - delta), g0, b0)
                return out

            for f_idx in range(24):
                frame_pixels: list[tuple[float, float, float]] = []
                if f_idx < 3:
                    frame_pixels = img_a
                elif f_idx < 17:
                    raw_t = (f_idx - 2) / 15.0
                    p = smoothstep(0.0, 1.0, raw_t)
                    for y in range(SIZE):
                        v = y / (SIZE - 1)
                        for x in range(SIZE):
                            u = x / (SIZE - 1)
                            frame_pixels.append(render_pixel(tid, u, v, p, img_a, img_b))
                elif f_idx < 21:
                    frame_pixels = img_b
                else:
                    ret_t = (f_idx - 20) / 4.0
                    for px_a, px_b in zip(img_a, img_b):
                        frame_pixels.append(mix3(px_b, px_a, ret_t))
                write_ppm(fdir / f"frame_{f_idx:02d}.ppm", frame_pixels)

            out_webp = PREVIEWS_DIR / f"{tid}.webp"
            webp_size = encode_animated_webp(fdir, out_webp)
            print(
                f"  [{idx:02d}/15] {tid} ({sample_a_name} -> {sample_b_name}): "
                f"shader={shader_file.stat().st_size}B, preview={webp_size}B"
            )

            manifest_items.append(
                {
                    "id": tid,
                    "titleAr": trn["titleAr"],
                    "titleEn": trn["titleEn"],
                    "categoryKey": trn["categoryKey"],
                    "categoryAr": trn["categoryAr"],
                    "categoryEn": trn["categoryEn"],
                    "shaderPath": f"assets/transitions/shaders/{tid}.glsl",
                    "shaderSha256": sha256_file(shader_file),
                    "shaderSizeBytes": shader_file.stat().st_size,
                    "previewPath": f"assets/transitions/previews/{tid}.webp",
                    "previewSha256": sha256_file(out_webp),
                    "previewSizeBytes": webp_size,
                    "defaultDurationMs": trn["defaultDurationMs"],
                    "minDurationMs": 100,
                    "maxDurationMs": 5000,
                    "audioCurve": trn["audioCurve"],
                    "defaultIntensity": 1.0,
                    "defaultDirection": 1.0,
                    "shaderContractVersion": 1,
                    "minEngineVersion": 1,
                    "isNew": True,
                    "sortOrder": idx,
                }
            )

    section_data = {
        "section": "transitions",
        "schemaVersion": 1,
        "version": 2,
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "items": manifest_items,
    }
    SECTION_PATH.write_text(json.dumps(section_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: Generated {len(manifest_items)} Animated WebP previews (2.000s / 24f) and {SECTION_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
