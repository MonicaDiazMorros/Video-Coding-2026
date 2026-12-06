# JPEG as a Service – Video Coding 2026

## 1. Project description

This project implements an image-processing REST API using **Python and FastAPI**.

It provides six endpoints for image processing and compression:

- Health check.
- RGB to YUV colour conversion.
- Image resizing using an external FFmpeg service.
- Chroma subsampling using an external FFmpeg service.
- JPEG compression using the Discrete Cosine Transform (DCT).
- Comparison between JPEG (DCT) and JPEG2000 (DWT) compression.

The project also calculates image quality metrics such as PSNR and SSIM.

## 2. Technologies

- Python
- FastAPI
- Docker and Docker Compose
- FFmpeg
- Pillow (PIL)
- NumPy
- SciPy
- PyWavelets
- OpenCV
- Pytest

## 3. Architecture

The application is divided into an API layer, processing services and an external FFmpeg service.

```mermaid
flowchart TD
    U["User / curl / Swagger UI"] --> API["FastAPI Container (api :8000)"]

    API --> H["GET /health"]
    API --> C["POST /color/rgb-to-yuv"]
    API --> R["POST /image/resize"]
    API --> CH["POST /image/chroma"]
    API --> J["POST /jpeg/encode"]
    API --> B["POST /battle"]

    C --> CT["services/color.py"]

    R --> FC["services/ffmpeg_client.py"]
    CH --> FC
    API <--> VOL[("Shared Volume /data")]
    FC -- "HTTP (:8001)" --> FF["FFmpeg Container (ffmpeg_service/main.py)"]
    FF <--> VOL
    FF --> RES["services/resize.py + chroma.py"]
    RES --> BIN["FFmpeg CLI"]

    J --> DCT["services/jpeg.py (DCT)"]
    DCT --> Z["services/zigzag.py"]
    DCT --> RLE["services/rle.py"]

    B --> BT["services/battle.py"]
    BT --> DCT
    BT --> DWT["services/dwt.py (DWT)"]
    DWT --> Z
    DWT --> RLE
    BT --> Q["PSNR & SSIM"]
```

### Main components

| Component | Responsibility |
|---|---|
| `app/main.py` | Defines the FastAPI endpoints |
| `services/color.py` | RGB and YUV colour conversion |
| `services/ffmpeg_client.py` | Sends requests to the FFmpeg service |
| `services/resize.py` | Local FFmpeg resizing implementation |
| `services/chroma.py` | Local FFmpeg chroma subsampling implementation |
| `services/jpeg.py` | JPEG compression using DCT |
| `services/dwt.py` | JPEG2000-style compression using DWT |
| `services/battle.py` | Compares JPEG and JPEG2000 |
| `services/zigzag.py` | Zigzag coefficient ordering |
| `services/rle.py` | Run-Length Encoding and decoding |

The active resize and chroma API endpoints use the remote FFmpeg service through `ffmpeg_client.py`.

## 4. Requirements

To run the application, you need:

- Docker
- Docker Compose
- Git

## 5. Installation and execution

Clone the repository:

```bash
git clone https://github.com/MonicaDiazMorros/Video-Coding-2026.git
```

Enter the project directory:

```bash
cd Video-Coding-2026/practice1
```

Build and start both containers:

```bash
docker compose up --build
```

The application consists of two Docker services:

- **api:** Runs the FastAPI application on port 8000.
- **ffmpeg:** Provides image resizing and chroma subsampling operations through an HTTP API on port 8001.

The API waits for the FFmpeg service health check before starting.

### Shared storage

Both containers use a Docker named volume called `shared_data`, mounted at `/data`.

This allows the API to save uploaded images and the FFmpeg service to access the same files using their paths.

### Environment variables

| Variable | Value | Description |
|---|---|---|
| `FFMPEG_URL` | `http://ffmpeg:8001` | Address of the FFmpeg service |
| `DATA_DIR` | `/data` | Directory used for temporary image files |

### Accessing the API

The API is available at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

To stop the containers:

```bash
docker compose down
```

To stop the containers and remove the shared volume:

```bash
docker compose down -v
```

**Warning:** The second command also deletes the contents of the `shared_data` volume.

## 6. API documentation and curl examples

All endpoints are exposed by the FastAPI application.

### 6.1 Health check

**Method:** GET

