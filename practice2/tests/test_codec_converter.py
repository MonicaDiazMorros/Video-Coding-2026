import io
import json
import subprocess
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from codec_converter import (
    HLS_SEGMENT_SECONDS,
    app,
    build_ladder_ffmpeg_args,
    select_ladder_profiles,
)


client = TestClient(app)


@pytest.mark.parametrize(
    ("codec", "container", "encoder"),
    [
        ("vp8", "webm", "libvpx"),
        ("vp9", "webm", "libvpx-vp9"),
        ("h265", "mp4", "libx265"),
        ("av1", "mkv", "libaom-av1"),
    ],
)
def test_codec_mapping_and_success_download(
    monkeypatch, tmp_path, codec, container, encoder
):
    calls = []
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        assert args[0] == "ffmpeg"
        assert "-i" in args
        assert args[args.index("-c:v") + 1] == encoder
        output = Path(args[-1])
        output.write_bytes(b"converted-video")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)

    response = client.post(
        "/video/convert",
        data={"codec": codec},
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.content == b"converted-video"
    assert response.headers["content-disposition"].endswith("." + container + '"')
    assert "content-type" in response.headers
    assert calls[0][1]["check"] is True
    assert calls[0][1]["timeout"] == 600
    assert calls[0][1]["stdin"] == subprocess.DEVNULL
    if codec in ("vp8", "vp9", "av1"):
        assert calls[0][0][calls[0][0].index("-ac:a") + 1] == "2"
    assert list(tmp_path.iterdir()) == []


def test_invalid_codec():
    response = client.post(
        "/video/convert",
        data={"codec": "h264"},
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )
    assert response.status_code == 422


def test_empty_input():
    response = client.post(
        "/video/convert",
        data={"codec": "vp9"},
        files={"file": ("input.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_ffmpeg_called_process_error(monkeypatch, tmp_path):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)

    def fake_run(args, **kwargs):
        raise subprocess.CalledProcessError(
            1, args, stderr="Invalid data found when processing input"
        )

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/convert",
        data={"codec": "av1"},
        files={"file": ("input.bin", b"not-a-video", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Could not encode the uploaded video with the selected codec"
    )
    assert list(tmp_path.iterdir()) == []


def test_upload_size_limit(monkeypatch):
    monkeypatch.setattr("codec_converter.MAX_UPLOAD_BYTES", 1024)
    response = client.post(
        "/video/convert",
        data={"codec": "vp8"},
        files={"file": ("large.mp4", b"x" * 2048, "video/mp4")},
    )
    assert response.status_code == 413


def test_ffmpeg_timeout(monkeypatch):
    def fake_run(args, **kwargs):
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/convert",
        data={"codec": "h265"},
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )
    assert response.status_code == 504


def test_ffmpeg_unavailable(monkeypatch):
    def fake_run(args, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/convert",
        data={"codec": "vp8"},
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )
    assert response.status_code == 500
    assert "unavailable" in response.json()["detail"].lower()


def test_video_info_returns_metadata_from_first_video_stream(monkeypatch, tmp_path):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(
            args,
            0,
            json.dumps(
                {
                    "streams": [
                        {"codec_type": "audio", "codec_name": "aac"},
                        {
                            "codec_type": "video",
                            "codec_name": "h264",
                            "width": 1920,
                            "height": 1080,
                            "avg_frame_rate": "30000/1001",
                            "r_frame_rate": "30/1",
                        },
                        {
                            "codec_type": "video",
                            "codec_name": "hevc",
                            "width": 640,
                            "height": 360,
                            "avg_frame_rate": "25/1",
                        },
                    ],
                    "format": {"duration": "12.5"},
                }
            ),
            "",
        )

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/info",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == {
        "duration": 12.5,
        "width": 1920,
        "height": 1080,
        "frame_rate": pytest.approx(30000 / 1001),
        "video_codec": "h264",
    }
    assert calls[0][0][0] == "ffprobe"
    entries = (
        "stream=codec_type,codec_name,width,height,avg_frame_rate,"
        "r_frame_rate,duration:format=duration"
    )
    assert entries in calls[0][0]
    assert calls[0][1]["timeout"] == 60
    assert calls[0][1]["check"] is True
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "metadata",
    [
        "not-json",
        {"streams": []},
        {"streams": [{"codec_type": "audio", "codec_name": "aac"}]},
        {
            "streams": [
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1920,
                    "height": 1080,
                    "avg_frame_rate": "0/0",
                }
            ],
            "format": {"duration": "10"},
        },
        {"streams": [{"codec_type": "video"}]},
    ],
)
def test_video_info_rejects_missing_or_invalid_video_metadata(
    monkeypatch, tmp_path, metadata
):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)

    def fake_run(args, **kwargs):
        stdout = metadata if isinstance(metadata, str) else json.dumps(metadata)
        return subprocess.CompletedProcess(args, 0, stdout, "")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/info",
        files={"file": ("input.bin", b"not-a-video", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Uploaded file does not contain a valid video stream"
    )
    assert list(tmp_path.iterdir()) == []


def test_video_info_uses_ffprobe_timeout_handling(monkeypatch, tmp_path):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)

    def fake_run(args, **kwargs):
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/info",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 504
    assert response.json()["detail"] == "FFprobe inspection timed out"
    assert list(tmp_path.iterdir()) == []


