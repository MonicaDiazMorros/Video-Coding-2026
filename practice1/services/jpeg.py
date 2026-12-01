from scipy.fft import dctn, idctn
import numpy as np
from PIL import Image
from pathlib import Path
import cv2
from .zigzag import zig_zag_inverse, zig_zag_matrix
from .rle import run_length_encode, run_length_decode


# https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.dctn.html 
class DCT():
    def __init__(self, quality):
        self.rle_pairs = 0
        if(quality <1 or quality > 100):
            raise ValueError("Quality must be in the range [1, 100]")

        self.quality = quality

        self.Q = np.array([
            [16, 11, 10, 16, 24, 40, 51, 61],
            [12, 12, 14, 19, 26, 58, 60, 55],
            [14, 13, 16, 24, 40, 57, 69, 56],
            [14, 17, 22, 29, 51, 87, 80, 62],
            [18, 22, 37, 56, 68, 109, 103, 77],
            [24, 35, 55, 64, 81, 104, 113, 92],
            [49, 64, 78, 87, 103, 121, 120, 101],
            [72, 92, 95, 98, 112, 100, 103, 99]
        ])
        # https://www.uglypear.com/en/blog/jpeg-quality-factor.html 
        if quality < 50:
            s = 5000/quality
        elif quality >= 50:
            s = 200-2*quality
        self.Q = np.floor((self.Q*s+50)/100)
        self.Q = np.clip(self.Q, 1, 255)

    def dct(self, block):
        # block: 8x8 matrix
        # type=2: DCT-II
        result = dctn(block, type=2, norm="ortho")
        return result

    def inverse_dct(self, block):
        result = idctn(block, type=2, norm="ortho")
        return result

    # https://ca.wikipedia.org/wiki/JPEG
    def quantize(self, block):
        result = np.round(block/self.Q)
        return result
    
    def dequantize(self, block):
        result = block*self.Q
        return result

    def run_length_encode(self, data):
        return run_length_encode(data)
    
    def run_length_decode(self, encoded):
        return run_length_decode(encoded)
        
    
    def compression(self, path):
        image = Image.open(path).convert("L") #open the image in grayscale
        pixels = np.array(image, dtype=float)
        height, width = pixels.shape

        # Padding
        pad_h = (-height)%8
        pad_w = (-width)%8

        pixels = np.pad(
            pixels,
            ((0, pad_h), (0, pad_w)),
            mode = "edge"
        )
        new = np.zeros_like(pixels)
        rle_symbols = 0

        # apply conversion to each 8x8 block of the image
        for y in range(0, pixels.shape[0], 8):
            for x in range(0, pixels.shape[1], 8):
                block = pixels[y:y+8, x:x+8]
                block = block-128

                # apply dct to the block
                dct_block = self.dct(block)

                #apply quantization
                quantized_block = self.quantize(dct_block)

                #apply zig zag
                zigzag =zig_zag_matrix(quantized_block)

                # apply RLE
                encoded_block = self.run_length_encode(zigzag)
                rle_symbols += len(encoded_block)

                # apply inverse RLE
                decoded_block = self.run_length_decode(encoded_block)

                # apply the inverse zig zag
                inverse_zigzag = np.array(zig_zag_inverse(decoded_block))

                # dequantize
                dequantized_block = self.dequantize(inverse_zigzag)

                # apply inverse dct
                idct_block = self.inverse_dct(dequantized_block)

                new[y:y+8, x:x+8] = idct_block + 128
        # remove padding
        new = new[:height, :width]

        # limit pixel values to [0, 255]
        new = np.clip(new, 0, 255)
        new = new.astype(np.uint8)

        self.rle_pairs = rle_symbols

        print("Compressed size (RLE pairs):", rle_symbols)
        return Image.fromarray(new)


def calculate_psnr(original, reconstructed):

    original = np.asarray(original, dtype=np.float64)
    reconstructed = np.asarray(
        reconstructed, dtype=np.float64
    )

    mse = np.mean((original - reconstructed) ** 2)

    if mse == 0:
        return None

    return float(10 * np.log10((255 ** 2) / mse))



