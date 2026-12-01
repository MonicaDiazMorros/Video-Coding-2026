import numpy as np
from PIL import Image
import pytest

from services.jpeg import DCT


@pytest.mark.parametrize("quality", [1, 50, 100])
def test_jpeg_compression(tmp_path, quality):
    input_path = tmp_path / "input.png"

    matrix = np.arange(256, dtype=np.uint8).reshape(16, 16)

    Image.fromarray(matrix).save(input_path)

    codec = DCT(quality)

    reconstructed = codec.compression(str(input_path))

    assert isinstance(reconstructed, Image.Image)
    assert reconstructed.size == (16, 16)

    result = np.asarray(reconstructed)

    assert np.min(result) >= 0
    assert np.max(result) <= 255


def test_jpeg_padding(tmp_path):
    input_path = tmp_path / "input.png"

    image = Image.new("L", (19, 23), 128)
    image.save(input_path)

    codec = DCT(50)

    reconstructed = codec.compression(str(input_path))

    assert reconstructed.size == (19, 23)


def test_jpeg_quality(tmp_path):
    input_path = tmp_path / "input.png"

    rng = np.random.default_rng(42)

    original = rng.integers(
        0, 256, size=(32, 32), dtype=np.uint8
    )

    Image.fromarray(original).save(input_path)

    low_quality = DCT(1).compression(str(input_path))
    high_quality = DCT(100).compression(str(input_path))

    original = original.astype(float)

    mse_low = np.mean(
        (original - np.asarray(low_quality)) ** 2
    )

    mse_high = np.mean(
        (original - np.asarray(high_quality)) ** 2
    )

    assert mse_high < mse_low
