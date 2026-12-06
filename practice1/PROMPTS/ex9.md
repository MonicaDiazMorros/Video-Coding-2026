## Exercise 10 — AI Security Review & Attack Testing

### Prompts used

- Provided `app/main.py`, `services/ffmpeg_client.py`, and `ffmpeg_service/main.py` to the AI and asked it to act as an attacker to find ways to break the API (oversized files, corrupt images, path-traversal filenames such as `../../etc/passwd`, extreme scaling factors, and burst traffic).
- Asked the AI to provide defensive patches for every vulnerability that worked against our live Docker Compose setup and to structure `AI_ATTACKS.md`.

### Security findings, fixes, and manual review

- **What was already protected:** Path-traversal filenames (`../../etc/passwd`) did not work because `app/main.py` ignores `file.filename` and saves uploads under fixed names (`input.jpg` / `input.png`) inside `TemporaryDirectory(dir=DATA_DIR)`, and `ffmpeg_service/main.py` verifies `resolved.is_relative_to(DATA_DIR)`.
- **Vulnerabilities fixed (commit [`0839135`](https://github.com/MonicaDiazMorros/Video-Coding-2026/commit/0839135)):**
  - Added `read_upload_limited()` to enforce a **10 MB** upload limit (`HTTP 413`).
  - Added `open_validated_image()` with `Image.MAX_IMAGE_PIXELS` (`2048 × 2048`) and `try...except` error handling so corrupt images return `HTTP 400` instead of crashing with `HTTP 500`.
  - Capped the resize scaling `factor` to `ge=1, le=16` in both services (`HTTP 422` above 16) and added `requests.Timeout` handling (`HTTP 504`).
  - Added `threading.Semaphore(4)` in `ffmpeg_service/main.py` to limit concurrent FFmpeg executions under burst load.
- **Manual check on documentation:** Aligned `AI_ATTACKS.md` strictly with commit `0839135` so every documented fix matches the exact code committed to GitHub.

### Verification

- Rebuilt the containers with `docker compose up --build` and re-tested all attack vectors (corrupt files → `400`, oversized uploads/decompression bombs → `413`, `factor=500` → `422`, burst requests → handled cleanly).
- Ran `docker compose run api pytest` inside Docker and confirmed all **43 tests** pass without regressions.