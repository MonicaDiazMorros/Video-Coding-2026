# Prompts

## 1) Video information

> Create a FastAPI endpoint in Seminar2 that accepts a video file and returns its duration, resolution (width × height), frame rate, and video codec. Use FFprobe for metadata extraction, follow the repository's API and FFmpeg architecture, and include unit tests. Keep all changes in Seminar2.

## 2) Resolution conversion and progress

> Create a FastAPI endpoint in Seminar2 to change the resolution of the Big Buck Bunny video stored in `Seminar2/data`, using FFmpeg in a backend worker service. Let the client choose an output width and height, validate the values, and return a URL that can play the converted MP4 in a local browser. Add a localhost page with a form, a video preview, and a progress bar that shows the percentage converted while FFmpeg is working. Follow `AI_CONTEXT.md`'s API/FFmpeg microservice architecture, keep all changes in Seminar2, and include tests for the service and endpoint.

## 3) Chroma subsampling

> Create a FastAPI endpoint in Seminar2 to convert the Big Buck Bunny video to 4:4:4, 4:2:2, or 4:2:0 chroma sampling with FFmpeg in the backend worker. Use identical H.264 quality and preset settings for each format, return the converted file size and a playback URL, and provide an endpoint and local page table to compare all three output sizes. Add tests and record the prompt and size comparison in the Seminar2 deliverables.

## 4) Video information

> Create a multipart FastAPI endpoint in Seminar2 that accepts a video file and returns at least five useful metadata fields. Use FFprobe with JSON output to report codec, profile and level, bitrate, frame rate, pixel format, duration, resolution, container, file size, and frame count where available. Follow the API/FFmpeg worker architecture, validate empty and oversized files, add tests, and include a representative JSON response.

## 5) The BBB Container

> Create a FastAPI endpoint in Seminar2 that extracts a 20-second clip from Big Buck Bunny, exports AAC mono, MP3 stereo at a lower bitrate, and AC3 audio tracks using FFmpeg, and packages the H.264 video and the three audio tracks into a single MP4 file. Follow AI_CONTEXT.md and the existing two-container architecture. Include path validation, timeouts, error handling, unit tests and FFprobe verification of the four output tracks.

### First verification and correction

The initial FFprobe verification revealed five streams
instead of the four required streams. An additional
timecode (tmcd) data track was generated from the
original QuickTime metadata.

To solve this issue, we added `-map_metadata -1`
and `-write_tmcd 0` to the final FFmpeg multiplexing
command.

### Final verification

After correcting the additional timecode track,
FFprobe confirmed that the generated MP4 contains
exactly four streams:

- H.264 video: 20 seconds, 2892.77 kbps.
- AAC mono: 125.17 kbps.
- MP3 stereo: 64 kbps.
- AC3 5.1: 384 kbps.

The final container duration is 20.016 seconds.
The complete FFprobe output is available in
examples/bbb_container_response.json.

### Automated tests

Three automated tests were implemented to verify:
- Successful endpoint response.
- Missing source video handling (HTTP 404).
- Path traversal protection (HTTP 400).

All three tests passed successfully.

Result: 3 passed, 1 warning in 0.52s.

## 6) Track Counter

> Create a FastAPI endpoint that receives an MP4 file
> and returns the total number of tracks, including
> the type and codec of each track. Use FFprobe,
> follow AI_CONTEXT.md and the existing two-container
> architecture. Include input validation, error
> handling and automated tests. Verify the endpoint
> using the MP4 generated in exercise 5.

### Verification

The track counter endpoint was tested using the MP4
generated in exercise 5.

The endpoint correctly identified four tracks:
- Track 0: H.264 video.
- Track 1: AAC audio.
- Track 2: MP3 audio.
- Track 3: AC3 audio.

Both the local FFprobe implementation and the
FastAPI endpoint returned the same results.

The endpoint response is saved in
examples/track_counter_response.json.

### Automated tests

All four automated tests passed successfully:
- Successful track counting (HTTP 200).
- Missing video handling (HTTP 404).
- Path traversal protection (HTTP 400).
- Invalid file extension (HTTP 400).

Result: 4 passed, 1 warning in 0.56s.

## 7) Macroblocks and Motion Vectors

> Create a FastAPI endpoint that generates an MP4
> video showing macroblock boundaries and motion
> vectors using FFmpeg. Follow AI_CONTEXT.md and
> the existing two-container architecture.
> Include validation, error handling and tests.
> Verify that both macroblocks and motion vectors
> are actually visible in the resulting video.

### First attempt

The first AI-generated FFmpeg command executed
successfully and produced a 20-second MP4 video.

Motion vectors were clearly visible in the output.
However, macroblock boundaries could not be clearly
distinguished in the combined visualization.

To investigate this, we decided to test the block
visualization separately.

### Problem detected

The initial AI-generated command used:

codecview=mv=pf+bf+bb:block=1

Although the motion vectors were correctly displayed,
the macroblock boundaries were not visible.

We isolated the block visualization using
codecview=block=1 and confirmed that no visible
block boundaries were produced for our H.264 video.

### Proposed correction

We combined codecview with the drawgrid filter
to represent the 16x16 macroblock structure of H.264
while preserving the actual motion vectors.

The grid represents macroblock boundaries but does
not reveal the actual smaller prediction partitions
selected by the encoder.

### First AI-generated command

ffmpeg -y -flags2 +export_mvs -i input.mp4 -vf "codecview=mv=pf+bf+bb:block=1" -an -c:v libx264 -preset veryfast -crf 23 output.mp4

