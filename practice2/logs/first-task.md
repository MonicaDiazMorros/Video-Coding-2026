# First task log: Reject invalid FFprobe video metadata

## Goal

Harden `Seminar2/services/video.py` so malformed FFprobe output is rejected
instead of being returned as plausible video metadata.

## Changes

- Require a finite, positive duration and frame rate.
- Require positive video width and height and a non-empty codec name.
- Add parameterized unit coverage for invalid duration, dimensions, frame rate,
  and codec metadata.
- Keep the existing metadata response keys and valid-video behavior unchanged.

## Verification

- `venv\Scripts\python.exe -m pytest -q tests\test_video_info.py` from
  `Seminar2/`: **13 passed**, 1 existing Starlette/httpx deprecation warning.
- `venv\Scripts\python.exe -m pytest -q tests` from `Seminar2/`:
  **41 passed**, 1 existing Starlette/httpx deprecation warning.
- `practice2/.vscode/tasks.json`: parsed successfully as JSON.
- `practice2/VideoCoding.code-workspace`: parsed successfully as JSON.
- Ran `get_video_info` with FFprobe against
  `Seminar2/data/bbb_sunflower_1080p_30fps_normal.mp4`: returned 634.6 seconds,
  1920x1080, 30 fps, H.264, and 19,036 frames.
- Unit tests mock FFprobe output; the separate sample-video smoke test used the
  real local FFprobe executable. No media files were modified.
