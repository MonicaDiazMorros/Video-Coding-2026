## Exercise 1 - FastAPI + Docker

### Prompts
- Aquest es la practica1, com ho fem? (passem el document en PDF de la pràctica)
- Ja tinc el docker instalat, que faig ara?
- [Prompt amb l'error del contenidor]
- El Python és aquest o la versió que tinc jo?


### AI assistance
The AI helped us structure the `practice1` project and create the FastAPI application (`main.py`), the `Dockerfile`, and the `requirements.txt` file:
- In the first prompt, it summarized the assignment requirements and outlined the step-by-step workflow for each section.
- In the second prompt, it guided us through verifying our Docker installation, setting up the `practice1` directory, and writing the initial configuration files.
- After resolving environment issues, it instructed us to restart VS Code to refresh the terminal path, build the Docker image, and run the container mapping the appropriate port.

### Problems and fixes
- **Docker CLI not recognized:** Docker was initially not recognized in the PowerShell terminal. We fixed this by restarting VS Code so the terminal reloaded the updated system `PATH` environment variables.
- **Module import error:** The container failed to start due to a typo importing `fastai` instead of `fastapi`. We corrected the import in the Python file, rebuilt the Docker image, and successfully ran the container.

### Verification
- **Result of `GET /health`:** Visiting `http://localhost:<PORT>/health` returned HTTP `200 OK` with the JSON response `{"status": "ok"}`. *(Optional: insert your `localhost/health` screenshot here)*
- **Result of `/docs`:** Accessing `http://localhost:<PORT>/docs` loaded the interactive Swagger UI served directly from the running Docker container, confirming the `GET /health` endpoint works properly.

**[INSERT YOUR `localhost/docs` (`health_get`) SCREENSHOT HERE]**

![**`GET /health`**](image.png)

![**`/docs`**](image-1.png)