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

        frames = [render_frame(eid, src_rgb, i / NUM_FRAMES) for i in range(NUM_FRAMES)]
        size, used_q = encode_animated_webp(frames, out_path)
        item["previewSizeBytes"] = size
        print(f"  [WEBP] {eid} ({sample_path.stem}): {size}B q={used_q} ({NUM_FRAMES}f @ {FPS}fps, {OUT_SIZE}x{OUT_SIZE}, {TARGET_DURATION_MS}ms)")

    VFX_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: Generated {len(items)} Photographic Animated WebP VFX previews (all <= {MAX_PREVIEW_BYTES} bytes, {TARGET_DURATION_MS}ms).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
