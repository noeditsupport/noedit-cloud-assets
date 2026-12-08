#!/usr/bin/env python3
"""NoEdit Cloud Assets — Pure-Stdlib + ImageMagick + FFmpeg Animated WebP VFX Preview Generator."""
from __future__ import annotations

import json
import math
import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
REF_IMAGE = REPO_ROOT / "tools" / "assets" / "vfx_reference_frame.png"
VFX_MANIFEST = REPO_ROOT / "sections" / "vfx.json"
MAX_PREVIEW_BYTES = 25_600

SIM_W = 80
SIM_H = 80
OUT_SIZE = 128
NUM_FRAMES = 18
FPS = 12


def load_reference_rgb(w: int, h: int) -> bytes:
    proc = subprocess.run(
        ["convert", str(REF_IMAGE), "-resize", f"{w}x{h}!", "-depth", "8", "rgb:-"],
        check=True,
        capture_output=True,
    )
    data = proc.stdout
    if len(data) != w * h * 3:
        raise RuntimeError(f"Unexpected RGB size: {len(data)}")
    return data


def clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def clamp255(v: float) -> int:
    iv = int(v)
    return 0 if iv < 0 else (255 if iv > 255 else iv)


def sample_rgb(src: bytes, u: float, v: float) -> tuple[int, int, int]:
    x = int(clamp01(u) * (SIM_W - 1))
    y = int(clamp01(v) * (SIM_H - 1))
    idx = (y * SIM_W + x) * 3
    return src[idx], src[idx + 1], src[idx + 2]


