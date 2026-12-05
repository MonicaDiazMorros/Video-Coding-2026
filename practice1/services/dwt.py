import pywt
import numpy as np
from PIL import Image
from pathlib import Path
import cv2
import matplotlib.pyplot as plt
from SSIM_PIL import compare_ssim #https://pypi.org/project/SSIM-PIL/
from .zigzag import zig_zag_inverse, zig_zag_matrix
from .rle import run_length_encode, run_length_decode

# https://pywavelets.readthedocs.io/en/latest/
class DWT():
    def __init__(self, quality):
            self.rle_pairs = 0
            if(quality <1 or quality > 100):
                raise ValueError("Quality must be in the range [1, 100]")
    
            self.quality = quality
    
    def dwt(self, block):
        # block: 8x8 matrix
        result = pywt.dwt2(block,  "haar")
        return result

    def inverse_dwt(self, block):
        result = pywt.idwt2(block, "haar")
        return result

    def get_step(self):
        base = 1+(100-self.quality)*0.5
        return base, base*2, base*2, base*4

    # https://ca.wikipedia.org/wiki/JPEG
    def quantize(self, block, step):
        result = np.round(block/step)
        return result
    
    def dequantize(self, block, step):
        result = block*step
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
        steps = self.get_step()
        rle_symbols = 0

        # apply conversion to each 8x8 block of the image
        for y in range(0, pixels.shape[0], 8):
            for x in range(0, pixels.shape[1], 8):
                block = pixels[y:y+8, x:x+8]
                block = block-128

                # apply dct to the block
                dwt_block = self.dwt(block)

                LL, (LH, HL, HH) = dwt_block

                # Processar cada subbanda
                bands = [LL, LH, HL, HH]
                reconstructed_bands = []

                for i, step in zip(bands, steps):

                    #apply quantization
                    quantized_block = self.quantize(i, step)

                    #apply zig zag
                    zigzag =zig_zag_matrix(quantized_block)

                    # apply RLE
                    encoded_block = self.run_length_encode(zigzag)
                    rle_symbols += len(encoded_block)

                    # apply inverse RLE
                    decoded_block = self.run_length_decode(encoded_block)

                    # apply the inverse zig zag
                    inverse_zigzag = np.array(zig_zag_inverse(decoded_block, 4, 4))

                    # dequantize
                    dequantized_block = self.dequantize(inverse_zigzag, step)

                    reconstructed_bands.append(dequantized_block)

                     # Reconstruir les quatre subbandes
                LL_rec, LH_rec, HL_rec, HH_rec = reconstructed_bands

                reconstructed_coeffs = (
                    LL_rec,
                    (LH_rec, HL_rec, HH_rec)
                )


                # apply inverse dct
                idwt_block = self.inverse_dwt(reconstructed_coeffs)

                new[y:y+8, x:x+8] = idwt_block + 128
        # remove padding
        new = new[:height, :width]

        # limit pixel values to [0, 255]
        new = np.clip(new, 0, 255)
        new = new.astype(np.uint8)
        self.rle_pairs = rle_symbols

        return Image.fromarray(new)

    def show_subbands(self, path):
        titles = ['Approximation', ' Horizontal detail',
            'Vertical detail', 'Diagonal detail']
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        coeffs = pywt.dwt2(img, 'haar')
        LL, (LH, HL, HH) = coeffs
        fig = plt.figure(figsize=(12, 3))
        for i, a in enumerate([LL, LH, HL, HH]):
            ax = fig.add_subplot(1, 4, i + 1)
            ax.imshow(a, interpolation="nearest", cmap=plt.cm.gray)
            ax.set_title(titles[i], fontsize=10)
            ax.set_xticks([])
            ax.set_yticks([])

        fig.tight_layout()
        plt.show()
        
        return coeffs
