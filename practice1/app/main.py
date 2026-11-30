from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI(title="JPEG as a Service")

@app.get("/health")
def health():
    return{"status": "ok"}

@app.get("/images")
def get_image():
    return FileResponse("/data/Task5/image2.jpg", media_type = "image/jpeg")