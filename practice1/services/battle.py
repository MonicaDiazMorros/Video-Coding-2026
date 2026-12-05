import tempfile
from pathlib import Path

from SSIM_PIL import compare_ssim  # same SSIM library as task9.py

from .jpeg import DCT, calculate_psnr  # same PSNR as /jpeg/encode
from .dwt import DWT

BYTES_PER_PAIR = 3  # int16 value + uint8 run length

COMPARABLE_MIN_FILL = 0.85

# do the compression
def _run(codec_class, quality, path):
    """Compress with one quality factor. Returns (image, rle_pairs, bytes)."""
    codec = codec_class(quality)
    reconstructed = codec.compression(path)

    return reconstructed, codec.rle_pairs, codec.rle_pairs * BYTES_PER_PAIR

# finds de right quality
def _fit(codec_class, path, target):
    """Highest quality (1..100) whose estimated size is <= target bytes."""
    lo, hi = 1, 100
    best = None  # (quality, image, pairs, size)

    while lo <= hi:
        mid = (lo + hi) // 2
        image, pairs, size = _run(codec_class, mid, path)

        if size <= target:
            best = (mid, image, pairs, size)
            lo = mid + 1
        else:
            hi = mid - 1

    if best is None:  # even quality 1 is too big for this target
        image, pairs, size = _run(codec_class, 1, path)
        return 1, image, pairs, size, False

    return (*best, True)

def _is_fair(fit, target):
    """fit = (quality, image, pairs, size, reached). Fair = fits and fills."""
    return fit[4] and fit[3] >= COMPARABLE_MIN_FILL * target

def _common_target(path, target):
    smallest = max(_run(c, 1, path)[2] for c in (DCT, DWT))
    biggest = min(_run(c, 100, path)[2] for c in (DCT, DWT))

    if smallest > biggest:  # no size in common
        return target

    return min(max(target, smallest), biggest)

# the battle 
def _measure(original, reconstructed, quality, pairs, size, reached):
    psnr = calculate_psnr(original, reconstructed)
    ssim = compare_ssim(original, reconstructed, GPU=False)

    return {
        "bytes": size,
        "rle_pairs": pairs,
        "psnr": None if psnr is None else round(psnr, 4),
        "ssim": round(float(ssim), 6),
        "setting": {"quality": quality},
        "reached_target": reached,
    }

# winner
def _winner(jpeg_value, j2k_value):
    jv = float("inf") if jpeg_value is None else jpeg_value
    wv = float("inf") if j2k_value is None else j2k_value

    if jv == wv:
        return "tie"
    return "jpeg" if jv > wv else "jpeg2000"

# putting it all together
def battle(image, target_bytes):
    original = image.convert("L")  # S1 works on grayscale

    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "input.png"
        original.save(path)

        effective = target_bytes
        jpeg_fit = _fit(DCT, str(path), effective)
        j2k_fit = _fit(DWT, str(path), effective)

        # target impossible for at least one codec -> move it and fit again
        if not (_is_fair(jpeg_fit, effective) and _is_fair(j2k_fit, effective)):
            effective = _common_target(str(path), target_bytes)

            if effective != target_bytes:
                jpeg_fit = _fit(DCT, str(path), effective)
                j2k_fit = _fit(DWT, str(path), effective)

    jpeg = _measure(original, jpeg_fit[1], jpeg_fit[0], *jpeg_fit[2:])
    j2k = _measure(original, j2k_fit[1], j2k_fit[0], *j2k_fit[2:])

    comparable = _is_fair(jpeg_fit, effective) and _is_fair(j2k_fit, effective)

    return {
        "target_bytes": target_bytes,
        "effective_target_bytes": effective,          # NEW
        "target_adjusted": effective != target_bytes, # NEW
        "size_model": f"{BYTES_PER_PAIR} bytes per RLE pair (estimate)",
        "width": original.width,
        "height": original.height,
        "jpeg": jpeg,
        "jpeg2000": j2k,
        "comparable": comparable,
        "winner": {                                   # NO MORE "if comparable else None"
            "psnr": _winner(jpeg["psnr"], j2k["psnr"]),
            "ssim": _winner(jpeg["ssim"], j2k["ssim"]),
        },
}