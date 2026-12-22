"""Tests for the track counter endpoint."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)

EXPECTED_RESULT = {
    "total_tracks": 4,
    "tracks": [
        {"index": 0, "type": "video", "codec": "h264"},
        {"index": 1, "type": "audio", "codec": "aac"},
        {"index": 2, "type": "audio", "codec": "mp3"},
        {"index": 3, "type": "audio", "codec": "ac3"},
    ],
}


def test_track_counter_success(tmp_path):
    source = tmp_path / "bbb_20s.mp4"
    source.touch()

    with patch.object(main, "DATA_DIR", tmp_path), \
         patch.object(
             main,
             "track_counter_remote",
             return_value=EXPECTED_RESULT,
         ):
        response = client.post(
            "/video/track-counter",
            params={"filename": source.name},
        )

    assert response.status_code == 200
    assert response.json() == EXPECTED_RESULT


def test_track_counter_missing_video(tmp_path):
    with patch.object(main, "DATA_DIR", tmp_path):
        response = client.post(
            "/video/track-counter",
            params={"filename": "missing.mp4"},
        )

    assert response.status_code == 404


def test_track_counter_path_traversal():
    response = client.post(
        "/video/track-counter",
        params={"filename": "../secret.mp4"},
    )

    assert response.status_code == 400


def test_track_counter_invalid_extension():
    response = client.post(
        "/video/track-counter",
        params={"filename": "document.txt"},
    )

    assert response.status_code == 400