"""Unit tests for FFprobe metadata extraction."""

import json
import subprocess
from types import SimpleNamespace

import pytest

from services.video import get_video_info


def test_get_video_info_parses_ffprobe_output(monkeypatch, tmp_path):
    video_path = tmp_path / "sample.mp4"
    expected_metadata = {
        "format": {"duration": "12.5"},
        "streams": [{
            "index": 0,
            "codec_type": "video",
            "width": 1920,
            "height": 1080,
            "avg_frame_rate": "30000/1001",
            "r_frame_rate": "30/1",
            "codec_name": "h264",
            "profile": "High",
            "level": 41,
            "pix_fmt": "yuv420p",
            "bit_rate": "3000000",
            "nb_frames": "375",
        }],
        "format": {
            "duration": "12.5",
            "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
            "size": "1000000",
            "bit_rate": "3200000",
        },
    }
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(stdout=json.dumps(expected_metadata))

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = get_video_info(video_path)

    assert result["duration_seconds"] == 12.5
    assert result["resolution"] == {"width": 1920, "height": 1080}
    assert result["frame_rate_fps"] == pytest.approx(29.97002997)
    assert result["codec"] == "h264"
    assert result["profile"] == "High"
    assert result["level"] == 41
    assert result["bitrate_bps"] == 3000000
    assert result["pixel_format"] == "yuv420p"
    assert result["size_bytes"] == 1000000
    assert result["frame_count"] == 375
    assert calls[0][0][0] == "ffprobe"
    assert calls[0][0][-1] == str(video_path)
    assert calls[0][0][calls[0][0].index("-of") + 1] == "json"
    assert calls[0][1]["check"] is True
    assert calls[0][1]["timeout"] == 60


def test_get_video_info_rejects_missing_video_stream(monkeypatch, tmp_path):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            stdout=json.dumps({"format": {"duration": "2"}, "streams": []})
        ),
    )

    with pytest.raises(ValueError, match="No video stream"):
        get_video_info(tmp_path / "audio.mp4")


@pytest.mark.parametrize(
    "section, field, value",
    [
        ("format", "duration", "nan"),
        ("format", "duration", "inf"),
        ("format", "duration", "0"),
        ("format", "duration", "-1"),
        ("streams", "width", 0),
        ("streams", "height", -1),
        ("streams", "frame_rates", "0/0"),
        ("streams", "codec_name", ""),
    ],
)
def test_get_video_info_rejects_invalid_required_metadata(
    monkeypatch, tmp_path, section, field, value
):
    metadata = {
        "format": {"duration": "12.5"},
        "streams": [{
            "width": 1920,
            "height": 1080,
            "avg_frame_rate": "30/1",
            "r_frame_rate": "30/1",
            "codec_name": "h264",
        }],
    }
    if field == "frame_rates":
        metadata["streams"][0]["avg_frame_rate"] = value
        metadata["streams"][0]["r_frame_rate"] = value
    else:
        target = metadata[section] if section == "format" else metadata["streams"][0]
        target[field] = value
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(stdout=json.dumps(metadata)),
    )

    with pytest.raises(ValueError, match="incomplete or invalid"):
        get_video_info(tmp_path / "invalid.mp4")


def test_get_video_info_propagates_ffprobe_failure(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args[0])

    monkeypatch.setattr(subprocess, "run", fail)

    with pytest.raises(subprocess.CalledProcessError):
        get_video_info(tmp_path / "broken.mp4")


def test_video_info_endpoint_accepts_uploaded_video(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app import main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    expected = {
        "duration_seconds": 10.0,
        "resolution": {"width": 1280, "height": 720},
        "frame_rate_fps": 25.0,
        "codec": "h264",
        "profile": "High",
        "level": 40,
        "bitrate_bps": 1500000,
        "pixel_format": "yuv420p",
        "container": "mov,mp4,m4a,3gp,3g2,mj2",
        "size_bytes": 2000000,
        "frame_count": 250,
    }
    monkeypatch.setattr(main, "video_info_remote", lambda path: expected)

    response = TestClient(main.app).post(
        "/video/info",
        files={"file": ("sample.mp4", b"video-data", "video/mp4")},
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_video_info_endpoint_rejects_empty_upload(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app import main

    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    response = TestClient(main.app).post(
        "/video/info",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert response.status_code == 400
