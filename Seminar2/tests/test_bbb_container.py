"""Tests for the BBB container endpoints."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main
from ffmpeg_service import main as worker


client = TestClient(main.app)
worker_client = TestClient(worker.app)


def test_bbb_container_success(tmp_path):
    source = tmp_path / "input.mp4"
    source.touch()

    def fake_conversion(input_path, output_path):
        from pathlib import Path
        Path(output_path).write_bytes(b"test video")
        return output_path

    with patch.object(main, "SOURCE_VIDEO", source), \
         patch.object(main, "DATA_DIR", tmp_path), \
         patch.object(
             main,
             "bbb_container_remote",
             side_effect=fake_conversion,
         ):
        response = client.post("/video/bbb-container")

    assert response.status_code == 200
    assert response.json()["filename"].endswith(".mp4")
    assert response.json()["size_bytes"] > 0


def test_bbb_container_missing_source(tmp_path):
    with patch.object(
        main, "SOURCE_VIDEO", tmp_path / "missing.mp4"
    ):
        response = client.post("/video/bbb-container")

    assert response.status_code == 404


def test_bbb_container_path_traversal():
    response = worker_client.post(
        "/video/bbb-container",
        json={
            "input_path": "/data/../etc/passwd",
            "output_path": "/data/output.mp4",
        },
    )

    assert response.status_code == 400