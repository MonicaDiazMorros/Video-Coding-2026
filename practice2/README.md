# practice2 — Codec Converter

`practice2/` is the active project for new tasks. It contains the codec
converter API and reusable Copilot prompts/rules. `../Seminar2/` is a separate
reference project and is not modified by this endpoint.

## Start here

1. Open `practice2/VideoCoding.code-workspace` as the VS Code workspace. It
   includes both this workbench and `Seminar2/`, so instructions apply while
   editing the application.
2. Read [AI_CONTEXT.md](./AI_CONTEXT.md).
3. Use **Terminal → Run Task** to run the practice2 focused or full test suite.
4. Use the prompts in `.github/prompts/` for feature work or reviews.

Keep task-specific logs in `logs/`. The earlier Seminar2 metadata task is
recorded in [logs/first-task.md](./logs/first-task.md); this converter's build
and review are recorded in [logs/codec-converter.md](./logs/codec-converter.md).
The Frameforge GUI implementation and browser verification are in
[logs/gui-studio.md](./logs/gui-studio.md).

### Local setup

Use Python 3.11 or newer and install the practice2 dependencies:

```powershell
cd practice2
python -m pip install -r requirements.txt
```

System FFmpeg must be available on `PATH` (or set `FFMPEG_BINARY` to its
executable path). Verify it with `ffmpeg -version`.

Start the API:

```powershell
cd practice2
python -m uvicorn main:app --reload --port 8000
```

Open Swagger at <http://127.0.0.1:8000/docs>.

## Video Studio GUI

Open <http://127.0.0.1:8000/> (or `/studio`) for the Frameforge interface.
Drop or browse for a video, select **Single codec** or **Adaptive HLS ladder**,
and submit. The progress bar reports upload percentage, then switches to an
indeterminate encoding state while FFmpeg runs. The codec result appears in a
video preview with a download link; the HLS result opens the adaptive player
with its Auto/manual quality selector.

Some browsers cannot decode every output codec. In that case the preview may
not play, but the encoded file remains available from the download link. HLS
manual quality selection uses hls.js from jsDelivr.

The `POST /video/convert` endpoint accepts multipart fields:

- `file`: uploaded input video
- `codec`: exactly one of `vp8`, `vp9`, `h265`, or `av1`
  - `vp8` = VP8
  - `vp9` = VP9
  - `h265` = H.265/HEVC
  - `av1` = AV1

Example:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/video/convert" `
  -F "file=@C:\path\to\input.mp4" `
  -F "codec=h265" `
  --output converted.mp4
```

VP8 and VP9 use WebM/VP8 or VP9 with stereo Opus audio; H.265 uses MP4/H.265
with AAC audio; AV1 uses Matroska/AV1 with stereo Opus audio. Multichannel
audio is downmixed for Opus compatibility. The endpoint returns the encoded
file as a download, with at most 512 MB accepted per upload and a 10-minute
FFmpeg timeout.

### Inspect video metadata

`POST /video/info` accepts a multipart `file` upload and returns metadata from
the first video stream. For example:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/video/info" `
  -F "file=@C:\path\to\input.mp4"
```

The JSON response contains `duration` in seconds, `width` and `height` in
pixels, `frame_rate` as a numeric frames-per-second value, and `video_codec`
as FFprobe's codec name. A typical response is:

```json
{
  "duration": 12.5,
  "width": 1920,
  "height": 1080,
  "frame_rate": 29.97002997002997,
  "video_codec": "h264"
}
```

Invalid files and files without complete video metadata return HTTP 400.
Uploads share the 512 MB limit; FFprobe inspection has a 60-second timeout.

Run focused tests without real media or FFmpeg:

```powershell
cd practice2
python -m pytest -q tests/test_codec_converter.py
```

### Review and verify

1. Start the API using the Uvicorn command above.
2. Open <http://127.0.0.1:8000/docs>, expand **POST /video/convert**, and choose
   **Try it out**.
3. Upload a video, select one codec value (`vp8`, `vp9`, `h265`, or `av1`), and
   execute the request. The response downloads the converted file.
4. Optionally verify the result with
   `ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of
   default=noprint_wrappers=1:nokey=1 converted.mp4` (use the output's actual
   extension).

The focused tests mock FFmpeg and verify the endpoint contract. The reviewer
log records a separate smoke test that ran all four actual FFmpeg encoders.

## Encoding ladder

`POST /video/ladder` accepts a multipart `file` and returns a ZIP containing
one H.264/AAC MP4 per rendition and an `encoding_ladder.json` manifest. Open
<http://127.0.0.1:8000/docs>, choose **POST /video/ladder**, and upload a video
to try it in Swagger. Or use:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/video/ladder" `
  -F "file=@C:\path\to\input.mp4" `
  --output encoding_ladder.zip
```

For a 1080p source, the ladder targets 1080p at 5,000 kbps, 720p at 2,500
kbps, 480p at 1,000 kbps, and 360p at 600 kbps. These H.264 streaming-oriented
rates allocate more bits to higher-detail renditions and reduce bandwidth for
smaller screens. The endpoint preserves the source aspect ratio, omits rungs
above the source height (it does not upscale), and falls back to one native-size
rendition for sources below 360p. The MP4/AAC choice prioritizes broad playback
support. This endpoint returns the MP4 renditions in a ZIP bundle.

Focused ladder tests are included in
`python -m pytest -q tests/test_codec_converter.py`.

## HLS streaming and quality switching

`POST /video/ladder/hls` builds a four-second-segment HLS VOD package from the
same ladder profiles, writes a master playlist and variant playlists, and
returns the `master_playlist_url` and `player_url`. HLS assets are served by
the API and expire after one hour without requests. HLS renditions are video-only
to maximize browser playback compatibility; use the codec converter or MP4
ladder ZIP when audio is required.

For a browser demo, open <http://127.0.0.1:8000/video/player>, upload a video,
press play, and use **Quality** to select Auto or a specific rendition. The
page uses hls.js (loaded from jsDelivr) for manual switching in browsers with
Media Source Extensions; Safari can use native HLS playback. The HLS endpoint
can also be called directly from Swagger at `/docs`.

## Codec Wars benchmark

Run the reproducible 20-second Big Buck Bunny comparison with:

```powershell
cd practice2
python codec_wars.py
```

It performs two-pass, video-only encoding at a common 2,000 kbps target,
measures wall-clock encoding time and FFmpeg libvmaf VMAF, then writes CSV,
JSON, and an SVG trade-off chart under `reports/codec-wars/`. The measured
table, chart, and trade-off analysis are in
[reports/codec-wars/codec_wars_20s.md](./reports/codec-wars/codec_wars_20s.md).
