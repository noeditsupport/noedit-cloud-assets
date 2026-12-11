#!/usr/bin/env python3
"""NoEdit Cloud Assets — Photographic 144x144 Bilinear Animated WebP VFX Preview Generator."""
from __future__ import annotations

import json
import math
import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "tools" / "assets" / "vfx_samples"
FALLBACK_REF_IMAGE = REPO_ROOT / "tools" / "assets" / "vfx_reference_frame.png"
VFX_MANIFEST = REPO_ROOT / "sections" / "vfx.json"

MAX_PREVIEW_BYTES = 46_080  # 45 KB
SIM_W = 144
SIM_H = 144
OUT_SIZE = 144
NUM_FRAMES = 15
FPS = 10
TARGET_DURATION_MS = 1500
FRAME_DURATIONS_MS = [100] * 15  # sum == 1500 ms exactly

VFX_SAMPLE_MAP: dict[str, str] = {
    "vfx_cloud_handheld_cinema": "filter_teal_orange.png",
    "vfx_cloud_whip_zoom_pulse": "filter_cool_matte.png",
    "vfx_cloud_dutch_drift": "filter_mystery.png",
    "vfx_cloud_datamosh_slice": "filter_cyberpunk.png",
    "vfx_cloud_cyber_rgb_drift": "filter_danger.png",
    "vfx_cloud_crt_phosphor_warp": "filter_vintage_90s.png",
    "vfx_cloud_anamorphic_flare": "filter_golden_hour.png",
    "vfx_cloud_prism_leak": "filter_bright_summer.png",
    "vfx_cloud_dreamy_mist": "filter_comfort.png",
    "vfx_cloud_super8_kodak": "filter_kodak_portra.png",
    "vfx_cloud_projector_weave": "filter_old_cinema.png",
    "vfx_cloud_vintage_vignette_burn": "filter_sepia_nostalgia.png",
    "vfx_cloud_liquid_ripple": "filter_cold_atmosphere.png",
    "vfx_cloud_fisheye_dome": "filter_nordic_emerald.png",
        "vfx_cloud_kaleido_pulse": "filter_technicolor_2strip.png",
    "vfx_cloud_cam_orbit_float": "filter_bright_summer.png",
    "vfx_cloud_cam_bass_kick": "filter_vibrant_pop.png",
    "vfx_cloud_cam_vertigo_roll": "filter_isolation.png",
    "vfx_cloud_glitch_scan_tear": "filter_cyberpunk.png",
    "vfx_cloud_glitch_signal_drop": "filter_dramatic_bw.png",
    "vfx_cloud_glitch_pixel_mosaic": "filter_danger.png",
    "vfx_cloud_light_golden_leak": "filter_golden_hour.png",
    "vfx_cloud_light_halation_glow": "filter_teal_orange.png",
    "vfx_cloud_light_studio_strobe": "filter_cool_matte.png",
    "vfx_cloud_film_16mm_grain": "filter_vintage_film.png",
    "vfx_cloud_film_flicker_sepia": "filter_old_cinema.png",
    "vfx_cloud_film_cinema_matte": "filter_bleach_bypass.png",
    "vfx_cloud_dist_heat_haze": "filter_sepia_nostalgia.png",
    "vfx_cloud_dist_swirl_vortex": "filter_nordic_emerald.png",
    "vfx_cloud_dist_mirror_split": "filter_technicolor_2strip.png",
    "vfx_cloud_vhs_tracking_bar": "filter_vintage_90s.png",
    "vfx_cloud_vhs_chroma_bleed": "filter_kodak_portra.png",
    "vfx_cloud_vhs_tv_interlace": "filter_cold_atmosphere.png",
    "vfx_cloud_vhs_90s_camcorder": "filter_vintage_film.png",
    "vfx_cloud_vhs_tape_rewind": "filter_old_cinema.png",
    "vfx_cloud_neon_disco_flash": "filter_cyberpunk.png",
    "vfx_cloud_neon_cyber_border": "filter_vibrant_pop.png",
    "vfx_cloud_neon_edge_glow": "filter_danger.png",
    "vfx_cloud_neon_prism_sweep": "filter_bright_summer.png",
    "vfx_cloud_neon_laser_beams": "filter_mystery.png",
    "vfx_cloud_atmo_soft_fog": "filter_cold_atmosphere.png",
    "vfx_cloud_atmo_snowfall": "filter_isolation.png",
    "vfx_cloud_atmo_lens_rain": "filter_nordic_emerald.png",
    "vfx_cloud_atmo_dust_motes": "filter_comfort.png",
    "vfx_cloud_atmo_sunbeam": "filter_golden_hour.png",
}


def load_sample_rgb(path: pathlib.Path, w: int, h: int) -> bytes:
    proc = subprocess.run(
        ["convert", str(path), "-filter", "Lanczos", "-resize", f"{w}x{h}!", "-depth", "8", "rgb:-"],
        check=True,
        capture_output=True,
    )
    data = proc.stdout
    if len(data) != w * h * 3:
        raise RuntimeError(f"Unexpected RGB size for {path.name}: {len(data)}")
    return data


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def clamp255(v: float) -> int:
    iv = int(v + 0.5)
    return 0 if iv < 0 else (255 if iv > 255 else iv)


