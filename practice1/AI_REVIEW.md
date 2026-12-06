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

Running containers as a non-root user improves security by limiting the privileges available to the application.

This change must also configure the permissions of `/data`, because both services use a shared Docker volume.

### Suggestion 2: Remove unnecessary FFmpeg installation from the API image

**Decision: Accepted, provided local FFmpeg execution is not required.**

The API communicates with the separate FFmpeg service through `http://ffmpeg:8001`.

Therefore, installing FFmpeg in the API image appears unnecessary for normal API operation and could reduce its size if removed.

However, the project also contains local implementations in `services/resize.py` and `services/chroma.py` that use FFmpeg directly. Tests that execute these implementations inside the API container may still require the FFmpeg binary.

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

After applying the accepted improvements, the images will be rebuilt and measured again.

| Image | Before (disk usage) | After (disk usage) |
|---|---:|---:|
| API | 1.58 GB | [Measure after changes] |
| FFmpeg | 902 MB | [Measure after changes] |

The content sizes will also be recorded to make the comparison consistent.

## 6. Conclusion

The AI review identified opportunities to improve security and reduce unnecessary image contents.

Some suggestions were rejected because they would affect the existing architecture. In particular, the shared volume is necessary for communication between the API and FFmpeg services, and publishing the FFmpeg port is not required.

The final decisions prioritize security, maintainability and compatibility with the current application.