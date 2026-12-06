# ffmpeg_service/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pathlib import Path
from typing import Literal
import subprocess
import threading

from services.resize import resize
from services.chroma import chroma_subsampling

app = FastAPI(title="FFmpeg Service")
DATA_DIR = Path("/data").resolve()

# Limit concurrent FFmpeg executions to prevent CPU/RAM exhaustion under burst load
FFMPEG_SEMAPHORE = threading.Semaphore(4)


class ResizeRequest(BaseModel):
    path: str
    factor: int = Field(ge=1, le=16)
    opt: Literal["1", "2", "3"] = "1"


class ChromaRequest(BaseModel):
    path: str
    mode: Literal["4:4:4", "4:2:2", "4:2:0"]


def validate_path(path: str) -> str:
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(DATA_DIR):
        raise HTTPException(status_code=400, detail="Invalid file path")
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return str(resolved)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/resize")
def resize_image(request: ResizeRequest):
    path = validate_path(request.path)
    with FFMPEG_SEMAPHORE:
        try:
            output_path = resize(path, request.factor, request.opt)
            return {"output_path": str(output_path)}
        except subprocess.CalledProcessError:
            raise HTTPException(status_code=500, detail="FFmpeg resize failed")


@app.post("/chroma")
def chroma_image(request: ChromaRequest):
    path = validate_path(request.path)
    with FFMPEG_SEMAPHORE:
        try:
            output_path = chroma_subsampling(path, request.mode)
            return {"output_path": str(output_path)}
        except subprocess.CalledProcessError:
            raise HTTPException(status_code=500, detail="FFmpeg chroma subsampling failed")