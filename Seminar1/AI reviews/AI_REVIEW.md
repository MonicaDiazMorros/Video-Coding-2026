# AI review log

## 1. Prompts used

The first prompt is the user's request verbatim; P2–P7 are the working prompts I applied to each file as a checklist while doing the review (they are my own decomposition of P1, not extra input from the user).

| # | Prompt |
|---|---|
| P1 | *"Do for each class and method: a) code review b) unit tests. Do an AI_REVIEW.md with the prompts you used and a table: suggestion --> accepted/rejected --> why. The test must run (pytest)."* |
| P2 | "Review every class and method in these files for correctness bugs: wrong results, crashes, shadowed names, resource leaks, hidden state." |
| P3 | "Check each function for hidden coupling: hard-coded paths, prints, work done at import time, GUI calls that block." |
| P4 | "Is the zig-zag really the JPEG order? Is every copy of the shared helpers (zig-zag, RLE) identical in behavior?" (answered by running them, not by reading) |
| P5 | "For each method write pytest unit tests: normal case, edge cases (empty, 1×1, sizes not multiple of 8, quality 1/100), invalid input, and a property that must hold (round trip, bounds, monotonicity)." |
| P6 | "Run the tests against the original code to prove they detect the issues found." (result: 17 failures + 1 collection error on the original, 0 failures on the reviewed code) |
| P7 | "For each suggestion decide accept/reject. Reject anything that changes the assignment's interface or behavior without a demonstrated defect." |

Result: `pytest` → **209 passed** on the reviewed code.

## 2. Suggestions and decisions

### first_seminar.py

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S1 | Remove `from turtle import color` | ✅ Accepted | Unused auto-import; needs `tkinter`, so the module could not even be imported without it (reproduced). Shadowed by locals. |
| S2 | Always set `self.color` in `__init__` (`None` if no image) | ✅ Accepted | `ColorTranslator()` followed by `rgb_to_yuv()` raised `AttributeError`. |
| S3 | Raise `ValueError` in `rgb_to_yuv` if there is no image | ✅ Accepted | Clear message instead of a confusing failure. |
| S4 | Remove unused `color` variable in `rgb_yuv_rgb` | ✅ Accepted | Dead code. |
| S5 | Rename `rgb_to_yuv`/`yuv_to_rgb` to `*_ycbcr` (it is really YCbCr) | ❌ Rejected | Names come from the seminar statement; I only documented "YUV (YCbCr, BT.601)" in the docstring. |
| S6 | Vectorize the conversions with a 3×3 matrix product | ❌ Rejected | Current code is correct and readable; the gain is cosmetic and every coefficient would need re-verification. |
| S7 | Build the output name with `Path.with_name` instead of `str.replace(".jpg", …)` | ✅ Accepted | For non-`.jpg` or `Path` input the old code crashed or produced the **same path as the input** and overwrote it. |
| S8 | Add `-y` to ffmpeg | ✅ Accepted | Otherwise a second run waits forever on the overwrite prompt. |
| S9 | Pass the algorithm as `scale=…:flags=…` instead of `-sws_flags` | ✅ Accepted | Makes the choice explicit and local to the filter. Not shown to be a bug: real ffmpeg runs for all 3 options pass either way. |
| S10 | Validate `opt` (was: anything unknown meant "gauss") and `factor > 0` | ✅ Accepted | Typos silently picked an algorithm; `factor=0` gave a division by zero. `main` already only sends 1/2/3, so behavior there is unchanged. |
| S11 | Clamp new size to ≥ 1 px | ✅ Accepted | Large factors gave `scale=0:0`, which ffmpeg rejects. |
| S12 | Round (not truncate) when `main` casts YUV/RGB floats to `uint8` | ❌ Rejected | ≤1 gray-level difference; would change the saved seminar results for no functional gain. Noted in the review. |
| S13 | Make `resize` return `Path` | ❌ Rejected | Callers/seminar may rely on `str`; kept return type. |
| S14 | Replace ffmpeg with `Image.resize` | ❌ Rejected | The exercise explicitly asks for ffmpeg scaling algorithms. |
| S15 | `argparse` and config for paths instead of `input()`/hard-coded paths (all `main()`s) | ❌ Rejected | Out of scope for the assignment; would change how the course runs them. Listed as limitation. |

### task5.py / task7.py / shared helpers

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S16 | Move task5's demo code under `main()` + `__main__` guard | ✅ Accepted | It ran and printed on every `import`; made the module untestable without noise. |
| S17 | Drop unused imports in task5 | ✅ Accepted | Dead imports. |
| S18 | Move zig-zag and RLE into one shared module | ❌ Rejected (follow-up) | Each `taskN.py` is a separate deliverable and README documents it as such; I verified all copies behave identically and made the tests parametrized over every copy so any drift is caught. Best next refactor. |
| S19 | Replace the zig-zag loops by a precomputed index table | ❌ Rejected | The algorithm is verified equal to the JPEG order (8×8, 4×4, rectangular); rewriting adds risk. |
| S20 | task7: remove unused `numpy/PIL/os`, move demo to `main()` | ✅ Accepted | Same reasons as S16/S17. |
| S21 | Use JPEG-style (zero-run, value) pairs instead of (value, count) | ❌ Rejected | Changes the format defined by the assignment. |
| S22 | Make the RLE methods `@staticmethod` | ❌ Rejected | They are documented as instance methods; harmless. |

