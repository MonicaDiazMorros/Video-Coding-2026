from fastapi import UploadFile, File, Form, FastAPI, HTTPException
from fastapi.responses import Response
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from typing import Literal
import io
import os
import requests

from services.color import ColorTranslator
from services.jpeg import DCT, calculate_psnr
from services.ffmpeg_client import resize_remote, chroma_remote
from services.battle import battle as run_battle

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Security limits
MAX_UPLOAD_BYTES = 10 * 1024 * 1024       # 10 MB max upload size
MAX_IMAGE_PIXELS = 2048 * 2048            # Max pixel count for resize/chroma/jpeg
MAX_BATTLE_PIXELS = 1_048_576             # 1024 x 1024 for Python DCT/DWT loops
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS # Pillow decompression bomb guard

app = FastAPI(title="JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}


class RGBInput(BaseModel):
    r: int = Field(ge=0, le=255)
    g: int = Field(ge=0, le=255)
    b: int = Field(ge=0, le=255)


def read_upload_limited(upload_file: UploadFile, max_bytes: int = MAX_UPLOAD_BYTES) -> bytes:
    """Read uploaded file in chunks and reject if it exceeds max_bytes."""
    chunks = []
    total = 0
    while True:
        chunk = upload_file.file.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File too large (max {max_bytes // (1024 * 1024)} MB)"
            )
        chunks.append(chunk)
    if total == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    return b"".join(chunks)


def open_validated_image(content: bytes, max_pixels: int = MAX_IMAGE_PIXELS) -> Image.Image:
    """Safely open, check dimensions, and decode an image."""
    try:
        image = Image.open(io.BytesIO(content))
    except (UnidentifiedImageError, Image.DecompressionBombError, Exception):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image"
        )

    if image.width * image.height > max_pixels:
        raise HTTPException(
            status_code=413,
            detail=f"Image dimensions exceed maximum allowed pixels ({max_pixels})"
        )

    try:
        image.load()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded image is corrupted"
        )

    return image


def save_uploaded_image(content: bytes, path: Path) -> None:
    with open_validated_image(content) as image:
        image.convert("RGB").save(path, format="JPEG")


# Color
@app.post("/color/rgb-to-yuv")
def rgb_to_yuv(color: RGBInput):
    rgb = [color.r, color.g, color.b]
    translator = ColorTranslator(rgb)
    yuv = translator.rgb_to_yuv()
    return {
        "y": float(yuv[0]),
        "u": float(yuv[1]),
        "v": float(yuv[2])
    }


# Resize (ex 5)
@app.post("/image/resize")
def image_resize(
    file: UploadFile = File(...),
    factor: int = Form(2, ge=1, le=16),
    opt: Literal["1", "2", "3"] = Form("1")
):
    content = read_upload_limited(file)

    with TemporaryDirectory(dir=DATA_DIR) as temp_dir:
        input_path = Path(temp_dir) / "input.jpg"
        save_uploaded_image(content, input_path)

        try:
            output_path = resize_remote(str(input_path), factor, opt)
        except requests.Timeout:
            raise HTTPException(status_code=504, detail="FFmpeg service timed out")
        except requests.RequestException:
            raise HTTPException(status_code=502, detail="FFmpeg service unavailable or failed")

        image_data = Path(output_path).read_bytes()
        return Response(content=image_data, media_type="image/jpeg")


# Chroma (ex 5)
@app.post("/image/chroma")
def image_chroma(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0")
):
    content = read_upload_limited(file)

    with TemporaryDirectory(dir=DATA_DIR) as temp_dir:
        input_path = Path(temp_dir) / "input.jpg"
        save_uploaded_image(content, input_path)

        try:
            output_path = chroma_remote(str(input_path), mode)
        except requests.Timeout:
            raise HTTPException(status_code=504, detail="FFmpeg service timed out")
        except requests.RequestException:
            raise HTTPException(status_code=502, detail="FFmpeg service unavailable or failed")

        image_data = Path(output_path).read_bytes()
        return Response(content=image_data, media_type="image/jpeg")


# DCT
@app.post("/jpeg/encode")
def jpeg_encode(
    file: UploadFile = File(...),
    quality: int = Form(50, ge=1, le=100)
):
    content = read_upload_limited(file)

    with TemporaryDirectory() as temp_dir:
        input_path = Path(temp_dir) / "input.png"
        with open_validated_image(content) as image:
            original = image.convert("L")
            original.save(input_path)

        codec = DCT(quality)
        reconstructed = codec.compression(str(input_path))
        psnr = calculate_psnr(original, reconstructed)

        return {
            "quality": quality,
            "size": int(codec.rle_pairs),
            "size_unit": "RLE pairs",
            "psnr": psnr
        }


# Battle (ex 6)
@app.post("/battle")
def battle(
    file: UploadFile = File(...),
    target_size: int = Form(..., gt=0, description="Target file size in bytes")
):
    content = read_upload_limited(file)
    image = open_validated_image(content, max_pixels=MAX_BATTLE_PIXELS)
    return run_battle(image, target_size)