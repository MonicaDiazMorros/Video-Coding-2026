import json
import os
import shutil
import subprocess
import threading
import time
import uuid
import zipfile
from fractions import Fraction
from math import isfinite
from pathlib import Path
from typing import Literal, TypedDict

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse


class ZipFileResponse(FileResponse):
    media_type = "application/zip"


PRACTICE_DIR = Path(__file__).resolve().parent
WORK_DIR = PRACTICE_DIR / ".codec-converter"
MAX_UPLOAD_BYTES = 512 * 1024 * 1024
FFMPEG_TIMEOUT_SECONDS = 600
HLS_SEGMENT_SECONDS = 4
HLS_STREAM_TTL_SECONDS = 60 * 60
FFMPEG_BINARY = os.getenv("FFMPEG_BINARY", "ffmpeg")
FFPROBE_BINARY = os.getenv("FFPROBE_BINARY", "ffprobe")
PLAYER_HTML = PRACTICE_DIR / "static" / "hls_player.html"
STUDIO_HTML = PRACTICE_DIR / "static" / "video_studio.html"

WORK_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_PROCESS_SEMAPHORE = threading.Semaphore(2)

app = FastAPI(
    title="Video Encoding Tools",
    description=(
        "Convert videos to VP8, VP9, H.265, or AV1, or create an H.264 "
        "encoding ladder with multiple resolutions, playable as HLS."
    ),
)

Codec = Literal["vp8", "vp9", "h265", "av1"]


class CodecProfile(TypedDict):
    container: str
    media_type: str
    video_args: list[str]
    audio_args: list[str]


class LadderProfile(TypedDict):
    name: str
    height: int
    bitrate_kbps: int


class HLSRendition(TypedDict):
    name: str
    width: int
    height: int
    target_video_bitrate_kbps: int
    codecs: str
    playlist: str


CODEC_PROFILES: dict[Codec, CodecProfile] = {
    "vp8": {
        "container": "webm",
        "media_type": "video/webm",
        "video_args": ["-c:v", "libvpx", "-b:v", "0", "-crf", "10",
                       "-deadline", "good", "-cpu-used", "2", "-pix_fmt", "yuv420p"],
        "audio_args": ["-c:a", "libopus", "-b:a", "128k", "-ac:a", "2"],
    },
    "vp9": {
        "container": "webm",
        "media_type": "video/webm",
        "video_args": ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "32",
                       "-deadline", "good", "-cpu-used", "2", "-pix_fmt", "yuv420p"],
        "audio_args": ["-c:a", "libopus", "-b:a", "128k", "-ac:a", "2"],
    },
    "h265": {
        "container": "mp4",
        "media_type": "video/mp4",
        "video_args": ["-c:v", "libx265", "-preset", "medium", "-crf", "28",
                       "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        "audio_args": ["-c:a", "aac", "-b:a", "192k"],
    },
    "av1": {
        "container": "mkv",
        "media_type": "video/x-matroska",
        "video_args": ["-c:v", "libaom-av1", "-b:v", "0", "-crf", "32",
                       "-cpu-used", "6", "-pix_fmt", "yuv420p"],
        "audio_args": ["-c:a", "libopus", "-b:a", "128k", "-ac:a", "2"],
    },
}

LADDER_PROFILES: tuple[LadderProfile, ...] = (
    {"name": "1080p", "height": 1080, "bitrate_kbps": 5000},
    {"name": "720p", "height": 720, "bitrate_kbps": 2500},
    {"name": "480p", "height": 480, "bitrate_kbps": 1000},
    {"name": "360p", "height": 360, "bitrate_kbps": 600},
)


def build_ffmpeg_args(input_path: Path, output_path: Path, codec: Codec) -> list[str]:
    profile = CODEC_PROFILES[codec]
    return [
        FFMPEG_BINARY,
        "-y",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        *profile["video_args"],
        *profile["audio_args"],
        "-sn",
        "-dn",
        str(output_path),
    ]


