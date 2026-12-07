# AI_CONTEXT.md — Video Coding 2026 Repository Guide

This file provides essential architectural, coding, FFmpeg, and testing context for AI coding agents working on this repository.

---

## 1. Repository Structure & History

- **Root (`Video-Coding-2026/`):**
  - **Seminar 1 standalone scripts:** `first_seminar.py` (RGB/YUV & resize), `task5.py` (zig-zag), `task6.py` (DCT & RLE), `task7.py` (RLE), `task9.py` (DWT), plus `Report_S1.pdf`.
  - **`practice1/`:** Production-style two-container REST API ("JPEG as a Service") built with Python, FastAPI, Docker Compose, and FFmpeg.
  - **Video Coding Lab:** Extends the same FastAPI + FFmpeg microservice architecture for video processing, codec analysis, and streaming/encoding tasks.

### `practice1/` Layout (Reference Architecture)

```text
practice1/
├── app/
│   └── main.py                 # FastAPI routes, upload limits, validation, error handling
├── ffmpeg_service/
│   ├── main.py                 # Internal FFmpeg HTTP microservice (port 8001)
│   └── requirements.txt        # Lightweight dependencies for the FFmpeg container
├── services/
│   ├── battle.py               # JPEG (DCT) vs JPEG2000 (DWT) comparison + PSNR/SSIM
│   ├── chroma.py               # Local FFmpeg CLI wrapper for chroma subsampling
│   ├── color.py                # RGB <-> YUV conversion
│   ├── dwt.py                  # DWT encoder/decoder
│   ├── ffmpeg_client.py        # HTTP client calling http://ffmpeg:8001
│   ├── jpeg.py                 # DCT encoder/decoder + PSNR calculation
│   ├── resize.py               # Local FFmpeg CLI wrapper for resizing
│   ├── rle.py                  # Run-Length Encoding / decoding
│   └── zigzag.py               # Zigzag scan ordering
├── tests/                      # Pytest suite (unit + endpoint tests)
├── Dockerfile                  # Main API container (Python 3.11-slim, port 8000)
├── Dockerfile.ffmpeg           # Dedicated FFmpeg container (Python 3.11-slim, port 8001)
├── docker-compose.yml          # Orchestrates `api`, `ffmpeg`, and `shared_data` volume
├── AI_REVIEW.md                # Infrastructure audit
└── AI_ATTACKS.md               # Security & attack testing log
```

---

## 2. System Architecture & Data Flow

1. **Two-Container Microservice Design:**
   - **`api` (`port 8000`):** Public-facing FastAPI server. Handles request validation, lightweight Python math/codecs, and delegates heavy FFmpeg jobs over HTTP.
   - **`ffmpeg` (`port 8001`, internal only):** Dedicated FastAPI + FFmpeg CLI worker container. Never exposed to the host network; waits on a `/health` check before `api` starts.
2. **Shared Storage (`/data`):**
   - Both containers mount the named Docker volume `shared_data` at `/data` (`DATA_DIR=/data`).
   - Instead of streaming large media payloads over HTTP between containers, `api` saves validated uploads inside `TemporaryDirectory(dir=DATA_DIR)` and sends only the file path (e.g., `/data/tmp.../input.jpg`) via JSON to `http://ffmpeg:8001`.
   - `ffmpeg` writes the processed output back to `/data` and returns `{"output_path": "..."}`.

---

## 3. Coding Conventions & Security Rules

When adding new endpoints or services, follow these rules strictly:

1. **Separation of Concerns:**
   - Keep `app/main.py` thin: only handle HTTP parsing, input validation, temporary directories, and HTTP error mapping.
   - Put all processing logic in `services/<module>.py` and internal FFmpeg endpoints in `ffmpeg_service/main.py`.
2. **Validation & Pydantic:**
   - Use `pydantic.BaseModel` with `Field(...)` bounds for JSON bodies and `Form(...)` / `Literal[...]` constraints for multipart uploads.
   - Return clear HTTP status codes via `fastapi.HTTPException`:
     - `400 Bad Request`: Corrupt, empty, or invalid media files.
     - `413 Payload Too Large`: Uploads exceeding size limits (`MAX_UPLOAD_BYTES`) or excessive resolution.
     - `422 Unprocessable Entity`: Invalid parameters (handled automatically by FastAPI/Pydantic).
     - `502 Bad Gateway` / `504 Gateway Timeout`: Errors or timeouts communicating with the `ffmpeg` container (`requests.Timeout`, `requests.RequestException`).
3. **File & Path Security:**
   - **Never trust `file.filename`:** Always write uploads to fixed internal filenames (e.g., `input.jpg`, `input.mp4`) inside `TemporaryDirectory(dir=DATA_DIR)`.
   - **Path validation:** In `ffmpeg_service/main.py`, every incoming path must pass `Path(path).resolve().is_relative_to(DATA_DIR)` before execution.
   - **Non-root execution:** Both containers run as `appuser` (not `root`) with ownership of `/app` and `/data`.

---

## 4. How We Call FFmpeg & FFprobe

1. **Never use third-party Python FFmpeg wrappers** (do **not** import `ffmpeg-python`, `moviepy`, or `imageio-ffmpeg`).
2. **Invoke the `ffmpeg` / `ffprobe` CLI directly via Python's `subprocess.run`:**
   - Always pass arguments as a **list of strings** (`shell=False`), include `-y` to overwrite outputs without prompting, and set `check=True` with `capture_output=True` (or `stderr=subprocess.PIPE`) so `subprocess.CalledProcessError` is raised on failure.
   - Always enforce a `timeout` on `subprocess.run(...)` and `requests.post(...)` calls.
   - Example pattern:

```python
cmd = ["ffmpeg", "-y", "-i", str(input_path), "-vf", filter_arg, str(output_path)]
subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=60)
```

3. **Concurrency Guard:**
   - Inside `ffmpeg_service/main.py`, wrap FFmpeg subprocess calls in `with FFMPEG_SEMAPHORE:` (`threading.Semaphore(4)`) to avoid CPU/RAM exhaustion under concurrent requests.
4. **Dual-Mode Compatibility:**
   - Keep the local CLI wrapper in `services/<feature>.py` callable directly so unit tests inside the `api` container can test it without needing network calls, while the live API route calls `services/ffmpeg_client.py` -> `http://ffmpeg:8001`.

---

## 5. How We Test

- **Framework:** `pytest` (using `fastapi.testclient.TestClient` for endpoint tests and `unittest.mock.patch` when mocking `ffmpeg_client` calls in API unit tests).
- **Test Location:** `tests/test_<module>.py`.
- **Primary Test Command (inside Docker):**

```bash
docker compose run api pytest
```

- **Build & Run Command:**

```bash
docker compose up --build
```

- **Expectation for Every New Feature:**
  - Any new service or endpoint must include `pytest` tests covering:
    1. Happy path (valid input -> expected output/status `200`).
    2. Invalid/corrupt input -> `400` or `422`.
    3. Path traversal rejection (if adding a new `ffmpeg_service` endpoint) -> `400`.