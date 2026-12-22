"""Tests for the GOP Explorer endpoint."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_gop_explorer_success(tmp_path):
    source = tmp_path / "bbb_gop_a.mp4"
    source.touch()

    mock_result = {
        "total_frames": 3,
        "frame_counts": {"I": 1, "P": 1, "B": 1},
        "average_frame_sizes_bytes": {
            "I": 1000,
            "P": 500,
            "B": 100,
        },
        "file_size_bytes": 1600,
        "frames": [
            {"index": 0, "type": "I", "size_bytes": 1000},
            {"index": 1, "type": "B", "size_bytes": 100},
            {"index": 2, "type": "P", "size_bytes": 500},
        ],
    }

    with patch.object(main, "DATA_DIR", tmp_path), \
         patch.object(
             main,
             "gop_explorer_remote",
             return_value=mock_result,
         ):
        response = client.post(
            "/video/gop-explorer",
            params={"filename": source.name},
        )

    assert response.status_code == 200
    assert response.json() == mock_result


def test_gop_explorer_missing_video(tmp_path):
    with patch.object(main, "DATA_DIR", tmp_path):
        response = client.post(
            "/video/gop-explorer",
            params={"filename": "missing.mp4"},
        )

    assert response.status_code == 404


def test_gop_explorer_path_traversal():
    response = client.post(
        "/video/gop-explorer",
        params={"filename": "../secret.mp4"},
    )

    assert response.status_code == 400


def test_gop_explorer_invalid_extension():
    response = client.post(
        "/video/gop-explorer",
        params={"filename": "document.txt"},
    )

    assert response.status_code == 400