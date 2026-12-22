"""Generate a video displaying YUV histograms."""

import subprocess
from pathlib import Path


def create_yuv_histogram(
    input_path: str | Path,
    output_path: str | Path,
) -> str:
    """Generate the Y, U and V histograms of a video."""

    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-map", "0:v:0",
        "-vf",
        "histogram=display_mode=stack:components=7:level_height=200:scale_height=20",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "veryfast",
        "-crf", "23",
        "-movflags", "+faststart",
        str(output_path),
    ]

    subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )

    return str(output_path)