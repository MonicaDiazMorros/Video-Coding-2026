"""Public API and local preview for Big Buck Bunny resolution conversion."""

import os
from tempfile import TemporaryDirectory
import uuid
from pathlib import Path
from typing import Literal

import requests
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from services.ffmpeg_client import chroma_video_remote, resize_video_remote, video_info_remote
from services.ffmpeg_client import bbb_container_remote
from services.ffmpeg_client import track_counter_remote
from services.ffmpeg_client import motion_vectors_remote
from services.ffmpeg_client import yuv_histogram_remote
from services.ffmpeg_client import gop_explorer_remote

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR = Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR))).resolve()

SOURCE_VIDEO = DATA_DIR / os.getenv(
    "SOURCE_VIDEO", "bbb_sunflower_1080p_30fps_normal.mp4"
)
app = FastAPI(title="Big Buck Bunny Resolution Converter")
CHROMA_MODES = ("4:4:4", "4:2:2", "4:2:0")
MAX_VIDEO_INFO_UPLOAD_BYTES = 512 * 1024 * 1024


class ResolutionRequest(BaseModel):
    width: int = Field(ge=16, le=3840, multiple_of=2)
    height: int = Field(ge=16, le=2160, multiple_of=2)


class ChromaRequest(BaseModel):
    mode: Literal["4:4:4", "4:2:2", "4:2:0"]


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""<!doctype html><html><head><meta charset="utf-8"><title>Big Buck Bunny resolution</title>
<style>body{font:16px system-ui;max-width:900px;margin:3rem auto;padding:0 1rem}video{width:100%;margin-top:1rem}label{margin-right:1rem}button{padding:.5rem 1rem}</style></head>
<body><h1>Big Buck Bunny video tools</h1><p>Choose an output resolution and preview the converted video.</p>
<form id="form"><label>Width <input id="width" type="number" min="16" max="3840" step="2" value="640" required></label>
<label>Height <input id="height" type="number" min="16" max="2160" step="2" value="360" required></label>
<button id="submit">Convert</button></form><p id="status"></p><video id="preview" controls></video>
<hr><h2>Chroma subsampling</h2><p>Convert Big Buck Bunny with one of the three chroma formats and compare the resulting file sizes.</p>
<label>Format <select id="chroma-mode"><option>4:4:4</option><option>4:2:2</option><option selected>4:2:0</option></select></label>
<button id="chroma-convert">Convert selected format</button> <button id="chroma-compare">Compare all three</button>
<p id="chroma-status"></p><table id="chroma-results" hidden border="1" cellpadding="6"><thead><tr><th>Chroma format</th><th>File size</th><th>Video</th></tr></thead><tbody></tbody></table>
<script>const form=document.querySelector('#form'),status=document.querySelector('#status'),button=document.querySelector('#submit');
form.addEventListener('submit',async e=>{e.preventDefault();button.disabled=true;status.textContent='Converting video… this may take several minutes.';
try{const r=await fetch('/video/resolution',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({width:Number(document.querySelector('#width').value),height:Number(document.querySelector('#height').value)})});
const data=await r.json();if(!r.ok)throw Error(data.detail||'Conversion failed');const video=document.querySelector('#preview');video.src=data.video_url;video.load();status.textContent=`Converted to ${data.width} × ${data.height}.`;
}catch(err){status.textContent=err.message}finally{button.disabled=false}});
const chromaStatus=document.querySelector('#chroma-status'),chromaResults=document.querySelector('#chroma-results');
async function showChromaResults(url,body){chromaStatus.textContent='Encoding video(s)… this may take several minutes.';chromaResults.hidden=true;
try{const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});const data=await r.json();if(!r.ok)throw Error(data.detail||'Chroma conversion failed');
const rows=data.results||[data];const tbody=chromaResults.querySelector('tbody');tbody.replaceChildren();for(const item of rows){const row=document.createElement('tr');row.innerHTML=`<td>${item.mode}</td><td>${item.size_bytes.toLocaleString()} bytes (${(item.size_bytes/1048576).toFixed(2)} MiB)</td><td><a href="${item.video_url}">Open video</a></td>`;tbody.append(row)}chromaResults.hidden=false;chromaStatus.textContent='Conversion complete. All files use the same H.264 CRF and preset.';
}catch(err){chromaStatus.textContent=err.message}}
document.querySelector('#chroma-convert').addEventListener('click',()=>showChromaResults('/video/chroma',{mode:document.querySelector('#chroma-mode').value}));
document.querySelector('#chroma-compare').addEventListener('click',()=>showChromaResults('/video/chroma/compare'));
</script></body></html>""")


@app.post("/video/resolution")
def change_video_resolution(request: ResolutionRequest):
    if not SOURCE_VIDEO.is_file():
        raise HTTPException(status_code=404, detail="Big Buck Bunny source video not found in data directory")
    output_name = f"bbb_{request.width}x{request.height}_{uuid.uuid4().hex}.mp4"
    output_path = DATA_DIR / output_name
    try:
        resize_video_remote(str(SOURCE_VIDEO), str(output_path), request.width, request.height)
    except requests.Timeout as error:
        raise HTTPException(status_code=504, detail="FFmpeg service timed out") from error
    except requests.RequestException as error:
        raise HTTPException(status_code=502, detail="FFmpeg service unavailable or failed") from error
    return {"width": request.width, "height": request.height, "video_url": f"/video/output/{output_name}"}


@app.get("/video/output/{filename}")
def get_converted_video(filename: str):
    if not filename.startswith("bbb_") or not filename.endswith(".mp4") or Path(filename).name != filename:
        raise HTTPException(status_code=404, detail="Video not found")
    output_path = DATA_DIR / filename
    if not output_path.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(output_path, media_type="video/mp4")


@app.post("/video/info")
def read_video_info(file: UploadFile = File(...)):
    """Return FFprobe metadata for an uploaded video."""
    if not DATA_DIR.is_dir():
        raise HTTPException(status_code=500, detail="Data directory is unavailable")
    try:
        with TemporaryDirectory(prefix="video_info_", dir=DATA_DIR) as temp_dir:
            input_path = Path(temp_dir) / "input_video"
            total_bytes = 0
            with input_path.open("wb") as destination:
                while True:
                    chunk = file.file.read(1024 * 1024)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > MAX_VIDEO_INFO_UPLOAD_BYTES:
                        raise HTTPException(status_code=413, detail="Video file is too large (maximum 512 MB)")
                    destination.write(chunk)
            if total_bytes == 0:
                raise HTTPException(status_code=400, detail="Uploaded video is empty")
            try:
                return video_info_remote(str(input_path))
            except requests.Timeout as error:
                raise HTTPException(status_code=504, detail="FFprobe service timed out") from error
            except requests.HTTPError as error:
                status_code = error.response.status_code if error.response is not None else 502
                if status_code not in (400, 404):
                    status_code = 502
                raise HTTPException(status_code=status_code, detail="Could not read video metadata") from error
            except requests.RequestException as error:
                raise HTTPException(status_code=502, detail="FFprobe service unavailable or failed") from error
    finally:
        file.file.close()


def convert_chroma(mode: str) -> dict:
    if not SOURCE_VIDEO.is_file():
        raise HTTPException(status_code=404, detail="Big Buck Bunny source video not found in data directory")
    safe_mode = mode.replace(":", "_")
    output_name = f"bbb_chroma_{safe_mode}_{uuid.uuid4().hex}.mp4"
    output_path = DATA_DIR / output_name
    try:
        chroma_video_remote(str(SOURCE_VIDEO), str(output_path), mode)
    except requests.Timeout as error:
        raise HTTPException(status_code=504, detail="FFmpeg service timed out") from error
    except requests.RequestException as error:
        raise HTTPException(status_code=502, detail="FFmpeg service unavailable or failed") from error
    return {
        "mode": mode,
        "size_bytes": output_path.stat().st_size,
        "video_url": f"/video/output/{output_name}",
    }


@app.post("/video/chroma")
def change_video_chroma(request: ChromaRequest):
    return convert_chroma(request.mode)


@app.post("/video/chroma/compare")
def compare_chroma_sizes():
    results = [convert_chroma(mode) for mode in CHROMA_MODES]
    return {"settings": {"codec": "H.264", "preset": "veryfast", "crf": 23, "audio": "copied"}, "results": results}

@app.post("/video/bbb-container")
def build_bbb_container():
    """Create a 20-second MP4 with three audio tracks."""

    if not SOURCE_VIDEO.is_file():
        raise HTTPException(
            status_code=404,
            detail="Big Buck Bunny source video not found",
        )

    output_name = f"bbb_20s_{uuid.uuid4().hex}.mp4"
    output_path = DATA_DIR / output_name

    try:
        bbb_container_remote(
            str(SOURCE_VIDEO), str(output_path)
        )
    except requests.Timeout as error:
        raise HTTPException(
            status_code=504,
            detail="FFmpeg service timed out",
        ) from error
    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg service unavailable or failed",
        ) from error

    return {
        "filename": output_name,
        "size_bytes": output_path.stat().st_size,
        "video_url": f"/video/output/{output_name}",
    }

@app.post("/video/track-counter")
def video_track_counter(filename: str):
    """Count and identify the tracks of an MP4 file."""

    source = (DATA_DIR / filename).resolve()

    if (
        Path(filename).name != filename
        or not source.is_relative_to(DATA_DIR)
        or source.suffix.lower() != ".mp4"
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid MP4 filename"
        )

    if not source.is_file():
        raise HTTPException(
            status_code=404,
            detail="Video not found"
        )

    try:
        return track_counter_remote(str(source))

    except requests.Timeout as error:
        raise HTTPException(
            status_code=504,
            detail="FFmpeg service timed out"
        ) from error

    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 400:
            raise HTTPException(
                status_code=400,
                detail="Could not read video tracks"
            ) from error

        raise HTTPException(
            status_code=502,
            detail="FFmpeg service failed"
        ) from error

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg service unavailable"
        ) from error

@app.post("/video/motion-vectors")
def video_motion_vectors(filename: str):
    """Visualize macroblocks and motion vectors."""

    source = (DATA_DIR / filename).resolve()

    if (
        Path(filename).name != filename
        or not source.is_relative_to(DATA_DIR)
        or source.suffix.lower() != ".mp4"
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid MP4 filename"
        )

    if not source.is_file():
        raise HTTPException(
            status_code=404,
            detail="Video not found"
        )

    output_name = f"bbb_motion_vectors_{uuid.uuid4().hex}.mp4"
    output_path = DATA_DIR / output_name

    try:
        motion_vectors_remote(
            str(source), str(output_path)
        )

    except requests.Timeout as error:
        raise HTTPException(
            status_code=504,
            detail="FFmpeg service timed out"
        ) from error

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg service unavailable or failed"
        ) from error

    return {
        "filename": output_name,
        "size_bytes": output_path.stat().st_size,
        "video_url": f"/video/output/{output_name}",
    }

@app.post("/video/yuv-histogram")
def video_yuv_histogram(filename: str):
    """Generate a video displaying YUV histograms."""

    source = (DATA_DIR / filename).resolve()

    if (
        Path(filename).name != filename
        or not source.is_relative_to(DATA_DIR)
        or source.suffix.lower() != ".mp4"
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid MP4 filename"
        )

    if not source.is_file():
        raise HTTPException(
            status_code=404,
            detail="Video not found"
        )

    output_name = f"bbb_histogram_{uuid.uuid4().hex}.mp4"
    output_path = DATA_DIR / output_name

    try:
        yuv_histogram_remote(
            str(source), str(output_path)
        )

    except requests.Timeout as error:
        raise HTTPException(
            status_code=504,
            detail="FFmpeg service timed out"
        ) from error

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg service unavailable or failed"
        ) from error

    return {
        "filename": output_name,
        "size_bytes": output_path.stat().st_size,
        "video_url": f"/video/output/{output_name}",
    }

@app.post("/video/gop-explorer")
def video_gop_explorer(filename: str):
    """Analyze the GOP structure of an MP4 video."""

    source = (DATA_DIR / filename).resolve()

    if (
        Path(filename).name != filename
        or not source.is_relative_to(DATA_DIR)
        or source.suffix.lower() != ".mp4"
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid MP4 filename"
        )

    if not source.is_file():
        raise HTTPException(
            status_code=404,
            detail="Video not found"
        )

    try:
        return gop_explorer_remote(str(source))

    except requests.Timeout as error:
        raise HTTPException(
            status_code=504,
            detail="FFmpeg service timed out"
        ) from error

    except requests.HTTPError as error:
        if error.response is not None:
            if error.response.status_code == 400:
                raise HTTPException(
                    status_code=400,
                    detail="GOP analysis failed"
                ) from error

            if error.response.status_code == 504:
                raise HTTPException(
                    status_code=504,
                    detail="FFprobe timed out"
                ) from error

        raise HTTPException(
            status_code=502,
            detail="FFmpeg service failed"
        ) from error

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail="FFmpeg service unavailable"
        ) from error