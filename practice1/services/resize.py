import subprocess
from PIL import Image


def resize(path, factor, opt="1"):

    if factor <= 0:
        raise ValueError("Factor must be positive")

    with Image.open(path) as image:
        width, height = image.size

    new_width = max(1, int(width / factor))
    new_height = max(1, int(height / factor))

    if opt == "1":
        name = "default"
        command = []

    elif opt == "2":
        name = "neighbor"
        command = ["-sws_flags", "neighbor"]

    elif opt == "3":
        name = "gauss"
        command = ["-sws_flags", "gauss"]

    else:
        raise ValueError("Invalid scaling algorithm")

    output_path = path.replace(
        ".jpg", f"_factor{factor}_{name}.jpg"
    )

    subprocess.run([
        "ffmpeg",
        "-y",
        "-i", path,
        *command,
        "-vf", f"scale={new_width}:{new_height}",
        output_path
    ], check=True)

    return output_path
