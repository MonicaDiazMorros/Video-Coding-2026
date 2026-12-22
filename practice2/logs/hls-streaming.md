# HLS streaming task log

## Implementation

- Added `POST /video/ladder/hls`, reusing the ladder profiles, upload staging,
  media-process runner, and FFprobe dimension probing.
- Each H.264 rendition is written as a four-second MPEG-TS VOD playlist with
  forced, aligned keyframes. The endpoint writes a master playlist and serves
  the playlist/segment assets over HTTP.
- Added `GET /video/player`, a browser player using hls.js with Auto and manual
  rendition selection. HLS assets expire after one hour without requests.

## Verification

- `..\venv\Scripts\python.exe -m pytest -q tests` — 20 passed.
- A 12-second synthetic 1080p clip was posted through the real FFmpeg/FFprobe
  endpoint. It returned HTTP 200, a master playlist with four variants, and
  three playable segments per rendition.
- Browser playback and the requested video/GIF were not captured because
  permission to open the local player in a browser was declined.
