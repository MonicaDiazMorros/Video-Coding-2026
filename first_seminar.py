import numpy as np
from PIL import Image
from pathlib import Path


#Task 2
class ColorTranslator:
    def __init__(self, color):
        self.color = np.array(color, dtype = float)

    def rgb_to_yuv(self):
        color = self.color
        yuv = np.array(color)
        yuv[:,:,0] = 0.257*color[:,:,0] + 0.504*color[:,:,1] + 0.098*color[:,:,2] + 16
        yuv[:,:,1]  = -0.148*color[:,:,0] - 0.291*color[:,:,1] + 0.439*color[:,:,2] + 128
        yuv[:,:,2] = 0.439*color[:,:,0] -0.368*color[:,:,1] -0.071*color[:,:,2] + 128
        return yuv


    def yuv_to_rgb(self, color):
        rgb = np.array(color)
        # poder el max no està bé
        rgb[:,:,0] = np.clip((1.164*(color[:,:,0]-16) + 1.596*(color[:,:,2]-128)), 0, 255)
        rgb[:,:,1]  = np.clip((1.164*(color[:,:,0]-16) - 0.813*(color[:,:,2]-128) -0.391*(color[:,:,1]-128)), 0, 255)
        rgb[:,:,2] = np.clip((1.164*(color[:,:,0]-16) + 2.018*(color[:,:,1]-128)), 0, 255)
        return rgb

    def rgb_yuv_rgb(self):
        color = self.color
        result1 = self.rgb_to_yuv()
        result2 = self.yuv_to_rgb(result1)
        return result2


path = Path("data/image1.jpg")
image = Image.open(path)
# image.show()

image = image.convert("RGB")
color = np.array(image)      #color in RGB format


translator = ColorTranslator(color)

result1 = translator.rgb_to_yuv()
result1 = result1.astype(np.uint8)
image_result1 = Image.fromarray(result1)

result2 = translator.yuv_to_rgb(result1)
result2 = result2.astype(np.uint8)
image_result2 = Image.fromarray(result2)

result3 = translator.rgb_yuv_rgb()
result3 = result3.astype(np.uint8)
image_result3 = Image.fromarray(result3)

save_image1 = Path("data/image1_rgb_to_yuv.jpg")
image_result1.save(save_image1)
<<<<<<< HEAD

save_image2 = Path("data/image1_yuv_to_rgb.jpg")
image_result2.save(save_image2)

save_image3 = Path("data/image1_rgb_yuv_rgb.jpg")
image_result3.save(save_image3)

=======

save_image2 = Path("data/image1_yuv_to_rgb.jpg")
image_result2.save(save_image2)
>>>>>>> 883f508d5a4089890519d5f3d178d23e77cb831a

save_image3 = Path("data/image1_rgb_yuv_rgb.jpg")
image_result3.save(save_image3)

#Task 3