### Corrected command

ffmpeg -y -flags2 +export_mvs -i input.mp4 -vf "codecview=mv=pf+bf+bb,drawgrid=w=16:h=16:t=1:c=yellow@0.4" -an -c:v libx264 -preset veryfast -crf 23 output.mp4

### Verification

The corrected endpoint returned HTTP 200 and
successfully generated an MP4 video.

The 16x16 grid represents H.264 macroblock boundaries,
while the motion vectors are extracted from the
original encoded video.

The grid does not represent the smaller prediction
partitions selected by the encoder.

## 8) YUV Histogram

> Create a FastAPI endpoint that generates an MP4
> video displaying the Y, U and V histograms using
> the FFmpeg histogram filter.
> Follow AI_CONTEXT.md and the existing two-container
> architecture. Include input validation, error
> handling and automated tests.
> Verify the resulting video visually and provide
> a screenshot as evidence.

### FFmpeg command

ffmpeg -y -i input.mp4 -vf "histogram=display_mode=stack:components=7:level_height=200:scale_height=20" -an -c:v libx264 -pix_fmt yuv420p -preset veryfast -crf 23 output.mp4

### Verification

The initial FFmpeg command worked successfully.

The resulting video displays three stacked histograms
corresponding to the Y, U and V components.

The FastAPI endpoint returned HTTP 200 and generated
an MP4 file of 338172 bytes.

The endpoint follows the existing two-container
architecture.

The histogram generated through the FastAPI endpoint
was visually identical to the histogram generated
using the local FFmpeg command, confirming the
correct integration of the filter.

### Automated tests

All four automated tests passed successfully:
- Successful histogram generation (HTTP 200).
- Missing video handling (HTTP 404).
- Path traversal protection (HTTP 400).
- Invalid file extension (HTTP 400).

Result: 4 passed, 1 warning in 0.68s.

## 9) GOP Explorer

> Create a FastAPI endpoint that analyzes the GOP
> structure of an MP4 video using FFprobe.
> Return the frame type (I, P or B) and encoded
> size in bytes of each video frame.
> Encode Big Buck Bunny using different GOP sizes
> and B-frame configurations for comparison.
> Follow AI_CONTEXT.md and the existing two-container
> architecture. Include validation, error handling,
> automated tests and JSON verification.

### Experimental configuration

Three versions of the same 20-second Big Buck Bunny
clip were encoded using H.264, CRF 23 and the veryfast
preset. Scene-change keyframe insertion was disabled.

### Local verification

| Video | GOP | BF | I  | P   | B | Size (bytes) |
|-------|-----|----|----|-----|---|--------------|
| A     | 12  | 0  | 40 | 440 | 0 | 14012769 |
| B     | 48  | 0  | 10 | 470 | 0 | 9721920 |
| C     | 48  | 3  | 10 | 183 |287| 7294145 |

All three videos contain 480 frames.

### Endpoint verification

The three encoded videos were successfully analyzed
through the FastAPI endpoint running in Docker.

The complete JSON responses were saved in:
- examples/gop_a_response.json
- examples/gop_b_response.json
- examples/gop_c_response.json

### Automated tests

Result: 4 passed, 1 warning in 0.68s.

## Exercise 10 – Prompt Battle: ChatGPT vs Gemini

### Methodology

We selected the Track Counter endpoint from Exercise 6 and implemented it using two different AI assistants: ChatGPT and Gemini.

The Gemini implementation was integrated into a separate temporary copy of the project to preserve the original implementation. Both solutions were tested using the same MP4 file generated in Exercise 5.

### Comparison

| Criteria | ChatGPT | Gemini |
|---|---|---|
| Endpoint works | Yes | Yes |
| Service LOC (non-empty lines) | 35 | 40 |
| Test LOC (non-empty lines) | 48 | 98 |
| Tests passed | 4/4 | 8/8 |
| Test success rate | 100% | 100% |
| Test execution time | 0.56 s | 0.59 s |
| Correct track count | 4 | 4 |
| Input method | Existing filename | File upload |
| Correct track types and codecs | Yes | Yes |

### Verification

Both implementations successfully identified the four tracks contained in the MP4 file:

- Track 0: Video – H.264
- Track 1: Audio – AAC
- Track 2: Audio – MP3
- Track 3: Audio – AC3

The JSON responses are available in `examples/track_counter_response.json` and `examples/gemini_track_counter_response.json`.

### Integration issues

During the integration of Gemini's implementation, two issues were encountered:

- A missing `MotionVectorsRequest` class prevented the FFmpeg container from starting.
- A Docker port conflict occurred because the original implementation was already using port 8000. This was solved by assigning port 8002 to the Gemini implementation.

Neither issue was confirmed to be a defect in Gemini's Track Counter logic.

### Verdict

Both AI assistants successfully implemented the Track Counter endpoint. ChatGPT produced a more compact service, while Gemini generated a more extensive test suite covering additional error scenarios.

Gemini also implemented direct file uploading, whereas ChatGPT used files already available in the shared data directory.

We decided to retain the ChatGPT implementation because it integrates consistently with the other endpoints developed during this seminar. However, Gemini's additional error-handling tests provide useful ideas for future improvements.

The comparison has some limitations: the implementations use different input methods and test suites, and the original development time was not recorded. Therefore, the execution times and number of tests alone cannot establish which AI assistant is better.

The integration, debugging and verification of Gemini's implementation took approximately 30 minutes. The original ChatGPT implementation time was not recorded, so a direct comparison of development time was not possible.