def render_frame(effect_id: str, src: bytes, phase: float) -> bytes:
    # phase in [0, 1) -> seamless 2*pi periodic loop
    ang = phase * 2.0 * math.pi
    out = bytearray(SIM_W * SIM_H * 3)
    inv_w = 1.0 / (SIM_W - 1)
    inv_h = 1.0 / (SIM_H - 1)
    sin = math.sin
    cos = math.cos
    exp = math.exp
    atan2 = math.atan2
    sqrt = math.sqrt

    s1 = sin(ang)
    c1 = cos(ang)
    s2 = sin(ang * 2.0)
    c2 = cos(ang * 2.0)

    pos = 0
    for y in range(SIM_H):
        v = y * inv_h
        dy_c = v - 0.5
        for x in range(SIM_W):
            u = x * inv_w
            dx_c = u - 0.5

            if effect_id == "vfx_cloud_handheld_cinema":
                a = 0.055 * s1
                ca, sa = cos(a), sin(a)
                pu, pv = dx_c * 0.88, dy_c * 0.88
                ru = pu * ca - pv * sa + 0.5 + 0.032 * s1 + 0.014 * s2
                rv = pu * sa + pv * ca + 0.5 + 0.028 * c1
                r, g, b = sample_rgb(src, ru, rv)

            elif effect_id == "vfx_cloud_whip_zoom_pulse":
                pulse = (0.5 - 0.5 * c1) ** 2.2
                z = 1.0 - 0.28 * pulse
                ru = dx_c * z + 0.5
                rv = dy_c * z + 0.5
                r1, g1, b1 = sample_rgb(src, ru, rv)
                r2, g2, b2 = sample_rgb(src, dx_c * (z + 0.06 * pulse) + 0.5, dy_c * (z + 0.06 * pulse) + 0.5)
                r = (r1 * 2 + r2) // 3
                g = (g1 * 2 + g2) // 3
                b = (b1 * 2 + b2) // 3

            elif effect_id == "vfx_cloud_dutch_drift":
                a = 0.22 * s1
                ca, sa = cos(a), sin(a)
                pu, pv = dx_c * 0.74, dy_c * 0.74
                ru = pu * ca - pv * sa + 0.5
                rv = pu * sa + pv * ca + 0.5
                r, g, b = sample_rgb(src, ru, rv)
                vig = clamp01(1.0 - max(0.0, sqrt(dx_c * dx_c + dy_c * dy_c) - 0.32) * 1.1)
                r, g, b = int(r * vig), int(g * vig), int(b * vig)

            elif effect_id == "vfx_cloud_datamosh_slice":
                band = int(v * 14.0)
                step_t = int(phase * 6.0)
                h = sin(band * 12.9898 + step_t * 78.233) * 43758.5453
                h = h - math.floor(h)
                shift = (h - 0.5) * 0.22 if h > 0.52 else 0.0
                ch = 0.028 if h > 0.52 else 0.0
                bu = (u + shift) % 1.0
                r = sample_rgb(src, bu + ch, v)[0]
                g = sample_rgb(src, bu, v)[1]
                b = sample_rgb(src, bu - ch, v)[2]

            elif effect_id == "vfx_cloud_cyber_rgb_drift":
                sp = 0.032
                du, dv = c1 * sp, s1 * sp
                r = sample_rgb(src, u + du, v + dv)[0]
                g = sample_rgb(src, u, v)[1]
                b = sample_rgb(src, u - du, v - dv)[2]
                scan = 0.5 + 0.5 * sin(v * 70.0 + ang)
                r = clamp255(r + 12 * scan)
                g = clamp255(g + 26 * scan)
                b = clamp255(b + 38 * scan)

            elif effect_id == "vfx_cloud_crt_phosphor_warp":
                px, py = u * 2.0 - 1.0, v * 2.0 - 1.0
                r2 = px * px + py * py
                wx = (px * (1.0 + 0.26 * r2)) * 0.5 + 0.5 + 0.004 * sin(ang * 2.0 + v * 14.0)
                wy = (py * (1.0 + 0.26 * r2)) * 0.5 + 0.5
                if 0.0 <= wx <= 1.0 and 0.0 <= wy <= 1.0:
                    r = sample_rgb(src, wx + 0.008, wy)[0]
                    g = sample_rgb(src, wx, wy)[1]
                    b = sample_rgb(src, wx - 0.008, wy)[2]
                    sl = 0.72 + 0.28 * (0.5 + 0.5 * sin(wy * 110.0))
                    r, g, b = int(r * sl), int(g * sl), int(b * sl)
                else:
                    r, g, b = 8, 10, 14

            elif effect_id == "vfx_cloud_anamorphic_flare":
                r, g, b = sample_rgb(src, u, v)
                shimmer = 0.8 + 0.2 * s1
                band_y = exp(-((v - 0.42) * (v - 0.42)) / 0.012)
                s_col = sample_rgb(src, clamp01(u + 0.14 * s1), v)
                hi = max(0.0, (s_col[0] * 0.3 + s_col[1] * 0.59 + s_col[2] * 0.11) / 255.0 - 0.45)
                flare = (band_y * 0.75 + hi * 0.85) * shimmer
                r = clamp255(r + flare * 85)
                g = clamp255(g + flare * 165)
                b = clamp255(b + flare * 255)

            elif effect_id == "vfx_cloud_prism_leak":
                r, g, b = sample_rgb(src, u, v)
                c1u, c1v = 0.2 + 0.6 * (0.5 + 0.5 * s1), 0.3 + 0.4 * (0.5 + 0.5 * c1)
                c2u, c2v = 0.8 - 0.6 * (0.5 + 0.5 * c1), 0.7 - 0.4 * (0.5 + 0.5 * s1)
                g1 = exp(-((u - c1u) ** 2 + (v - c1v) ** 2) / 0.12)
                g2 = exp(-((u - c2u) ** 2 + (v - c2v) ** 2) / 0.14)
                lr = clamp01(g1 * 0.95 + g2 * 0.35)
                lg = clamp01(g1 * 0.42 + g2 * 0.65)
                lb = clamp01(g1 * 0.18 + g2 * 0.95)
                r = clamp255(255.0 * (1.0 - (1.0 - r / 255.0) * (1.0 - lr * 0.78)))
                g = clamp255(255.0 * (1.0 - (1.0 - g / 255.0) * (1.0 - lg * 0.78)))
                b = clamp255(255.0 * (1.0 - (1.0 - b / 255.0) * (1.0 - lb * 0.78)))

            elif effect_id == "vfx_cloud_dreamy_mist":
                sp = 0.022 * (0.85 + 0.15 * s1)
                r0, g0, b0 = sample_rgb(src, u, v)
                r1, g1, b1 = sample_rgb(src, u + sp, v)
                r2, g2, b2 = sample_rgb(src, u - sp, v)
                r3, g3, b3 = sample_rgb(src, u, v + sp)
                r4, g4, b4 = sample_rgb(src, u, v - sp)
                gr = (r1 + r2 + r3 + r4) * 0.25
                gg = (g1 + g2 + g3 + g4) * 0.25
                gb = (b1 + b2 + b3 + b4) * 0.25
                r = clamp255(r0 * 0.58 + gr * 0.62 + 12)
                g = clamp255(g0 * 0.58 + gg * 0.58 + 10)
                b = clamp255(b0 * 0.58 + gb * 0.52 + 8)

            elif effect_id == "vfx_cloud_super8_kodak":
                flick = 0.92 + 0.12 * s2
                r, g, b = sample_rgb(src, u, v + 0.008 * s1)
                gn = (((x * 37 + y * 91 + int(phase * 18) * 53) % 31) - 15) * 1.4
                r = clamp255((r * 1.12 + 18 + gn) * flick)
                g = clamp255((g * 1.02 + 12 + gn) * flick)
                b = clamp255((b * 0.84 + 8 + gn) * flick)
                edge = max(abs(dx_c), abs(dy_c))
                if edge > 0.42:
                    m = clamp01(1.0 - (edge - 0.42) * 9.0)
                    r, g, b = int(r * m), int(g * m), int(b * m)

            elif effect_id == "vfx_cloud_projector_weave":
                wy = 0.016 * s1 + 0.008 * c2
                r, g, b = sample_rgb(src, u + 0.006 * c1, v + wy)
                lamp = 0.90 + 0.14 * sin(ang * 3.0)
                sx = (phase * 1.7 + 0.23) % 1.0
                sc = 115 if abs(u - sx) < 0.012 else 0
                r = clamp255(r * lamp + sc)
                g = clamp255(g * lamp + sc)
                b = clamp255(b * lamp + sc)

            elif effect_id == "vfx_cloud_vintage_vignette_burn":
                r, g, b = sample_rgb(src, u, v)
                a = atan2(dy_c, dx_c)
                dist = sqrt(dx_c * dx_c + dy_c * dy_c) + 0.055 * sin(a * 4.0 + ang)
                burn = clamp01((dist - 0.34) / 0.26)
                r = clamp255(r * (1.0 - burn * 0.35) + 245 * burn * 0.88)
                g = clamp255(g * (1.0 - burn * 0.55) + 105 * burn * 0.78)
                b = clamp255(b * (1.0 - burn * 0.75) + 20 * burn * 0.55)

            elif effect_id == "vfx_cloud_liquid_ripple":
                w1 = sin(v * 16.0 + ang) + cos(u * 14.0 - ang)
                w2 = cos((u + v) * 12.0 + ang)
                ru = u + w1 * 0.022
                rv = v + w2 * 0.022
                r, g, b = sample_rgb(src, ru, rv)
                spec = max(0.0, w1 * 0.5) ** 4 * 55.0
                r, g, b = clamp255(r + spec * 0.85), clamp255(g + spec * 0.95), clamp255(b + spec)

            elif effect_id == "vfx_cloud_fisheye_dome":
                px, py = u * 2.0 - 1.0, v * 2.0 - 1.0
                rad = sqrt(px * px + py * py)
                dome = 0.85 + 0.25 * s1
                fac = 1.0 / (1.0 + dome * rad * rad)
                fu, fv = px * fac * 0.5 + 0.5, py * fac * 0.5 + 0.5
                ca = 0.018 * rad
                r = sample_rgb(src, fu + ca * px, fv + ca * py)[0]
                g = sample_rgb(src, fu, fv)[1]
                b = sample_rgb(src, fu - ca * px, fv - ca * py)[2]

            elif effect_id == "vfx_cloud_kaleido_pulse":
                rad = sqrt(dx_c * dx_c + dy_c * dy_c) * 1.1
                a = atan2(dy_c, dx_c) + ang * 0.5
                sec = 2.0 * math.pi / 6.0
                a = a % sec
                a = abs(a - sec * 0.5)
                ku = cos(a) * rad + 0.5
                kv = sin(a) * rad + 0.5
                r, g, b = sample_rgb(src, ku, kv)

            else:
                r, g, b = sample_rgb(src, u, v)

            out[pos] = r
            out[pos + 1] = g
            out[pos + 2] = b
            pos += 3

    return bytes(out)


