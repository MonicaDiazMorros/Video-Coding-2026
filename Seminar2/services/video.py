"""Video metadata extraction using FFprobe."""

import json
import math
import subprocess
from pathlib import Path
from typing import Any


def _number(value: Any) -> float | None:
    """Convert FFprobe numeric strings and fractions to a number."""
    if value in (None, "", "N/A", "0/0"):
        return None
    try:
        if isinstance(value, str) and "/" in value:
            numerator, denominator = value.split("/", 1)
            denominator_value = float(denominator)
            return float(numerator) / denominator_value if denominator_value else None
        parsed = float(value)
        return parsed if math.isfinite(parsed) else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _integer(value: Any) -> int | None:
    parsed = _number(value)
    return int(parsed) if parsed is not None and math.isfinite(parsed) else None


def get_video_info(path: str | Path) -> dict[str, Any]:
    """Return useful video stream and container metadata using FFprobe JSON.

    Raises ``subprocess.CalledProcessError`` when FFprobe cannot read the file
    and ``ValueError`` when no video stream or required metadata is present.
    """
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries",
            "format=format_name,duration,size,bit_rate:stream=index,codec_type,codec_name,profile,level,width,height,pix_fmt,avg_frame_rate,r_frame_rate,bit_rate,nb_frames",
            "-of", "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    metadata = json.loads(result.stdout)
    streams = metadata.get("streams", [])
    if not streams:
        raise ValueError("No video stream found")

    stream = streams[0]
    try:
        duration = _number(metadata["format"]["duration"])
        width = int(stream["width"])
        height = int(stream["height"])
        frame_rate = _number(stream.get("avg_frame_rate")) or _number(stream.get("r_frame_rate"))
        if duration is None or duration <= 0:
            raise ValueError("Duration must be finite and positive")
        if width <= 0 or height <= 0:
            raise ValueError("Resolution must be positive")
        if frame_rate is None or frame_rate <= 0:
            raise ValueError("Frame rate must be finite and positive")
        codec = stream["codec_name"]
        if not isinstance(codec, str) or not codec.strip():
            raise ValueError("Video codec is missing")
        profile = stream.get("profile")
        level = _integer(stream.get("level"))
        bitrate = _integer(stream.get("bit_rate")) or _integer(metadata.get("format", {}).get("bit_rate"))
        file_size = _integer(metadata.get("format", {}).get("size"))
        pixel_format = stream.get("pix_fmt")
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        raise ValueError("Video metadata is incomplete or invalid") from error

    return {
        "duration_seconds": duration,
        "resolution": {"width": width, "height": height},
        "frame_rate_fps": frame_rate,
        "codec": codec,
        "profile": profile,
        "level": level,
        "bitrate_bps": bitrate,
        "pixel_format": pixel_format,
        "container": metadata.get("format", {}).get("format_name"),
        "size_bytes": file_size,
        "frame_count": _integer(stream.get("nb_frames")),
    }
