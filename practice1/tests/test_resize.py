
from PIL import Image
import pytest

from services.resize import resize


@pytest.mark.parametrize("factor", [2, 4, 8])
def test_resize_dimensions(tmp_path, factor):
    input_path = tmp_path / "input.jpg"

    image = Image.new("RGB", (128, 128), (255, 0, 0))
    image.save(input_path)

    output_path = resize(str(input_path), factor, "1")

    with Image.open(output_path) as resized:
        assert resized.size == (128 // factor, 128 // factor)


@pytest.mark.parametrize("opt", ["1", "2", "3"])
def test_resize_algorithms(tmp_path, opt):
    input_path = tmp_path / "input.jpg"

    image = Image.new("RGB", (64, 64))
    image.save(input_path)

    output_path = resize(str(input_path), 2, opt)

    with Image.open(output_path) as resized:
        assert resized.size == (32, 32)


def test_resize_invalid_factor(tmp_path):
    with pytest.raises(ValueError):
        resize(str(tmp_path / "input.jpg"), 0)