def encode_animated_webp(frames: list[bytes], out_path: pathlib.Path) -> int:
    header = f"P6\n{SIM_W} {SIM_H}\n255\n".encode("ascii")
    payload = b"".join(header + f for f in frames)

    attempts = [
        (58, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (44, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (32, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (22, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (16, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (10, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear"),
        (8, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear,gblur=sigma=0.6"),
        (4, f"scale={OUT_SIZE}:{OUT_SIZE}:flags=bilinear,gblur=sigma=0.8"),
    ]
    for quality, vf in attempts:
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "ppm", "-framerate", str(FPS), "-i", "-",
            "-vf", vf,
            "-c:v", "libwebp_anim", "-loop", "0",
            "-lossless", "0", "-q:v", str(quality),
            "-compression_level", "6", "-preset", "photo",
            str(out_path),
        ]
        subprocess.run(cmd, input=payload, check=True)
        size = out_path.stat().st_size
        if size <= MAX_PREVIEW_BYTES:
            return size

    raise RuntimeError(f"Preview {out_path.name} exceeds {MAX_PREVIEW_BYTES} bytes ({out_path.stat().st_size})")


def main() -> int:
    if not REF_IMAGE.exists():
        print(f"ERROR: Missing reference frame: {REF_IMAGE}", file=sys.stderr)
        return 1
    if not VFX_MANIFEST.exists():
        print(f"ERROR: Missing manifest: {VFX_MANIFEST}", file=sys.stderr)
        return 1

    src_rgb = load_reference_rgb(SIM_W, SIM_H)
    manifest = json.loads(VFX_MANIFEST.read_text(encoding="utf-8"))
    items = manifest.get("items", [])

    for item in items:
        eid = item["id"]
        out_rel = item["previewPath"]
        out_path = REPO_ROOT / out_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        frames = [render_frame(eid, src_rgb, i / NUM_FRAMES) for i in range(NUM_FRAMES)]
        size = encode_animated_webp(frames, out_path)
        item["previewSizeBytes"] = size
        print(f"  [WEBP] {eid}: {size} bytes ({NUM_FRAMES}f @ {FPS}fps, {OUT_SIZE}x{OUT_SIZE})")

    VFX_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: Generated {len(items)} Animated WebP previews (all <= {MAX_PREVIEW_BYTES} bytes).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
