# Codec Wars benchmark task log

## Deliverables

- Benchmark runner: `codec_wars.py`
- Results, chart, methodology, and analysis: `reports/codec-wars/codec_wars_20s.md`
- Machine-readable output: `reports/codec-wars/results.csv` and `results.json`

## Work and verification

- Encoded the first 20 seconds of BBB with VP8, VP9, H.265, and AV1 using
  two-pass rate control, a common 2,000 kbps target, and no audio.
- Corrected VMAF frame alignment by normalizing both timelines to CFR 30 fps
  and resetting timestamps. Added a focused regression test for this filter.
- Measured encoding wall time, output size/rate, and VMAF v0.6.1 using FFmpeg
  libvmaf; generated the final CSV, JSON, and SVG from those measurements.
- Verified: `..\venv\Scripts\python.exe -m pytest tests -q` — 13 passed.
- VP9 achieved 1,815.9 kbps against the 2,000 kbps target; the report calls
  out this bitrate deviation as a comparison limitation.

