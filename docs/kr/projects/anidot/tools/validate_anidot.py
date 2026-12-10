#!/usr/bin/env python3
"""Deterministic validator, auto-fixer, and ASCII previewer for anidot Scene JSON v1.

Rules match docs/kr/projects/anidot/anidot-spec.md and anidot-preview.html 1:1.
Uses only Python standard library so it runs in any Python 3.10+ environment.
"""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import re
import sys
from dataclasses import dataclass, field
from typing import Any

MCU_LIMITS = {
    "MAX_GRID_W": 48,
    "MAX_GRID_H": 48,
    "MAX_PALETTE": 16,
    "MAX_OBJECTS": 16,
    "MAX_FRAMES_PER_OBJECT": 96,
    "MAX_ACTORS": 32,
    "MAX_BEHAVIORS_PER_ACTOR": 6,
    "MAX_JSON_BYTES": 256 * 1024,
}

SUPPORTED_THEMES = {"color_matrix", "lcd_classic", "lcd_ice", "oled_neon"}
SUPPORTED_DOT_SHAPES = {"square", "round", "lcd_segment"}
SUPPORTED_BEHAVIORS = {"frame_cycle", "move", "bounce", "blink"}
SUPPORTED_MOVE_MODES = {"pingpong", "loop", "wrap", "clamp"}
SUPPORTED_BOUNCE_AXES = {"x", "y"}

CLOCK_ENUMS = {
    "position": {"1h", "5h", "7h", "11h", "center"},
    "size": {"sm", "md", "lg"},
    "background": {"opaque", "translucent", "transparent"},
    "frame": {"none", "style_1", "style_2", "style_3"},
    "format": {"12h", "24h"},
    "weekday_lang": {"en", "ko"},
}

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


@dataclass
class ValidationResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    minified_bytes: int = 0
    fixes_applied: list[str] = field(default_factory=list)


