# AI Prompts

## Exercise 1 - FastAPI + Docker

### Prompts
- Aquest es la practica1, com ho fem? (passem el document en PDF de la pràctica)
- Ja tinc el docker instalat, que faig ara?
- [Prompt amb l'error del contenidor]
- El Python és aquest o la versió que tinc jo?


### AI assistance
The AI helped us create the FastAPI application,
the Dockerfile and the requirements.txt file.
- En el primer prompt, ens ha explicat de què va tota la pràctica i quins passos em de seguir a cada apartat.
- En el segon, ens ha fet comprovar si teniem el Docker ben instal·lat, hem creat la carpeta de la practice1 i el contingut de tots els documents
- Ens ha dit que tanquessim el VSCode i el tornessim a fer el build del dockerfile i finalment que executessim el contenidor. 

### Problems and fixes
- Docker was initially not recognised in PowerShell.  (no ens anava)
- We corrected an incorrect import from fastai
  to fastapi and rebuilt the Docker image.

### Verification
- [Actual result of GET /health]: ![alt text](image.png)
- [Actual result of /docs]

## Exercise 2 – FFmpeg in its own container
### Prompts
- Implementa el que demana al exercici 2 i explica'm.
- Es pot visualitzar les imatges al web?
- Què representa això, i es pot visualitzar com ho hem fet a Tasca 1?

## AI assistance
The AI helped us create a separate Dockerfile for FFmpeg using a lightweight Debian base image. It explained each instruction in the Dockerfile and provided the commands to build and run the Docker container.
It also explained the difference between the two Docker images, practice1-api and practice1-ffmpeg, and how to visualize them using Docker Desktop.
We learned that FastAPI can be accessed through a web browser because it runs an HTTP server, whereas FFmpeg is a command-line tool that executes a specific task and stops once it is completed.
Manual changes
[Describe any manual changes made to the suggested implementation.]

### Verification
We used the following commands to build and test the FFmpeg container:
docker build -f Dockerfile.ffmpeg -t practice1-ffmpeg .
docker run --rm practice1-ffmpeg ffmpeg -version
docker images
[Add the FFmpeg version obtained, the actual results and the corresponding screenshots.]

## Exercise 3 – Migrate Seminar1

### Prompts used

- "Ara podem fer l'exercici 3? Et passo el repositori del github del semi 1."
- "Has de migrar els arxius i carpetes dins de la carpeta Semi1. Torna-ho a fer."
- "Passa'm els testos de la resta també."
- We provided the pytest error outputs to identify and correct the problems related to module imports, numerical precision and missing function arguments.

### AI assistance

We used AI to help us reorganize our Seminar1 code into three main directories: `app/`, `services/` and `tests/`.

The AI suggested separating the different functionalities into independent modules to improve readability, maintainability and code reusability.

It also generated unit tests for color conversion, resizing, zig-zag, RLE, DCT and DWT.

### Problems and corrections

#### 1. Module imports

Initially, Python could not find the `practice1` module when running the tests.

The solution was to change the imports from `practice1.services` to `services` and execute pytest from the `practice1` directory.

#### 2. Numerical precision in color conversion

The RGB-to-YUV test failed because the expected luminance value was 235, while our implementation returned 235.045 due to the approximation of the conversion coefficients.

The proposed correction was to add an absolute tolerance of 0.1 to `np.allclose()`, without modifying the original conversion algorithm.

#### 3. Resize function arguments

All seven resizing tests initially failed because the function expected an additional positional argument.

The AI identified that the original `self` parameter was likely still present after moving the method outside its original class.

The proposed solution was to remove `self` from the independent function and add input validation to prevent invalid resizing factors.

### Verification

We used pytest to test the migrated functionalities:

    python -m pytest tests/ -v

The initial test executions helped us identify problems in both the AI-generated tests and the migrated code.

The complete test suite must be executed again after applying the corrections to verify that all functionalities work correctly.

## Exercise 4 – Four endpoints

### Prompts used

- "Podem fer la 4?" (followed by the exercise requirements).
- "El jpeg no funciona, arregla ho." (including the HTTP 500 error and our jpeg.py code).
- "No ens hauria d'haver sortit una imatge amb el jpeg?"

### AI assistance

We used AI to help us implement the four required FastAPI endpoints:

- `POST /color/rgb-to-yuv`
- `POST /image/resize`
- `POST /image/chroma`
- `POST /jpeg/encode`

The AI helped us connect the endpoints to the services migrated from Seminar1, avoiding unnecessary duplication of our original algorithms.

It also suggested using Pydantic for input validation, temporary directories to process uploaded images and `python-multipart` to handle file uploads.

### Implementation decisions

- RGB-to-YUV receives RGB values and returns the corresponding YUV values in JSON format.
- Image Resize uses our original FFmpeg resizing function and returns the resized image.
- Chroma Subsampling supports the three required formats: 4:4:4, 4:2:2 and 4:2:0.
- JPEG Encode uses our original DCT compression algorithm and returns the compressed size in RLE pairs and the PSNR in dB.

### Problems and corrections

#### 1. JPEG Internal Server Error

When testing the JPEG endpoint, we received an HTTP 500 Internal Server Error.

The AI-generated endpoint attempted to access `codec.rle_pairs`, but our original implementation stored the number of RLE pairs in a local variable called `rle_symbols`.

After providing our original code to the AI, the proposed correction was to add the following line before returning the reconstructed image:

    self.rle_pairs = rle_symbols

This allows the API to access the number of RLE pairs without changing the original compression algorithm or the return type of the compression method.

#### 2. JPEG response format

We initially expected the JPEG endpoint to return a reconstructed image. However, after reviewing the exercise requirements, we confirmed that this endpoint only needs to return the compressed size and PSNR.

The reconstructed image is generated internally and used to calculate the PSNR.

We also specified the size unit as RLE pairs, since our Mini-JPEG implementation does not generate an actual compressed JPEG file.

### Verification

We launched the FastAPI application using:

    python -m uvicorn app.main:app --reload

We used the Swagger UI available at:

    http://localhost:8000/docs

We tested the endpoints through the "Try it out" functionality.

The final verification consists of checking that all four endpoints return HTTP 200 responses with the expected results and taking a screenshot of each endpoint.

We also need to ensure that the Seminar1 tests continue passing after the modifications:

    python -m pytest tests/ -v

### Limitations and next steps

The resizing and chroma subsampling endpoints currently use FFmpeg installed on the host machine.

In Exercise 5, we will connect the API container to the independent FFmpeg container using Docker Compose.

## Exercise 5 – Docker Compose

### Prompts used

- We provided the Exercise 5 requirements:

  "**docker-compose**

  - Use docker-compose to launch both containers and make them interact: the API calls the FFmpeg container.
  - How they talk is your decision. Recommended: a shared volume. Also valid: a tiny HTTP server in the FFmpeg container, a queue…
  - Justify your choice in one paragraph, written by you, without AI.

  Deliver: docker compose up working + the paragraph."

### AI assistance

We used AI to help us configure Docker Compose and establish communication between the API and FFmpeg containers.

The AI proposed an architecture combining a shared volume and HTTP communication. It also helped us implement the necessary files and adapt the existing endpoints.

### Implementation

The AI suggested the following changes:

- Create `ffmpeg_service/main.py` to handle FFmpeg requests.
- Create `ffmpeg_service/requirements.txt` with the necessary dependencies.
- Modify `Dockerfile.ffmpeg` to include Python and the FastAPI server.
- Create `services/ffmpeg_client.py` to communicate with the FFmpeg container.
- Modify the resizing and chroma subsampling endpoints to use remote HTTP requests instead of executing FFmpeg locally.
- Add `requests` to the API dependencies.
- Create `docker-compose.yml` to configure both containers, their network and the shared volume.
- Add a health check to ensure that the FFmpeg service is ready before starting the API.

### Code changes

The resizing and chroma subsampling algorithms remain in their original service modules.

The main change is that the API now delegates these operations to the FFmpeg container through HTTP requests.

The RGB-to-YUV and Mini-JPEG endpoints remain unchanged because they do not require FFmpeg.

Temporary directories are created inside the shared `/data` volume so that both containers can access the input and output images.

### Verification

To build and launch both containers:

    docker compose up --build

To check the container status:

    docker compose ps

To verify the communication between both containers:

    docker compose logs -f ffmpeg

To check the FFmpeg installation:

    docker compose exec ffmpeg ffmpeg -version

The final verification consists of testing all four endpoints through Swagger UI and checking that the resizing and chroma subsampling requests are processed by the FFmpeg container.

### Manual review and corrections

Pending final execution and verification of both containers.

Any problems detected during testing and their corresponding
manual corrections will be documented here.

### Architecture justification

The architecture justification is written independently by the
team members, without AI assistance, as required by the exercise.

## Exercise 6 – POST /battle

### Prompts

Prompts sent to the AI, in order and word for word:

1. Link to the repository (`https://github.com/MonicaDiazMorros/Video-Coding-2026`) together with the exercise statement:

   "Given this repository: https://github.com/MonicaDiazMorros/Video-Coding-2026
   Do this given its code: 6) POST /battle
   * Your JPEG vs JPEG2000 battle from S1 (exercise 9), now as a service
   * Input: an image + a target file size. Output: JSON with PSNR and SSIM of each codec
   * You can use AI. Save every prompt in PROMPTS.md, plus what you had to fix by hand
   Deliver: endpoint working + PROMPTS.md"
