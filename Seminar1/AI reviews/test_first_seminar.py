import shutil
import subprocess
from pathlib import Path
from unittest import mock

import numpy as np
import pytest
from PIL import Image

from first_seminar import ColorTranslator


def rgb_pixels(*pixels):
    """1xN image from RGB tuples."""
    return np.array([pixels], dtype=float)


# ---------------------------------------------------------------- __init__
class TestInit:
    def test_without_image_color_is_none(self):
        assert ColorTranslator().color is None

    def test_image_converted_to_float_array(self):
        t = ColorTranslator(np.zeros((2, 2, 3), dtype=np.uint8))
        assert t.color.dtype == float and t.color.shape == (2, 2, 3)

    def test_does_not_alias_the_input(self):
        src = np.zeros((1, 1, 3), dtype=np.uint8)
        t = ColorTranslator(src)
        t.color[0, 0, 0] = 99
        assert src[0, 0, 0] == 0


# ------------------------------------------------------------- rgb_to_yuv
class TestRgbToYuv:
    def test_black_and_white_reference_values(self):
        yuv = ColorTranslator(rgb_pixels((0, 0, 0), (255, 255, 255))).rgb_to_yuv()
        assert yuv[0, 0] == pytest.approx([16, 128, 128])
        assert yuv[0, 1] == pytest.approx([235.05, 128, 128], abs=0.1)

    def test_pure_red_has_high_v(self):
        y, u, v = ColorTranslator(rgb_pixels((255, 0, 0))).rgb_to_yuv()[0, 0]
        assert v > 200 and u < 128

    def test_pure_blue_has_high_u(self):
        y, u, v = ColorTranslator(rgb_pixels((0, 0, 255))).rgb_to_yuv()[0, 0]
        assert u > 200 and v < 128

    def test_keeps_shape_and_does_not_modify_source(self):
        t = ColorTranslator(np.random.default_rng(0).integers(0, 256, (4, 5, 3)))
        before = t.color.copy()
        out = t.rgb_to_yuv()
        assert out.shape == (4, 5, 3)
        assert np.array_equal(t.color, before)

    def test_without_image_raises_clear_error(self):
        with pytest.raises(ValueError):
            ColorTranslator().rgb_to_yuv()


# ------------------------------------------------------------- yuv_to_rgb
class TestYuvToRgb:
    def test_black_and_white(self):
        rgb = ColorTranslator().yuv_to_rgb(rgb_pixels((16, 128, 128), (235, 128, 128)))
        assert rgb[0, 0] == pytest.approx([0, 0, 0], abs=0.5)
        assert rgb[0, 1] == pytest.approx([255, 255, 255], abs=1)

    def test_output_is_clipped_to_valid_range(self):
        extreme = rgb_pixels((0, 0, 0), (255, 255, 255), (255, 0, 255), (0, 255, 0))
        rgb = ColorTranslator().yuv_to_rgb(extreme)
        assert rgb.min() >= 0 and rgb.max() <= 255

    def test_accepts_uint8_input(self):
        rgb = ColorTranslator().yuv_to_rgb(np.full((2, 2, 3), 128, dtype=np.uint8))
        assert rgb.shape == (2, 2, 3)


# ------------------------------------------------------------ rgb_yuv_rgb
class TestRoundTrip:
    def test_round_trip_is_close_to_original(self):
        img = np.random.default_rng(1).integers(0, 256, (16, 16, 3))
        t = ColorTranslator(img)
        assert np.abs(t.rgb_yuv_rgb() - img).max() <= 2.5  # coefficients have 3 decimals

    def test_round_trip_equals_manual_composition(self):
        img = np.random.default_rng(2).integers(0, 256, (6, 6, 3))
        t = ColorTranslator(img)
        assert np.allclose(t.rgb_yuv_rgb(), t.yuv_to_rgb(t.rgb_to_yuv()))


# ----------------------------------------------------------------- resize
class TestResizeCommand:
    """ffmpeg is mocked: we only check the command that would be executed."""

    @pytest.fixture
    def img(self, tmp_path):
        p = tmp_path / "pic.jpg"
        Image.fromarray(np.zeros((40, 80, 3), dtype=np.uint8)).save(p)
        return p

    def run(self, img, factor, opt):
        with mock.patch("first_seminar.subprocess.run") as run:
            out = ColorTranslator().resize(str(img), factor, opt)
        return out, run.call_args[0][0]

    @pytest.mark.parametrize("opt,flag,name", [("1", "bicubic", "default"),
                                               ("2", "neighbor", "neighbor"),
                                               ("3", "gauss", "gauss")])
    def test_algorithm_and_output_name(self, img, opt, flag, name):
        out, cmd = self.run(img, 2, opt)
        assert f"scale=40:20:flags={flag}" in cmd
        assert out == str(img.with_name(f"pic_factor2_{name}.jpg"))
        assert cmd[-1] == out and "-y" in cmd

    def test_dimensions_follow_factor(self, img):
        _, cmd = self.run(img, 8, "1")
        assert "scale=10:5:flags=bicubic" in cmd

    def test_dimensions_never_reach_zero(self, img):
        _, cmd = self.run(img, 1000, "1")
        assert "scale=1:1:flags=bicubic" in cmd

    def test_accepts_pathlib_and_other_extensions(self, tmp_path):
        p = tmp_path / "pic.png"
        Image.fromarray(np.zeros((8, 8, 3), dtype=np.uint8)).save(p)
        with mock.patch("first_seminar.subprocess.run"):
            out = ColorTranslator().resize(p, 2, "2")
        assert out.endswith("pic_factor2_neighbor.png")

    def test_invalid_option_rejected(self, img):
        with pytest.raises(ValueError):
            ColorTranslator().resize(str(img), 2, "9")

    @pytest.mark.parametrize("factor", [0, -2])
    def test_invalid_factor_rejected(self, img, factor):
        with pytest.raises(ValueError):
            ColorTranslator().resize(str(img), factor, "1")

    def test_ffmpeg_failure_propagates(self, img):
        err = subprocess.CalledProcessError(1, "ffmpeg")
        with mock.patch("first_seminar.subprocess.run", side_effect=err):
            with pytest.raises(subprocess.CalledProcessError):
                ColorTranslator().resize(str(img), 2, "1")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
@pytest.mark.parametrize("opt", ["1", "2", "3"])
def test_resize_with_real_ffmpeg(tmp_path, opt):
    src = tmp_path / "real.jpg"
    Image.fromarray(np.random.default_rng(0).integers(0, 256, (32, 64, 3), dtype=np.uint8)).save(src)
    out = ColorTranslator().resize(str(src), 2, opt)
    with Image.open(out) as im:
        assert im.size == (32, 16)
