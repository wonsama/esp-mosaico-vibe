#!/usr/bin/env python3
"""Mode B helper: Extract pixel-accurate anidot sprite(s) and palette from reference image(s).

Uses border-connected flood fill (or alpha channel) to isolate the foreground subject
without punching holes into internal white details (eyes, teeth, white ears), tight-crops
the subject, resamples cleanly to pixel-art dimensions, quantizes to <= N palette colors,
and emits an anidot v1 sprite fragment JSON ready for Mode B+A LLM assembly.

Requires Pillow and numpy (e.g. /Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python).
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys
from typing import Any

PALETTE_KEYS = list("123456789ABCDEFG")


def _require_imaging():
    try:
        import numpy as np
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Pillow and numpy are required for Mode B image extraction. "
            "Run with the ESP-IDF Python venv (/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python) "
            "or install them via `pip install pillow numpy`."
        ) from exc
    return np, Image


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def _build_background_mask(
    rgba_arr: Any,
    bg_mode: str,
    bg_tolerance: float,
    np: Any,
) -> tuple[Any, tuple[int, int, int] | None]:
    """Return boolean mask where True = background/transparent pixel, plus dominant bg RGB."""
    h, w, _ = rgba_arr.shape
    alpha = rgba_arr[:, :, 3]
    rgb = rgba_arr[:, :, :3].astype(np.float32)

    alpha_bg = alpha < 128
    alpha_bg_ratio = float(alpha_bg.mean())

    mode = bg_mode
    if mode == "auto":
        mode = "alpha" if alpha_bg_ratio >= 0.02 else "corner"

    if mode == "none":
        return np.zeros((h, w), dtype=bool), None

    if mode == "alpha":
        return alpha_bg, None

    # 'corner': border-connected BFS flood fill starting from edge pixels matching border color
    corners = [
        rgb[0, 0],
        rgb[0, w - 1],
        rgb[h - 1, 0],
        rgb[h - 1, w - 1],
    ]
    # Pick median corner RGB as primary background reference
    bg_ref = np.median(np.stack(corners, axis=0), axis=0)
    bg_rgb = (int(round(bg_ref[0])), int(round(bg_ref[1])), int(round(bg_ref[2])))

    dist = np.linalg.norm(rgb - bg_ref[None, None, :], axis=2)
    candidate = (dist <= bg_tolerance) | alpha_bg

    visited = np.zeros((h, w), dtype=bool)
    queue: collections.deque[tuple[int, int]] = collections.deque()

    # Seed from all 4 image borders where pixel matches background candidate
    for x in range(w):
        for y in (0, h - 1):
            if candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))

    while queue:
        cy, cx = queue.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and candidate[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    return visited, bg_rgb


def _parse_wh(text: str) -> tuple[int, int]:
    parts = text.lower().replace("*", "x").split("x")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"Expected WxH (e.g. 32x32), got {text!r}")
    w, h = int(parts[0]), int(parts[1])
    if not (1 <= w <= 48 and 1 <= h <= 48):
        raise argparse.ArgumentTypeError("Width and height must be in 1..48.")
    return w, h


def extract_sprite_from_images(
    image_paths: list[pathlib.Path],
    sprite_id: str = "hero",
    size: tuple[int, int] | None = None,
    max_size: tuple[int, int] = (34, 34),
    max_colors: int = 10,
    bg_mode: str = "auto",
    bg_tolerance: float = 34.0,
    crop_bbox: bool = True,
    key_offset: int = 0,
) -> dict[str, Any]:
    """Extract a multi-frame anidot sprite and shared palette from 1+ reference images."""
    np, Image = _require_imaging()

    if not image_paths:
        raise ValueError("At least one image path is required.")
    if not (1 <= max_colors <= len(PALETTE_KEYS) - key_offset):
        raise ValueError(
            f"max_colors={max_colors} exceeds remaining palette key slots ({len(PALETTE_KEYS) - key_offset})."
        )

    processed_rgba: list[Any] = []
    suggested_bg: str | None = None

    for path in image_paths:
        img = Image.open(path).convert("RGBA")
        arr = np.array(img)
        bg_mask, bg_rgb = _build_background_mask(arr, bg_mode=bg_mode, bg_tolerance=bg_tolerance, np=np)
        if suggested_bg is None and bg_rgb is not None:
            suggested_bg = _rgb_to_hex(bg_rgb)

        fg_mask = ~bg_mask
        arr_clean = arr.copy()
        arr_clean[bg_mask, 3] = 0
        arr_clean[fg_mask, 3] = 255

        if crop_bbox and bool(fg_mask.any()):
            ys, xs = np.where(fg_mask)
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            arr_clean = arr_clean[y0:y1, x0:x1]

        processed_rgba.append(Image.fromarray(arr_clean, mode="RGBA"))

    # Determine target sprite WxH
    if size is not None:
        tw, th = size
    else:
        src_w, src_h = processed_rgba[0].size
        mw, mh = max_size
        scale = min(mw / max(1, src_w), mh / max(1, src_h))
        tw = max(4, min(mw, int(round(src_w * scale))))
        th = max(4, min(mh, int(round(src_h * scale))))

    # Downsample each frame preserving crisp edges (BOX averaging for RGB, alpha threshold >= 110)
    downsampled: list[Any] = []
    fg_pixels_list: list[Any] = []
    for img in processed_rgba:
        # Fit into tw x th centered while preserving aspect ratio
        sw, sh = img.size
        scale = min(tw / max(1, sw), th / max(1, sh))
        rw = max(1, min(tw, int(round(sw * scale))))
        rh = max(1, min(th, int(round(sh * scale))))
        resized = img.resize((rw, rh), resample=Image.Resampling.BOX)

        canvas_img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ox = (tw - rw) // 2
        oy = (th - rh) // 2
        canvas_img.paste(resized, (ox, oy))
        arr = np.array(canvas_img)
        downsampled.append(arr)

        fg = arr[:, :, 3] >= 110
        if bool(fg.any()):
            fg_pixels_list.append(arr[fg, :3])

    if not fg_pixels_list:
        raise RuntimeError("No foreground pixels detected after background removal. Try --bg-mode none.")

    # Build a combined strip of foreground pixels and quantize once via Pillow MEDIANCUT
    all_fg_rgb = np.concatenate(fg_pixels_list, axis=0)  # (N, 3)
    strip_img = Image.fromarray(all_fg_rgb.reshape(1, -1, 3).astype(np.uint8), mode="RGB")
    quant_img = strip_img.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

    raw_pal = quant_img.getpalette() or []
    flat_indices = np.asarray(quant_img).ravel().tolist()
    counts = collections.Counter(flat_indices)
    used_indices = sorted(counts.keys(), key=lambda idx: -counts[idx])

    palette: dict[str, str] = {}
    palette_rgbs: list[tuple[str, tuple[int, int, int]]] = []
    for slot_i, pal_idx in enumerate(used_indices[:max_colors]):
        key = PALETTE_KEYS[key_offset + slot_i]
        rgb = (raw_pal[pal_idx * 3], raw_pal[pal_idx * 3 + 1], raw_pal[pal_idx * 3 + 2])
        palette[key] = _rgb_to_hex(rgb)
        palette_rgbs.append((key, rgb))

    pal_matrix = np.array([rgb for _, rgb in palette_rgbs], dtype=np.float32)  # (K, 3)
    pal_keys = [k for k, _ in palette_rgbs]

    # Map every downsampled frame onto nearest palette key (or '.' if transparent)
    frames: list[list[str]] = []
    for arr in downsampled:
        rows: list[str] = []
        for y in range(th):
            row_chars: list[str] = []
            for x in range(tw):
                if arr[y, x, 3] < 110:
                    row_chars.append(".")
                else:
                    pix = arr[y, x, :3].astype(np.float32)
                    dists = np.sum((pal_matrix - pix) ** 2, axis=1)
                    nearest = int(np.argmin(dists))
                    row_chars.append(pal_keys[nearest])
            rows.append("".join(row_chars))
        frames.append(rows)

    return {
        "palette": palette,
        "object": {
            "id": sprite_id,
            "type": "sprite",
            "size": [tw, th],
            "frames": frames,
        },
        "suggested_bg_color": suggested_bg,
        "reserved_keys_used": pal_keys,
        "remaining_palette_keys": PALETTE_KEYS[key_offset + len(pal_keys) :],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract an anidot v1 sprite fragment + palette from 1+ reference images."
    )
    parser.add_argument("--image", "-i", nargs="+", required=True, type=pathlib.Path, help="Reference image path(s).")
    parser.add_argument("--id", default="hero", help="Sprite object id (default: hero).")
    parser.add_argument("--size", type=_parse_wh, default=None, help="Exact target WxH (e.g. 34x34).")
    parser.add_argument("--max-size", type=_parse_wh, default=(34, 34), help="Max WxH when --size is omitted (default: 34x34).")
    parser.add_argument("--max-colors", type=int, default=10, help="Max quantized colors (default: 10, leaving slots for bg/effects).")
    parser.add_argument("--bg-mode", choices=("auto", "alpha", "corner", "none"), default="auto", help="Background transparency mode.")
    parser.add_argument("--bg-tolerance", type=float, default=34.0, help="RGB distance tolerance for corner flood-fill (default: 34).")
    parser.add_argument("--no-crop", action="store_true", help="Disable automatic foreground bounding-box crop.")
    parser.add_argument("--out", "-o", type=pathlib.Path, default=None, help="Write sprite fragment JSON to file.")
    parser.add_argument("--ascii", action="store_true", help="Print extracted frame 0 ASCII art.")
    args = parser.parse_args()

    try:
        fragment = extract_sprite_from_images(
            image_paths=args.image,
            sprite_id=args.id,
            size=args.size,
            max_size=args.max_size,
            max_colors=args.max_colors,
            bg_mode=args.bg_mode,
            bg_tolerance=args.bg_tolerance,
            crop_bbox=not args.no_crop,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(fragment, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print(
            f"Extracted sprite '{args.id}' ({fragment['object']['size'][0]}x{fragment['object']['size'][1]}, "
            f"frames={len(fragment['object']['frames'])}, colors={len(fragment['palette'])}) -> {args.out}"
        )
    else:
        print(text)

    if args.ascii:
        print("\n--- Extracted Frame 0 ASCII ---")
        print("\n".join(fragment["object"]["frames"][0]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