def build_ladder_ffmpeg_args(
    input_path: Path,
    output_path: Path,
    *,
    width: int,
    height: int,
    bitrate_kbps: int,
    hls_segment_pattern: Path | None = None,
    include_audio: bool = True,
) -> list[str]:
    args = [
        FFMPEG_BINARY,
        "-y",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
    ]
    if include_audio:
        args.extend(["-map", "0:a?"])
    args.extend(
        [
            "-vf",
            f"scale={width}:{height}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-b:v",
            f"{bitrate_kbps}k",
            "-maxrate",
            f"{bitrate_kbps}k",
            "-bufsize",
            f"{bitrate_kbps * 2}k",
            "-pix_fmt",
            "yuv420p",
        ]
    )
    if include_audio:
        args.extend(["-c:a", "aac", "-b:a", "128k"])
    args.extend(["-sn", "-dn"])
    if hls_segment_pattern is None:
        args.extend(["-movflags", "+faststart", str(output_path)])
    else:
        args.extend(
            [
                "-force_key_frames",
                f"expr:gte(t,n_forced*{HLS_SEGMENT_SECONDS})",
                "-sc_threshold",
                "0",
                "-f",
                "hls",
                "-hls_time",
                str(HLS_SEGMENT_SECONDS),
                "-hls_playlist_type",
                "vod",
                "-hls_flags",
                "independent_segments",
                "-hls_segment_filename",
                str(hls_segment_pattern),
                str(output_path),
            ]
        )
    return args


def build_master_playlist(renditions: list[HLSRendition]) -> str:
    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
        "#EXT-X-INDEPENDENT-SEGMENTS",
    ]
    for rendition in renditions:
        audio_bandwidth = 128_000 if "mp4a.40.2" in rendition["codecs"] else 0
        bandwidth = rendition["target_video_bitrate_kbps"] * 1000 + audio_bandwidth
        lines.extend(
            [
                (
                    f"#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},"
                    f"RESOLUTION={rendition['width']}x{rendition['height']},"
                    f"CODECS=\"{rendition['codecs']}\""
                ),
                rendition["playlist"],
            ]
        )
    return "\n".join(lines) + "\n"


def probe_hls_codecs(segment_path: Path) -> str:
    result = run_media_command(
        [
            FFPROBE_BINARY,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,profile,level",
            "-of",
            "json",
            str(segment_path),
        ],
        timeout_seconds=60,
        timeout_detail="FFprobe inspection timed out",
        failure_detail="Could not inspect an HLS rendition",
        unavailable_detail="FFprobe is unavailable",
        start_error_detail="FFprobe could not be started",
    )
    try:
        streams = json.loads(result.stdout)["streams"]
        codecs = []
        for stream in streams:
            if stream["codec_name"] == "h264":
                profile_prefix = {
                    "Baseline": "42c0",
                    "Constrained Baseline": "42e0",
                    "Main": "4d00",
                    "High": "6400",
                }[stream["profile"]]
                level = int(stream["level"])
                codecs.append(f"avc1.{profile_prefix}{level:02x}")
            elif stream["codec_name"] == "aac":
                codecs.append("mp4a.40.2")
        if not codecs or not any(codec.startswith("avc1.") for codec in codecs):
            raise ValueError("HLS rendition has no supported H.264 video stream")
    except (IndexError, KeyError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=500,
            detail="Could not determine HLS rendition codecs",
        ) from error
    return ",".join(codecs)


def cleanup_expired_hls_streams() -> None:
    stream_root = WORK_DIR / "hls-streams"
    if not stream_root.is_dir():
        return
    expires_before = time.time() - HLS_STREAM_TTL_SECONDS
    for stream_dir in stream_root.iterdir():
        if not stream_dir.is_dir():
            continue
        try:
            uuid.UUID(hex=stream_dir.name)
        except ValueError:
            continue
        if stream_dir.stat().st_mtime < expires_before:
            cleanup_directory(stream_dir)


def run_media_command(
    args: list[str],
    *,
    timeout_seconds: int,
    timeout_detail: str,
    failure_detail: str,
    unavailable_detail: str,
    start_error_detail: str,
) -> subprocess.CompletedProcess:
    try:
        with MEDIA_PROCESS_SEMAPHORE:
            return subprocess.run(
                args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout_seconds,
                check=True,
                text=True,
            )
    except subprocess.TimeoutExpired as error:
        raise HTTPException(status_code=504, detail=timeout_detail) from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(status_code=400, detail=failure_detail) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=500, detail=unavailable_detail) from error
    except OSError as error:
        raise HTTPException(status_code=500, detail=start_error_detail) from error


def stage_upload(file: UploadFile, input_path: Path) -> int:
    total_bytes = 0
    with input_path.open("wb") as destination:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="Video file is too large (maximum 512 MB)",
                )
            destination.write(chunk)

    if total_bytes == 0:
        raise HTTPException(status_code=400, detail="Uploaded video is empty")
    return total_bytes