2. "I want you to tell me step by step what i have to do and explain it to me. If there is code, put what i have to add or change."
3. "Adapt the new file battle.py to have the code from exercise 9 from seminar1"
4. "No show me the code and explain it step by step and show me the changes"
5. "Then how i execute the program"
6. "This is the repsonse i have obtained when putting and image with quality 1, and it gives no winner, which is wrong. Correct the code." (followed by the JSON response with `target_bytes: 1`, `comparable: false` and `winner: null`)
7. "Show me the code you changeds"
8. "Okey, now do the PROMPT.md which has to contain: Prompts, AI assistance, Problems and fixes and Verification"

<!-- TODO: add here any other prompt you send to an AI about this exercise,
     word for word, so that this list stays complete. -->

### AI assistance

The AI read the repository (`practice1/app/main.py`, `services/jpeg.py`, `services/dwt.py`, `services/rle.py`, `services/zigzag.py` and `Seminar1/task9.py`) and produced:

- **`services/battle.py`** (new file): the battle logic.
  - "JPEG" is our `DCT` class and "JPEG2000" is our `DWT` class (Haar wavelet), the same two codecs as in S1 exercise 9.
  - PSNR is our `calculate_psnr` (from `/jpeg/encode`) and SSIM is `SSIM_PIL.compare_ssim`, as in `task9.py`. Everything is measured on the grayscale image, as in S1.
  - For each codec, a binary search over the quality factor (1-100) finds the highest quality whose estimated size is <= the target.
