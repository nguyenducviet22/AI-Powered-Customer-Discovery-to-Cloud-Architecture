"""Audio/video normalization utilities for Groq Whisper STT."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

GROQ_MAX_FILE_BYTES = 25 * 1024 * 1024  # 25 MB upload limit for Groq Whisper API


def prepare_audio_for_stt(
    input_path: str | Path,
    output_dir: str | Path = "data/tmp_audio",
) -> Path:
    """Convert an input video or audio file into a compact mono 16kHz 64kbps MP3.

    Parameters
    ----------
    input_path:
        Path to the source media file (.mp4, .mkv, .mov, .wav, .mp3, .m4a, etc.).
    output_dir:
        Directory where the normalized .mp3 file will be written.

    Returns
    -------
    Path
        Path to the generated .mp3 file.
    """
    src_path = Path(input_path)
    if not src_path.exists() or not src_path.is_file():
        raise FileNotFoundError(
            f"Input media file not found: '{src_path}'. Please check the file path."
        )

    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin is None:
        raise FileNotFoundError(
            "Required tool 'ffmpeg' was not found on PATH. "
            "Install ffmpeg (e.g., `winget install Gyan.FFmpeg` on Windows or "
            "`apt install ffmpeg` on Linux) and ensure it is available in your shell."
        )

    dest_dir = Path(output_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    output_path = dest_dir / f"{src_path.stem}.mp3"
    if output_path.resolve() == src_path.resolve():
        output_path = dest_dir / f"{src_path.stem}_stt.mp3"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-b:a",
        "64k",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        stderr = result.stderr.strip() or "Unknown ffmpeg error"
        raise RuntimeError(
            f"ffmpeg failed to convert '{src_path}' (exit code {result.returncode}): {stderr}"
        )

    if not output_path.exists():
        raise RuntimeError(f"ffmpeg finished without producing output file: '{output_path}'")

    file_size = output_path.stat().st_size
    if file_size > GROQ_MAX_FILE_BYTES:
        size_mb = file_size / (1024 * 1024)
        raise ValueError(
            f"Normalized audio '{output_path}' is {size_mb:.2f} MB, exceeding Groq API's "
            "25 MB limit. Trim or split the recording before running STT."
        )

    return output_path