def sample_rgb_bilinear(src: bytes, u: float, v: float) -> tuple[float, float, float]:
    fx = clamp01(u) * (SIM_W - 1)
    fy = clamp01(v) * (SIM_H - 1)
    x0 = int(fx)
    y0 = int(fy)
    x1 = x0 + 1 if x0 < SIM_W - 1 else x0
    y1 = y0 + 1 if y0 < SIM_H - 1 else y0
    tx = fx - x0
    ty = fy - y0
    w00 = (1.0 - tx) * (1.0 - ty)
    w10 = tx * (1.0 - ty)
    w01 = (1.0 - tx) * ty
    w11 = tx * ty

    row0 = y0 * SIM_W
    row1 = y1 * SIM_W
    i00 = (row0 + x0) * 3
    i10 = (row0 + x1) * 3
    i01 = (row1 + x0) * 3
    i11 = (row1 + x1) * 3

    r = src[i00] * w00 + src[i10] * w10 + src[i01] * w01 + src[i11] * w11
    g = src[i00 + 1] * w00 + src[i10 + 1] * w10 + src[i01 + 1] * w01 + src[i11 + 1] * w11
    b = src[i00 + 2] * w00 + src[i10 + 2] * w10 + src[i01 + 2] * w01 + src[i11 + 2] * w11
    return r, g, b


