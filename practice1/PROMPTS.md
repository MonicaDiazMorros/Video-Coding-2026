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

