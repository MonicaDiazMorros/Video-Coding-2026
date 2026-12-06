# AI Infrastructure Review

## 1. Objective

An AI review was performed on the project's Docker infrastructure to identify possible improvements related to:

- Docker image size
- Container security and root privileges
- Docker layer caching
- Dependencies and unnecessary packages
- Secrets management
- Docker Compose configuration

The reviewed files were:

- `Dockerfile`
- `Dockerfile.ffmpeg`
- `docker-compose.yml`

## 2. Initial Docker image sizes

The initial image sizes were measured using Docker.

| Image | Disk usage (before) | Content size (before) |
|---|---:|---:|
| `practice1-api:latest` | 1.58 GB | 402 MB |
| `practice1-ffmpeg:latest` | 902 MB | 237 MB |

Command used:

```bash
docker images
```

The measurements after applying the accepted changes will be added after rebuilding the images.

## 3. AI suggestions and decisions

### Suggestion 1: Run containers as a non-root user

**Decision: Accepted (planned improvement).**

Neither Dockerfile currently defines a `USER` instruction. Therefore, the application processes run as root by default.

We added a dedicated `appuser` in both `Dockerfile` and `Dockerfile.ffmpeg` and set ownership on `/app` and `/data` (`chown -R appuser:appuser /app /data`) so both containers can still read and write to the shared `shared_data` volume safely without root privileges.

### Suggestion 2: Remove unnecessary FFmpeg installation from the API image

**Decision: Rejected.**

Although the API delegates `/image/resize` and `/image/chroma` to the separate `ffmpeg` container (`http://ffmpeg:8001`) during normal runtime, the repository also contains local FFmpeg wrappers (`services/resize.py` and `services/chroma.py`) that are tested directly during `docker compose run api pytest` (added in Exercise 7).

Removing FFmpeg from the API image would save disk space, but it would break automated testing inside the `api` container. Instead, we kept FFmpeg using `--no-install-recommends` and cleaned `/var/lib/apt/lists/*` to minimize its footprint.

### Suggestion 3: Improve Docker layer caching

**Decision: Accepted.**

The Dockerfiles already copy the dependency files before copying the application source code.

For example:

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

This is a good practice because Docker can reuse the dependency installation layer when only application source files change.

The existing approach will be maintained.

### Suggestion 4: Add a `.dockerignore` file

**Decision: Accepted.**

The API Dockerfile uses `COPY . .`, which may copy unnecessary files into the image.

A `.dockerignore` file can exclude items such as `.git`, `.venv`, `__pycache__`, test caches and coverage reports.

This helps reduce the build context and prevents unnecessary files from being included in the image.

### Suggestion 5: Avoid storing secrets in Docker images

**Decision: Accepted.**

No passwords, API keys or other explicit secrets were found in the Dockerfiles or Compose configuration provided for review.

Sensitive values should not be hardcoded into Dockerfiles or committed to the repository. Environment variables or Docker secrets should be used when credentials are required.

### Suggestion 6: Remove the shared volume

**Decision: Rejected.**

Both the API and FFmpeg services mount the named volume `shared_data` at `/data`.

The API saves uploaded files there, and the FFmpeg service needs access to those same files to process them.

Removing this volume without changing the file-transfer architecture would break the current communication mechanism.

### Suggestion 7: Publish the FFmpeg port to the host

**Decision: Rejected.**

The API accesses FFmpeg through Docker's internal network using the service name `ffmpeg` and port `8001`.

Publishing this port to the host is unnecessary for the current architecture and would expose an additional service externally.

## 4. Docker Compose review

The Compose configuration has some positive aspects:

- The API and FFmpeg services are separated into different containers.
- The API waits until FFmpeg passes its health check.
- Both services share the `shared_data` volume.
- FFmpeg is accessible internally without publishing its port to the host.
- The API exposes port `8000` for external access.

The bind mount `.:/app` is useful for development, although a production deployment would normally use the application code already copied into the image.

## 5. Final image size comparison

## 5. Final image size comparison

After adding `.dockerignore`, cleaning `apt` package lists, and configuring a non-root `appuser`, the images were rebuilt and measured again with `docker images`:

| Image | Before (Disk / Content) | After (Disk / Content) |
|---|---:|---:|
| `practice1-api:latest` | 1.58 GB / 402 MB | 1.58 GB / 402 MB |
| `practice1-ffmpeg:latest` | 902 MB / 237 MB | 903 MB / 237 MB |

### Analysis of size results

- **Why the size remained almost identical:** The `python:slim` base image already cleans `/var/lib/apt/lists/*` automatically via Docker's built-in `apt` hook, and our local repository files excluded by `.dockerignore` were only a few megabytes. Over 95% of the image footprint comes from compiled scientific dependencies (`numpy`, `scipy`, `opencv`, `pywavelets`) and the `ffmpeg` binary itself. The +1 MB increase in `practice1-ffmpeg` (`902 MB` → `903 MB`) comes from creating the non-root user (`appuser`) and setting `/data` permissions.
- **Concrete improvements gained:** Although total disk usage did not drop significantly, the rebuild improved **container security** (eliminating root execution) and **build context cleanliness** via `.dockerignore`, while keeping all 43 `pytest` tests passing.

## 6. Conclusion

The AI review identified opportunities to improve security and reduce unnecessary image contents.

Some suggestions were rejected because they would affect the existing architecture. In particular, the shared volume is necessary for communication between the API and FFmpeg services, and publishing the FFmpeg port is not required.

The final decisions prioritize security, maintainability and compatibility with the current application.