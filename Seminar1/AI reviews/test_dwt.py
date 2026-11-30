import matplotlib.pyplot as plt
import numpy as np
import pytest
from PIL import Image

from task9 import DWT, PSNR, ssim
from conftest import psnr_manual, make_gray_image


def load(img):
    with Image.open(img) as im:
        return np.array(im.convert("L"))


# ------------------------------------------------------------------ __init__
class TestInit:
    @pytest.mark.parametrize("q", [0, -3, 101])
    def test_out_of_range_rejected(self, q):
        with pytest.raises(ValueError):
            DWT(q)

    @pytest.mark.parametrize("q", [1, 50, 100])
    def test_valid_quality_stored(self, q):
        assert DWT(q).quality == q


# ----------------------------------------------------------------- get_step
class TestGetStep:
    def test_quality_100(self):
        assert DWT(100).get_step() == (1, 2, 2, 4)

    def test_quality_1(self):
        assert DWT(1).get_step() == pytest.approx((50.5, 101, 101, 202))

    def test_detail_bands_are_quantized_more_coarsely(self):
        ll, lh, hl, hh = DWT(60).get_step()
        assert ll < lh == hl < hh

    def test_steps_decrease_with_quality(self):
        assert DWT(20).get_step()[0] > DWT(80).get_step()[0]

    def test_steps_always_positive(self):
        assert all(s > 0 for q in (1, 50, 100) for s in DWT(q).get_step())


# ---------------------------------------------------------- dwt / inverse_dwt
class TestDwt:
    def test_subbands_of_8x8_are_4x4(self):
        LL, (LH, HL, HH) = DWT(50).dwt(np.zeros((8, 8)))
        assert all(b.shape == (4, 4) for b in (LL, LH, HL, HH))

    def test_constant_block_has_no_detail(self):
        LL, details = DWT(50).dwt(np.full((8, 8), 5.0))
        assert all(np.allclose(d, 0) for d in details)
        assert np.allclose(LL, 10.0)  # haar 2D: 2 * value

    def test_perfect_reconstruction(self):
        block = np.random.default_rng(0).normal(size=(8, 8))
        d = DWT(50)
        assert np.allclose(d.inverse_dwt(d.dwt(block)), block)

    def test_inverse_returns_8x8(self):
        d = DWT(50)
        assert d.inverse_dwt(d.dwt(np.ones((8, 8)))).shape == (8, 8)

    def test_horizontal_edge_goes_to_horizontal_detail_band(self):
        block = np.zeros((8, 8))
        block[0::2, :] = 10  # alternate rows -> horizontal detail (pywt cH)
        LL, (LH, HL, HH) = DWT(50).dwt(block)
        assert np.abs(LH).sum() > 0 and np.allclose(HL, 0) and np.allclose(HH, 0)


# ------------------------------------------------------ quantize / dequantize
class TestQuantization:
    def test_round_and_scale_back(self):
        d = DWT(50)
        q = d.quantize(np.array([[10.0, 14.0], [-14.0, 0.0]]), 4)
        assert np.array_equal(q, [[2, 4], [-4, 0]])  # 2.5->2 (banker's), 3.5->4
        assert np.array_equal(d.dequantize(q, 4), [[8, 16], [-16, 0]])

    def test_error_bounded_by_half_step(self):
        d = DWT(50)
        x = np.random.default_rng(1).uniform(-100, 100, (4, 4))
        assert np.all(np.abs(d.dequantize(d.quantize(x, 6), 6) - x) <= 3 + 1e-9)

    def test_step_one_on_integers_is_lossless(self):
        d = DWT(50)
        x = np.arange(-8, 8, dtype=float).reshape(4, 4)
        assert np.array_equal(d.dequantize(d.quantize(x, 1), 1), x)


