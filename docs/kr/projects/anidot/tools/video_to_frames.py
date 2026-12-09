#!/usr/bin/env python3
"""Extract evenly spaced PNG keyframe(s) from a YouTube URL or local video file.

Uses yt-dlp (for YouTube URLs, downloading only the requested clip section when
possible) and ffmpeg (for exact timestamp seeking, frame sampling, and cropping).
Designed to feed directly into image_to_sprite.py (Mode B) and anidot_gen.py.
"""

from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any


def parse_timestamp(value: str | float | int) -> float:
    """Parse seconds ('11', '11.5', '11.5s') or 'MM:SS' / 'HH:MM:SS' into float seconds."""
    if isinstance(value, (int, float)):
        secs = float(value)
    else:
        raw = value.strip().rstrip("sS")
        if ":" in raw:
            parts = [float(p) for p in raw.split(":")]
            if len(parts) == 2:
                secs = parts[0] * 60.0 + parts[1]
            elif len(parts) == 3:
                secs = parts[0] * 3600.0 + parts[1] * 60.0 + parts[2]
            else:
                raise ValueError(f"Invalid timestamp: {value!r}")
        else:
            secs = float(raw)
    if secs < 0:
        raise ValueError(f"Timestamp must be >= 0 (got {value!r}).")
    return secs


