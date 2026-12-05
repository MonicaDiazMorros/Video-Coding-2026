from fastapi import UploadFile, File, Form
from fastapi.responses import Response
#from services.resize import resize per ex 4 si

from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import io

from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.color import ColorTranslator

from typing import Literal
#from services.chroma import chroma_subsampling -> per ex 4 si

from services.jpeg import DCT, calculate_psnr

# import ex 5
import os
import requests

from fastapi import HTTPException
from services.ffmpeg_client import resize_remote, chroma_remote

# exercise 6
from services.battle import battle as run_battle

DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))

DATA_DIR.mkdir(parents=True, exist_ok=True)


app = FastAPI(title="JPEG as a Service")


@app.get("/health")
def health():
    return {"status": "ok"}


class RGBInput(BaseModel):
    r: int = Field(ge=0, le=255)
    g: int = Field(ge=0, le=255)
    b: int = Field(ge=0, le=255)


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

def save_uploaded_image(content, path):

    with Image.open(io.BytesIO(content)) as image:
        image.convert("RGB").save(path, format="JPEG")

# Resize
# @app.post("/image/resize")
# async def image_resize(
#     file: UploadFile = File(...),
#     factor: int = Form(2, ge=1),
#     opt: str = Form("1")
# ):

#     with TemporaryDirectory() as temp_dir:

#         input_path = Path(temp_dir) / "input.jpg"

#         content = await file.read()

#         save_uploaded_image(content, input_path)

#         output_path = resize(
#             str(input_path), factor, opt
#         )

#         image_data = Path(output_path).read_bytes()

#         return Response(
#             content=image_data,
#             media_type="image/jpeg"
#         )

# resize ex 5
@app.post("/image/resize")
def image_resize(
    file: UploadFile = File(...),
    factor: int = Form(2, ge=1),
    opt: Literal["1", "2", "3"] = Form("1")
):

    with TemporaryDirectory(dir=DATA_DIR) as temp_dir:

        input_path = Path(temp_dir) / "input.jpg"

        content = file.file.read()

        save_uploaded_image(content, input_path)

        try:
            output_path = resize_remote(
                str(input_path),
                factor,
                opt
            )

        except requests.RequestException:
            raise HTTPException(
                status_code=502,
                detail="FFmpeg service unavailable or failed"
            )

        image_data = Path(output_path).read_bytes()

        return Response(
            content=image_data,
            media_type="image/jpeg"
        )




# Chroma -> 4
# @app.post("/image/chroma")
# async def image_chroma(
#     file: UploadFile = File(...),
#     mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0")
# ):

#     with TemporaryDirectory() as temp_dir:

#         input_path = Path(temp_dir) / "input.jpg"

#         content = await file.read()

#         save_uploaded_image(content, input_path)

#         output_path = chroma_subsampling(
#             str(input_path), mode
#         )

#         image_data = Path(output_path).read_bytes()

#         return Response(
#             content=image_data,
#             media_type="image/jpeg"
#         )

#Chroma 5
@app.post("/image/chroma")
def image_chroma(
    file: UploadFile = File(...),
    mode: Literal[
        "4:4:4", "4:2:2", "4:2:0"
    ] = Form("4:2:0")
):

    with TemporaryDirectory(dir=DATA_DIR) as temp_dir:

        input_path = Path(temp_dir) / "input.jpg"

        content = file.file.read()

        save_uploaded_image(content, input_path)

        try:
            output_path = chroma_remote(
                str(input_path),
                mode
            )

        except requests.RequestException:
            raise HTTPException(
                status_code=502,
                detail="FFmpeg service unavailable or failed"
            )

        image_data = Path(output_path).read_bytes()

        return Response(
            content=image_data,
            media_type="image/jpeg"
        )



# dct
@app.post("/jpeg/encode")
async def jpeg_encode(
    file: UploadFile = File(...),
    quality: int = Form(50, ge=1, le=100)
):

    with TemporaryDirectory() as temp_dir:

        input_path = Path(temp_dir) / "input.png"

        content = await file.read()

        with Image.open(io.BytesIO(content)) as image:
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

# Battle (ex 6): JPEG vs JPEG2000 at the same file size
# our DCT/DWT loop over every 8x8 block in Python, so keep images small
MAX_BATTLE_PIXELS = 1_048_576  # 1024 x 1024


@app.post("/battle")
def battle(
    file: UploadFile = File(...),
    target_size: int = Form(..., gt=0, description="Target file size in bytes")
):

    content = file.file.read()

    try:
        image = Image.open(io.BytesIO(content))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image"
        )

    # check the size from the header, before decoding the pixels
    if image.width * image.height > MAX_BATTLE_PIXELS:
        raise HTTPException(
            status_code=413,
            detail="Image too large (max 1024x1024 pixels)"
        )

    try:
        image.load()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image"
        )

    return run_battle(image, target_size)