def render_frame(effect_id: str, src: bytes, phase: float) -> bytes:
    t = phase * 2.0 * math.pi
    # Smooth periodic loop at 1.500s (18f @ 12fps) without frantic jitter
    ang = phase * 2.0 * math.pi
    out = bytearray(SIM_W * SIM_H * 3)
    inv_w = 1.0 / (SIM_W - 1)
    inv_h = 1.0 / (SIM_H - 1)

    sin = math.sin
    cos = math.cos
    exp = math.exp
    atan2 = math.atan2
    sqrt = math.sqrt
    sample = sample_rgb_bilinear

    s1 = sin(ang)
    c1 = cos(ang)
    s_soft = 0.5 * sin(ang + 0.65)
    c_soft = 0.5 * cos(ang + 0.65)

    pos = 0
    for y in range(SIM_H):
        v = y * inv_h
        dy_c = v - 0.5
        for x in range(SIM_W):
            u = x * inv_w
            dx_c = u - 0.5

            if effect_id == "vfx_cloud_handheld_cinema":
                a = 0.045 * s1
                ca, sa = cos(a), sin(a)
                pu, pv = dx_c * 0.90, dy_c * 0.90
                ru = pu * ca - pv * sa + 0.5 + 0.026 * s1 + 0.010 * s_soft
                rv = pu * sa + pv * ca + 0.5 + 0.022 * c1
                r, g, b = sample(src, ru, rv)

            elif effect_id == "vfx_cloud_whip_zoom_pulse":
                pulse = (0.5 - 0.5 * c1) ** 2.0
                z = 1.0 - 0.24 * pulse
                ru = dx_c * z + 0.5
                rv = dy_c * z + 0.5
                r1, g1, b1 = sample(src, ru, rv)
                r2, g2, b2 = sample(src, dx_c * (z + 0.045 * pulse) + 0.5, dy_c * (z + 0.045 * pulse) + 0.5)
                r = r1 * 0.7 + r2 * 0.3
                g = g1 * 0.7 + g2 * 0.3
                b = b1 * 0.7 + b2 * 0.3

            elif effect_id == "vfx_cloud_dutch_drift":
                a = 0.19 * s1
                ca, sa = cos(a), sin(a)
                pu, pv = dx_c * 0.78, dy_c * 0.78
                ru = pu * ca - pv * sa + 0.5
                rv = pu * sa + pv * ca + 0.5
                r, g, b = sample(src, ru, rv)
                vig = clamp01(1.0 - max(0.0, sqrt(dx_c * dx_c + dy_c * dy_c) - 0.34) * 0.95)
                r, g, b = r * vig, g * vig, b * vig

            elif effect_id == "vfx_cloud_datamosh_slice":
                band = int(v * 12.0)
                step_t = int(phase * 5.0)
                h = sin(band * 12.9898 + step_t * 78.233) * 43758.5453
                h = h - math.floor(h)
                shift = (h - 0.5) * 0.18 if h > 0.56 else 0.0
                ch = (0.020 if h > 0.56 else 0.005) + 0.004 * s1
                bu = (u + shift) % 1.0
                r = sample(src, bu + ch, v)[0]
                g = sample(src, bu, v)[1]
                b = sample(src, bu - ch, v)[2]

            elif effect_id == "vfx_cloud_cyber_rgb_drift":
                sp = 0.024
                du, dv = c1 * sp, s1 * sp
                r = sample(src, u + du, v + dv)[0]
                g = sample(src, u, v)[1]
                b = sample(src, u - du, v - dv)[2]
                scan = 0.5 + 0.5 * sin(v * 58.0 + ang)
                r = r + 10.0 * scan
                g = g + 22.0 * scan
                b = b + 32.0 * scan

            elif effect_id == "vfx_cloud_crt_phosphor_warp":
                px, py = u * 2.0 - 1.0, v * 2.0 - 1.0
                r2 = px * px + py * py
                wx = (px * (1.0 + 0.22 * r2)) * 0.5 + 0.5 + 0.003 * sin(ang + v * 12.0)
                wy = (py * (1.0 + 0.22 * r2)) * 0.5 + 0.5
                if 0.0 <= wx <= 1.0 and 0.0 <= wy <= 1.0:
                    r = sample(src, wx + 0.006, wy)[0]
                    g = sample(src, wx, wy)[1]
                    b = sample(src, wx - 0.006, wy)[2]
                    sl = 0.78 + 0.22 * (0.5 + 0.5 * sin(wy * 96.0))
                    r, g, b = r * sl, g * sl, b * sl
                else:
                    r, g, b = 8.0, 10.0, 14.0

            elif effect_id == "vfx_cloud_anamorphic_flare":
                r, g, b = sample(src, u, v)
                shimmer = 0.82 + 0.18 * s1
                band_y = exp(-((v - 0.44) * (v - 0.44)) / 0.011)
                s_col = sample(src, clamp01(u + 0.12 * s1), v)
                hi = max(0.0, (s_col[0] * 0.3 + s_col[1] * 0.59 + s_col[2] * 0.11) / 255.0 - 0.45)
                flare = (band_y * 0.72 + hi * 0.80) * shimmer
                r = r + flare * 82.0
                g = g + flare * 158.0
                b = b + flare * 245.0

            elif effect_id == "vfx_cloud_prism_leak":
                r, g, b = sample(src, u, v)
                c1u, c1v = 0.22 + 0.56 * (0.5 + 0.5 * s1), 0.30 + 0.40 * (0.5 + 0.5 * c1)
                c2u, c2v = 0.78 - 0.56 * (0.5 + 0.5 * c1), 0.70 - 0.40 * (0.5 + 0.5 * s1)
                g1 = exp(-((u - c1u) ** 2 + (v - c1v) ** 2) / 0.13)
                g2 = exp(-((u - c2u) ** 2 + (v - c2v) ** 2) / 0.15)
                lr = clamp01(g1 * 0.92 + g2 * 0.32)
                lg = clamp01(g1 * 0.40 + g2 * 0.62)
                lb = clamp01(g1 * 0.18 + g2 * 0.92)
                r = 255.0 * (1.0 - (1.0 - r / 255.0) * (1.0 - lr * 0.72))
                g = 255.0 * (1.0 - (1.0 - g / 255.0) * (1.0 - lg * 0.72))
                b = 255.0 * (1.0 - (1.0 - b / 255.0) * (1.0 - lb * 0.72))

            elif effect_id == "vfx_cloud_dreamy_mist":
                sp = 0.018 * (0.88 + 0.12 * s1)
                r0, g0, b0 = sample(src, u, v)
                r1, g1, b1 = sample(src, u + sp, v)
                r2, g2, b2 = sample(src, u - sp, v)
                r3, g3, b3 = sample(src, u, v + sp)
                r4, g4, b4 = sample(src, u, v - sp)
                gr = (r1 + r2 + r3 + r4) * 0.25
                gg = (g1 + g2 + g3 + g4) * 0.25
                gb = (b1 + b2 + b3 + b4) * 0.25
                r = r0 * 0.62 + gr * 0.56 + 10.0
                g = g0 * 0.62 + gg * 0.54 + 9.0
                b = b0 * 0.62 + gb * 0.48 + 7.0

            elif effect_id == "vfx_cloud_super8_kodak":
                flick = 0.94 + 0.08 * s1
                r, g, b = sample(src, u, v + 0.006 * s1)
                gn = (((x * 37 + y * 91 + int(phase * 12) * 53) % 31) - 15) * 0.85
                r = (r * 1.10 + 14.0 + gn) * flick
                g = (g * 1.02 + 10.0 + gn) * flick
                b = (b * 0.86 + 6.0 + gn) * flick
                edge = max(abs(dx_c), abs(dy_c))
                if edge > 0.43:
                    m = clamp01(1.0 - (edge - 0.43) * 9.5)
                    r, g, b = r * m, g * m, b * m

            elif effect_id == "vfx_cloud_projector_weave":
                wy = 0.013 * s1 + 0.006 * c_soft
                r, g, b = sample(src, u + 0.005 * c1, v + wy)
                lamp = 0.93 + 0.09 * s1
                sx = (phase * 1.0 + 0.23) % 1.0
                sc = 95.0 if abs(u - sx) < 0.008 else 0.0
                r = r * lamp + sc
                g = g * lamp + sc
                b = b * lamp + sc

            elif effect_id == "vfx_cloud_vintage_vignette_burn":
                r, g, b = sample(src, u, v)
                a = atan2(dy_c, dx_c)
                dist = sqrt(dx_c * dx_c + dy_c * dy_c) + 0.045 * sin(a * 4.0 + ang)
                burn = clamp01((dist - 0.35) / 0.25)
                r = r * (1.0 - burn * 0.32) + 245.0 * burn * 0.84
                g = g * (1.0 - burn * 0.52) + 105.0 * burn * 0.74
                b = b * (1.0 - burn * 0.72) + 22.0 * burn * 0.50

            elif effect_id == "vfx_cloud_liquid_ripple":
                w1 = sin(v * 14.0 + ang) + cos(u * 12.0 - ang)
                w2 = cos((u + v) * 10.0 + ang)
                ru = u + w1 * 0.018
                rv = v + w2 * 0.018
                r, g, b = sample(src, ru, rv)
                spec = max(0.0, w1 * 0.5) ** 4 * 48.0
                r, g, b = r + spec * 0.85, g + spec * 0.95, b + spec

            elif effect_id == "vfx_cloud_fisheye_dome":
                px, py = u * 2.0 - 1.0, v * 2.0 - 1.0
                rad = sqrt(px * px + py * py)
                dome = 0.78 + 0.20 * s1
                fac = 1.0 / (1.0 + dome * rad * rad)
                fu, fv = px * fac * 0.5 + 0.5, py * fac * 0.5 + 0.5
                ca = 0.014 * rad
                r = sample(src, fu + ca * px, fv + ca * py)[0]
                g = sample(src, fu, fv)[1]
                b = sample(src, fu - ca * px, fv - ca * py)[2]

            elif effect_id == "vfx_cloud_kaleido_pulse":
                rad = sqrt(dx_c * dx_c + dy_c * dy_c) * 1.08
                a = atan2(dy_c, dx_c) + ang * 0.5
                sec = 2.0 * math.pi / 6.0
                a = a % sec
                a = abs(a - sec * 0.5)
                ku = cos(a) * rad + 0.5
                kv = sin(a) * rad + 0.5
                r, g, b = sample(src, ku, kv)

            elif effect_id == "vfx_cloud_cam_orbit_float":
                ang = 0.05 * s1
                ca, sa = cos(ang), sin(ang)
                zoom = 0.87 - 0.025 * (0.5 + 0.5 * s1)
                pu, pv = dx_c * zoom, dy_c * zoom
                ru = pu * ca - pv * sa + 0.5 + 0.032 * s1
                rv = pu * sa + pv * ca + 0.5 + 0.028 * cos(t * 1.3 + 0.6)
                r, g, b = sample(src, ru, rv)

            elif effect_id == "vfx_cloud_cam_bass_kick":
                ph = (phase * 2.0) % 1.0
                kick = math.exp(-ph * 5.2)
                zoom = 1.0 - 0.14 * kick
                bu = dx_c * zoom + 0.5 + 0.01 * kick * sin(t * 9.0)
                bv = dy_c * zoom + 0.5 + 0.01 * kick * cos(t * 11.0)
                ca = 0.022 * kick
                r = sample(src, bu + dx_c * ca, bv + dy_c * ca)[0]
                g = sample(src, bu, bv)[1]
                b = sample(src, bu - dx_c * ca, bv - dy_c * ca)[2]
                boost = 1.0 + 0.14 * kick
                r, g, b = r * boost, g * boost, b * boost

            elif effect_id == "vfx_cloud_cam_vertigo_roll":
                ang = 0.22 * s1
                ca, sa = cos(ang), sin(ang)
                dolly = 0.84 - 0.05 * cos(t * 2.0)
                pu, pv = dx_c * dolly, dy_c * dolly
                r, g, b = sample(src, pu * ca - pv * sa + 0.5, pu * sa + pv * ca + 0.5)
                dist = math.hypot(dx_c, dy_c)
                vig = 1.0 - max(0.0, min(1.0, (dist - 0.34) / 0.5)) * 0.35
                r, g, b = r * vig, g * vig, b * vig

            elif effect_id == "vfx_cloud_glitch_scan_tear":
                row = int(v * 22.0)
                hv = ((row * 37 + int(phase * 15) * 17) % 100) / 100.0
                act = 1.0 if hv > 0.58 else 0.0
                sh = (((row * 53 + int(phase * 15) * 29) % 100) / 100.0 - 0.5) * 0.14 * act
                tu = u + sh
                sp = 0.018 * act
                r = sample(src, tu + sp, v)[0]
                g = sample(src, tu, v)[1]
                b = sample(src, tu - sp, v)[2]
                sc = sin(v * 220.0 + t * 5.0) * 16.0 + 18.0 * act
                r, g, b = r + sc, g + sc, b + sc

            elif effect_id == "vfx_cloud_glitch_signal_drop":
                tick = int(phase * 10.0)
                burst = 1.0 if ((tick * 41) % 10) > 4 else 0.0
                ry = (v + burst * 0.28) % 1.0
                jx = burst * (((int(v * 18) * 19 + tick * 13) % 100) / 100.0 - 0.5) * 0.07
                ca = 0.022 if burst > 0.5 else 0.008
                r = sample(src, u + jx + ca, ry)[0]
                g = sample(src, u + jx, ry)[1]
                b = sample(src, u + jx - ca, ry)[2]
                sn = ((((x * 31 + y * 17 + tick * 71) % 97) / 97.0) - 0.5) * 65.0 * burst
                r, g, b = r + sn, g + sn, b + sn

            elif effect_id == "vfx_cloud_glitch_pixel_mosaic":
                gs = 16.0
                cx, cy_i = int(u * gs), int(v * gs)
                rnd = ((cx * 73 + cy_i * 41 + int(phase * 12) * 29) % 100) / 100.0
                if rnd > 0.45:
                    fu, fv = (cx + 0.5) / gs, (cy_i + 0.5) / gs
                    r = sample(src, fu + 0.018, fv)[0]
                    g = sample(src, fu, fv)[1]
                    b = sample(src, fu - 0.018, fv)[2]
                else:
                    r, g, b = sample(src, u, v)

            elif effect_id == "vfx_cloud_light_golden_leak":
                r, g, b = sample(src, u, v)
                sw = 0.35 * s1 + 0.5
                d1 = math.hypot(u - sw * 0.65, v - (0.28 + 0.18 * c1))
                d2 = math.hypot(u - (1.0 - sw * 0.5), v - (0.76 + 0.14 * s1))
                l1 = math.exp(-(d1 * d1) / 0.14) * 0.72
                l2 = math.exp(-(d2 * d2) / 0.18) * 0.52
                gr = min(1.0, l1 * 1.0 + l2 * 1.0)
                gg = min(1.0, l1 * 0.66 + l2 * 0.78)
                gb = min(1.0, l1 * 0.24 + l2 * 0.42)
                r = 255.0 * (1.0 - (1.0 - r / 255.0) * (1.0 - gr))
                g = 255.0 * (1.0 - (1.0 - g / 255.0) * (1.0 - gg))
                b = 255.0 * (1.0 - (1.0 - b / 255.0) * (1.0 - gb))

            elif effect_id == "vfx_cloud_light_halation_glow":
                r, g, b = sample(src, u, v)
                rad = 0.022 * (0.85 + 0.15 * s1)
                ar = ag = ab = 0.0
                for ou, ov in ((rad, 0.0), (-rad, 0.0), (0.0, rad), (0.0, -rad)):
                    tr, tg, tb = sample(src, u + ou, v + ov)
                    lum = (0.299 * tr + 0.587 * tg + 0.114 * tb) / 255.0
                    w = max(0.0, min(1.0, (lum - 0.48) / 0.28))
                    ar += tr * w
                    ag += tg * w
                    ab += tb * w
                r = r + ar * 0.38
                g = g + ag * 0.21
                b = b + ab * 0.12

            elif effect_id == "vfx_cloud_light_studio_strobe":
                r, g, b = sample(src, u, v)
                ph = (phase * 3.0) % 1.0
                fl = math.exp(-ph * 6.0) * 0.85
                r = (r - 127.5) * (1.0 + 0.22 * fl) + 127.5 + 108.0 * fl
                g = (g - 127.5) * (1.0 + 0.22 * fl) + 127.5 + 100.0 * fl
                b = (b - 127.5) * (1.0 + 0.22 * fl) + 127.5 + 90.0 * fl

            elif effect_id == "vfx_cloud_film_16mm_grain":
                r, g, b = sample(src, u, v)
                fr = int(phase * 15)
                nr = (((x * 43 + y * 97 + fr * 61) % 101) / 101.0 - 0.5) * 62.0
                ng = (((x * 59 + y * 83 + fr * 73) % 101) / 101.0 - 0.5) * 62.0
                nb = (((x * 71 + y * 67 + fr * 89) % 101) / 101.0 - 0.5) * 62.0
                sx = ((fr * 37 + 19) % 100) / 100.0
                sc = 75.0 if abs(u - sx) < 0.006 else 0.0
                r, g, b = r + nr + sc, g + ng + sc, b + nb + sc

            elif effect_id == "vfx_cloud_film_flicker_sepia":
                r, g, b = sample(src, u, v)
                fr = int(phase * 15)
                flk = 0.86 + (((fr * 53 + 11) % 100) / 100.0) * 0.28
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                r = (r * 0.45 + lum * 1.08 * 0.55) * flk
                g = (g * 0.45 + lum * 0.94 * 0.55) * flk
                b = (b * 0.45 + lum * 0.72 * 0.55) * flk
                dist = math.hypot(dx_c, dy_c)
                vig = 1.0 - max(0.0, min(1.0, (dist - 0.30) / 0.52)) * 0.40
                r, g, b = r * vig, g * vig, b * vig

            elif effect_id == "vfx_cloud_film_cinema_matte":
                r, g, b = sample(src, u, v)
                ed = min(v, 1.0 - v)
                wv = 0.035 * sin(u * 8.0 + t)
                bm = max(0.0, min(1.0, (0.28 + wv - ed) / 0.28))
                r = r * 0.92 + 10.0 + 135.0 * bm
                g = g * 0.92 + 8.0 + 58.0 * bm
                b = b * 0.92 + 6.0 + 20.0 * bm

            elif effect_id == "vfx_cloud_dist_heat_haze":
                w1 = sin(v * 24.0 - t * 2.0) + 0.5 * cos(u * 16.0 - t)
                w2 = cos(u * 19.0 + t * 1.5) * 0.6
                r, g, b = sample(src, u + w1 * 0.018, v + w2 * 0.018)
                sh = max(0.0, w1) * 14.0
                r, g, b = r + sh, g + sh * 0.6, b + sh * 0.2

            elif effect_id == "vfx_cloud_dist_swirl_vortex":
                dist = math.hypot(dx_c, dy_c)
                tw = math.exp(-(dist * dist) / 0.14) * (1.8 * s1 + 0.55)
                ca, sa = cos(tw), sin(tw)
                r, g, b = sample(src, dx_c * ca - dy_c * sa + 0.5, dx_c * sa + dy_c * ca + 0.5)

            elif effect_id == "vfx_cloud_dist_mirror_split":
                axis = 0.5 + 0.04 * s1
                mu = axis - abs(u - axis)
                r, g, b = sample(src, mu, v)

            elif effect_id == "vfx_cloud_vhs_tracking_bar":
                bar_y = (1.0 - phase) % 1.0
                in_b = max(0.0, 1.0 - abs(v - bar_y) / 0.10)
                bot = max(0.0, 1.0 - v / 0.06) * 0.7
                tr = max(in_b, bot)
                wv = sin(v * 110.0 + t * 8.0) * 0.045 * tr
                ca = 0.007 + 0.016 * tr
                r = sample(src, u + wv + ca, v)[0]
                g = sample(src, u + wv, v)[1]
                b = sample(src, u + wv - ca, v)[2]
                sn = (((x * 37 + y * 53 + int(phase * 15) * 41) % 97) / 97.0) * 125.0 * tr
                r, g, b = r + sn, g + sn, b + sn

            elif effect_id == "vfx_cloud_vhs_chroma_bleed":
                r, g, b = sample(src, u, v)
                dr = 0.022 * (0.85 + 0.15 * s1)
                c1 = sample(src, u - dr, v)
                c2 = sample(src, u + dr, v)
                sr = (r + c1[0] + c2[0]) / 3.0
                sg = (g + c1[1] + c2[1]) / 3.0
                sb = (b + c1[2] + c2[2]) / 3.0
                bl = 0.299 * r + 0.587 * g + 0.114 * b
                sl = 0.299 * sr + 0.587 * sg + 0.114 * sb
                r = bl + (sr - sl) * 1.45
                g = bl + (sg - sl) * 1.45
                b = bl + (sb - sl) * 1.45

            elif effect_id == "vfx_cloud_vhs_tv_interlace":
                odd = (y + int(phase * 15)) % 2
                jx = (odd - 0.5) * 0.015
                r, g, b = sample(src, u + jx, v)
                dk = 1.0 - odd * 0.28
                r, g, b = r * dk, g * dk * 1.06, b * dk

            elif effect_id == "vfx_cloud_vhs_90s_camcorder":
                ca = 0.007
                r = sample(src, u + ca, v)[0]
                g = sample(src, u, v)[1]
                b = sample(src, u - ca, v - 0.002)[2]
                fr = int(phase * 15)
                ns = ((((x * 29 + y * 47 + fr * 67) % 89) / 89.0) - 0.5) * 32.0
                ae = 1.0 + 0.06 * s1
                r = r * ae * 0.96 + 5.0 + ns
                g = g * ae * 1.02 + 7.0 + ns
                b = b * ae * 1.05 + 14.0 + ns

            elif effect_id == "vfx_cloud_vhs_tape_rewind":
                b1 = max(0.0, 1.0 - abs(((v - phase * 1.2) % 1.0) - 0.25) / 0.06)
                b2 = max(0.0, 1.0 - abs(((v - phase * 1.8) % 1.0) - 0.72) / 0.05)
                bd = max(b1, b2)
                fr = int(phase * 15)
                tear = ((((int(v * 35) * 23 + fr * 41) % 100) / 100.0) - 0.5) * 0.09 * bd
                r, g, b = sample(src, u + tear, v)
                st = (((x * 41 + y * 19 + fr * 53) % 97) / 97.0) * 165.0 * bd
                r, g, b = r + st, g + st, b + st

            elif effect_id == "vfx_cloud_neon_disco_flash":
                beat = (phase * 3.0) % 1.0
                idx = int(phase * 3.0)
                pu = math.exp(-beat * 4.0)
                zm = 1.0 - 0.055 * pu
                r, g, b = sample(src, dx_c * zm + 0.5, dy_c * zm + 0.5)
                ang = idx * 1.57 + u * 1.8
                nr = 0.5 + 0.5 * cos(ang)
                ng = 0.5 + 0.5 * cos(ang + 2.094)
                nb = 0.5 + 0.5 * cos(ang + 4.188)
                st = 0.30 + 0.42 * pu
                r = 255.0 * (1.0 - (1.0 - r / 255.0) * (1.0 - nr * st))
                g = 255.0 * (1.0 - (1.0 - g / 255.0) * (1.0 - ng * st))
                b = 255.0 * (1.0 - (1.0 - b / 255.0) * (1.0 - nb * st))

            elif effect_id == "vfx_cloud_neon_cyber_border":
                r, g, b = sample(src, u, v)
                ed = min(u, 1.0 - u, v, 1.0 - v)
                gl = math.exp(-ed / 0.055) * (0.8 + 0.2 * sin(t * 2.0))
                cr = max(0.0, 1.0 - ed / 0.025)
                ang = math.atan2(dy_c, dx_c) + t
                nr = 0.5 + 0.5 * cos(ang)
                ng = 0.5 + 0.5 * cos(ang + 2.094)
                nb = 0.5 + 0.5 * cos(ang + 4.188)
                wt = (gl * 0.72 + cr * 0.75) * 230.0
                r, g, b = r + nr * wt, g + ng * wt, b + nb * wt

            elif effect_id == "vfx_cloud_neon_edge_glow":
                r, g, b = sample(src, u, v)
                st = 0.008
                lL = sum(sample(src, u - st, v)) / 765.0
                lR = sum(sample(src, u + st, v)) / 765.0
                lU = sum(sample(src, u, v + st)) / 765.0
                lD = sum(sample(src, u, v - st)) / 765.0
                edge = min(1.0, math.hypot(lR - lL, lU - lD) * 4.2)
                ang = t + u * 3.0 + v * 2.0
                nr = 0.5 + 0.5 * cos(ang)
                ng = 0.5 + 0.5 * cos(ang + 2.094)
                nb = 0.5 + 0.5 * cos(ang + 4.188)
                r = r * 0.72 + nr * edge * 255.0
                g = g * 0.72 + ng * edge * 255.0
                b = b * 0.72 + nb * edge * 255.0

            elif effect_id == "vfx_cloud_neon_prism_sweep":
                diag = u * 0.75 + v * 0.65
                ctr = phase * 1.6 - 0.25
                bd = math.exp(-((diag - ctr) / 0.24) ** 2)
                sh = 0.018 * bd
                r = sample(src, u + sh, v - sh * 0.5)[0]
                g = sample(src, u, v)[1]
                b = sample(src, u - sh, v + sh * 0.5)[2]
                ang = (diag - ctr) * 9.0
                r += (0.5 + 0.5 * cos(ang)) * bd * 115.0
                g += (0.5 + 0.5 * cos(ang + 2.094)) * bd * 115.0
                b += (0.5 + 0.5 * cos(ang + 4.188)) * bd * 115.0

            elif effect_id == "vfx_cloud_neon_laser_beams":
                r, g, b = sample(src, u, v)
                a1 = math.atan2(v - 1.05, u - 0.15) + sin(t) * 0.5
                a2 = math.atan2(v - 1.05, u - 0.85) + cos(t) * 0.5
                a3 = math.atan2(v - 1.08, u - 0.50) + sin(t + 1.2) * 0.4
                bm1 = math.exp(-abs(sin(a1 * 3.0)) * 28.0)
                bm2 = math.exp(-abs(sin(a2 * 3.0)) * 28.0)
                bm3 = math.exp(-abs(sin(a3 * 2.0)) * 24.0)
                pu = 0.72 + 0.28 * sin(t * 2.0)
                r += (bm1 * 20.0 + bm2 * 220.0 + bm3 * 120.0) * pu
                g += (bm1 * 210.0 + bm2 * 35.0 + bm3 * 55.0) * pu
                b += (bm1 * 235.0 + bm2 * 180.0 + bm3 * 225.0) * pu

            elif effect_id == "vfx_cloud_atmo_soft_fog":
                r, g, b = sample(src, u, v)
                hm = max(0.0, min(1.0, (v - 0.15) / 0.85))
                n1 = 0.5 + 0.25 * sin((u * 2.4 + phase * 1.2) * 3.1 + sin(v * 5.2)) + 0.25 * cos(v * 7.4 - cos(u * 6.0))
                mist = min(0.75, n1 * hm * 0.72)
                r = r * (1.0 - mist) + 232.0 * mist
                g = g * (1.0 - mist) + 238.0 * mist
                b = b * (1.0 - mist) + 245.0 * mist

            elif effect_id == "vfx_cloud_atmo_snowfall":
                r, g, b = sample(src, u, v)
                snow = 0.0
                for sc, sp_y, wn in ((8.0, 1.5, 0.35), (14.0, 0.9, 0.2)):
                    px = u * sc + sin(v * sc * 0.7 + t) * wn
                    py = v * sc - phase * sc * sp_y
                    ix, iy = int(math.floor(px)), int(math.floor(py))
                    h = ((ix * 73 + iy * 151) & 255) / 255.0
                    if h < 0.42:
                        fx = px - ix - 0.5 - (((ix * 31 + iy * 17) & 63) / 63.0 - 0.5) * 0.5
                        fy = py - iy - 0.5 - (((ix * 43 + iy * 29) & 63) / 63.0 - 0.5) * 0.5
                        d = math.hypot(fx, fy)
                        if d < 0.18:
                            snow = max(snow, (1.0 - d / 0.18) * (1.0 if sc < 10 else 0.65))
                r = r * (1.0 - snow * 0.9) + 248.0 * snow * 0.9
                g = g * (1.0 - snow * 0.9) + 252.0 * snow * 0.9
                b = b * (1.0 - snow * 0.9) + 255.0 * snow * 0.9

            elif effect_id == "vfx_cloud_atmo_lens_rain":
                grid = 7.0
                sx = u * grid
                ci = int(math.floor(sx))
                cseed = ((ci * 53 + 17) % 100) / 100.0
                sy = v * grid - phase * (1.6 + cseed * 1.4) * grid
                ix, iy = ci, int(math.floor(sy))
                ex = 1.0 if ((ix * 47 + iy * 89) % 100) > 42 else 0.0
                fx = (sx - ix - 0.5) * 1.15
                fy = (sy - iy - 0.5) * 0.82
                d = math.hypot(fx, fy)
                mk = max(0.0, min(1.0, (0.28 - d) / 0.18)) * ex
                r, g, b = sample(src, u - fx * 0.055 * mk, v - fy * 0.055 * mk)
                sp = max(0.0, 1.0 - math.hypot(fx + 0.06, fy + 0.07) / 0.11) * mk * 115.0
                r, g, b = r + sp, g + sp, b + sp

            elif effect_id == "vfx_cloud_atmo_dust_motes":
                r, g, b = sample(src, u, v)
                mote = 0.0
                for sc, sp_y in ((5.5, 0.55), (9.5, 0.35)):
                    px = u * sc + sin(t * 0.6) * 0.35
                    py = v * sc + phase * sc * sp_y
                    ix, iy = int(math.floor(px)), int(math.floor(py))
                    h = ((ix * 67 + iy * 131) & 255) / 255.0
                    if h < 0.46:
                        fx = px - ix - 0.5 - sin(t + h * 12.0) * 0.25
                        fy = py - iy - 0.5 - cos(t + h * 19.0) * 0.25
                        d = math.hypot(fx, fy)
                        if d < 0.22:
                            tw = 0.5 + 0.5 * sin(t * 2.0 + h * 20.0)
                            mote += (1.0 - d / 0.22) * tw * (0.75 if sc < 7 else 0.5)
                mote = min(1.0, mote)
                r, g, b = r + 245.0 * mote * 0.72, g + 210.0 * mote * 0.72, b + 125.0 * mote * 0.72

            elif effect_id == "vfx_cloud_atmo_sunbeam":
                r, g, b = sample(src, u, v)
                dx_s, dy_s = u - 0.15, v + 0.08
                dist = math.hypot(dx_s, dy_s)
                ang = math.atan2(dy_s, dx_s)
                rays = max(0.0, 0.5 + 0.5 * sin(ang * 14.0 + t) * cos(ang * 7.0 - t * 0.5)) ** 1.6
                fall = max(0.0, min(1.0, (1.30 - dist) / 1.25))
                bm = rays * fall * 0.68
                r = 255.0 * (1.0 - (1.0 - r / 255.0) * (1.0 - bm * 1.0))
                g = 255.0 * (1.0 - (1.0 - g / 255.0) * (1.0 - bm * 0.85))
                b = 255.0 * (1.0 - (1.0 - b / 255.0) * (1.0 - bm * 0.52))

            else:
                r, g, b = sample(src, u, v)

            out[pos] = clamp255(r)
            out[pos + 1] = clamp255(g)
            out[pos + 2] = clamp255(b)
            pos += 3

    return bytes(out)


