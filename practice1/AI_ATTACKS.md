# AI Security Review & Attack Testing (`AI_ATTACKS.md`)

## 1. Objective

We used an AI to audit `app/main.py`, `services/ffmpeg_client.py`, and `ffmpeg_service/main.py` for security weaknesses, tested each scenario against the live Docker Compose API, and patched every vulnerability that succeeded.

---

## 2. Attack Scenarios, Results, and Fixes

| # | Attack Scenario | Did it work before fix? | Impact Observed | Fix Implemented | Commit |
|---|---|---|---|---|---|
| 1 | **Corrupt / non-image file upload** to `/image/resize`, `/image/chroma`, and `/jpeg/encode` | **Yes (Worked)** | Returned unhandled **HTTP 500 Internal Server Error** (`UnidentifiedImageError` in Pillow). | Added `open_validated_image()` with `try...except` validation in `app/main.py` to return clean **HTTP 400 Bad Request**. | [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135) |
| 2 | **Huge file upload (50 MB+)** | **Yes (Worked)** | Full file was read into RAM (`file.file.read()`) with no size cap. | Added chunked `read_upload_limited()` in `app/main.py` enforcing a **10 MB** limit (`HTTP 413` if exceeded). | [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135) |
| 3 | **Decompression bomb / huge pixel dimensions** on `/image/resize` & `/jpeg/encode` | **Yes (Worked)** | Pillow decoded full pixel buffers in RAM without checking header dimensions first. | Configured `Image.MAX_IMAGE_PIXELS` and checked `width * height <= 2048x2048` before `.load()`. | [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135) |
| 4 | **Extreme resize factor (`factor=500`)** on `/image/resize` | **Yes (Worked)** | Forced FFmpeg to upscale by 500×, spiking CPU/RAM and stalling the request. | Capped `factor` to `ge=1, le=16` in Pydantic/Form validation in both `app/main.py` and `ffmpeg_service/main.py`, plus `requests.Timeout` handling (`HTTP 504`). | [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135) |
| 5 | **Burst concurrency (100 simultaneous requests)** | **Partially** | Spawned too many parallel `ffmpeg` processes at once, slowing down responses. | Added `threading.Semaphore(4)` in `ffmpeg_service/main.py` to queue FFmpeg jobs safely. | [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135) |
| 6 | **Path traversal filename (`../../etc/passwd`)** in multipart `filename` | **No (Blocked)** | Original `file.filename` is never used; files are saved as `input.jpg` inside `TemporaryDirectory(dir=DATA_DIR)` and checked with `is_relative_to(DATA_DIR)`. | Verified existing defense works; no path traversal possible. | N/A |

---

## 3. Best Attack Found & Fixed (Highlight)

- **Best Attack:** Combining **unbounded upload size / decompression bombs** with **unbounded resize `factor` (`factor=500`)** on `POST /image/resize`.
- **Why it was critical:** A single small request could force the API and FFmpeg containers to allocate gigabytes of memory and tie up worker threads, causing a Denial of Service (DoS).
- **How it was fixed:** Enforced a 10 MB streaming upload limit (`read_upload_limited`), pixel dimension validation before decoding (`open_validated_image`), a `le=16` upper bound on `factor`, `requests.Timeout` handling (`HTTP 504`), and a concurrency semaphore (`threading.Semaphore(4)`) in `ffmpeg_service/main.py`.

---

## 4. Verification After Fixes

- Rebuilt containers with `docker compose up --build` and verified health checks pass.
- Re-tested attack inputs: corrupt files return `400`, oversized uploads and decompression bombs return `413`, invalid resize factors return `422`, and burst traffic completes cleanly without crashing either container.
- Executed `docker compose run api pytest` confirming **43 passed** tests after applying all security patches.