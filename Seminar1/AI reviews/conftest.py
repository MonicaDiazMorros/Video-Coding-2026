import os

os.environ.setdefault("MPLBACKEND", "Agg")  # no GUI needed for show_subbands

import numpy as np
import pytest
from PIL import Image


def make_gray_image(height, width, seed=0):
    """Smooth gradient + a bit of noise (deterministic), so DCT/DWT behave like on a photo."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:height, 0:width]
    base = 40 + 120 * (x / max(width - 1, 1)) + 60 * (y / max(height - 1, 1))
    noisy = base + rng.normal(0, 4, size=base.shape)
    return np.clip(noisy, 0, 255).astype(np.uint8)


@pytest.fixture
def gray_png(tmp_path):
    """43x52 image: deliberately NOT a multiple of 8, to exercise the padding code."""
    path = tmp_path / "gray.png"
    Image.fromarray(make_gray_image(43, 52)).save(path)
    return path


@pytest.fixture
def square_png(tmp_path):
    """64x64 image (large enough for SSIM's 11x11 window)."""
    path = tmp_path / "square.png"
    Image.fromarray(make_gray_image(64, 64, seed=1)).save(path)
    return path


@pytest.fixture
def constant_png(tmp_path):
    path = tmp_path / "constant.png"
    Image.fromarray(np.full((16, 24), 100, dtype=np.uint8)).save(path)
    return path


def psnr_manual(a, b):
    mse = np.mean((a.astype(float) - b.astype(float)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse)