def enforce_exact_webp_frame_durations(webp_path: pathlib.Path, durations_ms: list[int]) -> None:
    data = bytearray(webp_path.read_bytes())
    target_total_ms = sum(durations_ms)
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise RuntimeError(f"Invalid WebP container: {webp_path}")
    pos = 12
    anmf_offsets: list[int] = []
    anmf_durs: list[int] = []
    while pos + 8 <= len(data):
        fourcc = bytes(data[pos : pos + 4])
        chunk_sz = int.from_bytes(data[pos + 4 : pos + 8], "little")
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
    if len(anmf_offsets) < 4:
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


def encode_animated_webp(frames: list[bytes], out_path: pathlib.Path) -> tuple[int, int]:
    header = f"P6\n{SIM_W} {SIM_H}\n255\n".encode("ascii")
    payload = b"".join(header + f for f in frames)
    for quality in (80, 74, 68, 62, 56, 50, 44, 38, 32, 26):
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "ppm", "-framerate", str(FPS), "-i", "-",
            "-c:v", "libwebp_anim", "-loop", "0",
            "-lossless", "0", "-q:v", str(quality),
            "-compression_level", "6", "-pix_fmt", "yuv420p",
            str(out_path),
        ]
        subprocess.run(cmd, input=payload, check=True)
        enforce_exact_webp_frame_durations(out_path, FRAME_DURATIONS_MS)
        size = out_path.stat().st_size
        if size <= MAX_PREVIEW_BYTES:
            return size, quality
    raise RuntimeError(f"Preview {out_path.name} exceeds {MAX_PREVIEW_BYTES} bytes ({out_path.stat().st_size})")


