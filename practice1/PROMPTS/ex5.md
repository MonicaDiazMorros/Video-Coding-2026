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
```bash
    docker compose up --build
```

To check the container status:
```bash
    docker compose ps
```

To verify the communication between both containers:
```bash
    docker compose logs -f ffmpeg
```

To check the FFmpeg installation:
```bash
    docker compose exec ffmpeg ffmpeg -version
```
We tested all four endpoints through Swagger UI (http://localhost:8000/docs) and confirmed that `/image/resize` and `/image/chroma` were successfully processed by the ffmpeg container using the shared `/data` volume, while `/color/rgb-to-yuv` and `/jpeg/encode` continued working normally. (Screenshots of docker compose ps, Docker Desktop, endpoint executions, container logs, and `docker compose down` are included in the PDF report).

### Manual review and corrections
We completed the final execution and verification of both containers. No critical errors occurred during multi-container startup or testing, and we confirmed that temporary folders inside `/data` are created per request and deleted automatically afterward without leaving leftover files.


### Architecture justification
We chose to combine a shared folder (`/data`) with simple HTTP requests because it is fast, easy to set up, and works much better for quick image tasks than a message queue, which would require extra containers and complicated background code. Instead of sending heavy image files over the network between containers, the API saves each uploaded image into its own separate temporary folder inside `/data` and only sends the file path and instructions to the FFmpeg container via HTTP. Once FFmpeg finishes processing the image and replies, the API sends the result back to the user and immediately deletes the temporary folder. Using a separate folder for each request prevents files from getting mixed up when several users send requests at the same time and keeps the disk clean, with the only downside being that both containers must run on the same computer to share the folder.

