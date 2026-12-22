# AI Context: practice2 Codec Converter

## Purpose and workspace layout

`practice2/` is the active project for new tasks. It contains a standalone
FastAPI codec converter. `Seminar2/` is a separate reference project; do not
copy its application or media files into practice2, or change Seminar2 unless
the user explicitly asks.

```text
Video-Coding-2026/
├── practice2/
│   ├── codec_converter.py     # Upload endpoints, FFmpeg conversion and ladder
│   ├── codec_wars.py          # Reproducible equal-target-bitrate benchmark
│   ├── main.py                # ASGI app entry point
│   ├── static/                # Studio and HLS player pages
│   ├── tests/                 # Unit and endpoint tests
│   ├── reports/               # Measured benchmark deliverables
│   ├── .github/               # Copilot rules and reusable prompts
│   └── logs/                  # Task implementation and review logs
└── Seminar2/                  # Separate reference app and large local videos
    ├── app/main.py             # Public FastAPI endpoints and browser preview
    ├── ffmpeg_service/main.py  # Internal FFmpeg/FFprobe worker API
    ├── services/               # FFmpeg/FFprobe wrappers and analysis logic
    ├── tests/                  # Pytest tests
    ├── examples/               # Representative responses and visual evidence
    └── data/                   # Local source/generated media; do not copy or clean
```

## practice2 application

- `main.py` exposes `codec_converter.app`; run it with Uvicorn on port 8000.
- `/` and `/studio` serve the GUI for codec conversion and HLS ladder playback.
- `POST /video/convert` takes a multipart `file` and one `codec` value:
  `vp8`, `vp9`, `h265`, or `av1`.
- `POST /video/ladder` takes a multipart `file` and returns a ZIP of H.264/AAC
  MP4 renditions with an `encoding_ladder.json` manifest.
- `POST /video/ladder/hls` packages that ladder as HLS VOD and returns a master
  playlist and player URL. HLS assets are streamed from `/video/streams/` and
  expire after one hour without requests. `/video/player` hosts the hls.js UI.
- `codec_converter.py` stages uploads in `.codec-converter/`, invokes the
  system FFmpeg executable, and returns a temporary file download.
- Supported output containers are WebM (VP8/VP9), MP4 (H.265), and Matroska
  (AV1). Optional audio is re-encoded to a compatible codec; Opus outputs are
  downmixed to stereo for multichannel compatibility.
- Upload size is capped at 512 MiB; FFmpeg is limited to 600 seconds and two
  concurrent conversions. Temporary files are removed after response delivery.
- `codec_wars.py` compares the first 20 seconds of BBB with two-pass encoding,
  matched 30 fps timelines, video-only 2 Mbps target, and libvmaf.
- The ladder targets 1080p/5000 kbps, 720p/2500 kbps, 480p/1000 kbps, and
  360p/600 kbps. It probes source dimensions, preserves aspect ratio, and does
  not upscale; rungs above the source height are omitted.
- HLS uses aligned forced keyframes and four-second MPEG-TS VOD segments so
  renditions can be switched at segment boundaries. HLS renditions are
  video-only for broad MSE compatibility; MP4 and single-codec conversion
  retain audio.
- The GUI reports upload percentage and an indeterminate encoding state; do
  not claim an encoding percentage because the FFmpeg API does not expose one.

Reuse `stage_upload`, `run_media_command`, and `cleanup_directory` across
endpoints. Keep subprocess argument construction in dedicated builders and
profiles in `CODEC_PROFILES` or `LADDER_PROFILES`.

## Repository-specific rules

- Read the endpoint, FFmpeg profile, tests, and relevant prompt before changing
  behavior. Preserve established response shapes unless the task calls for an
  API change.
- Use argument lists with `subprocess.run` (`shell=False`), explicit timeouts,
  and checked subprocess results. Do not add Python FFmpeg wrapper libraries.
- Ignore user-supplied filenames when creating paths. Use generated names and
  clean up per-request temp files after download or on failure.
- Map invalid uploads to 4xx responses and conversion timeouts to 504. Do not
  expose raw subprocess diagnostics to the client.
- Keep tests deterministic: mock subprocess boundaries and use small temporary
  files. Real FFmpeg encodes belong in explicit smoke tests, not the unit suite.
- Do not alter, remove, regenerate, or copy files under `Seminar2/data/` unless
  the user explicitly requests a media operation. Source videos are large and
  generated outputs may be deliverables.
- Keep changes scoped to practice2 unless the user asks to modify Seminar2.
- Open `practice2/VideoCoding.code-workspace` to work with both project folders.

## Setup and verification

Use Python 3.11 or newer, install `practice2/requirements.txt`, and ensure
FFmpeg is available on `PATH` or configure `FFMPEG_BINARY`.

From `practice2/`:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q tests
python -m uvicorn main:app --reload --port 8000
```

For a focused test:

```powershell
python -m pytest -q tests/test_codec_converter.py
```

Swagger UI is at `http://127.0.0.1:8000/docs`. Use the `practice2:` tasks in
`.vscode/tasks.json` for repeatable focused/full tests. Report the exact command
and result; distinguish mocked unit tests from real media smoke tests.
