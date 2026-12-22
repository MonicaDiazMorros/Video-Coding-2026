"""Visualize H.264 macroblocks and motion vectors."""

import subprocess
from pathlib import Path


def create_motion_vectors(
    input_path: str | Path,
    output_path: str | Path,
) -> str:
    """Generate a video with motion vectors and a macroblock grid."""

    command = [
        "ffmpeg",
        "-y",
        "-flags2", "+export_mvs",
        "-i", str(input_path),
        "-map", "0:v:0",
        "-vf",
        "codecview=mv=pf+bf+bb,drawgrid=w=16:h=16:t=1:c=yellow@0.4",
        "-an",
        "-c:v", "libx264",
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