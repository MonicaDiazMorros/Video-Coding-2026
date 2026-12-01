import numpy as np
from services.zigzag import (
    zig_zag_matrix,
    zig_zag_inverse
)


def test_zigzag_roundtrip():

    matrix = np.arange(64).reshape(8, 8)

    encoded = zig_zag_matrix(matrix)
    decoded = zig_zag_inverse(encoded)

    assert np.array_equal(matrix, decoded)