def test_ladder_endpoint_returns_all_renditions_and_manifest(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)
    monkeypatch.setattr(
        "codec_converter.probe_video_dimensions",
        lambda input_path: (1920, 1080),
    )

    def fake_run(args, **kwargs):
        calls.append(args)
        Path(args[-1]).write_bytes(b"rendition")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/ladder",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        manifest = json.loads(archive.read("encoding_ladder.json"))

    assert names == [
        "1080p_5000k.mp4",
        "720p_2500k.mp4",
        "480p_1000k.mp4",
        "360p_600k.mp4",
        "encoding_ladder.json",
    ]
    assert [item["height"] for item in manifest["renditions"]] == [
        1080,
        720,
        480,
        360,
    ]
    assert [args[args.index("-vf") + 1] for args in calls] == [
        "scale=1920:1080",
        "scale=1280:720",
        "scale=854:480",
        "scale=640:360",
    ]
    assert list(tmp_path.iterdir()) == []


def test_ladder_omits_renditions_above_source_resolution(monkeypatch, tmp_path):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)
    monkeypatch.setattr(
        "codec_converter.probe_video_dimensions",
        lambda input_path: (1280, 720),
    )

    def fake_run(args, **kwargs):
        Path(args[-1]).write_bytes(b"rendition")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/ladder",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        manifest = json.loads(archive.read("encoding_ladder.json"))
    assert [item["name"] for item in manifest["renditions"]] == [
        "720p",
        "480p",
        "360p",
    ]


def test_ladder_uses_native_size_for_source_below_360p():
    assert select_ladder_profiles(240) == (
        {"name": "240p", "height": 240, "bitrate_kbps": 400},
    )


def test_ladder_ffmpeg_error_returns_400_and_cleans_up(
    monkeypatch, tmp_path
):
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)
    monkeypatch.setattr(
        "codec_converter.probe_video_dimensions",
        lambda input_path: (1920, 1080),
    )

    def fake_run(args, **kwargs):
        raise subprocess.CalledProcessError(1, args, stderr="encoder error")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/ladder",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Could not generate the encoding ladder"
    assert list(tmp_path.iterdir()) == []


def test_ladder_openapi_documents_zip_download():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    operation = response.json()["paths"]["/video/ladder"]["post"]
    assert operation["requestBody"]["content"]["multipart/form-data"]
    assert operation["responses"]["200"]["content"]["application/zip"][
        "schema"
    ] == {"type": "string", "format": "binary"}


def test_hls_ladder_command_forces_aligned_keyframes(tmp_path):
    segment_pattern = tmp_path / "360p_%03d.ts"
    args = build_ladder_ffmpeg_args(
        tmp_path / "input.mp4",
        tmp_path / "360p.m3u8",
        width=640,
        height=360,
        bitrate_kbps=600,
        hls_segment_pattern=segment_pattern,
        include_audio=False,
    )

    assert args[args.index("-f") + 1] == "hls"
    assert args[args.index("-hls_time") + 1] == str(HLS_SEGMENT_SECONDS)
    assert args[args.index("-hls_segment_filename") + 1] == str(segment_pattern)
    assert "-hls_playlist_type" in args
    assert "-force_key_frames" in args
    assert "0:a?" not in args
    assert "-c:a" not in args


def test_hls_endpoint_generates_master_and_serves_player_assets(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr("codec_converter.WORK_DIR", tmp_path)
    monkeypatch.setattr(
        "codec_converter.probe_video_dimensions",
        lambda input_path: (1920, 1080),
    )

    def fake_run(args, **kwargs):
        calls.append(args)
        if args[0] == "ffprobe":
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "streams": [
                            {"codec_name": "h264", "profile": "High", "level": 40}
                        ]
                    }
                ),
                "",
            )
        playlist = Path(args[-1])
        segment_pattern = Path(args[args.index("-hls_segment_filename") + 1])
        playlist.write_text(
            "#EXTM3U\n#EXTINF:4.0,\n"
            f"{segment_pattern.name.replace('%03d', '000')}\n#EXT-X-ENDLIST\n",
            encoding="utf-8",
        )
        segment_path = playlist.parent / segment_pattern.name.replace(
            "%03d", "000"
        )
        segment_path.write_bytes(b"segment")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr("codec_converter.subprocess.run", fake_run)
    response = client.post(
        "/video/ladder/hls",
        files={"file": ("input.mp4", b"fake-video", "video/mp4")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["audio_included"] is False
    assert len(result["renditions"]) == 4
    assert [item["height"] for item in result["renditions"]] == [
        1080,
        720,
        480,
        360,
    ]
    assert all(
        args[0] == "ffprobe" or "-force_key_frames" in args for args in calls
    )

    master = client.get(result["master_playlist_url"])
    assert master.status_code == 200
    assert master.headers["content-type"].startswith(
        "application/vnd.apple.mpegurl"
    )
    assert master.text.count("#EXT-X-STREAM-INF") == 4
    assert master.text.count('CODECS="avc1.640028"') == 4
    first_playlist = result["renditions"][0]["playlist"]
    variant = client.get(
        f"/video/streams/{result['stream_id']}/assets/{first_playlist}"
    )
    assert variant.status_code == 200
    assert variant.text.startswith("#EXTM3U")
    segment = client.get(
        f"/video/streams/{result['stream_id']}/assets/1080p_5000k_000.ts"
    )
    assert segment.status_code == 200
    assert segment.content == b"segment"
    player = client.get("/video/player")
    assert player.status_code == 200
    assert "Adaptive HLS player" in player.text
    assert "hls.currentLevel" in player.text


def test_video_studio_serves_codec_ladder_progress_and_preview_ui():
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Single codec" in response.text
    assert "Adaptive HLS ladder" in response.text
    assert 'id="upload-progress"' in response.text
    assert 'id="video-preview"' in response.text
    assert 'id="hls-player"' in response.text
    assert 'request.upload.addEventListener("progress"' in response.text
    assert "HLS ladder ready · press Play in the player below." in response.text
