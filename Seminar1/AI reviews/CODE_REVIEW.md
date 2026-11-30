# Code review (per class / method)

Legend: ✅ fine as is · 🔧 changed in this review · ⚠️ limitation noted, not changed.
Every 🔧 item is traced to a decision in `AI_REVIEW.md` (IDs like **S1**). Tests are in `tests/`.

## first_seminar.py — `ColorTranslator`

| Method | Status | Review |
|---|---|---|
| module imports | 🔧 | `from turtle import color` was an accidental IDE auto-import: it needs `tkinter`, so the **whole module failed to import** on machines without it (reproduced), and it was shadowed by local variables called `color` (S1). |
| `__init__` | 🔧 | `self.color` only existed when an image was passed, so `ColorTranslator().rgb_to_yuv()` raised `AttributeError` (S2). Now always set (`None` if no image). Docstring added. |
| `rgb_to_yuv` | 🔧 ⚠️ | Math is correct (BT.601 limited range; actually YCbCr, channel 1 = Cb, channel 2 = Cr — verified black → (16,128,128), white → (235,128,128)). Now raises a clear `ValueError` with no image (S3). The copy `np.array(color)` is needed, because source and result are read/written in the same statements. |
| `yuv_to_rgb` | ✅ ⚠️ | Correct inverse, clipped to [0,255]. Returns float: callers that do `.astype(np.uint8)` *truncate* instead of round (≤1 level error) (S12, not changed). |
| `rgb_yuv_rgb` | 🔧 | Unused local `color` removed (S4). Equivalent to `yuv_to_rgb(rgb_to_yuv())`, covered by a test. |
| `resize` | 🔧 | Worked only for `.jpg` + `str` paths (`path.replace(".jpg", …)` silently overwrote the *input* for any other extension!), blocked on ffmpeg's overwrite prompt when re-run, accepted any unknown option as "gauss", could produce 0-pixel sizes, and left the image file open (S7–S12). All fixed; algorithm now selected in the `scale` filter (`flags=`), so it is explicit. |
| `main` | ⚠️ | Interactive I/O + hard-coded paths; not unit tested (S15). |

## task5.py — zig-zag

| Function | Status | Review |
|---|---|---|
| `zig_zag_matrix` | ✅ | Verified equal to the JPEG standard order for 8×8, plus 4×4 and non-square shapes; visits each element once. Returns a list of numpy scalars (fine). |
| `zig_zag_inverse` | ✅ ⚠️ | Correct inverse for square and rectangular shapes (`n`, `m` must be passed for non-8×8). Too-short input → `IndexError`; **extra** elements are silently ignored (no length validation). |
| module level code | 🔧 | Demo ran (and printed) on `import`; moved into `main()` (S16). Unused `PIL`/`Path` imports removed (S17). |

## task6_8.py — `DCT` + helpers

| Method | Status | Review |
|---|---|---|
| `__init__` | ✅ | Range check and quality→table scaling follow the standard JPEG formula; q=50 gives the base table, q=100 clips to all ones. New attribute `last_rle_symbols` (S23). |
| `dct` / `inverse_dct` | ✅ | `scipy.fft.dctn/idctn`, type-II, `norm="ortho"`: orthonormal (DC = 8·mean, Parseval and perfect reconstruction tested). |
| `quantize` / `dequantize` | ✅ ⚠️ | Correct. `np.round` is round-half-to-even (JPEG convention is half-away); negligible (S28). Error ≤ Q/2 tested. |
| `run_length_encode` / `run_length_decode` | ✅ | Correct incl. empty / single / all-equal. Do not use `self` (could be static) but documented as methods in the README (S22). |
| `compression` | 🔧 ⚠️ | Pipeline correct: padding by edge replication, −128 level shift, per block DCT→Q→zigzag→RLE→inverse. Fixed: `print` inside the method (now `self.last_rle_symbols`, printed by `main`) and un-closed file (S23, S24). ⚠️ it encodes **and** decodes in one pass and the "size" is the number of RLE pairs, not bytes: no real bitstream/entropy coder (S29). |
| `zig_zag_matrix`, `zig_zag_inverse` | ✅ | Copy of task5 (S18). |
| `PSNR` | 🔧 | Original path was hard-coded inside the function → now a parameter with the same default; clear `FileNotFoundError` instead of an obscure OpenCV error when `imread` returns `None` (S25, S26). |
| `main` | ⚠️ | `int(opt)` crashes on non-numeric input; not unit tested (S15). |

## task7.py — RLE

| Function | Status | Review |
|---|---|---|
| `run_length_encode` / `run_length_decode` | ✅ | Correct. Identical to the `DCT` / `DWT` methods (tests are parametrized over all three copies). |
| module level code | 🔧 | Demo ran on import → `main()`; unused `numpy`, `PIL`, `os` imports removed (S20). |

## task9.py — `DWT` + helpers

| Method | Status | Review |
|---|---|---|
| `__init__` | 🔧 | Same validation as `DCT`; body had 12-space indentation (S31). |
| `dwt` / `inverse_dwt` | ✅ 🔧 | Haar `dwt2`/`idwt2`: 8×8 → four 4×4 bands and back (perfect reconstruction tested). Docstrings/comments fixed (S32). |
| `get_step` | ✅ | Detail bands quantized progressively coarser (×2, ×2, ×4); always > 0. |
| `quantize` / `dequantize` | ✅ | Correct, bounded error ≤ step/2. |
| `run_length_encode` / `decode` | ✅ | As above. |
| `compression` | 🔧 ⚠️ | Pipeline correct (uses `zig_zag_*(…, 4, 4)` on 4×4 bands). Comments said "dct" (S32), file closed (S24). Same "no real bitstream" limitation as `DCT`. Only 1 level of DWT per 8×8 block (S39). |
| `show_subbands` | 🔧 | `plt.show()` always blocked (unusable headless / in tests) and the figure was never closed; now `show=True` parameter and `plt.close` (S37). Stray space in a title (S38). |
| `PSNR` | 🔧 | Passed a `Path` straight to `cv2.imread` → `TypeError` on the installed OpenCV (S34); hard-coded original path (S36). |
| `ssim` | 🔧 | Local variable named `ssim` shadowed the function; file handles not closed (S35). |
| `main` | 🔧 | Output was saved as **`.jpg`**: JPEG re-compresses the DWT result, so the PSNR/SSIM printed measured DWT **+** JPEG loss. Now `.png`, like `task6_8` (S33). |

## Test map

| File | Covers |
|---|---|
| `tests/test_first_seminar.py` | `ColorTranslator`: `__init__`, `rgb_to_yuv`, `yuv_to_rgb`, `rgb_yuv_rgb`, `resize` (mocked ffmpeg + real ffmpeg if installed) |
| `tests/test_zigzag_and_rle.py` | `zig_zag_matrix`, `zig_zag_inverse` (task5/task6_8/task9 copies), RLE (task7/DCT/DWT copies), `task5.main`, `task7.main`, no output on import |
| `tests/test_dct.py` | every `DCT` method + `PSNR` |
| `tests/test_dwt.py` | every `DWT` method + `PSNR`, `ssim` |

`main()` of `first_seminar`, `task6_8`, `task9` (interactive `input()`) is not covered.
