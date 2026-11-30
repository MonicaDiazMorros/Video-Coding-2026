import numpy as np
from PIL import Image
import os


def run_length_encode(data):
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


def run_length_decode(encoded):
    decoded = []  #declara la llista decoded

    for value, count in encoded:  #recorre la llista encoded
        decoded.extend([value] * count)  #afegim a la llista el num les vegades que fica al count

    return decoded


data = [5, 5, 0, 5, 0, 0, 2, 2, 2, 2, 0]

encoded = run_length_encode(data)
decoded = run_length_decode(encoded)

print("Original:", data)
print("Encoded:", encoded)
print("Decoded:", decoded)

print("Correct reconstruction:", data == decoded)