### task6_8.py (DCT)

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S23 | Don't `print` inside `compression`; store the count in `self.last_rle_symbols` | ✅ Accepted | Hidden output and the value was unreachable for callers/tests. `main` still prints it. |
| S24 | Open images with `with Image.open(...)` (also in task9) | ✅ Accepted | File handles were never closed. |
| S25 | `PSNR(img, original_path=<same default>)` | ✅ Accepted | Hard-coded path made it untestable; default keeps old calls working. |
| S26 | Raise `FileNotFoundError` when `cv2.imread` returns `None` | ✅ Accepted | Otherwise an obscure OpenCV assertion. |
| S27 | Type-check `quality` (int only) | ❌ Rejected | The range check is sufficient; floats work fine. |
| S28 | Use round-half-away in `quantize` | ❌ Rejected | Negligible effect; documented, and a test pins the current behavior. |
| S29 | Split encode/decode and produce a real bitstream for true compressed size | ❌ Rejected | Beyond the assignment (RLE pair count is what it asks for). Noted as a limitation. |
| S30 | DPCM for the DC coefficient | ❌ Rejected | Beyond the assignment. |

### task9.py (DWT)

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S31 | Fix 12-space indentation of `__init__` | ✅ Accepted | Style only, no behavior change. |
| S32 | Fix comments that say "dct" in the DWT code; add class/method docstrings | ✅ Accepted | Misleading comments. |
| S33 | Save the result as `.png`, not `.jpg` | ✅ Accepted | Saving as JPEG adds a second lossy step, so PSNR/SSIM would measure DWT + JPEG instead of the DWT codec. Highest-impact finding. |
| S34 | `PSNR`: `cv2.imread(str(img))` | ✅ Accepted | `main` passes a `Path` → `TypeError` on the installed OpenCV (test failed on the original). `task6_8` already did this. |
| S35 | Rename local `ssim` that shadows the function; close files | ✅ Accepted | Shadowing is a trap and the handles leaked. |
| S36 | `PSNR`/`ssim` take `original_path` with the old default | ✅ Accepted | Testability, no change for old callers. |
| S37 | `show_subbands(path, show=True)` + `plt.close(fig)` | ✅ Accepted | `plt.show()` blocks headless/CI and figures leaked. Default keeps the old behavior. |
| S38 | Remove leading space in the `' Horizontal detail'` title | ✅ Accepted | Typo. |
| S39 | Use multi-level / whole-image DWT instead of 8×8 blocks | ❌ Rejected | Different algorithm from the assignment (block-wise to compare with DCT); it would also avoid block artifacts, noted. |
| S40 | Give LH and HL different quantization steps | ❌ Rejected | No evidence it helps; changes results. |

### Repo / tests

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S41 | README: `task6.py` → `task6_8.py` | ✅ Accepted | The file is named `task6_8.py`. |
| S42 | Add `pytest` to `requirements.txt`, add run instructions | ✅ Accepted | Tests must be runnable from a clean install. |
| S43 | Replace `opencv-python` with `opencv-python-headless` in requirements | ❌ Rejected | Works either way; the headless build was only used in my sandbox. |
| T1 | Test zig-zag against the standard JPEG order table | ✅ Accepted | Independent oracle, not just a round-trip. |
| T2 | Run every shared-helper test over all copies (task5/6_8/9, task7/DCT/DWT) | ✅ Accepted | Catches the copies drifting apart (see S18). |
| T3 | Mock `subprocess.run` for `resize` and add one real-ffmpeg test (skipped if absent) | ✅ Accepted | Fast and deterministic, but still proves the real command works. |
| T4 | Golden-image / exact PSNR value assertions | ❌ Rejected | Brittle across scipy/OpenCV/Pillow versions; use formula cross-checks, bounds and monotonicity instead. |
| T5 | Synthetic images (43×52 etc.) generated in fixtures | ✅ Accepted | No dependency on `data/` files, and sizes not multiple of 8 exercise padding. |
| T6 | Ignore SSIM_PIL's third-party `DeprecationWarning` in `pytest.ini` | ✅ Accepted | Noise from the library, not from this code. |

## 3. How it was verified

* `pytest` on the reviewed code: **209 passed**.
* The same tests on the original uploaded code: **17 failed + 1 collection error** (`first_seminar` cannot be imported) → the tests detect the issues.
* Not covered: the interactive `main()` of `first_seminar`, `task6_8`, `task9`.