- **`POST /battle`** in `app/main.py`, written in the same style as the other endpoints. Input: multipart form with `file` (image) and `target_size` (integer, in bytes). Output: JSON with `bytes`, `rle_pairs`, `psnr`, `ssim`, the quality found and `reached_target` for each codec, plus `effective_target_bytes`, `target_adjusted`, `comparable` and `winner`.
- **A small change in `services/dwt.py`**: the `DWT` class now counts RLE pairs (`self.rle_pairs`), like `DCT` already did.
- **`tests/test_battle.py`**: 13 tests for the battle and the endpoint.
- **`httpx`** added to `requirements.txt` (needed by FastAPI's `TestClient`).
- Step-by-step explanations of the code, instructions to run the project (locally and with Docker), and this file.

The first version of `battle.py` used Pillow's real JPEG and JPEG2000 encoders. The AI was then asked to use the code from S1 exercise 9 instead, so the final version uses our own `DCT` and `DWT` classes.

**Design decisions**

- **File size.** Our codecs do not write a real file, they produce RLE pairs (value, run length). The size in bytes is estimated with a fixed model: each pair = int16 value + uint8 run length = 3 bytes (no header, no entropy coding). It is the same model for both codecs, so the comparison is fair, but the number is an estimate, not the size of a real file. The response includes it as `size_model`.
- **Binary search.** It is valid because we checked that, for both codecs, the size never decreases when the quality increases. It needs about 7 compressions per codec instead of 100.
- **Image limit:** 1024x1024 pixels (HTTP 413 above that), because our codecs loop over every 8x8 block in Python (about 0.2 s for DCT and 0.4 s for DWT per compression of a 512x512 image).

### Problems and fixes

#### 1. The first version did not use the S1 code

The first `battle.py` used Pillow's real encoders instead of our DCT/DWT classes, so it did not really reproduce the S1 exercise 9 battle.

Fix (prompt 3): `battle.py` was rewritten to use our `DCT` and `DWT` classes. Our codecs have no file size, so the 3-bytes-per-RLE-pair model was defined, and `DWT` had to be changed to count its RLE pairs (it only existed in `DCT`):

    # services/dwt.py
    self.rle_pairs = 0                       # in __init__
    rle_symbols = 0                          # in compression(), next to get_step()
    rle_symbols += len(encoded_block)        # after run_length_encode(zigzag)
    self.rle_pairs = rle_symbols             # at the end, before the return

The image limit was also lowered from 16 megapixels to 1024x1024, because our codecs are much slower than the real encoders.

#### 2. A winner was declared for files of very different size (found while testing)

With an impossible target, the first version still printed a winner even though one file was much bigger than the other. Comparing PSNR at different sizes is not a fair battle.

First fix: a `comparable` field, true only if both codecs fit in the target and each uses at least 85% of it. In that first version `winner` was `null` when `comparable` was false. This turned out to be wrong too, see problem 6.

#### 3. Image size checked after decoding

The endpoint called `image.load()` before checking the image size, so a huge image would have been fully decoded before being rejected. Fix: the size is checked from the header first (HTTP 413) and the pixels are decoded afterwards.

#### 4. Infinite PSNR

For identical images `calculate_psnr` returns `None` (MSE = 0). We keep this as `null` in the JSON (JSON cannot represent infinity) and the winner logic treats `null` as the best value (or a tie if both are `null`).

#### 5. DWT cannot reach small targets

Our `DWT` has a limited quantization range (the biggest step is 50.5 at quality 1). On a 512x512 test image its smallest output is about 95 KB, while the DCT goes down to about 27 KB. This is a limitation of the S1 algorithm, not of the endpoint, and we did not change the DWT quantization. How the endpoint deals with it is explained in problem 6.

#### 6. No winner for an impossible target (found by us with a 769x512 image)

We called `/battle` with `target_size=1` (we meant "the lowest quality") and the response had `comparable: false` and `winner: null`. A battle that gives no result is not useful (prompt 6).

Fix proposed by the AI (`services/battle.py`): each codec can only produce sizes between its quality 1 and its quality 100. If the requested target is outside the range shared by both codecs, it is moved to the closest size both can reach (new function `_common_target`) and both codecs are fitted again at that size. The response keeps the requested `target_bytes` and adds `effective_target_bytes` and `target_adjusted`, so the user knows the battle was done at a different size. The same applies to a target that is bigger than what a codec can use (e.g. 10 MB). Now `winner` is always given. The old test that expected `winner: null` was replaced by three new tests.

Notes:

- `target_size` is a size in bytes, not a quality factor. The quality factor is what the endpoint searches for, and it is returned in `setting.quality`.
- An adjusted battle is slower (about 14 s for a 769x512 image, instead of about 6 s) because it needs extra compressions to find the common range and to fit again.
- `comparable` can only be `false` if the two codecs have no size in common (for example a perfectly flat image). The winner is still given, but it should be taken with caution.

#### Fixes done by hand

<!-- TODO: write here, in your own words, everything you had to change by hand
     after running it yourself (docker compose up, Swagger UI, your own images).
     Only list what really happened. If you changed nothing by hand, say so. -->

### Verification

**Automatic tests.** From the `practice1` folder:

    python -m pytest tests/ -v

Result of the run done while developing: **37 passed** (24 from S1 and the previous exercises + 13 new ones in `tests/test_battle.py`). The new tests check, among other things: that both codecs respect the target, that the quality found is the highest that fits, that a bigger budget gives better PSNR, that impossible targets (too small and too big) are moved to a common size and still give a winner, that a reachable target is not modified, and the endpoint errors.

**Manual test of the endpoint.** The API was started with `uvicorn` and called with `curl` using a 512x512 grayscale test image (one call takes about 4-5 s):

    curl -F file=@image.png -F target_size=200000 localhost:8000/battle

| target (bytes) | JPEG (DCT): bytes / quality / PSNR / SSIM | JPEG2000 (DWT): bytes / quality / PSNR / SSIM |
|---|---|---|
| 120 000 | 119 097 / 46 / 32.34 / 0.910 | 118 707 / 35 / 29.86 / 0.846 |
| 200 000 | 194 799 / 77 / 35.46 / 0.953 | 198 513 / 74 / 33.91 / 0.921 |
| 400 000 | 383 970 / 95 / 44.58 / 0.990 | 394 374 / 97 / 44.96 / 0.990 |

With our codecs the DCT usually wins at the same size, and at about 400 000 bytes they are almost tied.

**Impossible targets.** Tested with a 769x512 image (`target_adjusted: true` in both cases, and a winner is given):

| requested | effective | JPEG (DCT): bytes / quality / PSNR / SSIM | JPEG2000 (DWT): bytes / quality / PSNR / SSIM |
|---|---|---|---|
| 1 | 138 804 | 137 835 / 32 / 33.42 / 0.916 | 138 804 / 1 / 28.65 / 0.814 |
| 10 000 000 | 731 589 | 678 057 / 98 / 49.57 / 0.996 | 731 589 / 100 / 50.00 / 0.996 |

The failing case of problem 6 was reproduced before the fix (`comparable: false`, `winner: null`) and checked again after it, also through the HTTP endpoint (`target_size=1` returns 200 with `winner: {"psnr": "jpeg", "ssim": "jpeg"}`). The image used was our own test image (the test photo resized to 769x512), not the image of the original report.

**Error cases checked.** A non-image file returns 400, an image above 1024x1024 returns 413, and `target_size` missing, 0 or not a number returns 422.

**Not verified yet** (to do by us and add here):

<!-- TODO: run `docker compose up --build`, test POST /battle in Swagger
     (http://localhost:8000/docs) and add here the result and the screenshot. -->




## Exercise 7 — API endpoint tests

### Prompt used

Inspect the FastAPI application in `app/main.py`
and generate pytest tests using FastAPI TestClient
for every public endpoint implemented there:

- GET /health
- POST /color/rgb-to-yuv
- POST /image/resize
- POST /image/chroma
- POST /jpeg/encode
- POST /battle

Use the real request fields, response formats,
validation rules and error handling from the
source code.

For endpoints that call the separate FFmpeg
service, mock the remote-call functions in
endpoint tests so the API tests are deterministic
and do not require a running FFmpeg container.

Use small in-memory image fixtures.

Do not invent routes such as /items or /.

Include positive and negative cases, and configure
the tests to run with pytest inside the existing
Docker Compose api service with pytest-cov
coverage of at least 70%.

### Corrections made after reviewing the generated tests

- Replaced placeholder / and /items tests:
  those routes are not implemented by this JPEG API.
- Fixed the TestClient fixture to pass the FastAPI
  object (app.main.app), not the imported module.
- Mocked resize_remote and chroma_remote in API
  tests to avoid requiring the FFmpeg service
  for these endpoint tests.
- Mocked the battle service in the /battle
  endpoint test to check its HTTP response.
- Added validation and error tests for RGB bounds,
  resize parameters, chroma mode, JPEG quality,
  invalid battle images, oversized battle images
  and non-positive target sizes.

### Verification status

The new test files were syntax-checked.

A complete test run has not yet been verified.
Run `docker compose run api pytest` and record
the actual test results and coverage percentage.
