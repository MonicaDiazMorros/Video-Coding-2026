"""Change video chroma sampling with FFmpeg."""

import subprocess
from pathlib import Path
from typing import Literal


ChromaMode = Literal["4:4:4", "4:2:2", "4:2:0"]
PIXEL_FORMATS = {"4:4:4": "yuv444p", "4:2:2": "yuv422p", "4:2:0": "yuv420p"}


def chroma_video(
    input_path: str | Path,
    output_path: str | Path,
    mode: ChromaMode,
) -> str:
    """Encode a video using the selected chroma sampling format."""
    if mode not in PIXEL_FORMATS:
        raise ValueError(f"Unsupported chroma mode: {mode}")

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_path),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-pix_fmt", PIXEL_FORMATS[mode], "-c:a", "copy",
            "-movflags", "+faststart", str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=3600,
    )
    return str(output_path)
