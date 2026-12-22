"""Analyze video frame types and encoded sizes."""

import json
import subprocess
from pathlib import Path


def explore_gop(input_path: str | Path) -> dict:
    """Return the frame sequence, sizes and frame statistics."""

    command = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_frames",
        "-show_entries", "frame=pict_type,pkt_size",
        "-of", "json",
        str(input_path),
    ]

    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )

    metadata = json.loads(result.stdout)

    frames = []
    counts = {"I": 0, "P": 0, "B": 0}
    sizes = {"I": 0, "P": 0, "B": 0}

    for index, frame in enumerate(metadata.get("frames", [])):
        frame_type = frame.get("pict_type", "unknown")
        size = int(frame.get("pkt_size", 0))

        frames.append({
            "index": index,
            "type": frame_type,
            "size_bytes": size,
        })

        if frame_type in counts:
            counts[frame_type] += 1
            sizes[frame_type] += size

    average_sizes = {
        frame_type: round(
            sizes[frame_type] / counts[frame_type], 2
        ) if counts[frame_type] else None
        for frame_type in counts
    }

    return {
        "total_frames": len(frames),
        "frame_counts": counts,
        "average_frame_sizes_bytes": average_sizes,
        "file_size_bytes": Path(input_path).stat().st_size,
        "frames": frames,
    }