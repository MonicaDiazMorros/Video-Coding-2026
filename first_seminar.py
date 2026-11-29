from turtle import color

import numpy as np
from PIL import Image
from pathlib import Path
import subprocess


#Task 2
class ColorTranslator:
    def __init__(self, color=None):
        if color is not None:
            self.color = np.array(color, dtype = float)

    def rgb_to_yuv(self):
        color = self.color  #color in RGB format
        yuv = np.array(color) #change the type of color to array
        yuv[:,:,0] = 0.257*color[:,:,0] + 0.504*color[:,:,1] + 0.098*color[:,:,2] + 16
        yuv[:,:,1]  = -0.148*color[:,:,0] - 0.291*color[:,:,1] + 0.439*color[:,:,2] + 128
        yuv[:,:,2] = 0.439*color[:,:,0] -0.368*color[:,:,1] -0.071*color[:,:,2] + 128
        return yuv


    def yuv_to_rgb(self, color):
        color = np.asarray(color, dtype=float) #color in YUV format
        rgb = np.array(color) #change the type of color to array
        rgb[:,:,0] = np.clip((1.164*(color[:,:,0]-16) + 1.596*(color[:,:,2]-128)), 0, 255)
        rgb[:,:,1]  = np.clip((1.164*(color[:,:,0]-16) - 0.813*(color[:,:,2]-128) -0.391*(color[:,:,1]-128)), 0, 255)
        rgb[:,:,2] = np.clip((1.164*(color[:,:,0]-16) + 2.018*(color[:,:,1]-128)), 0, 255)
        return rgb

    def rgb_yuv_rgb(self):
        color = self.color  #color in RGB format
        result1 = self.rgb_to_yuv()  #convert to YUV
        result2 = self.yuv_to_rgb(result1) #convert back to RGB
        return result2

    def resize(self, path, factor, opt): #resize the image using ffmpeg with different scaling algorithms
        image = Image.open(path)
        width, height = image.size
        # calculate the new image sizes
        new_width = int(width/factor)
        new_height = int(height/factor)

        if(opt == "1"): #if 1, use default scaling algorithm (bicubic)
            name = "default"
            command = []
        elif(opt == "2"): #if 2, use neighbor scaling algorithm
            name = "neighbor"
            command = ["-sws_flags", "neighbor"]

        else:
            name = "gauss" #else, use gaussian scaling algorithm
            command = ["-sws_flags", "gauss"]

        output_path = path.replace(".jpg", f"_factor{factor}_{name}.jpg")

        # subprocess call (https://docs.python.org/3/library/subprocess.html)
        subprocess.run([
            "ffmpeg",
            "-i", path,
            *command,
            "-vf", f"scale={new_width}:{new_height}", 
            output_path
        ], check=True)

        return output_path 

    
def main():
    print("Quin exercici vols executar?")
    print("\t1. Conversió RGB - YUV - RGB")
    print("\t2. Resize images")
    option = input("\nSelecciona una opció (1 o 2): ")
    if option == "1": 
        path = Path("data/image1.jpg")
        image = Image.open(path)
        # image.show()

        image = image.convert("RGB")
        color = np.asarray(image)   #color in RGB format

        translator = ColorTranslator(color)

        # Exercise 1: RGB to YUV to RGB
        result1 = translator.rgb_to_yuv()
        result1 = result1.astype(np.uint8)
        image_result1 = Image.fromarray(result1)

        result2 = translator.yuv_to_rgb(result1)
        result2 = result2.astype(np.uint8)
        image_result2 = Image.fromarray(result2)

        result3 = translator.rgb_yuv_rgb()
        result3 = result3.astype(np.uint8)
        image_result3 = Image.fromarray(result3)

        #save the resulting images
        save_image1 = Path("data/image1_rgb_to_yuv.jpg")
        image_result1.save(save_image1)

        save_image2 = Path("data/image1_yuv_to_rgb.jpg")
        image_result2.save(save_image2)

        save_image3 = Path("data/image1_rgb_yuv_rgb.jpg")
        image_result3.save(save_image3)

        print("Exercise 1 completed!")
    
    elif option == "2": 
        # Exercise 2: Resize images
        path = "data/Task5/image2.jpg"
        translator = ColorTranslator()
        print("Which scaler algorithm you want to apply?")
        print("\t1. Default: Bicubic")
        print("\t2. Neighbor")
        print("\t3. Gaussian")
        opt = input("\nSelect one option (1, 2 or 3): ")
        if(opt == "1" or opt=="2" or opt=="3"): 
            translator.resize(path, 2, opt)
            translator.resize(path, 4, opt)
            translator.resize(path, 8, opt)
            print("Exercise 2 completed!")

        else: print("Not a valid option. ")

    else:
        print("Not a valid option")

if __name__ == "__main__":
    main()
