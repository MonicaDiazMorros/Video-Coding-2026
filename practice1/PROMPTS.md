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
- [Actual result of GET /health]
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




