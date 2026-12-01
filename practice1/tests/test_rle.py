from services.rle import run_length_encode, run_length_decode


def test_rle_encode():
    data = [5, 5, 0, 5, 0, 0]

    expected = [(5, 2), (0, 1), (5, 1), (0, 2)]

    assert run_length_encode(data) == expected


def test_rle_decode():
    encoded = [(5, 2), (0, 1), (5, 1), (0, 2)]

    expected = [5, 5, 0, 5, 0, 0]

    assert run_length_decode(encoded) == expected


def test_rle_roundtrip():
    data = [5, 5, 0, 5, 0, 0, 2, 2]

    encoded = run_length_encode(data)
    decoded = run_length_decode(encoded)

    assert decoded == data


def test_rle_empty():
    assert run_length_encode([]) == []
    assert run_length_decode([]) == []


def test_rle_repeated_values():
    data = [7, 7, 7, 7]

    assert run_length_encode(data) == [(7, 4)]
