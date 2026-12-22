# Codec Converter: endpoint and review log

## Endpoint

`POST /video/convert` accepts multipart fields:

- `file`: uploaded input video
- `codec`: one of `vp8`, `vp9`, `h265`, `av1`

It returns the encoded video as a download. VP8/VP9 use WebM, H.265 uses MP4,
and AV1 uses Matroska.

## How to view and review it

From `practice2/`, install requirements and start the server:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Open <http://127.0.0.1:8000/docs>, expand **POST /video/convert**, click
**Try it out**, upload a video, select a codec, and execute. The response body
is the converted file. To verify the codec, run FFprobe on the downloaded file:

```powershell
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name `
  -of default=noprint_wrappers=1:nokey=1 converted.mp4
```

Use the actual output extension (`.webm` or `.mkv`) when appropriate. Run the
automated checks from `practice2/` with:

```powershell
python -m pytest -q tests
```

## What the implementation agent did

- Added a standalone FastAPI application and `POST /video/convert`.
- Added FFmpeg profiles for VP8/libvpx, VP9/libvpx-vp9, H.265/libx265, and
  AV1/libaom-av1, with compatible output containers and audio encoders.
- Added chunked uploads with a 512 MiB limit, a 600-second FFmpeg timeout, a
  two-conversion concurrency limit, and download responses.
- Added mocked endpoint tests, local setup instructions, and requirements.

## What the reviewer changed

- Removed raw FFmpeg stderr from client error responses; added an assertion
  that the response remains a clear generic 400 error.
- Added a `TypedDict` for codec profiles so encoder/container/audio settings
  retain precise types.
- Made temporary-directory cleanup report unexpected filesystem errors, while
  treating an already-missing directory as harmless; ensured upload closure and
  cleanup also occur when directory creation or conversion fails.
- Added tests confirming request directories are removed after successful
  downloads and conversion failures.
- Reproduced the reported 400s with a real Seminar2 video clip. Its 5.1(side)
  AC-3 audio could not be encoded as Opus with the default channel mapping, so
  VP8, VP9, and AV1 failed even though the video encoders were available.
- Added an explicit stereo downmix (`-ac:a 2`) to all Opus profiles and a
  regression assertion for the FFmpeg arguments.
- Updated agent context, Copilot rules/prompts, and VS Code tasks to make
  practice2 the active project and keep Seminar2 as reference-only.
- Documented how to run the API, open Swagger, submit a request, and verify the
  output with FFprobe.

## Verification

- `python -m pytest -q tests` from `practice2/`: **10 passed**, with one
  Starlette/httpx deprecation warning.
- Parsed `tasks.json` and `VideoCoding.code-workspace` as valid JSON.
- Confirmed FastAPI's OpenAPI schema exposes `POST /video/convert`; the
  `.codec-converter/` staging directory was empty after the test run.
- Exercised the endpoint with a generated 0.5-second H.264 sample and real
  FFmpeg, then checked each downloaded video using FFprobe:
  - `vp8` → `vp8` (WebM)
  - `vp9` → `vp9` (WebM)
  - `h265` → `hevc` (MP4)
  - `av1` → `av1` (Matroska)
- Re-tested using a one-second clip from
  `Seminar2/data/bbb_sunflower_1080p_30fps_normal.mp4`: all four requests
  returned HTTP 200; FFprobe confirmed all four video codecs, and both Opus
  audio streams were stereo.
- The one-second smoke-test clip and encoded outputs were temporary. The
  Seminar2 source video was read but not modified.