# ----------------------------------------------------------------------- RLE
class TestRle:
    def test_round_trip(self):
        d = DWT(50)
        data = [0, 0, 0, 1, 1, 0]
        assert d.run_length_decode(d.run_length_encode(data)) == data

    def test_empty(self):
        d = DWT(50)
        assert d.run_length_encode([]) == [] and d.run_length_decode([]) == []

    def test_known_output(self):
        assert DWT(50).run_length_encode([7, 7, 7, 2]) == [(7, 3), (2, 1)]


# --------------------------------------------------------------- compression
class TestCompression:
    def test_size_and_mode_preserved(self, gray_png):
        out = DWT(50).compression(gray_png)
        assert out.mode == "L" and out.size == (52, 43)

    def test_tiny_and_odd_sizes(self, tmp_path):
        for h, w in [(1, 1), (5, 13), (8, 8), (17, 9)]:
            p = tmp_path / f"i{h}x{w}.png"
            Image.fromarray(np.full((h, w), 60, dtype=np.uint8)).save(p)
            assert DWT(50).compression(p).size == (w, h)

    def test_constant_image_is_reproduced(self, constant_png):
        out = np.array(DWT(50).compression(constant_png)).astype(int)
        assert np.abs(out - 100).max() <= 2

    def test_quality_100_is_near_lossless(self, gray_png):
        out = np.array(DWT(100).compression(gray_png))
        assert psnr_manual(load(gray_png), out) > 40

    def test_quality_monotonic_in_psnr(self, gray_png):
        orig = load(gray_png)
        psnrs = [psnr_manual(orig, np.array(DWT(q).compression(gray_png))) for q in (5, 30, 60, 95)]
        assert psnrs == sorted(psnrs)

    def test_output_dtype_uint8(self, gray_png):
        assert np.array(DWT(1).compression(gray_png)).dtype == np.uint8

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            DWT(50).compression(tmp_path / "nope.png")


# ------------------------------------------------------------- show_subbands
class TestShowSubbands:
    def test_returns_four_half_size_subbands(self, gray_png):
        LL, (LH, HL, HH) = DWT(50).show_subbands(gray_png, show=False)
        assert LL.shape == LH.shape == HL.shape == HH.shape == (22, 26)  # ceil(43/2), 52/2

    def test_does_not_open_a_window_or_leak_figures(self, gray_png):
        before = len(plt.get_fignums())
        DWT(50).show_subbands(gray_png, show=False)
        assert len(plt.get_fignums()) == before

    def test_show_true_calls_plt_show(self, gray_png, monkeypatch):
        called = []
        monkeypatch.setattr(plt, "show", lambda: called.append(1))
        DWT(50).show_subbands(gray_png, show=True)
        assert called == [1]

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(Exception):  # cv2.imread returns None -> pywt error
            DWT(50).show_subbands(tmp_path / "nope.png", show=False)


# ------------------------------------------------------------- PSNR and SSIM
class TestMetrics:
    def test_psnr_matches_formula(self, tmp_path, square_png):
        out = tmp_path / "c.png"
        DWT(30).compression(square_png).save(out)
        assert PSNR(out, square_png) == pytest.approx(psnr_manual(load(square_png), load(out)), abs=1e-6)

    def test_psnr_accepts_path_objects(self, square_png):
        assert PSNR(square_png, square_png) > 100

    def test_psnr_missing_file_raises(self, square_png, tmp_path):
        with pytest.raises(FileNotFoundError):
            PSNR(tmp_path / "x.png", square_png)

    def test_ssim_identical_is_one(self, square_png):
        assert ssim(square_png, square_png) == pytest.approx(1.0)

    def test_ssim_drops_when_image_degrades(self, tmp_path, square_png):
        good, bad = tmp_path / "good.png", tmp_path / "bad.png"
        DWT(95).compression(square_png).save(good)
        DWT(2).compression(square_png).save(bad)
        s_good, s_bad = ssim(good, square_png), ssim(bad, square_png)
        assert 0 <= s_bad < s_good <= 1

    def test_ssim_is_a_function_not_shadowed(self):
        assert callable(ssim)
