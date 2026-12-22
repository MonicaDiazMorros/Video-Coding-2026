# Frameforge GUI task log

## Implementation

- Added `/` and `/studio` as entry points to the Frameforge video studio.
- Added drag-and-drop/file-picker upload, codec or HLS mode selection, upload
  progress, an encoding state, result preview, and download links.
- Embedded an HLS.js player with Auto and manual rendition selection.
- Kept HLS renditions video-only for compatibility with the available browser;
  codec and MP4 ladder outputs continue to preserve audio.
- Added lazy HLS loading, an explicit Play control, and bounded buffering so a
  manual rendition change can be observed during playback.
- Changed the HLS completion message to tell the user to press Play, instead
  of leaving the progress card on “loading player…” after generation finished.

## Verification

- `..\venv\Scripts\python.exe -m pytest -q tests` — 21 passed (one existing
  Starlette/httpx deprecation warning).
- Browser test against a 12-second, 1080p synthetic clip: HLS decoded at
  640×360, then after selecting 1080p decoded at 1920×1080 while playback
  continued.
- Browser GUI HLS upload against the 12-second clip completed with a 100%
  progress value, an “HLS ready” result, and the player status “Stream ready.”
  The user's `curt.mp4` upload also returned HTTP 200 and produced a ready
  player; the old progress text incorrectly still said “loading player…”.
- Browser GUI upload and VP8 conversion completed. FFprobe confirmed a 1920×1080
  VP8 video stream with Opus audio. This embedded browser reports VP8 support
  but no Opus support, so its preview is unavailable; Frameforge reports that
  limitation and retains the encoded download.
