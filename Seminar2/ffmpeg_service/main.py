"""Internal FFmpeg worker API."""

import threading
import subprocess
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.resize_video import resize_video
from services.chroma_video import chroma_video
from services.video import get_video_info

app = FastAPI(title="Seminar2 FFmpeg Worker")
DATA_DIR = Path("/data").resolve()
FFMPEG_SEMAPHORE = threading.Semaphore(2)


@app.get("/health")
def health():
    return {"status": "ok"}


class ResizeRequest(BaseModel):
    input_path: str
    output_path: str
    width: int = Field(ge=16, le=3840, multiple_of=2)
    height: int = Field(ge=16, le=2160, multiple_of=2)


class ChromaRequest(BaseModel):
    input_path: str
    output_path: str
    mode: Literal["4:4:4", "4:2:2", "4:2:0"]


class VideoInfoRequest(BaseModel):
    input_path: str


def validate_data_path(path: str, *, must_exist: bool) -> Path:
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(DATA_DIR):
        raise HTTPException(status_code=400, detail="Invalid file path")
    if must_exist and not resolved.is_file():
        raise HTTPException(status_code=404, detail="Input video not found")
    return resolved


@app.post("/video/resize")
def resize(request: ResizeRequest):
    source = validate_data_path(request.input_path, must_exist=True)
    target = validate_data_path(request.output_path, must_exist=False)
    with FFMPEG_SEMAPHORE:
        try:
            result = resize_video(source, target, request.width, request.height)
        except subprocess.CalledProcessError as error:
            raise HTTPException(status_code=500, detail="FFmpeg resolution conversion failed") from error
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg conversion timed out") from error
    return {"output_path": result}


@app.post("/video/chroma")
def chroma(request: ChromaRequest):
    source = validate_data_path(request.input_path, must_exist=True)
    target = validate_data_path(request.output_path, must_exist=False)
    with FFMPEG_SEMAPHORE:
        try:
            result = chroma_video(source, target, request.mode)
        except subprocess.CalledProcessError as error:
            raise HTTPException(status_code=500, detail="FFmpeg chroma conversion failed") from error
        except subprocess.TimeoutExpired as error:
            raise HTTPException(status_code=504, detail="FFmpeg chroma conversion timed out") from error
    return {"output_path": result}


@app.post("/video/info")
def video_info(request: VideoInfoRequest):
    source = validate_data_path(request.input_path, must_exist=True)
    try:
        return get_video_info(source)
    except FileNotFoundError as error:
        raise HTTPException(status_code=500, detail="FFprobe is unavailable") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(status_code=400, detail="Could not read video metadata") from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Could not read video metadata") from error
