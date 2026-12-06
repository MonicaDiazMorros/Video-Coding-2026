
"""Integration tests for every public JPEG-as-a-Service endpoint."""

import io
from pathlib import Path

import pytest
from PIL import Image

from app import main


def assert_jpeg_response(response, expected_size=None):
    """Check that an endpoint returned a readable JPEG image."""
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/jpeg")

    with Image.open(io.BytesIO(response.content)) as result:
        assert result.format == "JPEG"

        if expected_size is not None:
            assert result.size == expected_size


# --------------------------------------------------
# 1. GET /health
# --------------------------------------------------

def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --------------------------------------------------
# 2. POST /color/rgb-to-yuv
# --------------------------------------------------

def test_rgb_to_yuv_white(client):
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 255, "g": 255, "b": 255},
    )

    assert response.status_code == 200

    result = response.json()

    assert set(result) == {"y", "u", "v"}
    assert result["y"] == pytest.approx(235.045, abs=0.01)
    assert result["u"] == pytest.approx(128.0, abs=0.01)
    assert result["v"] == pytest.approx(128.0, abs=0.01)


def test_rgb_to_yuv_rejects_out_of_range_channel(client):
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 256, "g": 0, "b": 0},
    )

    assert response.status_code == 422


def test_rgb_to_yuv_requires_all_channels(client):
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 10, "g": 20},
    )

    assert response.status_code == 422


# --------------------------------------------------
# 3. POST /image/resize
# --------------------------------------------------

def test_resize_returns_resized_jpeg(
    client, monkeypatch, tmp_path, png_bytes
):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)

    def fake_resize_remote(input_path, factor, opt):
        output_path = Path(input_path).with_name("resized.jpg")

        with Image.open(input_path) as source:
            source.resize(
                (
                    source.width // factor,
                    source.height // factor,
                )
            ).save(output_path, format="JPEG")

        return str(output_path)

    monkeypatch.setattr(main, "resize_remote", fake_resize_remote)

    response = client.post(
        "/image/resize",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "factor": "2",
            "opt": "1",
        },
    )

    assert_jpeg_response(response, expected_size=(8, 6))


def test_resize_rejects_factor_below_one(client, png_bytes):
    response = client.post(
        "/image/resize",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "factor": "0",
            "opt": "1",
        },
    )

    assert response.status_code == 422


def test_resize_rejects_unknown_algorithm(client, png_bytes):
    response = client.post(
        "/image/resize",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "factor": "2",
            "opt": "4",
        },
    )

    assert response.status_code == 422


def test_resize_maps_ffmpeg_failure_to_502(
    client, monkeypatch, tmp_path, png_bytes
):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)

    def failed_resize(*args, **kwargs):
        import requests
        raise requests.RequestException("FFmpeg unavailable")

    monkeypatch.setattr(main, "resize_remote", failed_resize)

    response = client.post(
        "/image/resize",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "factor": "2",
            "opt": "1",
        },
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "FFmpeg service unavailable or failed"
    )


# --------------------------------------------------
# 4. POST /image/chroma
# --------------------------------------------------

@pytest.mark.parametrize(
    "mode",
    ["4:4:4", "4:2:2", "4:2:0"],
)
def test_chroma_returns_jpeg_for_supported_modes(
    client, monkeypatch, tmp_path, png_bytes, mode
):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)

    def fake_chroma_remote(input_path, selected_mode):
        output_path = Path(input_path).with_name("chroma.jpg")

        with Image.open(input_path) as source:
            source.save(output_path, format="JPEG")

        return str(output_path)

    monkeypatch.setattr(main, "chroma_remote", fake_chroma_remote)

    response = client.post(
        "/image/chroma",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "mode": mode,
        },
    )

    assert_jpeg_response(response, expected_size=(16, 12))


def test_chroma_rejects_unsupported_mode(client, png_bytes):
    response = client.post(
        "/image/chroma",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "mode": "4:1:1",
        },
    )

    assert response.status_code == 422


def test_chroma_maps_ffmpeg_failure_to_502(
    client, monkeypatch, tmp_path, png_bytes
):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)

    def failed_chroma(*args, **kwargs):
        import requests
        raise requests.RequestException("FFmpeg unavailable")

    monkeypatch.setattr(main, "chroma_remote", failed_chroma)

    response = client.post(
        "/image/chroma",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "mode": "4:2:0",
        },
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "FFmpeg service unavailable or failed"
    )


# --------------------------------------------------
# 5. POST /jpeg/encode
# --------------------------------------------------

def test_jpeg_encode_returns_metrics(client, png_bytes):
    response = client.post(
        "/jpeg/encode",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "quality": "50",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["quality"] == 50
    assert isinstance(result["size"], int)
    assert result["size"] > 0
    assert result["size_unit"] == "RLE pairs"

    assert (
        result["psnr"] is None
        or isinstance(result["psnr"], (int, float))
    )


def test_jpeg_encode_rejects_quality_outside_range(
    client, png_bytes
):
    response = client.post(
        "/jpeg/encode",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "quality": "101",
        },
    )

    assert response.status_code == 422


# --------------------------------------------------
# 6. POST /battle
# --------------------------------------------------

def test_battle_returns_both_codec_results(
    client, monkeypatch, png_bytes
):
    expected = {
        "target_bytes": 1000,
        "jpeg": {
            "psnr": 30.0,
            "ssim": 0.9,
        },
        "jpeg2000": {
            "psnr": 31.0,
            "ssim": 0.92,
        },
        "winner": {
            "psnr": "jpeg2000",
            "ssim": "jpeg2000",
        },
    }

    monkeypatch.setattr(
        main,
        "run_battle",
        lambda image, size: expected,
    )

    response = client.post(
        "/battle",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "target_size": "1000",
        },
    )

    assert response.status_code == 200
    assert response.json() == expected


def test_battle_rejects_invalid_image(client):
    response = client.post(
        "/battle",
        files={
            "file": (
                "broken.png",
                b"not an image",
                "image/png",
            )
        },
        data={
            "target_size": "1000",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "The uploaded file is not a valid image"
    )


def test_battle_rejects_images_over_pixel_limit(client):
    image = Image.new("RGB", (1025, 1025), color="white")

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    response = client.post(
        "/battle",
        files={
            "file": (
                "large.png",
                buffer.getvalue(),
                "image/png",
            )
        },
        data={
            "target_size": "1000",
        },
    )

    assert response.status_code == 413


def test_battle_requires_positive_target_size(
    client, png_bytes
):
    response = client.post(
        "/battle",
        files={
            "file": ("sample.png", png_bytes, "image/png")
        },
        data={
            "target_size": "0",
        },
    )

    assert response.status_code == 422
