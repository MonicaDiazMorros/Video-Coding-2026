import subprocess
from pathlib import Path


def chroma_subsampling(path, mode):

    formats = {
        "4:4:4": "yuvj444p",
        "4:2:2": "yuvj422p",
        "4:2:0": "yuvj420p"
    }

    if mode not in formats:
        raise ValueError("Invalid chroma subsampling mode")

    path = Path(path)

    output_path = path.with_name(
        f"{path.stem}_{mode.replace(':', '')}.jpg"
    )

    subprocess.run([
        "ffmpeg",
        "-y",
        "-i", str(path),
        "-pix_fmt", formats[mode],
        "-q:v", "2",
        str(output_path)
    ], check=True)

    return str(output_path)