def minified_byte_length(scene: Any) -> int:
    return len(json.dumps(scene, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def auto_fix_scene(scene: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Apply safe, deterministic repairs for minor LLM formatting drift.

    Never invents missing structural sections; only repairs benign drift such as:
    - Uppercasing valid 6-digit hex colors
    - Padding/trimming sprite rows that differ from size[0] by <= 2 chars
    - Stripping accidental '.' or ' ' keys from palette
    - Pruning unused palette keys if palette exceeds MAX_PALETTE
    """
    fixed = copy.deepcopy(scene)
    notes: list[str] = []

    if not isinstance(fixed, dict):
        return fixed, notes

    if "schema_version" not in fixed:
        fixed["schema_version"] = 1
        notes.append("Added missing schema_version=1")

    palette = fixed.get("palette")
    if isinstance(palette, dict):
        for bad_key in (".", " "):
            if bad_key in palette:
                del palette[bad_key]
                notes.append(f"Removed reserved palette key {bad_key!r}")
        for k, v in list(palette.items()):
            if isinstance(v, str) and HEX_RE.match(v.strip()):
                up = v.strip().upper()
                if up != v:
                    palette[k] = up

    objects = fixed.get("objects")
    used_keys: set[str] = set()
    if isinstance(objects, list):
        for obj in objects:
            if not isinstance(obj, dict) or obj.get("type") != "sprite":
                continue
            size = obj.get("size")
            frames = obj.get("frames")
            if (
                isinstance(size, list)
                and len(size) == 2
                and all(isinstance(v, int) and v > 0 for v in size)
                and isinstance(frames, list)
            ):
                w, h = size
                for f_idx, frame in enumerate(frames):
                    if not isinstance(frame, list):
                        continue
                    for r_idx, row in enumerate(frame):
                        if not isinstance(row, str):
                            continue
                        diff = len(row) - w
                        if 0 < abs(diff) <= 2:
                            if diff < 0:
                                frame[r_idx] = row + ("." * (-diff))
                            else:
                                frame[r_idx] = row[:w]
                            notes.append(
                                f"Adjusted objects['{obj.get('id')}'].frames[{f_idx}][{r_idx}] length {len(row)}->{w}"
                            )
                        for ch in frame[r_idx]:
                            if ch not in (".", " "):
                                used_keys.add(ch)

    actors = fixed.get("actors")
    if isinstance(actors, list):
        for actor in actors:
            if isinstance(actor, dict) and isinstance(actor.get("palette_map"), dict):
                for dst in actor["palette_map"].values():
                    if isinstance(dst, str):
                        used_keys.add(dst)

    if isinstance(palette, dict) and len(palette) > MCU_LIMITS["MAX_PALETTE"]:
        pruned = [k for k in list(palette.keys()) if k not in used_keys]
        for k in pruned:
            if len(palette) <= MCU_LIMITS["MAX_PALETTE"]:
                break
            del palette[k]
            notes.append(f"Pruned unused palette key '{k}' to stay within {MCU_LIMITS['MAX_PALETTE']} colors")

    return fixed, notes


def validate_scene(scene: Any) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(scene, dict):
        return ValidationResult(ok=False, errors=["Root JSON must be an object."])

    byte_len = minified_byte_length(scene)
    if byte_len > MCU_LIMITS["MAX_JSON_BYTES"]:
        errors.append(
            f"Minified JSON size ({byte_len} B) exceeds MAX_JSON_BYTES ({MCU_LIMITS['MAX_JSON_BYTES']} B)."
        )

    if scene.get("schema_version") != 1:
        errors.append(f"schema_version must be 1 (got: {scene.get('schema_version')!r}).")

    if not isinstance(scene.get("id"), str) or not scene["id"].strip():
        errors.append("Missing or empty string field: id.")
    if not isinstance(scene.get("name"), str) or not scene["name"].strip():
        warnings.append("Missing or empty string field: name.")

    # canvas
    cv = scene.get("canvas")
    if not isinstance(cv, dict):
        errors.append("Missing canvas object.")
    else:
        for dim, limit_key in (("width", "MAX_GRID_W"), ("height", "MAX_GRID_H")):
            val = cv.get(dim)
            if not isinstance(val, int) or isinstance(val, bool) or val < 1 or val > MCU_LIMITS[limit_key]:
                errors.append(f"canvas.{dim} must be an integer in 1..{MCU_LIMITS[limit_key]} (got: {val!r}).")
        fps = cv.get("fps")
        if fps is not None and (not isinstance(fps, (int, float)) or isinstance(fps, bool) or fps <= 0 or fps > 60):
            errors.append(f"canvas.fps must be in 1..60 (got: {fps!r}).")
        theme = cv.get("theme")
        if theme is not None and theme not in SUPPORTED_THEMES:
            errors.append(f"canvas.theme={theme!r} not in {sorted(SUPPORTED_THEMES)}.")
        dot_shape = cv.get("dot_shape")
        if dot_shape is not None and dot_shape not in SUPPORTED_DOT_SHAPES:
            errors.append(f"canvas.dot_shape={dot_shape!r} not in {sorted(SUPPORTED_DOT_SHAPES)}.")
        for col_field in ("bg_color", "off_dot_color"):
            cval = cv.get(col_field)
            if cval is not None and (not isinstance(cval, str) or not HEX_RE.match(cval)):
                errors.append(f"canvas.{col_field}={cval!r} must be #RRGGBB.")

    # palette
    palette = scene.get("palette")
    valid_palette_keys: set[str] = set()
    if not isinstance(palette, dict):
        errors.append("Missing palette object.")
    else:
        if len(palette) > MCU_LIMITS["MAX_PALETTE"]:
            errors.append(f"palette has {len(palette)} entries (max {MCU_LIMITS['MAX_PALETTE']}).")
        for key, val in palette.items():
            if not isinstance(key, str) or len(key) != 1 or key in (".", " "):
                errors.append(f"palette key {key!r} must be a single character other than '.' or space.")
            else:
                valid_palette_keys.add(key)
            if not isinstance(val, str) or not HEX_RE.match(val):
                errors.append(f"palette[{key!r}]={val!r} must be #RRGGBB.")

    # objects
    object_map: dict[str, dict[str, Any]] = {}
    objects = scene.get("objects")
    if not isinstance(objects, list) or len(objects) == 0:
        errors.append("objects must be a non-empty array.")
    else:
        if len(objects) > MCU_LIMITS["MAX_OBJECTS"]:
            errors.append(f"objects count ({len(objects)}) exceeds max ({MCU_LIMITS['MAX_OBJECTS']}).")
        for idx, obj in enumerate(objects):
            if not isinstance(obj, dict):
                errors.append(f"objects[{idx}] must be an object.")
                continue
            oid = obj.get("id")
            if not isinstance(oid, str) or not oid.strip():
                errors.append(f"objects[{idx}].id is missing.")
                continue
            if oid in object_map:
                errors.append(f"Duplicate object id: {oid!r}.")
            object_map[oid] = obj

            if obj.get("type") != "sprite":
                errors.append(f"objects[{oid!r}].type={obj.get('type')!r} — v1 supports only 'sprite'.")
                continue

            size = obj.get("size")
            if (
                not isinstance(size, list)
                or len(size) != 2
                or not all(isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 48 for v in size)
            ):
                errors.append(f"objects[{oid!r}].size must be [w, h] integers in 1..48.")
                continue
            w, h = size

            frames = obj.get("frames")
            if not isinstance(frames, list) or len(frames) == 0:
                errors.append(f"objects[{oid!r}].frames must contain at least 1 frame.")
                continue
            if len(frames) > MCU_LIMITS["MAX_FRAMES_PER_OBJECT"]:
                errors.append(
                    f"objects[{oid!r}] frame count ({len(frames)}) exceeds max ({MCU_LIMITS['MAX_FRAMES_PER_OBJECT']})."
                )

            undefined_chars: set[str] = set()
            for f_idx, frame in enumerate(frames):
                if not isinstance(frame, list) or len(frame) != h:
                    errors.append(
                        f"objects[{oid!r}].frames[{f_idx}] row count ({len(frame) if isinstance(frame, list) else type(frame).__name__}) != size[1] ({h})."
                    )
                    continue
                for r_idx, row in enumerate(frame):
                    if not isinstance(row, str) or len(row) != w:
                        errors.append(
                            f"objects[{oid!r}].frames[{f_idx}][{r_idx}] length ({len(row) if isinstance(row, str) else type(row).__name__}) != size[0] ({w})."
                        )
                        continue
                    for ch in row:
                        if ch not in (".", " ") and ch not in valid_palette_keys:
                            undefined_chars.add(ch)
            if undefined_chars:
                errors.append(
                    f"objects[{oid!r}] uses undefined palette keys: {sorted(undefined_chars)}."
                )

    # actors
    actors = scene.get("actors")
    if not isinstance(actors, list):
        errors.append("Missing actors array.")
    else:
        if len(actors) > MCU_LIMITS["MAX_ACTORS"]:
            errors.append(f"actors count ({len(actors)}) exceeds max ({MCU_LIMITS['MAX_ACTORS']}).")
        for idx, actor in enumerate(actors):
            if not isinstance(actor, dict):
                errors.append(f"actors[{idx}] must be an object.")
                continue
            aid = actor.get("id", f"#{idx}")
            oid = actor.get("object_id")
            if not isinstance(oid, str) or oid not in object_map:
                errors.append(f"actors[{aid!r}].object_id={oid!r} does not exist in objects.")
            for coord in ("x", "y", "z"):
                val = actor.get(coord)
                if not isinstance(val, int) or isinstance(val, bool):
                    errors.append(f"actors[{aid!r}].{coord} must be an integer.")
            tint = actor.get("tint")
            if tint is not None and (not isinstance(tint, str) or not HEX_RE.match(tint)):
                errors.append(f"actors[{aid!r}].tint={tint!r} must be #RRGGBB.")
            pmap = actor.get("palette_map")
            if pmap is not None:
                if not isinstance(pmap, dict):
                    errors.append(f"actors[{aid!r}].palette_map must be an object.")
                else:
                    for src_k, dst_k in pmap.items():
                        if dst_k not in valid_palette_keys:
                            errors.append(
                                f"actors[{aid!r}].palette_map[{src_k!r}]={dst_k!r} not in palette."
                            )

            behaviors = actor.get("behaviors", [])
            if not isinstance(behaviors, list):
                errors.append(f"actors[{aid!r}].behaviors must be an array.")
            else:
                if len(behaviors) > MCU_LIMITS["MAX_BEHAVIORS_PER_ACTOR"]:
                    errors.append(
                        f"actors[{aid!r}] has {len(behaviors)} behaviors (max {MCU_LIMITS['MAX_BEHAVIORS_PER_ACTOR']})."
                    )
                for b_idx, beh in enumerate(behaviors):
                    if not isinstance(beh, dict) or beh.get("type") not in SUPPORTED_BEHAVIORS:
                        errors.append(
                            f"actors[{aid!r}].behaviors[{b_idx}].type={beh.get('type') if isinstance(beh, dict) else beh!r} not in {sorted(SUPPORTED_BEHAVIORS)}."
                        )
                        continue
                    btype = beh["type"]
                    if btype == "move" and "mode" in beh and beh["mode"] not in SUPPORTED_MOVE_MODES:
                        errors.append(f"actors[{aid!r}].behaviors[{b_idx}].mode={beh['mode']!r} invalid.")
                    if btype == "bounce" and "axis" in beh and beh["axis"] not in SUPPORTED_BOUNCE_AXES:
                        errors.append(f"actors[{aid!r}].behaviors[{b_idx}].axis={beh['axis']!r} invalid.")

    # clock (optional)
    clock = scene.get("clock")
    if clock is not None:
        if not isinstance(clock, dict):
            errors.append("clock must be an object.")
        else:
            for field_name, allowed in CLOCK_ENUMS.items():
                if field_name in clock and clock[field_name] not in allowed:
                    errors.append(f"clock.{field_name}={clock[field_name]!r} not in {sorted(allowed)}.")
            for str_field in ("time_format", "date_format"):
                if str_field in clock and (not isinstance(clock[str_field], str) or not clock[str_field].strip()):
                    errors.append(f"clock.{str_field} must be a non-empty string.")
            for col_field in ("bg_color", "text_color", "accent_color"):
                cval = clock.get(col_field)
                if cval is not None and (not isinstance(cval, str) or not HEX_RE.match(cval)):
                    errors.append(f"clock.{col_field}={cval!r} must be #RRGGBB or null.")

    return ValidationResult(
        ok=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        minified_bytes=byte_len,
    )


def render_ascii_frame0(scene: dict[str, Any]) -> str:
    cv = scene["canvas"]
    gw, gh = cv["width"], cv["height"]
    grid = [["." for _ in range(gw)] for _ in range(gh)]
    obj_map = {o["id"]: o for o in scene["objects"]}
    actors = sorted(enumerate(scene["actors"]), key=lambda pair: (pair[1].get("z", 0), pair[0]))
    for _, actor in actors:
        obj = obj_map.get(actor["object_id"])
        if not obj or obj.get("type") != "sprite":
            continue
        frame = obj["frames"][0]
        w, h = obj["size"]
        ax, ay = actor["x"], actor["y"]
        flip_x = bool(actor.get("flip_x"))
        flip_y = bool(actor.get("flip_y"))
        pmap = actor.get("palette_map") or {}
        for r in range(h):
            sr = (h - 1 - r) if flip_y else r
            row = frame[sr]
            for c in range(w):
                sc = (w - 1 - c) if flip_x else c
                ch = row[sc]
                if ch in (".", " "):
                    continue
                ch = pmap.get(ch, ch)
                gx, gy = ax + c, ay + r
                if 0 <= gx < gw and 0 <= gy < gh:
                    grid[gy][gx] = ch
    return "\n".join("".join(row) for row in grid)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an anidot Scene JSON v1 file.")
    parser.add_argument("json_file", type=pathlib.Path, help="Path to anidot scene JSON file.")
    parser.add_argument("--auto-fix", action="store_true", help="Apply safe auto-fixes before validating.")
    parser.add_argument("--write", action="store_true", help="Overwrite input file when --auto-fix makes changes.")
    parser.add_argument("--ascii", action="store_true", help="Print tick 0 ASCII composite preview.")
    args = parser.parse_args()

    try:
        scene = json.loads(args.json_file.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Failed to parse JSON: {exc}", file=sys.stderr)
        return 1

    fixes: list[str] = []
    if args.auto_fix and isinstance(scene, dict):
        scene, fixes = auto_fix_scene(scene)
        if fixes and args.write:
            args.json_file.write_text(
                json.dumps(scene, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    res = validate_scene(scene)
    res.fixes_applied = fixes

    if fixes:
        print(f"Auto-fixes applied ({len(fixes)}):")
        for note in fixes:
            print(f"  * {note}")

    if res.warnings:
        print(f"Warnings ({len(res.warnings)}):")
        for w in res.warnings:
            print(f"  ! {w}")

    if not res.ok:
        print(f"VALIDATION FAILED ({len(res.errors)} errors):", file=sys.stderr)
        for err in res.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"VALID: {scene.get('id')} ({scene['canvas']['width']}x{scene['canvas']['height']}, "
        f"objects={len(scene['objects'])}, actors={len(scene['actors'])}, "
        f"minified={res.minified_bytes} B / {MCU_LIMITS['MAX_JSON_BYTES']} B)"
    )

    if args.ascii:
        print("\n--- Tick 0 ASCII Preview ---")
        print(render_ascii_frame0(scene))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