def main() -> int:
    if not VFX_MANIFEST.exists():
        print(f"ERROR: Missing manifest: {VFX_MANIFEST}", file=sys.stderr)
        return 1

    manifest = json.loads(VFX_MANIFEST.read_text(encoding="utf-8"))
    items = manifest.get("items", [])
    sample_cache: dict[pathlib.Path, bytes] = {}

    for item in items:
        eid = item["id"]
        sample_name = VFX_SAMPLE_MAP.get(eid)
        sample_path = (SAMPLES_DIR / sample_name) if sample_name else FALLBACK_REF_IMAGE
        if not sample_path.exists():
            sample_path = FALLBACK_REF_IMAGE
        if sample_path not in sample_cache:
            sample_cache[sample_path] = load_sample_rgb(sample_path, SIM_W, SIM_H)
        src_rgb = sample_cache[sample_path]

        out_rel = item["previewPath"]
        out_path = REPO_ROOT / out_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)

        force_all = "--force" in sys.argv
        if not force_all and out_path.exists() and 0 < out_path.stat().st_size <= MAX_PREVIEW_BYTES:
            size = out_path.stat().st_size
            item["previewSizeBytes"] = size
            print(f"  [KEEP] {eid}: {size}B (existing valid preview preserved)")
            continue
        frames = [render_frame(eid, src_rgb, i / NUM_FRAMES) for i in range(NUM_FRAMES)]
        size, used_q = encode_animated_webp(frames, out_path)
        item["previewSizeBytes"] = size
        print(f"  [WEBP] {eid} ({sample_path.stem}): {size}B q={used_q} ({NUM_FRAMES}f @ {FPS}fps, {OUT_SIZE}x{OUT_SIZE}, {TARGET_DURATION_MS}ms)")

    VFX_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: Generated {len(items)} Photographic Animated WebP VFX previews (all <= {MAX_PREVIEW_BYTES} bytes, {TARGET_DURATION_MS}ms).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
