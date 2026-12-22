"""HTTP client for the internal FFmpeg worker."""

import os

import requests


FFMPEG_URL = os.getenv("FFMPEG_URL", "http://ffmpeg:8001")


def resize_video_remote(input_path: str, output_path: str, width: int, height: int) -> str:
    response = requests.post(
        f"{FFMPEG_URL}/video/resize",
        json={"input_path": input_path, "output_path": output_path, "width": width, "height": height},
        timeout=3600,
    )
    response.raise_for_status()
    return response.json()["output_path"]


def chroma_video_remote(input_path: str, output_path: str, mode: str) -> str:
    response = requests.post(
        f"{FFMPEG_URL}/video/chroma",
        json={"input_path": input_path, "output_path": output_path, "mode": mode},
        timeout=3600,
    )
    response.raise_for_status()
    return response.json()["output_path"]


def video_info_remote(input_path: str) -> dict:
    response = requests.post(
        f"{FFMPEG_URL}/video/info",
        json={"input_path": input_path},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()

def bbb_container_remote(
    input_path: str, output_path: str
) -> str:
    response = requests.post(
        f"{FFMPEG_URL}/video/bbb-container",
        json={
            "input_path": input_path,
            "output_path": output_path,
        },
        timeout=660,
    )
    response.raise_for_status()
    return response.json()["output_path"]

def track_counter_remote(input_path: str) -> dict:
    response = requests.post(
        f"{FFMPEG_URL}/video/track-counter",
        json={"input_path": input_path},
        timeout=130,
    )

    response.raise_for_status()
    return response.json()

def motion_vectors_remote(
    input_path: str,
    output_path: str,
) -> str:
    response = requests.post(
        f"{FFMPEG_URL}/video/motion-vectors",
        json={
            "input_path": input_path,
            "output_path": output_path,
        },
        timeout=130,
    )

    response.raise_for_status()
    return response.json()["output_path"]

def yuv_histogram_remote(
    input_path: str,
    output_path: str,
) -> str:
    response = requests.post(
        f"{FFMPEG_URL}/video/yuv-histogram",
        json={
            "input_path": input_path,
            "output_path": output_path,
        },
        timeout=130,
    )

    response.raise_for_status()
    return response.json()["output_path"]

def gop_explorer_remote(input_path: str) -> dict:
    response = requests.post(
        f"{FFMPEG_URL}/video/gop-explorer",
        json={"input_path": input_path},
        timeout=130,
    )

    response.raise_for_status()
    return response.json()