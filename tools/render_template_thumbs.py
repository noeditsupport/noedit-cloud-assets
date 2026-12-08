#!/usr/bin/env python3
"""NoEdit Cloud Assets — Automated Template WebP Thumbnail Generator (240x160 <= 15 KB).
Pure native ImageMagick (FreeType + libwebp, zero external rsvg/pip dependencies).
Renders real TTF fonts, multi-stop gradients, concentric strokes, drop shadows, neon glows,
curved arches, and all 5 background shapes (RECTANGLE, PILL, PER_LINE_ROUNDED, SPEECH_BUBBLE, RIBBON).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PAYLOADS_DIR = REPO_ROOT / "assets" / "templates" / "payloads"
PREVIEWS_DIR = REPO_ROOT / "assets" / "templates" / "previews"
FONTS_DIR = REPO_ROOT / "assets" / "fonts"
TEMPLATES_SEC_PATH = REPO_ROOT / "sections" / "templates.json"
MAX_WEBP_BYTES = 15_360


def argb_to_rgba_css(argb: str, extra_opacity: float = 1.0) -> str:
    s = (argb or "#FFFFFFFF").strip().lstrip("#")
    if len(s) == 6:
        r, g, b, a = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 1.0
    elif len(s) == 8:
        a = int(s[0:2], 16) / 255.0
        r, g, b = int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16)
    else:
        r, g, b, a = 255, 255, 255, 1.0
    final_a = max(0.0, min(1.0, a * extra_opacity))
    return f"rgba({r},{g},{b},{final_a:.3f})"


def argb_to_hex6(argb: str) -> str:
    s = (argb or "#FFFFFFFF").strip().lstrip("#")
    if len(s) == 8:
        return f"#{s[2:8]}"
    if len(s) == 6:
        return f"#{s}"
    return "#FFFFFF"


def render_single(payload: dict[str, Any], out_webp: pathlib.Path, tmp: pathlib.Path) -> int:
    w, h = 480, 320
    cx, cy = w // 2, h // 2
    tid = payload["id"]

    word = str(payload.get("previewWordEn") or payload.get("titleEn") or "TEXT").strip()
    typo = payload.get("typography") or {}
    if str(typo.get("textCase", "NONE")).upper() == "UPPERCASE":
        word = word.upper()

    fill = payload.get("fillStyle") or {}
    strokes = payload.get("strokes") or []
    shadow = payload.get("shadow") or {}
    bg = payload.get("background") or {}

    font_id = str(payload.get("fontFamily", "")).upper()
    font_path = FONTS_DIR / f"{font_id}.ttf"
    if not font_path.exists():
        fallback = FONTS_DIR / "CLOUD_MARKAZI_TEXT_BOLD.ttf"
        if not fallback.exists():
            t = sorted(FONTS_DIR.glob("*.ttf"))
            fallback = t[0] if t else font_path
        font_path = fallback
    font_args = ["-font", str(font_path)] if font_path.exists() else []

    pointsize = 76 if len(word) <= 5 else (62 if len(word) <= 7 else 50)
    ls = float(typo.get("letterSpacing", 0.0)) * pointsize * 0.45
    curve = float(typo.get("curveRadius", 0.0))

    base_png = tmp / f"{tid}_base.png"
    text_png = tmp / f"{tid}_text.png"
    mask_png = tmp / f"{tid}_mask.png"
    grad_png = tmp / f"{tid}_grad.png"

    # 1. Card radial background + optional smart background shape
    cmd_base = [
        "convert",
        "-size", f"{w}x{h}",
        "radial-gradient:#2A2A35-#15151B",
    ]
    if bool(bg.get("enabled")):
        b_op = float(bg.get("opacity", 100.0)) / 100.0
        b_col = argb_to_rgba_css(str(bg.get("colorHex", "#FF222222")), b_op)
        shape = str(bg.get("shape", "RECTANGLE")).upper()
        bw = min(408, max(210, len(word) * 34 + 92))
        bh = 104
        x1, y1 = (w - bw) // 2, (h - bh) // 2
        x2, y2 = x1 + bw, y1 + bh
        cmd_base += ["-fill", b_col, "-stroke", "none"]
        if shape == "PILL":
            cmd_base += ["-draw", f"roundrectangle {x1},{y1} {x2},{y2} 52,52"]
        elif shape == "RIBBON":
            pts = f"{x1-18},{y1} {x2+18},{y1} {x2},{cy} {x2+18},{y2} {x1-18},{y2} {x1},{cy}"
            cmd_base += ["-draw", f"polygon {pts}"]
        elif shape == "SPEECH_BUBBLE":
            tail = f"{cx-16},{y2-3} {cx+16},{y2-3} {cx-6},{y2+26}"
            cmd_base += ["-draw", f"roundrectangle {x1},{y1} {x2},{y2} 26,26", "-draw", f"polygon {tail}"]
        elif shape == "PER_LINE_ROUNDED":
            rx = int(min(30, float(bg.get("cornerRadiusPercent", 40.0)) * 0.55))
            cmd_base += ["-draw", f"roundrectangle {x1+8},{y1+4} {x2-8},{y2-4} {rx},{rx}"]
        else:
            rx = int(min(28, float(bg.get("cornerRadiusPercent", 16.0)) * 0.45))
            cmd_base += ["-draw", f"roundrectangle {x1},{y1} {x2},{y2} {rx},{rx}"]

    cmd_base.append(str(base_png))
    subprocess.run(cmd_base, check=True)

    # 2. Render text composite layer (glow -> drop shadow -> outside-in strokes -> fill/gradient)
    text_common = font_args + ["-pointsize", str(pointsize), "-gravity", "Center"]
    if abs(ls) > 0.2:
        text_common += ["-kerning", f"{ls:.1f}"]

    cmd_text = ["convert", "-size", f"{w}x{h}", "xc:none"]

    # 2a. Neon Glow Pass
    glow_en = bool(shadow.get("glowEnabled")) and float(shadow.get("glowRadius", 0)) > 0
    if glow_en:
        g_col = argb_to_rgba_css(str(shadow.get("glowColorHex", "#FF00E5FF")), 0.92)
        g_blur = max(3.0, min(18.0, float(shadow.get("glowRadius", 12)) * 0.85))
        cmd_text += [
            "(", "-size", f"{w}x{h}", "xc:none", *text_common,
            "-fill", g_col, "-stroke", g_col, "-strokewidth", "6",
            "-annotate", "+0+0", word,
            "-blur", f"0x{g_blur:.1f}", ")",
            "-composite",
        ]

    # 2b. Drop Shadow Pass
    sh_en = bool(shadow.get("enabled")) and (
        float(shadow.get("blurRadius", 0)) > 0 or float(shadow.get("offsetX", 0)) != 0 or float(shadow.get("offsetY", 0)) != 0
    )
    if sh_en:
        s_col = argb_to_rgba_css(str(shadow.get("colorHex", "#CC000000")))
        s_blur = max(0.5, min(14.0, float(shadow.get("blurRadius", 6)) * 0.7))
        dx = int(round(float(shadow.get("offsetX", 0.0)) * 2.0))
        dy = int(round(float(shadow.get("offsetY", 4.0)) * 2.0))
        off = f"{dx:+d}{dy:+d}"
        cmd_text += [
            "(", "-size", f"{w}x{h}", "xc:none", *text_common,
            "-fill", s_col, "-stroke", s_col, "-strokewidth", "4",
            "-annotate", off, word,
            "-blur", f"0x{s_blur:.1f}", ")",
            "-composite",
        ]

    # 2c. Outside-In Concentric Multi-Strokes
    cum = []
    running = 0.0
    for st in strokes:
        w_u = float(st.get("widthUnits", 0.0))
        if w_u > 0:
            running += w_u
            cum.append((st, running))
    for st, eff_w in reversed(cum):
        st_op = float(st.get("opacity", 100.0)) / 100.0
        st_col = argb_to_rgba_css(str(st.get("colorHex", "#FF000000")), st_op)
        sw = max(2.0, eff_w * 4.0)
        cmd_text += [
            "(", "-size", f"{w}x{h}", "xc:none", *text_common,
            "-fill", "none", "-stroke", st_col, "-strokewidth", f"{sw:.1f}",
            "-annotate", "+0+0", word, ")",
            "-composite",
        ]

    # 2d. Fill Pass (Multi-Stop Gradient or Solid)
    is_grad = bool(fill.get("isGradient")) and len(fill.get("gradientColorHexes") or []) >= 2
    if is_grad:
        g_colors = [argb_to_hex6(str(c)) for c in fill.get("gradientColorHexes", [])]
        # Build vertical or angled multi-stop gradient strip then resize to w x h
        if len(g_colors) == 2:
            subprocess.run(["convert", "-size", f"{w}x{h}", f"gradient:{g_colors[0]}-{g_colors[1]}", str(grad_png)], check=True)
        else:
            half_h = h // 2
            subprocess.run([
                "convert",
                "(", "-size", f"{w}x{half_h}", f"gradient:{g_colors[0]}-{g_colors[1]}", ")",
                "(", "-size", f"{w}x{h - half_h}", f"gradient:{g_colors[1]}-{g_colors[-1]}", ")",
                "-append", str(grad_png),
            ], check=True)

        angle = float(fill.get("gradientAngleDeg", 90.0))
        if abs((angle % 360.0) - 90.0) > 15.0:
            rot = angle - 90.0
            subprocess.run([
                "convert", str(grad_png), "-virtual-pixel", "Edge",
                "-distort", "SRT", f"1.4,{rot:.1f}",
                "-gravity", "Center", "-crop", f"{w}x{h}+0+0", "+repage", str(grad_png),
            ], check=True)

        # Render white text mask and composite gradient inside mask
        subprocess.run([
            "convert", "-size", f"{w}x{h}", "xc:none", *text_common,
            "-fill", "white", "-stroke", "none", "-annotate", "+0+0", word, str(mask_png),
        ], check=True)
        cmd_text += [
            "(", str(grad_png), str(mask_png), "-alpha", "Off", "-compose", "CopyOpacity", "-composite", ")",
            "-compose", "Over", "-composite",
        ]
    else:
        solid_col = argb_to_rgba_css(str(fill.get("solidColorHex", "#FFFFFFFF")))
        cmd_text += [
            "(", "-size", f"{w}x{h}", "xc:none", *text_common,
            "-fill", solid_col, "-stroke", "none", "-annotate", "+0+0", word, ")",
            "-compose", "Over", "-composite",
        ]

    # Optional subtle arch effect when curveRadius != 0
    if abs(curve) > 0.05:
        arc_deg = int(max(18, min(42, abs(curve) * 110)))
        if curve > 0:
            cmd_text += ["-virtual-pixel", "transparent", "-distort", "Arc", str(arc_deg)]
        else:
            cmd_text += ["-rotate", "180", "-virtual-pixel", "transparent", "-distort", "Arc", str(arc_deg), "-rotate", "180"]
        cmd_text += ["-gravity", "Center", "-extent", f"{w}x{h}"]

    cmd_text.append(str(text_png))
    subprocess.run(cmd_text, check=True)

    # 3. Final composite over card background and encode 240x160 WebP <= 15 KB
    for quality in (82, 70, 56):
        subprocess.run([
            "convert", str(base_png), str(text_png),
            "-gravity", "Center", "-compose", "Over", "-composite",
            "-resize", "240x160!",
            "-quality", str(quality),
            "-define", "webp:method=6",
            str(out_webp),
        ], check=True)
        sz = out_webp.stat().st_size
        if sz <= MAX_WEBP_BYTES:
            return sz

    raise RuntimeError(f"Preview {out_webp.name} exceeded {MAX_WEBP_BYTES} bytes")


def render_all() -> int:
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    payload_files = sorted(PAYLOADS_DIR.glob("*.json"))
    if not payload_files:
        print("No template payloads found.", file=sys.stderr)
        return 1

    size_map: dict[str, int] = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        for pfile in payload_files:
            payload = json.loads(pfile.read_text(encoding="utf-8"))
            tid = payload["id"]
            out_webp = PREVIEWS_DIR / f"{tid}.webp"
            size_map[tid] = render_single(payload, out_webp, tmp)

    if TEMPLATES_SEC_PATH.exists():
        sec = json.loads(TEMPLATES_SEC_PATH.read_text(encoding="utf-8"))
        for item in sec.get("items", []):
            tid = item.get("id")
            if tid in size_map:
                item["previewPath"] = f"assets/templates/previews/{tid}.webp"
                item["previewSizeBytes"] = size_map[tid]
        TEMPLATES_SEC_PATH.write_text(json.dumps(sec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    max_sz = max(size_map.values())
    avg_sz = sum(size_map.values()) // len(size_map)
    print(f"OK: Rendered {len(size_map)} WebP thumbnails (240x160). avg={avg_sz}B, max={max_sz}B (limit={MAX_WEBP_BYTES}B).")
    return 0


if __name__ == "__main__":
    sys.exit(render_all())
