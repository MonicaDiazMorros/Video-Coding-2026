---
name: seminar2-ffmpeg-worker
description: Add or change an FFmpeg/FFprobe worker operation safely
---

Change the specified FFmpeg operation in practice2:

${input:worker change}

Use this flow:

1. Inspect the matching API route, codec profile, and tests. Use the Seminar2
   project as reference only when useful.
2. Ignore upload filenames and use generated names in the per-request temporary
   directory.
3. Invoke the system `ffmpeg` binary with an argument list, no shell,
   a finite timeout, and checked execution.
4. Map invalid media, missing inputs, timeouts, and execution failures
   explicitly; do not return raw FFmpeg diagnostics to clients.
5. Add tests that mock subprocess boundaries and exercise relevant
   failure cases.
6. Run focused tests and report any real-encoding smoke test separately.
