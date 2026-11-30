import pywt
import numpy as np
from PIL import Image
from pathlib import Path
import cv2
import matplotlib.pyplot as plt
from SSIM_PIL import compare_ssim #https://pypi.org/project/SSIM-PIL/

# https://pywavelets.readthedocs.io/en/latest/
class DWT():
    def __init__(self, quality):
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
        if len(data) == 0:  #comprova la mida de la llista, si és buida retorna una llista buida
            return []

        encoded = [] #declara la llista
        actual = data[0] #agafa el primer element de la llista
        count = 1

        for num in data[1:]:
            if num == actual:  #si el valor actual és igual al següent suma un al count
                count += 1
            else:
                encoded.append((actual, count)) #si no és igual, afegeix a la llista encoded amb el valor actual i el count que porta el num
                actual = num #comença un nou count amb un nou num
                count = 1

        encoded.append((actual, count)) #afegim l'últim valor i el seu count a la llista encoded

        return encoded
    
    def run_length_decode(self, encoded):
        decoded = []  #declara la llista decoded

        for value, count in encoded:  #recorre la llista encoded
            decoded.extend([value] * count)  #afegim a la llista el num les vegades que fica al count
        return decoded
        
    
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
    
    
def zig_zag_matrix(mat):
    n = len(mat)
    m = len(mat[0])
    row = 0
    col = 0

    result = []

    # Boolean variable that is true if we need
    # to increment 'row' value;
    # otherwise, false if we increment 'col' value.
    row_inc = False

    # Print the first half of the zig-zag pattern
    mn = min(m, n)
    for length in range(1, mn + 1):
        for i in range(length):
            result.append(mat[row][col])

            if i + 1 == length:
                break

            # If row_inc is true, increment row 
            # and decrement col;
            # otherwise, decrement row and increment col.
            if row_inc:
                row += 1
                col -= 1
            else:
                row -= 1
                col += 1

        if length == mn:
            break

        # Update row or col value based on the
        # last increment
        if row_inc:
            row += 1
            row_inc = False
        else:
            col += 1
            row_inc = True

    # Adjust row and col for the second half of the matrix
    if row == 0:
        if col == m - 1:
            row += 1
        else:
            col += 1
        row_inc = True
    else:
        if row == n - 1:
            col += 1
        else:
            row += 1
        row_inc = False

    # Print the second half of the zig-zag pattern
    MAX = max(m, n) - 1
    for diag in range(MAX, 0, -1):
        length = mn if diag > mn else diag
        for i in range(length):
            result.append(mat[row][col])

            if i + 1 == length:
                break

            # Update row or col value based on the last increment
            if row_inc:
                row += 1
                col -= 1
            else:
                col += 1
                row -= 1

        # Update row and col based on position in the matrix
        if row == 0 or col == m - 1:
            if col == m - 1:
                row += 1
            else:
                col += 1
            row_inc = True
        elif col == 0 or row == n - 1:
            if row == n - 1:
                col += 1
            else:
                row += 1
            row_inc = False
    return result


def zig_zag_inverse(lista_zigzag, n=8, m=8):
    mat = [[0] * m for _ in range(n)]
    index = 0

    row = 0
    col = 0
    row_inc = False

    mn = min(m, n)

    # First half
    for length in range(1, mn + 1):
        for i in range(length):
            mat[row][col] = lista_zigzag[index]
            index += 1

            if i + 1 == length:
                break

            if row_inc:
                row += 1
                col -= 1
            else:
                row -= 1
                col += 1

        if length == mn:
            break

        if row_inc:
            row += 1
            row_inc = False
        else:
            col += 1
            row_inc = True

    # Adjust row and col for the second half
    if row == 0:
        if col == m - 1:
            row += 1
        else:
            col += 1
        row_inc = True
    else:
        if row == n - 1:
            col += 1
        else:
            row += 1
        row_inc = False

    # Second half
    MAX = max(m, n) - 1

    for diag in range(MAX, 0, -1):
        length = mn if diag > mn else diag

        for i in range(length):
            mat[row][col] = lista_zigzag[index]
            index += 1

            if i + 1 == length:
                break

            if row_inc:
                row += 1
                col -= 1
            else:
                col += 1
                row -= 1

        if row == 0 or col == m - 1:
            if col == m - 1:
                row += 1
            else:
                col += 1
            row_inc = True

        elif col == 0 or row == n - 1:
            if row == n - 1:
                col += 1
            else:
                row += 1
            row_inc = False

    return mat

# https://dsp.stackexchange.com/questions/38065/peak-signal-to-noise-ratio-psnr-in-python-for-an-image
def PSNR(img):
    original = cv2.imread("data/Task5/image2.jpg", cv2.IMREAD_GRAYSCALE)
    encoded = cv2.imread(img, cv2.IMREAD_GRAYSCALE)
    psnr = cv2.PSNR(original, encoded)
    return psnr

def ssim(img):
    original = Image.open("data/Task5/image2.jpg").convert("L")
    compressed = Image.open(img).convert("L")
    ssim = compare_ssim(original, compressed)
    return ssim

def main():
    path = Path("data/Task5/image2.jpg")
    print("Which quality factor you want to apply?")
    opt = input("\nChoose one number between 1-100: ")
    dwt = DWT(int(opt))
    result = dwt.compression(path)
    output_path = path.with_name(path.stem+f"_act9_dwt_qf{opt}.jpg")
    result.save(output_path)
    print("Resulting image saved at: ", output_path)

    path = "data/Task5/image2.jpg"
    dwt.show_subbands(path)

    print("Error measurements: ")
    print("\tPSNR between original image and compressed: ", PSNR(output_path))
    print("\tSSIM between original image and compressed: ", ssim(output_path))


if __name__ == "__main__":
    main()