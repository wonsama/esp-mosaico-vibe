---
name: anidot-gen
description: >-
  Generates anidot-spec.md compliant dot-matrix animation Scene JSON v1 from a
  scene prompt and optional reference image(s). Supports Mode A (direct
  generation for 16x16~24x24 or text-only prompts) and Mode B+A (hybrid
  image-to-sprite quantization + LLM scene/motion assembly for 48x48
  image-referenced scenes), validates output with validate_anidot.py, and
  outputs JSON ready for anidot-preview.html. Use when the user asks to create
  an anidot scene JSON from text or reference images (e.g. "/anidot-gen",
  "anidot json 생성", "이 이미지로 anidot 장면 만들어줘").
---

# `anidot` Scene JSON Generator (`anidot-spec.md`)

Generate validated `anidot` Scene JSON v1 files from a text prompt and optional
reference image(s), selecting **Mode A (direct)** or **Mode B+A (hybrid)**
automatically or per user option.

## Required references and tools

- Specification: `docs/kr/projects/anidot/anidot-spec.md`
- JSON Schema: `docs/kr/projects/anidot/anidot.schema.json`
- Preview Playground: `docs/kr/projects/anidot/anidot-preview.html`
- Tools directory: `docs/kr/projects/anidot/tools/`
  - `validate_anidot.py` — deterministic validator + safe `--auto-fix`
  - `video_to_frames.py` — extracts N evenly spaced PNG keyframes from a YouTube
    URL (`yt-dlp` + `ffmpeg`) or local video file (`--start`, `--end`,
    `--frames`, `--center-crop`, `--crop`)
  - `image_to_sprite.py` — Mode B foreground isolation + palette quantizer
    *(run with `/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python`
    or any Python environment with `pillow` and `numpy`)*
  - `anidot_gen.py` — standalone Gemini API (`gemini-4-hydrogen`) CLI supporting
    `--image`, `--youtube`, `--video`, and `--mode auto|direct|hybrid`

## Step 1: Load spec and select generation mode

1. Read `docs/kr/projects/anidot/anidot-spec.md` before designing any scene.
2. Select the mode based on the user's request (or honor an explicit user choice):
   - **Mode A (`direct`)**: Use for **`16×16` ~ `24×24`** grids OR **text-only**
     prompts without reference images.
   - **Mode B+A (`hybrid`)**: Use for **`32×32` ~ `48×48`** scenes that include
     **1 or more reference images, a YouTube link (`--youtube`), or a local
     video clip (`--video`)**.

## Step 2A: Mode A (Direct generation)

- Author the complete `anidot` Scene JSON v1 directly (or run
  `anidot_gen.py --mode direct` if `GEMINI_API_KEY` is configured and CLI
  generation was requested).
- Follow every constraint in `anidot-spec.md`:
  - `width`/`height` in `1..48`, `palette <= 16` single-char keys (`#RRGGBB`),
    `objects <= 16`, `frames <= 16`, `actors <= 32`, `behaviors <= 6`,
    minified size `<= 32,768 B`.
  - Keep backgrounds tiled (`16×H` or `24×H` + `move` with `mode: "wrap"`).
  - Include `clock` if requested (or preserve sensible R60-safe default).

## Step 2B: Mode B+A (Hybrid image/video extraction + scene assembly)

When reference image(s), a YouTube link, or a local video clip are provided for
a `32×32`~`48×48` scene:

0. **(If YouTube URL or local video)** Extract N keyframes into a temp directory:
   ```sh
   python3 docs/kr/projects/anidot/tools/video_to_frames.py \
     --youtube "<youtube_url>" --start 11 --end 13.5 --frames 4 \
     --center-crop --out-dir /tmp/anidot_frames
   ```
   *(Pass `--video <clip.mp4>` for local files, or `--crop x,y,w,h` for a custom
   region. Clean up `/tmp/anidot_frames` after finishing.)*
1. **Extract pixel-exact hero sprite(s) (Mode B)**:
   ```sh
   /Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python \
     docs/kr/projects/anidot/tools/image_to_sprite.py \
     --image <ref_image_1> [<ref_image_2> ...] \
     --id hero --max-size 34x34 --max-colors 10 --bg-mode auto \
     --out /tmp/anidot_hero_fragment.json --ascii
   ```
   - For full-scene close-up cuts (where background + character fill the whole
     `48×48` frame), use `--size 48x48 --max-colors 14 --bg-mode none --no-crop`
     (or `--full-frame` in `anidot_gen.py`).
   - Inspect the `--ascii` output and extracted `palette` to verify key character
     traits (ears, face, outline, colors) are preserved cleanly. Adjust
     `--bg-tolerance`, `--bg-mode corner|alpha|none`, `--size`, or `--max-colors`
     if needed.
2. **Assemble scene around the extracted hero (Mode A)**:
   - Keep the extracted `hero` sprite frames and reserved `palette` keys intact
     (or add subtle expression/motion frames while preserving the extracted
     silhouette and colors).
   - Use the `remaining_palette_keys` to add background tiles (`16×H` / `24×H`),
     effects (`spark`, `dust`, `rays`), `actors`, `behaviors` (`frame_cycle`,
     `move`, `bounce`, `blink`), and `clock`.
   - Alternatively, if the user wants standalone Gemini API execution:
     ```sh
     /Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python \
       docs/kr/projects/anidot/tools/anidot_gen.py \
       --mode hybrid --grid 48x48 --youtube "<youtube_url>" \
       --start 11 --end 13.5 --frames 4 \
       --prompt "<scene prompt>" --out <output.json> --ascii
     ```

## Step 3: Validate and auto-repair

Always validate the output JSON with `validate_anidot.py` before delivering:

```sh
python3 docs/kr/projects/anidot/tools/validate_anidot.py <output.json> --auto-fix --write --ascii
```

- Must exit with status `0` (`VALID`) and zero errors.
- Inspect the `--ascii` preview to verify silhouette clarity, alignment, and
  horizon continuity (no accidental sky gaps).

## Step 4: Deliver result

- Provide the validated `.json` file path (clickable `file://` link) so the user
  can drag-and-drop it directly into `docs/kr/projects/anidot/anidot-preview.html`
  (or inject it as a built-in preset in `anidot-preview.html` if requested).
- Report the selected mode (`Mode A` or `Mode B+A`), canvas size, palette count,
  minified byte size (`<= 32,768 B`), and validation result.
