# Encoding ladder task log

## Endpoint and package

- Added `POST /video/ladder` in `codec_converter.py`; it accepts a multipart
  `file` and returns an `application/zip` download.
- The ZIP contains an H.264/AAC MP4 for each applicable rendition plus
  `encoding_ladder.json` with actual dimensions, target bitrate, and filename.
- Composed the existing upload staging, bounded media-process runner, and
  request-directory cleanup helpers rather than duplicating converter logic.
- FFprobe detects source dimensions. The endpoint preserves aspect ratio,
  omits rungs above source height, and uses a native-size fallback below 360p.

## Ladder choice

- 1080p — 5,000 kbps
- 720p — 2,500 kbps
- 480p — 1,000 kbps
- 360p — 600 kbps

H.264/AAC in MP4 was chosen for broad playback compatibility. The bitrate
decreases as pixel count and intended display size drop, conserving bandwidth
for lower-resolution clients while retaining a higher-rate 1080p option.

## Verification

- `..\venv\Scripts\python.exe -m pytest -q tests` — 18 passed.
- A real FFmpeg/FFprobe smoke test posted a one-second synthetic 1080p clip;
  the endpoint returned HTTP 200 with all four expected renditions and a JSON
  manifest. FFprobe confirmed H.264 and the expected rendition dimensions.
- No files under `Seminar2/data/` were modified.
