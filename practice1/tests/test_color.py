import numpy as np
from services.color import ColorTranslator


def test_rgb_to_yuv():

    rgb = np.array([255, 255, 255])
    translator = ColorTranslator(rgb)

    yuv = translator.rgb_to_yuv()

    assert np.allclose(yuv, [235, 128, 128], atol=0.1)


def test_rgb_roundtrip():

    rgb = np.array([[[100, 150, 200]]])
    translator = ColorTranslator(rgb)

    reconstructed = translator.rgb_yuv_rgb()

    assert np.allclose(rgb, reconstructed, atol=1)