def probe_video_dimensions(input_path: Path) -> tuple[int, int]:
    result = run_media_command(
        [
            FFPROBE_BINARY,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            str(input_path),
        ],
        timeout_seconds=60,
        timeout_detail="FFprobe inspection timed out",
        failure_detail="Could not inspect the uploaded video",
        unavailable_detail="FFprobe is unavailable",
        start_error_detail="FFprobe could not be started",
    )
    try:
        stream = json.loads(result.stdout)["streams"][0]
        width, height = int(stream["width"]), int(stream["height"])
    except (IndexError, KeyError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file does not contain a valid video stream",
        ) from error
    if width < 2 or height < 2:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file does not contain a valid video stream",
        )
    return width, height


def probe_video_info(input_path: Path) -> dict[str, int | float | str]:
    result = run_media_command(
        [
            FFPROBE_BINARY,
            "-v",
            "error",
            "-show_entries",
            (
                "stream=codec_type,codec_name,width,height,avg_frame_rate,"
                "r_frame_rate,duration:format=duration"
            ),
            "-of",
            "json",
            str(input_path),
        ],
        timeout_seconds=60,
        timeout_detail="FFprobe inspection timed out",
        failure_detail="Could not inspect the uploaded video",
        unavailable_detail="FFprobe is unavailable",
        start_error_detail="FFprobe could not be started",
    )
    try:
        metadata = json.loads(result.stdout)
        if not isinstance(metadata, dict):
            raise ValueError("FFprobe returned invalid metadata")
        streams = metadata.get("streams")
        if not isinstance(streams, list):
            raise ValueError("FFprobe did not return a stream list")
        stream = next(
            (
                item
                for item in streams
                if isinstance(item, dict) and item.get("codec_type") == "video"
            ),
            None,
        )
        if stream is None:
            raise ValueError("FFprobe did not return a video stream")

        width, height = int(stream["width"]), int(stream["height"])
        codec = stream["codec_name"]
        format_metadata = metadata.get("format")
        duration_value = (
            format_metadata.get("duration")
            if isinstance(format_metadata, dict)
            else None
        )
        if duration_value is None:
            duration_value = stream.get("duration")
        duration = float(duration_value)
        frame_rate = None
        for rate_value in (
            stream.get("avg_frame_rate"),
            stream.get("r_frame_rate"),
        ):
            try:
                parsed_rate = float(Fraction(rate_value))
            except (TypeError, ValueError, ZeroDivisionError, OverflowError):
                continue
            if isfinite(parsed_rate) and parsed_rate > 0:
                frame_rate = parsed_rate
                break
    except (IndexError, KeyError, TypeError, ValueError, OverflowError) as error:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file does not contain a valid video stream",
        ) from error

    if (
        width < 2
        or height < 2
        or not isinstance(codec, str)
        or not codec.strip()
        or not isfinite(duration)
        or duration <= 0
        or frame_rate is None
    ):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file does not contain a valid video stream",
        )
    return {
        "duration": duration,
        "width": width,
        "height": height,
        "frame_rate": frame_rate,
        "video_codec": codec.strip(),
    }


def select_ladder_profiles(source_height: int) -> tuple[LadderProfile, ...]:
    profiles = tuple(
        profile
        for profile in LADDER_PROFILES
        if profile["height"] <= source_height
    )
    if profiles:
        return profiles
    fallback_height = source_height - source_height % 2
    if fallback_height < 2:
        raise HTTPException(
            status_code=400,
            detail="Uploaded video resolution is too small to encode",
        )
    return (
        {
            "name": f"{fallback_height}p",
            "height": fallback_height,
            "bitrate_kbps": 400,
        },
    )


def get_rendition_dimensions(
    source_width: int, source_height: int, target_height: int
) -> tuple[int, int]:
    height = min(source_height, target_height)
    scaled_width = int(round((source_width * height / source_height) / 2)) * 2
    width = max(2, min(source_width, scaled_width))
    if width % 2:
        width -= 1
    return width, height


def cleanup_directory(directory: Path) -> None:
    try:
        shutil.rmtree(directory)
    except FileNotFoundError:
        pass


