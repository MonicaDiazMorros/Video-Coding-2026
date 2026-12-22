
"""Create a 20-second BBB container with three audio tracks."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def run_ffmpeg(*args: str) -> None:
    """Execute an FFmpeg command with error handling and timeout."""
    subprocess.run(
        ["ffmpeg", "-y", *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


def create_bbb_container(
    input_path: str | Path,
    output_path: str | Path,
) -> str:
    """Package H.264 video and AAC, MP3 and AC3 audio into an MP4."""

    with TemporaryDirectory(dir=Path(output_path).parent) as temp:
        temp_dir = Path(temp)

        video = str(temp_dir / "video.mp4")
        aac = str(temp_dir / "audio.m4a")
        mp3 = str(temp_dir / "audio.mp3")
        ac3 = str(temp_dir / "audio.ac3")

        # 1. Extract 20 seconds of H.264 video.
        run_ffmpeg(
            "-i", str(input_path), "-t", "20",
            "-map", "0:v:0", "-an",
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "23", video,
        )

        # 2. Export AAC mono audio.
        run_ffmpeg(
            "-i", str(input_path), "-t", "20",
            "-map", "0:a:0", "-vn",
            "-c:a", "aac", "-ac", "1",
            "-b:a", "128k", aac,
        )

        # 3. Export MP3 stereo at a lower bitrate.
        run_ffmpeg(
            "-i", str(input_path), "-t", "20",
            "-map", "0:a:0", "-vn",
            "-c:a", "libmp3lame", "-ac", "2",
            "-b:a", "64k", mp3,
        )

        # 4. Export AC3 audio.
        run_ffmpeg(
            "-i", str(input_path), "-t", "20",
            "-map", "0:a:0", "-vn",
            "-c:a", "ac3", "-b:a", "384k", ac3,
        )

        # 5. Multiplex all four tracks into one MP4.
        run_ffmpeg(
            "-i", video,
            "-i", aac,
            "-i", mp3,
            "-i", ac3,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-map", "2:a:0",
            "-map", "3:a:0",
            "-c", "copy",
            "-t", "20",
            "-map_metadata", "-1",
            "-write_tmcd", "0",
            "-movflags", "+faststart",
            str(output_path),
        )

    return str(output_path)
