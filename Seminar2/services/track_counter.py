"""Count and identify the tracks of a multimedia file."""

import json
import subprocess
from pathlib import Path


def count_tracks(input_path: str | Path) -> dict:
    """Return the number, type and codec of each track."""

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "stream=index,codec_type,codec_name",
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
    streams = metadata.get("streams", [])

    tracks = [
        {
            "index": stream["index"],
            "type": stream.get("codec_type", "unknown"),
            "codec": stream.get("codec_name", "unknown"),
        }
        for stream in streams
    ]

    return {
        "total_tracks": len(tracks),
        "tracks": tracks,
    }