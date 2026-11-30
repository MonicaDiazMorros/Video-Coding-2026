import cv2
import numpy as np
import pytest
from PIL import Image

from task6_8 import DCT, PSNR
from conftest import psnr_manual

BASE_Q = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56], [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99]])


def load(img):
    with Image.open(img) as im:
        return np.array(im.convert("L"))


# ------------------------------------------------------------------ __init__
class TestInit:
    @pytest.mark.parametrize("q", [0, -1, 101, 1000])
    def test_out_of_range_quality_rejected(self, q):
        with pytest.raises(ValueError):
            DCT(q)

    @pytest.mark.parametrize("q", [1, 50, 100])
    def test_boundary_qualities_accepted(self, q):
        assert DCT(q).quality == q

    def test_quality_50_is_the_standard_table(self):
        assert np.array_equal(DCT(50).Q, BASE_Q)

    def test_quality_100_is_all_ones(self):
        assert np.array_equal(DCT(100).Q, np.ones((8, 8)))

    @pytest.mark.parametrize("q", [1, 10, 25, 49, 50, 51, 75, 99, 100])
    def test_table_always_within_1_255(self, q):
        Q = DCT(q).Q
        assert Q.shape == (8, 8) and Q.min() >= 1 and Q.max() <= 255

    def test_lower_quality_means_coarser_table(self):
        qs = [DCT(q).Q.sum() for q in (10, 30, 50, 70, 90)]
        assert qs == sorted(qs, reverse=True)

    def test_counter_starts_at_zero(self):
        assert DCT(50).last_rle_symbols == 0


# ------------------------------------------------------------- dct / inverse
class TestDct:
    def test_constant_block_only_has_dc(self):
        out = DCT(50).dct(np.full((8, 8), 10.0))
        assert out[0, 0] == pytest.approx(80.0)  # orthonormal: 8 * mean
        assert np.allclose(out.flatten()[1:], 0)

    def test_inverse_recovers_block(self):
        block = np.random.default_rng(0).normal(size=(8, 8))
        d = DCT(50)
        assert np.allclose(d.inverse_dct(d.dct(block)), block)

    def test_energy_preserved(self):  # Parseval for orthonormal transform
        block = np.random.default_rng(1).normal(size=(8, 8))
        assert np.sum(DCT(50).dct(block) ** 2) == pytest.approx(np.sum(block ** 2))


# --------------------------------------------------------- quantize / dequant
class TestQuantization:
    def test_quantize_divides_and_rounds(self):
        d = DCT(50)
        out = d.quantize(d.Q * 3 + 0.4)
        assert np.array_equal(out, np.full((8, 8), 3.0))

    def test_zero_stays_zero(self):
        assert not DCT(30).quantize(np.zeros((8, 8))).any()

    def test_dequantize_multiplies(self):
        d = DCT(50)
        assert np.array_equal(d.dequantize(np.ones((8, 8))), d.Q)

    def test_dequantize_then_quantize_is_identity_on_integers(self):
        d = DCT(40)
        ints = np.random.default_rng(2).integers(-20, 20, (8, 8)).astype(float)
        assert np.array_equal(d.quantize(d.dequantize(ints)), ints)

    def test_quantization_error_bounded_by_half_step(self):
        d = DCT(60)
        block = np.random.default_rng(3).uniform(-500, 500, (8, 8))
        err = np.abs(d.dequantize(d.quantize(block)) - block)
        assert np.all(err <= d.Q / 2 + 1e-9)


# ----------------------------------------------------------------------- RLE
class TestRle:
    def test_encode_decode_round_trip(self):
        d = DCT(50)
        data = [3, 3, 0, 0, 0, 1]
        assert d.run_length_decode(d.run_length_encode(data)) == data

    def test_zero_tail_collapses_to_one_pair(self):
        d = DCT(50)
        assert d.run_length_encode([4, 2] + [0] * 62) == [(4, 1), (2, 1), (0, 62)]

    def test_empty(self):
        d = DCT(50)
        assert d.run_length_encode([]) == [] and d.run_length_decode([]) == []


# --------------------------------------------------------------- compression
class TestCompression:
    def test_returns_grayscale_image_with_original_size(self, gray_png):
        out = DCT(50).compression(gray_png)
        assert out.mode == "L" and out.size == (52, 43)  # PIL size = (w, h)

    def test_non_multiple_of_8_sizes_do_not_fail(self, tmp_path):
        for h, w in [(1, 1), (7, 9), (8, 8), (9, 17)]:
            p = tmp_path / f"i{h}x{w}.png"
            Image.fromarray(np.full((h, w), 77, dtype=np.uint8)).save(p)
            assert DCT(50).compression(p).size == (w, h)

    def test_accepts_color_input_and_converts_to_gray(self, tmp_path):
        p = tmp_path / "color.png"
        Image.fromarray(np.random.default_rng(0).integers(0, 256, (16, 16, 3), dtype=np.uint8)).save(p)
        assert DCT(50).compression(p).mode == "L"

    def test_constant_image_is_reproduced(self, constant_png):
        out = np.array(DCT(50).compression(constant_png))
        assert np.abs(out.astype(int) - 100).max() <= 1

    def test_high_quality_is_near_lossless(self, gray_png):
        out = np.array(DCT(100).compression(gray_png))
        assert psnr_manual(load(gray_png), out) > 45

    def test_quality_monotonic_in_psnr(self, gray_png):
        orig = load(gray_png)
        psnrs = [psnr_manual(orig, np.array(DCT(q).compression(gray_png))) for q in (5, 30, 60, 95)]
        assert psnrs == sorted(psnrs)

    def test_lower_quality_uses_fewer_rle_pairs(self, gray_png):
        low, high = DCT(5), DCT(95)
        low.compression(gray_png)
        high.compression(gray_png)
        assert 0 < low.last_rle_symbols < high.last_rle_symbols

    def test_pixel_values_stay_in_uint8_range(self, tmp_path):
        p = tmp_path / "edges.png"  # hard black/white edges provoke over/undershoot
        img = np.zeros((16, 16), dtype=np.uint8)
        img[:, 8:] = 255
        Image.fromarray(img).save(p)
        assert np.array(DCT(5).compression(p)).dtype == np.uint8

    def test_is_deterministic(self, gray_png):
        d = DCT(40)
        assert np.array_equal(np.array(d.compression(gray_png)), np.array(d.compression(gray_png)))

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            DCT(50).compression(tmp_path / "nope.png")


# ---------------------------------------------------------------------- PSNR
class TestPsnr:
    def test_matches_manual_formula(self, tmp_path, gray_png):
        noisy = tmp_path / "noisy.png"
        arr = load(gray_png).astype(int) + np.random.default_rng(0).integers(-10, 10, (43, 52))
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(noisy)
        assert PSNR(noisy, gray_png) == pytest.approx(psnr_manual(load(gray_png), load(noisy)), abs=1e-6)

    def test_accepts_path_objects(self, gray_png):
        assert PSNR(gray_png, gray_png) > 100  # identical images

    def test_missing_compressed_image_raises(self, gray_png, tmp_path):
        with pytest.raises(FileNotFoundError):
            PSNR(tmp_path / "missing.png", gray_png)

    def test_missing_original_raises(self, gray_png, tmp_path):
        with pytest.raises(FileNotFoundError):
            PSNR(gray_png, tmp_path / "missing.png")
