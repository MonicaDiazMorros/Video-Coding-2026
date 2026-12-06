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

```bash
python -m uvicorn app.main:app --reload
```

We used the Swagger UI available at:

    http://localhost:8000/docs

We tested the endpoints through the "Try it out" functionality.

The final verification consists of checking that all four endpoints return HTTP 200 responses with the expected results and taking a screenshot of each endpoint.

We also need to ensure that the Seminar1 tests continue passing after the modifications:

    python -m pytest tests/ -v

### Limitations and next steps

The resizing and chroma subsampling endpoints currently use FFmpeg installed on the host machine.

In Exercise 5, we will connect the API container to the independent FFmpeg container using Docker Compose.