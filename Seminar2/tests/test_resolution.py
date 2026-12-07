import subprocess
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import main
from services.resize_video import resize_video
from services.chroma_video import chroma_video
from ffmpeg_service.main import validate_data_path
from fastapi import HTTPException


def test_resize_video_builds_ffmpeg_command(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: calls.append((command, kwargs)))
    source, output = tmp_path / "source.mp4", tmp_path / "output.mp4"

    assert resize_video(source, output, 640, 360) == str(output)
    assert calls[0][0][0] == "ffmpeg"
    assert calls[0][0][calls[0][0].index("-vf") + 1] == "scale=640:360"
    assert calls[0][1]["check"] is True
    assert calls[0][1]["timeout"] == 3600


def test_resolution_endpoint_returns_playable_url(monkeypatch, tmp_path):
    source = tmp_path / "bbb_sunflower_1080p_30fps_normal.mp4"
    source.write_bytes(b"video")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "SOURCE_VIDEO", source)
    monkeypatch.setattr(main, "resize_video_remote", lambda *args: args[1])
    client = TestClient(main.app)

    response = client.post("/video/resolution", json={"width": 640, "height": 360})

    assert response.status_code == 200
    result = response.json()
    assert result["width"] == 640
    assert result["height"] == 360
    assert result["video_url"].startswith("/video/output/bbb_640x360_")


def test_resolution_endpoint_rejects_out_of_range_dimensions():
    response = TestClient(main.app).post("/video/resolution", json={"width": 0, "height": 360})
    assert response.status_code == 422


def test_home_page_has_resolution_form_and_video_preview():
    response = TestClient(main.app).get("/")
    assert response.status_code == 200
    assert "video/resolution" in response.text
    assert '<video id="preview" controls>' in response.text
    assert "video/chroma/compare" in response.text
    assert 'id="chroma-results"' in response.text


def test_chroma_video_uses_pixel_format_for_selected_mode(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: calls.append((command, kwargs)))
    output = tmp_path / "chroma.mp4"

    assert chroma_video(tmp_path / "source.mp4", output, "4:2:2") == str(output)
    command = calls[0][0]
    assert command[command.index("-pix_fmt") + 1] == "yuv422p"
    assert command[command.index("-crf") + 1] == "23"
    assert calls[0][1]["check"] is True


def test_chroma_endpoint_returns_output_size(monkeypatch, tmp_path):
    source = tmp_path / "bbb_sunflower_1080p_30fps_normal.mp4"
    source.write_bytes(b"source")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "SOURCE_VIDEO", source)

    def fake_chroma(input_path, output_path, mode):
        Path(output_path).write_bytes(mode.encode())
        return output_path

    monkeypatch.setattr(main, "chroma_video_remote", fake_chroma)
    response = TestClient(main.app).post("/video/chroma", json={"mode": "4:2:0"})

    assert response.status_code == 200
    result = response.json()
    assert result["mode"] == "4:2:0"
    assert result["size_bytes"] == len("4:2:0")
    assert result["video_url"].startswith("/video/output/bbb_chroma_4_2_0_")


def test_chroma_compare_returns_all_three_sizes(monkeypatch, tmp_path):
    source = tmp_path / "bbb_sunflower_1080p_30fps_normal.mp4"
    source.write_bytes(b"source")
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "SOURCE_VIDEO", source)

    def fake_chroma(input_path, output_path, mode):
        Path(output_path).write_bytes(mode.encode())
        return output_path

    monkeypatch.setattr(main, "chroma_video_remote", fake_chroma)
    response = TestClient(main.app).post("/video/chroma/compare")

    assert response.status_code == 200
    result = response.json()
    assert [item["mode"] for item in result["results"]] == ["4:4:4", "4:2:2", "4:2:0"]
    assert all(item["size_bytes"] > 0 for item in result["results"])


def test_chroma_endpoint_rejects_unsupported_mode():
    response = TestClient(main.app).post("/video/chroma", json={"mode": "4:1:1"})
    assert response.status_code == 422


def test_chroma_worker_rejects_paths_outside_data():
    import pytest
    with pytest.raises(HTTPException) as error:
        validate_data_path("/outside/input.mp4", must_exist=True)
    assert error.value.status_code == 400
