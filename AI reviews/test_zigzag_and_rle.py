"""zig_zag_matrix / zig_zag_inverse / run-length coding.

The same functions are copy-pasted in task5, task6_8, task7 and task9, so every test
is parametrized over all copies: if one copy diverges, the test names which one.
"""
import numpy as np
import pytest

import task5
import task6_8
import task7
import task9

# Standard JPEG zig-zag order for an 8x8 block (flat indices, row-major)
JPEG_ORDER = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27,
              20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58,
              59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]

ZIGZAG_MODULES = [task5, task6_8, task9]
RLE_FUNCS = {
    "task7": (task7.run_length_encode, task7.run_length_decode),
    "task6_8.DCT": (task6_8.DCT(50).run_length_encode, task6_8.DCT(50).run_length_decode),
    "task9.DWT": (task9.DWT(50).run_length_encode, task9.DWT(50).run_length_decode),
}


@pytest.fixture(params=ZIGZAG_MODULES, ids=lambda m: m.__name__)
def zz(request):
    return request.param


@pytest.fixture(params=list(RLE_FUNCS), ids=list(RLE_FUNCS))
def rle(request):
    return RLE_FUNCS[request.param]


# ------------------------------------------------------------ zig_zag_matrix
class TestZigZagMatrix:
    def test_8x8_matches_jpeg_standard(self, zz):
        assert [int(v) for v in zz.zig_zag_matrix(np.arange(64).reshape(8, 8))] == JPEG_ORDER

    def test_4x4(self, zz):
        out = [int(v) for v in zz.zig_zag_matrix(np.arange(16).reshape(4, 4))]
        assert out == [0, 1, 4, 8, 5, 2, 3, 6, 9, 12, 13, 10, 7, 11, 14, 15]

    def test_1x1(self, zz):
        assert list(zz.zig_zag_matrix([[7]])) == [7]

    def test_2x2(self, zz):
        assert list(zz.zig_zag_matrix([[1, 2], [3, 4]])) == [1, 2, 3, 4]

    def test_non_square_wide(self, zz):
        out = [int(v) for v in zz.zig_zag_matrix(np.arange(6).reshape(2, 3))]
        assert out == [0, 1, 3, 4, 2, 5]

    def test_accepts_plain_lists(self, zz):
        assert len(zz.zig_zag_matrix([[1, 2, 3, 4]] * 4)) == 16

    @pytest.mark.parametrize("shape", [(8, 8), (4, 4), (3, 5), (5, 3), (2, 7), (1, 6)])
    def test_visits_every_element_exactly_once(self, zz, shape):
        n, m = shape
        out = sorted(int(v) for v in zz.zig_zag_matrix(np.arange(n * m).reshape(n, m)))
        assert out == list(range(n * m))


# ----------------------------------------------------------- zig_zag_inverse
class TestZigZagInverse:
    def test_default_is_8x8(self, zz):
        mat = zz.zig_zag_inverse(JPEG_ORDER)
        assert np.array_equal(np.array(mat), np.arange(64).reshape(8, 8))

    @pytest.mark.parametrize("shape", [(8, 8), (4, 4), (2, 2), (1, 1), (3, 5), (5, 3), (2, 7)])
    def test_inverse_of_forward(self, zz, shape):
        n, m = shape
        mat = np.arange(n * m).reshape(n, m)
        back = zz.zig_zag_inverse(zz.zig_zag_matrix(mat), n, m)
        assert np.array_equal(np.array(back), mat)

    def test_random_float_block_round_trip(self, zz):
        mat = np.random.default_rng(3).normal(size=(8, 8))
        back = zz.zig_zag_inverse(zz.zig_zag_matrix(mat))
        assert np.array_equal(np.array(back), mat)

    def test_too_short_input_raises(self, zz):
        with pytest.raises(IndexError):
            zz.zig_zag_inverse([1, 2, 3])


# ------------------------------------------------------------------------ RLE
class TestRunLength:
    def test_known_example(self, rle):
        enc, _ = rle
        assert enc([5, 5, 0, 5, 0, 0, 2, 2, 2, 2, 0]) == [(5, 2), (0, 1), (5, 1), (0, 2), (2, 4), (0, 1)]

    def test_empty(self, rle):
        enc, dec = rle
        assert enc([]) == [] and dec([]) == []

    def test_single_element(self, rle):
        enc, _ = rle
        assert enc([9]) == [(9, 1)]

    def test_all_equal(self, rle):
        enc, _ = rle
        assert enc([0] * 64) == [(0, 64)]

    def test_no_repetition(self, rle):
        enc, _ = rle
        assert enc([1, 2, 3]) == [(1, 1), (2, 1), (3, 1)]

    def test_decode_expands_counts(self, rle):
        _, dec = rle
        assert dec([("a", 3), ("b", 1)]) == ["a", "a", "a", "b"]

    def test_round_trip_random(self, rle):
        enc, dec = rle
        data = list(np.random.default_rng(4).integers(0, 3, 200))
        assert dec(enc(data)) == data

    def test_round_trip_numpy_floats(self, rle):
        enc, dec = rle
        data = list(np.array([0.0, 0.0, -3.0, -3.0, -3.0, 1.0]))
        assert dec(enc(data)) == data

    def test_runs_have_positive_counts_and_sum_to_length(self, rle):
        enc, _ = rle
        data = [1, 1, 2, 2, 2, 3, 1]
        runs = enc(data)
        assert all(c > 0 for _, c in runs) and sum(c for _, c in runs) == len(data)

    def test_adjacent_runs_have_different_values(self, rle):
        enc, _ = rle
        runs = enc([1, 1, 2, 2, 1, 1, 1])
        assert all(a[0] != b[0] for a, b in zip(runs, runs[1:]))


# ------------------------------------------------------------ demo `main()`s
def test_task5_main_reports_equal(capsys):
    task5.main()
    assert "True" in capsys.readouterr().out.splitlines()[-1]


def test_task7_main_reports_correct(capsys):
    task7.main()
    assert "Correct reconstruction: True" in capsys.readouterr().out


def test_importing_task5_and_task7_prints_nothing(capsys):
    import importlib
    importlib.reload(task5)
    importlib.reload(task7)
    assert capsys.readouterr().out == ""