def format_hhmmss(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def parse_crop_rect(text: str) -> tuple[int, int, int, int]:
    """Parse 'x,y,w,h' pixel crop box."""
    parts = [p.strip() for p in text.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(f"Expected crop 'x,y,w,h', got {text!r}")
    x, y, w, h = (int(p) for p in parts)
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError("Crop x,y must be >= 0 and w,h > 0.")
    return x, y, w, h


def check_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    candidates = [
        pathlib.Path(sys.executable).resolve().parent / name,
        pathlib.Path.home() / ".espressif/python_env/idf6.2_py3.13_env/bin" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return None


def download_youtube_clip(
    url: str,
    start_sec: float,
    end_sec: float,
    work_dir: pathlib.Path,
) -> tuple[pathlib.Path, float]:
    """Download a bounded YouTube video clip using yt-dlp + ffmpeg.

    Returns (clip_path, effective_start_offset_within_clip).
    Uses a small 1s pre-padding when downloading sections so ffmpeg seeking is frame-accurate.
    """
    yt_dlp = check_tool("yt-dlp")
    if not yt_dlp:
        raise RuntimeError(
            "yt-dlp is not installed. Install with `brew install yt-dlp` or pass a local --video file."
        )
    if not check_tool("ffmpeg"):
        raise RuntimeError("ffmpeg is required to extract video frames.")

    pad_start = max(0.0, start_sec - 1.0)
    pad_end = max(pad_start + 1.0, end_sec + 1.0)
    section_spec = f"*{format_hhmmss(pad_start)}-{format_hhmmss(pad_end)}"
    out_template = str(work_dir / "yt_clip.%(ext)s")

    cmd = [
        yt_dlp,
        "--no-playlist",
        "--quiet",
        "--no-warnings",
        "-f",
        "bv*[height<=720][ext=mp4]/b[height<=720][ext=mp4]/bv*[height<=720]/b[height<=720]/b",
        "--download-sections",
        section_spec,
        "--force-keyframes-at-cuts",
        "-o",
        out_template,
        url,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"yt-dlp failed (exit {proc.returncode}): {err}")

    clips = sorted(p for p in work_dir.glob("yt_clip.*") if p.is_file() and not p.name.endswith(".part"))
    if not clips:
        raise RuntimeError("yt-dlp completed but produced no clip file.")

    return clips[0], max(0.0, start_sec - pad_start)


def extract_frames_from_video(
    video_path: pathlib.Path,
    out_dir: pathlib.Path,
    start_sec: float = 0.0,
    end_sec: float | None = None,
    num_frames: int = 4,
    center_crop: bool = False,
    crop_rect: tuple[int, int, int, int] | None = None,
) -> list[pathlib.Path]:
    """Extract `num_frames` evenly spaced PNG frames from `video_path` using ffmpeg."""
    ffmpeg = check_tool("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is not installed.")
    if not video_path.is_file():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    if num_frames < 1 or num_frames > 16:
        raise ValueError("num_frames must be in 1..16 (anidot MAX_FRAMES_PER_OBJECT).")

    out_dir.mkdir(parents=True, exist_ok=True)
    duration = max(0.2, (end_sec - start_sec)) if (end_sec is not None and end_sec > start_sec) else 2.0

    # Build optional crop filter
    vf_parts: list[str] = []
    if crop_rect is not None:
        cx, cy, cw, ch = crop_rect
        vf_parts.append(f"crop={cw}:{ch}:{cx}:{cy}")
    elif center_crop:
        vf_parts.append("crop=min(iw\\,ih):min(iw\\,ih):(iw-min(iw\\,ih))/2:(ih-min(iw\\,ih))/2")

    # Compute exact timestamps for evenly spaced frames across [start_sec, start_sec + duration]
    if num_frames == 1:
        timestamps = [start_sec]
    else:
        step = duration / (num_frames - 1)
        timestamps = [start_sec + i * step for i in range(num_frames)]

    extracted: list[pathlib.Path] = []
    for idx, ts in enumerate(timestamps, start=1):
        out_png = out_dir / f"frame_{idx:02d}.png"
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
        ]
        if vf_parts:
            cmd.extend(["-vf", ",".join(vf_parts)])
        cmd.append(str(out_png))

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        if proc.returncode != 0 or not out_png.is_file():
            err = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"ffmpeg failed at t={ts:.3f}s: {err}")
        extracted.append(out_png)

    return extracted


def extract_frames_from_source(
    out_dir: pathlib.Path,
    youtube_url: str | None = None,
    video_path: pathlib.Path | None = None,
    start_sec: float = 0.0,
    end_sec: float | None = None,
    num_frames: int = 4,
    center_crop: bool = True,
    crop_rect: tuple[int, int, int, int] | None = None,
) -> list[pathlib.Path]:
    """Unified entry point supporting either a YouTube URL or a local video path."""
    if bool(youtube_url) == bool(video_path):
        raise ValueError("Specify exactly one of youtube_url or video_path.")

    eff_end = end_sec if (end_sec is not None and end_sec > start_sec) else (start_sec + 2.5)

    if youtube_url:
        with tempfile.TemporaryDirectory(prefix="anidot_yt_") as tmp:
            clip_path, local_start = download_youtube_clip(
                url=youtube_url,
                start_sec=start_sec,
                end_sec=eff_end,
                work_dir=pathlib.Path(tmp),
            )
            local_end = local_start + (eff_end - start_sec)
            return extract_frames_from_video(
                video_path=clip_path,
                out_dir=out_dir,
                start_sec=local_start,
                end_sec=local_end,
                num_frames=num_frames,
                center_crop=center_crop,
                crop_rect=crop_rect,
            )

    assert video_path is not None
    return extract_frames_from_video(
        video_path=video_path,
        out_dir=out_dir,
        start_sec=start_sec,
        end_sec=eff_end,
        num_frames=num_frames,
        center_crop=center_crop,
        crop_rect=crop_rect,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract evenly spaced PNG frames from a YouTube URL or local video clip."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--youtube", "-y", help="Public YouTube video URL.")
    src.add_argument("--video", "-v", type=pathlib.Path, help="Local video file path (.mp4, .mov, etc.).")
    parser.add_argument("--start", default="0", help="Clip start time (seconds or MM:SS, default: 0).")
    parser.add_argument("--end", default=None, help="Clip end time (seconds or MM:SS, default: start + 2.5s).")
    parser.add_argument("--frames", "-n", type=int, default=4, help="Number of frames to sample (1..16, default: 4).")
    parser.add_argument("--center-crop", action="store_true", help="Center-crop 16:9 frame to square before saving.")
    parser.add_argument("--crop", type=parse_crop_rect, default=None, help="Explicit crop box 'x,y,w,h'.")
    parser.add_argument("--out-dir", "-o", type=pathlib.Path, required=True, help="Output directory for frame_XX.png.")
    args = parser.parse_args()

    try:
        start_sec = parse_timestamp(args.start)
        end_sec = parse_timestamp(args.end) if args.end is not None else None
        frames = extract_frames_from_source(
            out_dir=args.out_dir,
            youtube_url=args.youtube,
            video_path=args.video,
            start_sec=start_sec,
            end_sec=end_sec,
            num_frames=args.frames,
            center_crop=args.center_crop,
            crop_rect=args.crop,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Extracted {len(frames)} frame(s) -> {args.out_dir}:")
    for f in frames:
        print(f"  - {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