def create_hls_renditions(
    input_path: Path,
    asset_dir: Path,
    source_width: int,
    source_height: int,
) -> list[HLSRendition]:
    asset_dir.mkdir(parents=True)
    renditions: list[HLSRendition] = []
    for profile in select_ladder_profiles(source_height):
        width, height = get_rendition_dimensions(
            source_width, source_height, profile["height"]
        )
        stem = f"{profile['name']}_{profile['bitrate_kbps']}k"
        playlist_name = f"{stem}.m3u8"
        playlist_path = asset_dir / playlist_name
        segment_pattern = asset_dir / f"{stem}_%03d.ts"
        args = build_ladder_ffmpeg_args(
            input_path,
            playlist_path,
            width=width,
            height=height,
            bitrate_kbps=profile["bitrate_kbps"],
            hls_segment_pattern=segment_pattern,
            include_audio=False,
        )
        run_media_command(
            args,
            timeout_seconds=FFMPEG_TIMEOUT_SECONDS,
            timeout_detail="FFmpeg HLS ladder generation timed out",
            failure_detail="Could not generate the HLS encoding ladder",
            unavailable_detail="FFmpeg is unavailable",
            start_error_detail="FFmpeg could not be started",
        )
        if (
            not playlist_path.is_file()
            or playlist_path.stat().st_size == 0
        ):
            raise HTTPException(
                status_code=500,
                detail="FFmpeg completed without producing a valid HLS rendition",
            )
        segment_paths = sorted(asset_dir.glob(f"{stem}_*.ts"))
        if not segment_paths:
            raise HTTPException(
                status_code=500,
                detail="FFmpeg completed without producing a valid HLS rendition",
            )
        renditions.append(
            {
                "name": profile["name"],
                "width": width,
                "height": height,
                "target_video_bitrate_kbps": profile["bitrate_kbps"],
                "codecs": probe_hls_codecs(segment_paths[0]),
                "playlist": playlist_name,
            }
        )

    (asset_dir / "master.m3u8").write_text(
        build_master_playlist(renditions),
        encoding="utf-8",
    )
    return renditions


@app.post("/video/convert", summary="Convert an uploaded video")
def convert_video(
    file: UploadFile = File(..., description="Input video file"),
    codec: Codec = Form(
        ...,
        description="Codec: vp8=VP8, vp9=VP9, h265=H.265/HEVC, av1=AV1",
    ),
):
    """Encode an uploaded video and download the converted file."""
    request_dir = WORK_DIR / uuid.uuid4().hex
    download_ready = False

    try:
        request_dir.mkdir(parents=True)
        input_path = request_dir / "input_video"
        stage_upload(file, input_path)

        profile = CODEC_PROFILES[codec]
        output_name = f"converted_{uuid.uuid4().hex}.{profile['container']}"
        output_path = request_dir / output_name
        args = build_ffmpeg_args(input_path, output_path, codec)

        run_media_command(
            args,
            timeout_seconds=FFMPEG_TIMEOUT_SECONDS,
            timeout_detail="FFmpeg conversion timed out",
            failure_detail=(
                "Could not encode the uploaded video with the selected codec"
            ),
            unavailable_detail="FFmpeg is unavailable",
            start_error_detail="FFmpeg could not be started",
        )

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise HTTPException(
                status_code=500,
                detail="FFmpeg completed without producing a valid output file",
            )

        # FileResponse needs the directory to remain until the download completes.
        # Returning a cleanup task keeps local converted files temporary.
        background = BackgroundTasks()
        background.add_task(cleanup_directory, request_dir)
        download_ready = True
        return FileResponse(
            output_path,
            media_type=profile["media_type"],
            filename=output_name,
            background=background,
        )
    finally:
        try:
            file.file.close()
        finally:
            if not download_ready:
                cleanup_directory(request_dir)


@app.post("/video/info", summary="Inspect an uploaded video's metadata")
def get_video_info(
    file: UploadFile = File(..., description="Input video file"),
) -> dict[str, int | float | str]:
    """Return duration, dimensions, frame rate, and codec for an uploaded video."""
    request_dir = WORK_DIR / uuid.uuid4().hex

    try:
        request_dir.mkdir(parents=True)
        input_path = request_dir / "input_video"
        stage_upload(file, input_path)
        return probe_video_info(input_path)
    finally:
        try:
            file.file.close()
        finally:
            cleanup_directory(request_dir)


