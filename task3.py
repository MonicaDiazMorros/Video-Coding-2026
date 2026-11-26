#Task 3

import cv2 as cv2
import subprocess
import numpy as np

# Cambia estos valores por la resolución de tu imagen
WIDTH = 1920
HEIGHT = 1080

KERNEL = 51

# Leer el archivo YUV 4:4:4
with open("imge1444p.yuv", "rb") as f:
    data = np.frombuffer(f.read(), dtype=np.uint8)

# Separar los planos Y, U y V
size = WIDTH * HEIGHT

Y = data[:size].reshape((HEIGHT, WIDTH))
U = data[size:2*size].reshape((HEIGHT, WIDTH))
V = data[2*size:3*size].reshape((HEIGHT, WIDTH))

# Experimento 1: difuminar únicamente U y V
U_blur = cv2.GaussianBlur(U, (KERNEL, KERNEL), 0)
V_blur = cv2.GaussianBlur(V, (KERNEL, KERNEL), 0)

chroma_blur = np.concatenate([
    Y.flatten(),
    U_blur.flatten(),
    V_blur.flatten()
])

with open("blur_chroma.yuv", "wb") as f:
    f.write(chroma_blur.tobytes())

# Experimento 2: difuminar únicamente Y
Y_blur = cv2.GaussianBlur(Y, (KERNEL, KERNEL), 0)

luma_blur = np.concatenate([
    Y_blur.flatten(),
    U.flatten(),
    V.flatten()
])

with open("blur_luma.yuv", "wb") as f:
    f.write(luma_blur.tobytes())

# Convertir los resultados a PNG para visualizarlos
for input_file, output_file in [
    ("blur_chroma.yuv", "blur_chroma.png"),
    ("blur_luma.yuv", "blur_luma.png")
]:
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-pixel_format", "yuv444p",
        "-video_size", f"{WIDTH}x{HEIGHT}",
        "-i", input_file,
        "-frames:v", "1",
        output_file
    ], check=True)

print("Experimentos completados.")

