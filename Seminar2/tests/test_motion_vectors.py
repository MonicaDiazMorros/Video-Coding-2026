"""Tests for the motion vector visualization endpoint."""

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_motion_vectors_success(tmp_path):
    source = tmp_path / "bbb_20s.mp4"
    source.touch()

    def fake_conversion(input_path, output_path):
        Path(output_path).write_bytes(b"test video")
        return output_path

    with patch.object(main, "DATA_DIR", tmp_path), \
         patch.object(
             main,
             "motion_vectors_remote",
             side_effect=fake_conversion,
         ):
        response = client.post(
            "/video/motion-vectors",
            params={"filename": source.name},
        )

    assert response.status_code == 200
    assert response.json()["filename"].endswith(".mp4")
    assert response.json()["size_bytes"] > 0


def test_motion_vectors_missing_video(tmp_path):
    with patch.object(main, "DATA_DIR", tmp_path):
        response = client.post(
            "/video/motion-vectors",
            params={"filename": "missing.mp4"},
        )

    assert response.status_code == 404


def test_motion_vectors_path_traversal():
    response = client.post(
        "/video/motion-vectors",
        params={"filename": "../secret.mp4"},
    )

    assert response.status_code == 400


def test_motion_vectors_invalid_extension():
    response = client.post(
        "/video/motion-vectors",
        params={"filename": "document.txt"},
    )

    assert response.status_code == 400