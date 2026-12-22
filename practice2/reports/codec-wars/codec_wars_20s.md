# Codec Wars: 20-second Big Buck Bunny benchmark

## Results

The first 20 seconds of the 1920×1080, 30 fps Big Buck Bunny source were encoded
video-only. Each encoder used two-pass rate control with the same nominal target
of 2,000 kbps. Output timelines were normalized to 30 fps. VMAF uses FFmpeg
`libvmaf` model `vmaf_v0.6.1`, comparing each encode to the corresponding
decoded source frames.

| Codec | Encoding time (s, two passes) | File size (MiB) | Average file rate (kbps) | Mean VMAF |
|---|---:|---:|---:|---:|
| VP8 | 47.66 | 4.77 | 2,002.7 | 86.45 |
| VP9 | 164.13 | 4.33 | 1,815.9 | 93.55 |
| H.265 | 61.68 | 4.85 | 2,034.2 | 94.57 |
| AV1 | 118.04 | 4.67 | 1,960.3 | 96.25 |

Average file rate is output file bytes × 8 divided by the 20-second duration;
it includes small container overhead. The chart plots VMAF against elapsed
encoding time; each point label also gives file size.

![VMAF versus encoding time, with file size labels](codec_wars_chart.svg)

Raw results are available in [CSV](results.csv) and [JSON](results.json). The
reproducible command is `python codec_wars.py` from `practice2/`.

## Trade-off analysis

For this clip and these encoder settings, AV1 produced the highest mean VMAF
(96.25) and a 4.67 MiB file. It was not the fastest: the two-pass encode took
118 seconds. Compared with H.265, AV1 gained about 1.68 VMAF points and made a
file roughly 3.7% smaller, but took about 1.9 times as long. That is a modest
quality/size improvement for a substantial encoding-time cost.

AV1 is most attractive when encoding can happen offline and the resulting
quality or bandwidth saving will matter many times—for example, a large video
library or heavily viewed streaming content. For a one-off short clip, rapid
turnaround, or environments where decode support is uncertain, this result
does not make AV1 an automatic choice. H.265 was close in VMAF and encoded in
about half the time. VP8 was fastest, but its VMAF score was notably lower.
VP9 was slowest in this run and had the smallest output, but scored below AV1
and H.265.

These are not universal codec rankings. The score is relative to an already
compressed H.264 reference, and encoder speed settings were selected per
encoder (`cpu-used 4`, `preset fast`, and `cpu-used 8`), not made equivalent.
The achieved file rates also differed despite the common 2,000 kbps target:
VP9 undershot at 1,815.9 kbps, while the other outputs were within about 2% of
target. This gives VP9 a bitrate advantage in the comparison, so its size and
quality should be interpreted with that caveat. Results and encoding times
describe this single 20-second segment and this machine only.

**Authorship note:** This analysis was written by the AI assistant from the
measured results. I cannot truthfully label it as written without AI. If your
submission rules require independent writing, use the measurements and rewrite
the analysis yourself.
