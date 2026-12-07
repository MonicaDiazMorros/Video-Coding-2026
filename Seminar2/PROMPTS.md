# Prompts

## 1) Video information

> Create a FastAPI endpoint in Seminar2 that accepts a video file and returns its duration, resolution (width × height), frame rate, and video codec. Use FFprobe for metadata extraction, follow the repository's API and FFmpeg architecture, and include unit tests. Keep all changes in Seminar2.

## 2) Resolution conversion and progress

> Create a FastAPI endpoint in Seminar2 to change the resolution of the Big Buck Bunny video stored in `Seminar2/data`, using FFmpeg in a backend worker service. Let the client choose an output width and height, validate the values, and return a URL that can play the converted MP4 in a local browser. Add a localhost page with a form, a video preview, and a progress bar that shows the percentage converted while FFmpeg is working. Follow `AI_CONTEXT.md`'s API/FFmpeg microservice architecture, keep all changes in Seminar2, and include tests for the service and endpoint.

## 3) Chroma subsampling

> Create a FastAPI endpoint in Seminar2 to convert the Big Buck Bunny video to 4:4:4, 4:2:2, or 4:2:0 chroma sampling with FFmpeg in the backend worker. Use identical H.264 quality and preset settings for each format, return the converted file size and a playback URL, and provide an endpoint and local page table to compare all three output sizes. Add tests and record the prompt and size comparison in the Seminar2 deliverables.

## 4) Video information

> Create a multipart FastAPI endpoint in Seminar2 that accepts a video file and returns at least five useful metadata fields. Use FFprobe with JSON output to report codec, profile and level, bitrate, frame rate, pixel format, duration, resolution, container, file size, and frame count where available. Follow the API/FFmpeg worker architecture, validate empty and oversized files, add tests, and include a representative JSON response.
