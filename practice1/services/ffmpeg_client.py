import os
import requests


FFMPEG_URL = os.getenv(
    "FFMPEG_URL",
    "http://ffmpeg:8001"
)


def resize_remote(path, factor, opt="1"):

    response = requests.post(
        f"{FFMPEG_URL}/resize",
        json={
            "path": str(path),
            "factor": factor,
            "opt": opt
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["output_path"]


def chroma_remote(path, mode):

    response = requests.post(
        f"{FFMPEG_URL}/chroma",
        json={
            "path": str(path),
            "mode": mode
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["output_path"]