**Endpoint:** `/health`

Checks whether the API is running.

Request:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

### 6.2 RGB to YUV conversion

**Method:** POST

**Endpoint:** `/color/rgb-to-yuv`

Converts an RGB colour into YUV.

Parameters:

| Parameter | Type | Constraints |
|---|---|---|
| `r` | Integer | 0–255 |
| `g` | Integer | 0–255 |
| `b` | Integer | 0–255 |

Request:

```bash
curl -X POST http://localhost:8000/battle \
  -F "file=@sample.jpg" \
  -F "target_size=150000"
```

Response format:

```json
{
  "target_bytes": 150000,
  "effective_target_bytes": 150000,
  "target_adjusted": false,
  "comparable": true,
  "size_model": "3 bytes per RLE pair",
  "jpeg": {
    "bytes": 148200,
    "rle_pairs": 49400,
    "psnr": 34.12,
    "ssim": 0.932,
    "setting": { "quality": 62 },
    "reached_target": true
  },
  "jpeg2000": {
    "bytes": 149100,
    "rle_pairs": 49700,
    "psnr": 31.85,
    "ssim": 0.895,
    "setting": { "quality": 54 },
    "reached_target": true
  },
  "winner": {
    "psnr": "jpeg",
    "ssim": "jpeg"
  }
}
```

The numerical values depend on the input RGB colour.

### 6.3 Image resizing

**Method:** POST

**Endpoint:** `/image/resize`

Resizes an uploaded image using the FFmpeg service.

Parameters:

| Parameter | Type | Default / constraints |
|---|---|---|
| `file` | Image file | Required |
| `factor` | Integer | Default: 2, minimum: 1 |
| `opt` | String | `"1"`, `"2"` or `"3"`; default: `"1"` |

Scaling options:

- `"1"`: Default FFmpeg scaling.
- `"2"`: Neighbour scaling.
- `"3"`: Gaussian scaling.

Request:

```bash
curl -X POST http://localhost:8000/image/resize \
  -F "file=@sample.jpg" \
  -F "factor=2" \
  -F "opt=1" \
  --output resized.jpg
```

The response is a JPEG image.

### 6.4 Chroma subsampling

**Method:** POST

**Endpoint:** `/image/chroma`

Applies chroma subsampling to an uploaded image using the FFmpeg service.

Parameters:

| Parameter | Type | Default / constraints |
|---|---|---|
| `file` | Image file | Required |
| `mode` | String | `"4:4:4"`, `"4:2:2"` or `"4:2:0"`; default: `"4:2:0"` |

Request:

```bash
curl -X POST http://localhost:8000/image/chroma \
  -F "file=@sample.jpg" \
  -F "mode=4:2:0" \
  --output chroma.jpg
```

The response is a JPEG image.

### 6.5 JPEG encoding

**Method:** POST

**Endpoint:** `/jpeg/encode`

Compresses an uploaded image using DCT and returns compression information and PSNR.

Parameters:

| Parameter | Type | Default / constraints |
|---|---|---|
| `file` | Image file | Required |
| `quality` | Integer | Default: 50, range: 1–100 |

Request:

```bash
curl -X POST http://localhost:8000/jpeg/encode \
  -F "file=@sample.jpg" \
  -F "quality=50"
```

Response format:

```json
{
  "quality": 50,
  "size": 0,
  "size_unit": "RLE pairs",
  "psnr": 0.0
}
```

The returned values depend on the uploaded image and compression quality. If the reconstructed image is identical to the original, PSNR is returned as `null`.

### 6.6 JPEG vs JPEG2000 battle

**Method:** POST

**Endpoint:** `/battle`

Compares JPEG compression (DCT) with JPEG2000-style compression (DWT) using the same target file size.

The comparison uses:

- PSNR (Peak Signal-to-Noise Ratio).
- SSIM (Structural Similarity Index).
- Estimated compressed size.
- Compression quality.

Parameters:

| Parameter | Type | Constraints |
|---|---|---|
| `file` | Image file | Required |
| `target_size` | Integer | Required, greater than 0, in bytes |

The maximum supported image size is 1,048,576 pixels (1024 × 1024).

Request:

```bash
curl
```

## 7. Running Automated Tests
To run the full `pytest` suite and check code coverage inside the Docker container:

```bash
docker compose run api pytest
```

