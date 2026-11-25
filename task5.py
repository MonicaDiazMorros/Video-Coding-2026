import numpy as np
from PIL import Image
from pathlib import Path
import cv2
import jpeglib

# https://www.geeksforgeeks.org/dsa/print-matrix-in-zig-zag-fashion/ 
# Utility function to print matrix in zig-zag form

# Llegir la imatge JPG
jpeg = jpeglib.read_dct("data/image1_rgb_to_yuv.jpg")

# Obtenir els coeficients DCT
Y = jpeg.Y
Cb = jpeg.Cb
Cr = jpeg.Cr

print("Y shape:", Y.shape)
print("Cb shape:", Cb.shape)
print("Cr shape:", Cr.shape)

# Obtenir el primer bloc 8x8 de luminància
block = Y[0, 0]

print(block)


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

def zig_zag_inverse(mat):
    result = zig_zag_matrix(mat)
    return result[::-1]

def apply_zigzag_channel(channel):
    result = []

    rows, cols = channel.shape[:2]

    for i in range(rows):
        for j in range(cols):
            block = channel[i, j]
            zigzag = zig_zag_matrix(block)
            result.append(zigzag)

    return result

zigzag_Y = apply_zigzag_channel(Y)
zigzag_Cb = apply_zigzag_channel(Cb)
zigzag_Cr = apply_zigzag_channel(Cr)

print("Nombre de blocs Y:", len(zigzag_Y))
print("Nombre de blocs Cb:", len(zigzag_Cb))
print("Nombre de blocs Cr:", len(zigzag_Cr))

print("Primer bloc Y en zig-zag:", zigzag_Y[0])


# # Driver code
# if __name__ == '__main__':
#     mat = [[1,  2,  3,  4,  5,  6,  7,  8],
#            [9,  10, 11, 12, 13, 14, 15, 16],
#            [17, 18, 19, 20, 21, 22, 23, 24],
#            [25, 26, 27, 28, 29, 30, 31, 32],
#            [33, 34, 35, 36, 37, 38, 39, 40],
#            [41, 42, 43, 44, 45, 46, 47, 48],
#            [49, 50, 51, 52, 53, 54, 55, 56],
#            [57, 58, 59, 60, 61, 62, 63, 64]]
#     print("Zig Zag: " , zig_zag_matrix(mat))
#     print("\nInverse Zig Zag: ", zig_zag_inverse(mat))

          