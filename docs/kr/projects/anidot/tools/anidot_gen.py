#!/usr/bin/env python3
"""Generate anidot-spec.md compliant Scene JSON v1 from text + optional reference image(s).

Supports both generation modes:
  - Mode A (direct): Multimodal/text Gemini Interactions API -> Structured Output JSON.
                     Auto-selected for 16x16~24x24 grids or text-only prompts.
  - Mode B+A (hybrid): Extracts pixel-accurate hero sprite(s) + palette from reference
                     image(s) via image_to_sprite.py (Mode B), then asks Gemini to
                     assemble background tiles, effects, actors, behaviors, and clock
                     (Mode A) and merges deterministically before validation.
                     Auto-selected for >=32x32 (e.g. 48x48) scenes with reference images.

Uses the modern google-genai Interactions API (google-genai >= 3.5.0, default model
gemini-4-hydrogen) with Structured Output + deterministic self-repair loop.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import pathlib
import sys
from typing import Any

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
ANIDOT_DIR = TOOLS_DIR.parent
SPEC_PATH = ANIDOT_DIR / "anidot-spec.md"
SCHEMA_PATH = ANIDOT_DIR / "anidot.schema.json"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from image_to_sprite import _parse_wh, extract_sprite_from_images
from validate_anidot import MCU_LIMITS, auto_fix_scene, render_ascii_frame0, validate_scene

DEFAULT_MODEL = "gemini-4-hydrogen"


def resolve_mode(requested_mode: str, grid_w: int, grid_h: int, has_images: bool) -> str:
    if requested_mode == "direct":
        return "direct"
    if requested_mode == "hybrid":
        if not has_images:
            raise ValueError("--mode hybrid requires at least one --image reference.")
        return "hybrid"
    # auto: Mode B+A for >=32x32 with reference images; Mode A otherwise
    if has_images and max(grid_w, grid_h) >= 32:
        return "hybrid"
    return "direct"


def encode_image_block(image_path: pathlib.Path) -> dict[str, str]:
    mime, _ = mimetypes.guess_type(str(image_path))
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    raw = image_path.read_bytes()
    return {
        "type": "image",
        "data": base64.b64encode(raw).decode("ascii"),
        "mime_type": mime,
    }


def build_hybrid_schema(base_schema: dict[str, Any]) -> dict[str, Any]:
    """Allow objects=[] in hybrid assembly output because the extracted hero is merged afterward."""
    hybrid = json.loads(json.dumps(base_schema))
    hybrid["properties"]["objects"]["minItems"] = 0
    return hybrid


def build_direct_prompt(
    user_prompt: str,
    grid_w: int,
    grid_h: int,
    theme: str | None,
    dot_shape: str | None,
    clock_hint: str,
) -> str:
    theme_line = f"- Preferred theme: {theme}" if theme else "- Choose the most fitting theme (color_matrix / lcd_classic / lcd_ice / oled_neon)."
    shape_line = f"- Preferred dot_shape: {dot_shape}" if dot_shape else "- Choose the most fitting dot_shape (square / round / lcd_segment)."
    full_bleed = "true" if max(grid_w, grid_h) >= 32 else "false"
    gap = 1 if max(grid_w, grid_h) >= 32 else (2 if max(grid_w, grid_h) >= 24 else 3)

    return (
        f"Create a complete, valid anidot Scene JSON v1 matching this request:\n"
        f"USER SCENE PROMPT: {user_prompt}\n\n"
        f"REQUIREMENTS:\n"
        f"- canvas.width={grid_w}, canvas.height={grid_h}, full_bleed={full_bleed}, gap={gap}\n"
        f"{theme_line}\n"
        f"{shape_line}\n"
        f"{clock_hint}\n"
        f"- Strictly follow every rule and hard limit in anidot-spec.md.\n"
        f"- Every frame row string length MUST equal size[0], and frame row count MUST equal size[1].\n"
        f"- Keep minified JSON strictly under {MCU_LIMITS['MAX_JSON_BYTES']} bytes.\n"
        f"- Output ONLY valid JSON conforming to the response schema."
    )


def build_hybrid_prompt(
    user_prompt: str,
    grid_w: int,
    grid_h: int,
    theme: str | None,
    dot_shape: str | None,
    clock_hint: str,
    hero_fragment: dict[str, Any],
) -> str:
    hero_obj = hero_fragment["object"]
    hw, hh = hero_obj["size"]
    n_frames = len(hero_obj["frames"])
    reserved_pal = json.dumps(hero_fragment["palette"], ensure_ascii=False)
    free_keys = ", ".join(hero_fragment["remaining_palette_keys"]) or "(none)"
    suggested_bg = hero_fragment.get("suggested_bg_color") or "#87CEEB"
    theme_line = f"- Preferred theme: {theme}" if theme else "- Preferred theme: color_matrix (or oled_neon for dark scenes)."
    shape_line = f"- Preferred dot_shape: {dot_shape}" if dot_shape else "- Preferred dot_shape: square."

    return (
        f"Assemble an anidot Scene JSON v1 around an ALREADY-EXTRACTED hero sprite from the reference image(s).\n"
        f"USER SCENE PROMPT: {user_prompt}\n\n"
        f"PRE-EXTRACTED HERO SPRITE (DO NOT re-emit its pixel frames in `objects` — it will be merged automatically):\n"
        f"- object id: {hero_obj['id']!r}\n"
        f"- size: [{hw}, {hh}], frames: {n_frames}\n"
        f"- reserved palette keys (DO NOT overwrite these keys): {reserved_pal}\n"
        f"- suggested canvas bg_color from image border: {suggested_bg}\n"
        f"- available palette keys for NEW background/effect sprites: {free_keys}\n\n"
        f"YOUR JOB:\n"
        f"1. Define `canvas` ({grid_w}x{grid_h}, full_bleed=true, gap=1), {theme_line}, {shape_line}\n"
        f"2. Define `palette` containing ONLY new keys from [{free_keys}] for background tiles and effects.\n"
        f"3. Define compact supporting sprites in `objects` (e.g. scrolling background tiles 16xH/24xH, clouds, sparkles, rays — do NOT redefine {hero_obj['id']!r}).\n"
        f"4. Define `actors` placing {hero_obj['id']!r} cleanly inside the R60-safe center with appropriate behaviors "
        f"({'frame_cycle + ' if n_frames > 1 else ''}bounce/move) along with background and effect actors.\n"
        f"5. {clock_hint}\n"
        f"6. Keep total minified JSON (including the merged hero sprite) strictly under {MCU_LIMITS['MAX_JSON_BYTES']} bytes.\n"
        f"Output ONLY valid JSON conforming to the response schema."
    )


def merge_hybrid_scene(assembled: dict[str, Any], hero_fragment: dict[str, Any]) -> dict[str, Any]:
    """Deterministically merge the Mode B extracted hero sprite & palette into Gemini's scene."""
    merged = json.loads(json.dumps(assembled))
    hero_obj = hero_fragment["object"]
    hero_id = hero_obj["id"]

    # Merge palette: reserved hero keys take precedence
    llm_palette = merged.get("palette") if isinstance(merged.get("palette"), dict) else {}
    final_palette = dict(hero_fragment["palette"])
    for k, v in llm_palette.items():
        if k not in final_palette and len(final_palette) < MCU_LIMITS["MAX_PALETTE"]:
            final_palette[k] = v
    merged["palette"] = final_palette

    # Replace or insert hero object
    llm_objects = merged.get("objects") if isinstance(merged.get("objects"), list) else []
    filtered_objects = [o for o in llm_objects if not (isinstance(o, dict) and o.get("id") == hero_id)]
    merged["objects"] = [hero_obj] + filtered_objects

    # Ensure at least one actor references hero_id
    actors = merged.get("actors") if isinstance(merged.get("actors"), list) else []
    if not any(isinstance(a, dict) and a.get("object_id") == hero_id for a in actors):
        gw = merged.get("canvas", {}).get("width", 48)
        gh = merged.get("canvas", {}).get("height", 48)
        hw, hh = hero_obj["size"]
        hero_behaviors: list[dict[str, Any]] = [
            {"type": "bounce", "axis": "y", "amplitude": 1, "period_frames": 10}
        ]
        if len(hero_obj["frames"]) > 1:
            hero_behaviors.insert(0, {"type": "frame_cycle", "interval_frames": 3, "loop": True})
        actors.append(
            {
                "id": f"{hero_id}_main",
                "object_id": hero_id,
                "x": max(0, (gw - hw) // 2),
                "y": max(0, (gh - hh) // 2),
                "z": 5,
                "behaviors": hero_behaviors,
            }
        )
        merged["actors"] = actors

    return merged


def make_dry_run_skeleton(
    prompt: str,
    grid_w: int,
    grid_h: int,
    hero_fragment: dict[str, Any] | None,
    clock_pos: str,
    clock_lang: str,
    enable_clock: bool,
) -> dict[str, Any]:
    """Build a valid local skeleton JSON for --dry-run testing without API calls."""
    if hero_fragment is not None:
        base = {
            "schema_version": 1,
            "id": f"dryrun_{hero_fragment['object']['id']}_{grid_w}",
            "name": prompt[:40] or "Dry-Run Hybrid Scene",
            "canvas": {
                "width": grid_w,
                "height": grid_h,
                "fps": 10,
                "theme": "color_matrix",
                "dot_shape": "square",
                "gap": 1 if max(grid_w, grid_h) >= 32 else 2,
                "full_bleed": max(grid_w, grid_h) >= 32,
                "bg_color": hero_fragment.get("suggested_bg_color") or "#87CEEB",
                "off_dot_color": "#7AC0DE",
            },
            "palette": {},
            "clock": {
                "enabled": enable_clock,
                "position": clock_pos,
                "size": "sm",
                "background": "translucent",
                "frame": "style_1",
                "format": "24h",
                "time_format": "HH:mm",
                "show_weekday": True,
                "weekday_lang": clock_lang,
                "show_date": True,
                "date_format": "MM/DD",
                "blink_colon": True,
            },
            "objects": [],
            "actors": [],
        }
        return merge_hybrid_scene(base, hero_fragment)

    return {
        "schema_version": 1,
        "id": f"dryrun_direct_{grid_w}",
        "name": prompt[:40] or "Dry-Run Direct Scene",
        "canvas": {
            "width": grid_w,
            "height": grid_h,
            "fps": 10,
            "theme": "lcd_classic",
            "dot_shape": "square",
            "gap": 2,
            "full_bleed": False,
            "bg_color": "#9BBC0F",
            "off_dot_color": "#8BAC0F",
        },
        "palette": {"1": "#0F380F"},
        "objects": [{"id": "dot", "type": "sprite", "size": [3, 3], "frames": [[".1.", "111", ".1."]]}],
        "actors": [{"id": "dot_main", "object_id": "dot", "x": grid_w // 2 - 1, "y": grid_h // 2 - 1, "z": 1, "behaviors": []}],
    }


def call_gemini_with_repair(
    model: str,
    system_instruction: str,
    user_text: str,
    image_paths: list[pathlib.Path],
    schema: dict[str, Any],
    hero_fragment: dict[str, Any] | None,
    max_retries: int,
) -> dict[str, Any]:
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError(
            "google-genai >= 3.5.0 is required for live API generation. "
            "Install with: pip install -U google-genai"
        ) from exc

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        raise RuntimeError(
            "Missing GEMINI_API_KEY environment variable. "
            "Set GEMINI_API_KEY or run with --dry-run to test locally."
        )

    client = genai.Client()

    first_input: Any
    if image_paths:
        blocks: list[dict[str, Any]] = [{"type": "text", "text": user_text}]
        for img_path in image_paths:
            blocks.append(encode_image_block(img_path))
        first_input = blocks
    else:
        first_input = user_text

    response_format = {
        "type": "text",
        "mime_type": "application/json",
        "schema": schema,
    }

    prev_id: str | None = None
    next_input: Any = first_input
    last_errors: list[str] = []

    for attempt in range(1, max_retries + 2):
        kwargs: dict[str, Any] = {
            "model": model,
            "system_instruction": system_instruction,
            "input": next_input,
            "response_format": response_format,
        }
        if prev_id is not None:
            kwargs["previous_interaction_id"] = prev_id

        interaction = client.interactions.create(**kwargs)
        prev_id = getattr(interaction, "id", None)
        raw_text = interaction.output_text or ""

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            last_errors = [f"JSON parse error: {exc}"]
            next_input = (
                f"Your previous output was not valid JSON ({exc}). "
                "Return ONLY valid JSON strictly matching the schema."
            )
            continue

        candidate = merge_hybrid_scene(parsed, hero_fragment) if hero_fragment is not None else parsed
        candidate, fixes = auto_fix_scene(candidate)
        res = validate_scene(candidate)

        if res.ok:
            if fixes:
                print(f"[attempt {attempt}] Auto-fixed {len(fixes)} minor formatting item(s).", file=sys.stderr)
            return candidate

        last_errors = res.errors
        print(f"[attempt {attempt}] Validation failed ({len(res.errors)} errors), requesting repair...", file=sys.stderr)
        err_bullets = "\n".join(f"- {e}" for e in res.errors)
        next_input = (
            "The generated JSON failed anidot-spec.md validation with these exact errors:\n"
            f"{err_bullets}\n\n"
            "Fix ALL listed errors while keeping the scene faithful to the prompt, and return ONLY valid JSON."
        )

    raise RuntimeError(
        f"Failed to produce valid anidot JSON after {max_retries + 1} attempts:\n"
        + "\n".join(f"  - {e}" for e in last_errors)
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate anidot-spec.md compliant Scene JSON (Mode A direct / Mode B+A hybrid)."
    )
    parser.add_argument("--prompt", "-p", required=True, help="Scene description prompt.")
    parser.add_argument("--image", "-i", nargs="*", type=pathlib.Path, default=[], help="Optional reference image path(s).")
    parser.add_argument("--grid", type=_parse_wh, default=(48, 48), help="Target canvas WxH (default: 48x48).")
    parser.add_argument(
        "--mode",
        choices=("auto", "direct", "hybrid"),
        default="auto",
        help="auto (default: hybrid for >=32x32+image, direct otherwise), direct (Mode A), hybrid (Mode B+A).",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model name (default: {DEFAULT_MODEL}).")
    parser.add_argument("--theme", choices=("color_matrix", "lcd_classic", "lcd_ice", "oled_neon"), default=None)
    parser.add_argument("--dot-shape", choices=("square", "round", "lcd_segment"), default=None)
    parser.add_argument("--sprite-id", default="hero", help="Hybrid mode extracted hero sprite id.")
    parser.add_argument("--sprite-size", type=_parse_wh, default=None, help="Hybrid mode exact hero sprite WxH.")
    parser.add_argument("--sprite-max-size", type=_parse_wh, default=(34, 34), help="Hybrid mode max hero WxH.")
    parser.add_argument("--sprite-colors", type=int, default=10, help="Hybrid mode max hero palette colors (default: 10).")
    parser.add_argument("--bg-mode", choices=("auto", "alpha", "corner", "none"), default="auto")
    parser.add_argument("--bg-tolerance", type=float, default=34.0)
    parser.add_argument("--clock-position", choices=("1h", "5h", "7h", "11h", "center"), default="1h")
    parser.add_argument("--clock-lang", choices=("en", "ko"), default="ko")
    parser.add_argument("--no-clock", action="store_true", help="Disable clock overlay in generated scene.")
    parser.add_argument("--max-retries", type=int, default=3, help="Max self-repair retries on validation error.")
    parser.add_argument("--out", "-o", type=pathlib.Path, default=None, help="Output .json path.")
    parser.add_argument("--ascii", action="store_true", help="Print tick 0 ASCII preview of final scene.")
    parser.add_argument("--dry-run", action="store_true", help="Run Mode B extraction + prompt/validation locally without calling Gemini API.")
    args = parser.parse_args()

    grid_w, grid_h = args.grid
    image_paths: list[pathlib.Path] = args.image or []
    for p in image_paths:
        if not p.is_file():
            print(f"ERROR: Reference image not found: {p}", file=sys.stderr)
            return 1

    try:
        resolved_mode = resolve_mode(args.mode, grid_w, grid_h, has_images=bool(image_paths))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    spec_text = SPEC_PATH.read_text(encoding="utf-8")
    base_schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    clock_hint = (
        "- Omit clock or set clock.enabled=false."
        if args.no_clock
        else f"- Include clock overlay: enabled=true, position={args.clock_position!r}, size='sm', background='translucent', frame='style_1', format='24h', time_format='HH:mm', show_weekday=true, weekday_lang={args.clock_lang!r}, show_date=true, blink_colon=true."
    )

    hero_fragment: dict[str, Any] | None = None
    if resolved_mode == "hybrid":
        print(f"[mode=hybrid] Extracting hero sprite from {len(image_paths)} image(s)...", file=sys.stderr)
        hero_fragment = extract_sprite_from_images(
            image_paths=image_paths,
            sprite_id=args.sprite_id,
            size=args.sprite_size,
            max_size=args.sprite_max_size,
            max_colors=args.sprite_colors,
            bg_mode=args.bg_mode,
            bg_tolerance=args.bg_tolerance,
        )
        print(
            f"[mode=hybrid] Extracted '{args.sprite_id}' "
            f"{hero_fragment['object']['size'][0]}x{hero_fragment['object']['size'][1]} "
            f"({len(hero_fragment['object']['frames'])} frame(s), {len(hero_fragment['palette'])} colors).",
            file=sys.stderr,
        )
        user_text = build_hybrid_prompt(
            user_prompt=args.prompt,
            grid_w=grid_w,
            grid_h=grid_h,
            theme=args.theme,
            dot_shape=args.dot_shape,
            clock_hint=clock_hint,
            hero_fragment=hero_fragment,
        )
        schema = build_hybrid_schema(base_schema)
    else:
        print(f"[mode=direct] Preparing direct structured generation ({grid_w}x{grid_h})...", file=sys.stderr)
        user_text = build_direct_prompt(
            user_prompt=args.prompt,
            grid_w=grid_w,
            grid_h=grid_h,
            theme=args.theme,
            dot_shape=args.dot_shape,
            clock_hint=clock_hint,
        )
        schema = base_schema

    if args.dry_run:
        scene = make_dry_run_skeleton(
            prompt=args.prompt,
            grid_w=grid_w,
            grid_h=grid_h,
            hero_fragment=hero_fragment,
            clock_pos=args.clock_position,
            clock_lang=args.clock_lang,
            enable_clock=not args.no_clock,
        )
        res = validate_scene(scene)
        assert res.ok, f"Dry-run skeleton validation failed: {res.errors}"
        print(
            f"[dry-run] mode={resolved_mode}, model={args.model}, prompt_chars={len(user_text)}, "
            f"skeleton_minified={res.minified_bytes} B (VALID)",
            file=sys.stderr,
        )
    else:
        try:
            scene = call_gemini_with_repair(
                model=args.model,
                system_instruction=spec_text,
                user_text=user_text,
                image_paths=image_paths,
                schema=schema,
                hero_fragment=hero_fragment,
                max_retries=args.max_retries,
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    output_text = json.dumps(scene, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_text, encoding="utf-8")
        res = validate_scene(scene)
        print(
            f"Saved valid anidot JSON ({scene['canvas']['width']}x{scene['canvas']['height']}, "
            f"{res.minified_bytes} B minified) -> {args.out}",
            file=sys.stderr,
        )
    else:
        print(output_text)

    if args.ascii:
        print("\n--- Tick 0 ASCII Preview ---", file=sys.stderr)
        print(render_ascii_frame0(scene), file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