@app.post(
    "/video/ladder",
    summary="Create an encoding ladder",
    response_class=ZipFileResponse,
    responses={
        200: {
            "description": "ZIP archive of H.264 renditions and JSON manifest",
            "content": {
                "application/zip": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        }
    },
)
def create_encoding_ladder(
    file: UploadFile = File(..., description="Input video file"),
):
    """Create a ZIP containing H.264 renditions and their JSON manifest."""
    request_dir = WORK_DIR / uuid.uuid4().hex
    download_ready = False

    try:
        request_dir.mkdir(parents=True)
        input_path = request_dir / "input_video"
        stage_upload(file, input_path)
        source_width, source_height = probe_video_dimensions(input_path)
        profiles = select_ladder_profiles(source_height)
        renditions = []

        for profile in profiles:
            width, height = get_rendition_dimensions(
                source_width, source_height, profile["height"]
            )
            output_name = f"{profile['name']}_{profile['bitrate_kbps']}k.mp4"
            output_path = request_dir / output_name
            args = build_ladder_ffmpeg_args(
                input_path,
                output_path,
                width=width,
                height=height,
                bitrate_kbps=profile["bitrate_kbps"],
            )
            run_media_command(
                args,
                timeout_seconds=FFMPEG_TIMEOUT_SECONDS,
                timeout_detail="FFmpeg encoding ladder generation timed out",
                failure_detail="Could not generate the encoding ladder",
                unavailable_detail="FFmpeg is unavailable",
                start_error_detail="FFmpeg could not be started",
            )
            if not output_path.is_file() or output_path.stat().st_size == 0:
                raise HTTPException(
                    status_code=500,
                    detail="FFmpeg completed without producing a valid rendition",
                )
            renditions.append(
                {
                    "name": profile["name"],
                    "width": width,
                    "height": height,
                    "target_video_bitrate_kbps": profile["bitrate_kbps"],
                    "file": output_name,
                }
            )

        manifest = {
            "video_codec": "H.264/AVC",
            "audio_codec": "AAC when the input contains audio",
            "renditions": renditions,
        }
        archive_path = request_dir / "encoding_ladder.zip"
        with zipfile.ZipFile(
            archive_path, "w", compression=zipfile.ZIP_STORED
        ) as archive:
            for rendition in renditions:
                archive.write(
                    request_dir / rendition["file"],
                    arcname=rendition["file"],
                )
            archive.writestr(
                "encoding_ladder.json",
                json.dumps(manifest, indent=2),
            )

        background = BackgroundTasks()
        background.add_task(cleanup_directory, request_dir)
        download_ready = True
        return ZipFileResponse(
            archive_path,
            media_type="application/zip",
            filename="encoding_ladder.zip",
            background=background,
        )
    finally:
        try:
            file.file.close()
        finally:
            if not download_ready:
                cleanup_directory(request_dir)


@app.get("/video/player", summary="Open the adaptive HLS video player")
def hls_video_player():
    return FileResponse(PLAYER_HTML, media_type="text/html")


@app.post(
    "/video/ladder/hls",
    summary="Create and host an HLS encoding ladder",
    responses={
        200: {
            "description": (
                "HLS stream URLs and rendition metadata; streams expire after "
                "one hour without requests."
            )
        }
    },
)
def create_hls_encoding_ladder(
    file: UploadFile = File(..., description="Input video file"),
):
    stream_id = uuid.uuid4().hex
    stream_root = WORK_DIR / "hls-streams" / stream_id
    work_dir = stream_root / "work"
    asset_dir = stream_root / "assets"
    stream_ready = False

    try:
        cleanup_expired_hls_streams()
        work_dir.mkdir(parents=True)
        input_path = work_dir / "input_video"
        stage_upload(file, input_path)
        source_width, source_height = probe_video_dimensions(input_path)
        renditions = create_hls_renditions(
            input_path,
            asset_dir,
            source_width,
            source_height,
        )
        cleanup_directory(work_dir)
        stream_ready = True
        return {
            "stream_id": stream_id,
            "audio_included": False,
            "master_playlist_url": (
                f"/video/streams/{stream_id}/assets/master.m3u8"
            ),
            "player_url": f"/video/player?stream_id={stream_id}",
            "segment_duration_seconds": HLS_SEGMENT_SECONDS,
            "renditions": renditions,
        }
    finally:
        try:
            file.file.close()
        finally:
            if not stream_ready:
                cleanup_directory(stream_root)


@app.get(
    "/video/streams/{stream_id}/assets/{asset_path:path}",
    include_in_schema=False,
)
def serve_hls_asset(stream_id: str, asset_path: str):
    try:
        stream_id = uuid.UUID(hex=stream_id).hex
    except ValueError as error:
        raise HTTPException(status_code=404, detail="HLS stream not found") from error

    cleanup_expired_hls_streams()
    stream_root = WORK_DIR / "hls-streams" / stream_id
    asset_root = (stream_root / "assets").resolve()
    asset_path_on_disk = (asset_root / asset_path).resolve()
    if (
        not asset_path_on_disk.is_relative_to(asset_root)
        or asset_path_on_disk == asset_root
        or not asset_path_on_disk.is_file()
    ):
        raise HTTPException(status_code=404, detail="HLS asset not found")

    os.utime(stream_root, None)
    media_type = (
        "application/vnd.apple.mpegurl"
        if asset_path_on_disk.suffix.lower() == ".m3u8"
        else "video/mp2t"
    )
    return FileResponse(
        asset_path_on_disk,
        media_type=media_type,
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/", include_in_schema=False)
@app.get("/studio", include_in_schema=False)
def video_studio():
    return FileResponse(STUDIO_HTML, media_type="text/html")
