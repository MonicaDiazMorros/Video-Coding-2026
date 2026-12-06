## Exercise 2 – FFmpeg in its own container

### Prompts
- "Implementa el que demana a l'exercici 2 i explica'm."
- "Es pot visualitzar les imatges al web?"
- "Què representa això, i es pot visualitzar com ho hem fet a Tasca 1?"

### AI assistance
The AI helped us create a separate `Dockerfile.ffmpeg` for FFmpeg using a lightweight Debian base image. It explained each instruction in the Dockerfile and provided the commands to build and run the Docker container.

It also explained the difference between the two Docker images, `practice1-api` and `practice1-ffmpeg`, and how to visualize them using Docker Desktop: FastAPI can be accessed through a web browser because it runs an HTTP server, whereas FFmpeg is a command-line tool that executes a specific task and stops once it is completed.

### Manual changes
No manual changes were required to the generated `Dockerfile.ffmpeg`; we saved it as a separate file (`Dockerfile.ffmpeg`) in the `practice1` directory so it could coexist with the Exercise 1 `Dockerfile` without conflicts.

### Verification
We used the following commands to build and test the FFmpeg container:

```bash
docker build -f Dockerfile.ffmpeg -t practice1-ffmpeg .
docker run --rm practice1-ffmpeg ffmpeg -version
docker images