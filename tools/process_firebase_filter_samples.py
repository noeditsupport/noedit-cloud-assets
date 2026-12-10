#!/usr/bin/env python3
"""
NoEdit Cloud Assets — Firebase Storage Filter Sample Processor & Scoped Cleanup Tool.
Uses ONLY Python 3 stdlib + openssl + ImageMagick `convert` (zero pip dependencies).
- Downloads ONLY img/Pictures_to_use.zip from khawlani-noedit.firebasestorage.app into an isolated /tmp work dir.
- Decodes Windows Arabic CP720 ZIP entries when UTF-8 flag is unset.
- Deduplicates identical files via SHA-256 -> 18 unique real photographs.
- Compresses each to crisp 256x256 WebP (Lanczos + subtle unsharp, <= 50 KB) under tools/assets/filter_samples/.
- Removes the 7 legacy synthetic PNG samples.
- Supports --cleanup-firebase with strict prefix guard (ONLY deletes img/ objects).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict

BUCKET = "khawlani-noedit.firebasestorage.app"
ZIP_OBJECT = "img/Pictures_to_use.zip"
MAX_SAMPLE_BYTES = 51_200  # 50 KB hard cap
SAMPLE_DIM = 256

LEGACY_SYNTHETIC_PNGS = (
    "bw_contrast.png",
    "cafe_warm.png",
    "golden_sunset.png",
    "nature_emerald.png",
    "night_neon.png",
    "portrait_natural.png",
    "urban_street.png",
)

# Priority order ensures Cinema keeps its 3 photos while Vintage gets its 2 unique photos
FOLDER_MAP = [
    ("هادئ واخرى", "calm_portrait"),
    ("Cinema and old cinema", "cinema_scene"),
    ("Pictures of nature and beaches", "nature_beach"),
    ("سايبرنيك ونيون", "night_neon"),
    ("Vintage and classic", "vintage_classic"),
]


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def get_oauth_token(sa_key_path: pathlib.Path, scope: str) -> str:
    sa = json.loads(sa_key_path.read_text("utf-8"))
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode())
    claim = b64url(json.dumps({
        "iss": sa["client_email"],
        "scope": scope,
        "aud": sa["token_uri"],
        "iat": now,
        "exp": now + 3600,
    }, separators=(",", ":")).encode())
    signing_input = f"{header}.{claim}".encode("ascii")

    with tempfile.NamedTemporaryFile("w", delete=False) as kf:
        kf.write(sa["private_key"])
        key_file = kf.name
    try:
        sig = subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", key_file], input=signing_input)
    finally:
        os.unlink(key_file)

    assertion = f"{header}.{claim}.{b64url(sig)}"
    req = urllib.request.Request(
        sa["token_uri"],
        data=urllib.parse.urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion,
        }).encode("ascii"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))["access_token"]


def list_img_objects(token: str) -> list[str]:
    url = f"https://storage.googleapis.com/storage/v1/b/{urllib.parse.quote(BUCKET, safe='')}/o?prefix=img/"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [it["name"] for it in data.get("items", []) if it.get("name")]


def cleanup_firebase_img_only(sa_key_path: pathlib.Path) -> int:
    token = get_oauth_token(sa_key_path, "https://www.googleapis.com/auth/devstorage.read_write")
    names = list_img_objects(token)
    # Delete nested files before the directory placeholder "img/"
    names.sort(key=lambda n: (n == "img/", -len(n), n))
    deleted = 0
    for obj_name in names:
        if not (obj_name == "img/" or obj_name.startswith("img/")):
            raise RuntimeError(f"SAFETY ABORT: Refusing to delete non-img object: {obj_name}")
        del_url = (
            f"https://storage.googleapis.com/storage/v1/b/"
            f"{urllib.parse.quote(BUCKET, safe='')}/o/{urllib.parse.quote(obj_name, safe='')}"
        )
        req = urllib.request.Request(del_url, method="DELETE", headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            if resp.status not in (200, 204):
                raise RuntimeError(f"Unexpected HTTP {resp.status} deleting {obj_name}")
        deleted += 1
        print(f"DELETED_FIREBASE_OBJECT={obj_name}")

    remaining = list_img_objects(token)
    print(f"FIREBASE_DELETED_COUNT={deleted} REMAINING_IMG_OBJECTS={len(remaining)}")
    if remaining:
        raise RuntimeError(f"Expected 0 remaining img/ objects, found: {remaining}")
    return 0


def decode_zip_member_name(info: zipfile.ZipInfo) -> str:
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437")
    try:
        return raw.decode("cp720")
    except Exception:
        return info.filename


def compress_to_webp(src_path: pathlib.Path, out_path: pathlib.Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (86, 82, 78, 74, 68):
        subprocess.run(
            [
                "convert", str(src_path),
                "-colorspace", "sRGB",
                "-filter", "Lanczos",
                "-resize", f"{SAMPLE_DIM}x{SAMPLE_DIM}^",
                "-gravity", "center",
                "-extent", f"{SAMPLE_DIM}x{SAMPLE_DIM}",
                "-unsharp", "0x0.65+0.55+0.02",
                "-strip",
                "-quality", str(quality),
                "-define", "webp:method=6",
                "-define", "webp:alpha-quality=0",
                str(out_path),
            ],
            check=True,
        )
        sz = out_path.stat().st_size
        if sz <= MAX_SAMPLE_BYTES:
            return sz
    raise RuntimeError(f"Sample {out_path.name} exceeded {MAX_SAMPLE_BYTES} bytes ({out_path.stat().st_size})")


def process_samples(sa_key_path: pathlib.Path, work_dir: pathlib.Path, samples_dir: pathlib.Path) -> int:
    work_dir.mkdir(parents=True, exist_ok=True)
    token = get_oauth_token(sa_key_path, "https://www.googleapis.com/auth/devstorage.read_only")
    zip_path = work_dir / "Pictures_to_use.zip"
    dl_url = (
        f"https://storage.googleapis.com/storage/v1/b/"
        f"{urllib.parse.quote(BUCKET, safe='')}/o/{urllib.parse.quote(ZIP_OBJECT, safe='')}?alt=media"
    )
    req = urllib.request.Request(dl_url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=90) as resp, zip_path.open("wb") as out:
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            out.write(chunk)
    print(f"DOWNLOADED_ZIP_BYTES={zip_path.stat().st_size}")

    extract_dir = work_dir / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)

    folder_files: dict[str, list[tuple[str, pathlib.Path, str]]] = defaultdict(list)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            decoded = decode_zip_member_name(info)
            parts = [p for p in decoded.replace("\\", "/").split("/") if p]
            if any(p == "__MACOSX" or p.startswith(".") for p in parts):
                continue
            fname = parts[-1]
            if not fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                continue
            folder_name = parts[-2] if len(parts) >= 2 else ""
            raw_bytes = zf.read(info)
            digest = hashlib.sha256(raw_bytes).hexdigest()
            safe_tmp = extract_dir / f"{digest[:16]}_{fname}"
            safe_tmp.write_bytes(raw_bytes)
            folder_files[folder_name].append((fname, safe_tmp, digest))

    # Remove legacy synthetic PNGs
    removed_legacy = 0
    for old_name in LEGACY_SYNTHETIC_PNGS:
        old_file = samples_dir / old_name
        if old_file.exists():
            old_file.unlink()
            removed_legacy += 1

    seen_sha: set[str] = set()
    generated: list[tuple[str, int]] = []
    for folder_key, semantic_prefix in FOLDER_MAP:
        entries = sorted(folder_files.get(folder_key, []), key=lambda x: x[0])
        seq = 1
        for fname, tmp_file, digest in entries:
            if digest in seen_sha:
                continue
            seen_sha.add(digest)
            out_name = f"{semantic_prefix}_{seq:02d}.webp"
            out_path = samples_dir / out_name
            sz = compress_to_webp(tmp_file, out_path)
            generated.append((out_name, sz))
            seq += 1

    total_kb = sum(sz for _, sz in generated) / 1024.0
    max_b = max((sz for _, sz in generated), default=0)
    print(f"PROCESSED_SAMPLES={len(generated)} REMOVED_LEGACY={removed_legacy} MAX_SAMPLE_B={max_b} TOTAL_SAMPLES_KB={total_kb:.1f}")
    for name, sz in generated:
        print(f"  SAMPLE: {name} -> {sz} B ({sz/1024:.1f} KB)")
    if len(generated) != 18:
        raise RuntimeError(f"Expected 18 unique samples, produced {len(generated)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sa-key", required=True, type=pathlib.Path)
    parser.add_argument("--work-dir", default=pathlib.Path("/tmp/noedit_filter_build"), type=pathlib.Path)
    parser.add_argument("--cleanup-firebase", action="store_true")
    args = parser.parse_args()

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    samples_dir = repo_root / "tools" / "assets" / "filter_samples"
    if args.cleanup_firebase:
        return cleanup_firebase_img_only(args.sa_key)
    return process_samples(args.sa_key, args.work_dir, samples_dir)


if __name__ == "__main__":
    sys.exit(main())
