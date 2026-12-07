"""FFmpeg video resolution conversion."""

import subprocess
from pathlib import Path


def resize_video(input_path: str | Path, output_path: str | Path, width: int, height: int) -> str:
    """Scale a video to the requested dimensions, preserving its audio."""
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("Width and height must be positive even numbers")

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_path),
            "-vf", f"scale={width}:{height}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "copy", "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=3600,
    )
    return str(output_path)
