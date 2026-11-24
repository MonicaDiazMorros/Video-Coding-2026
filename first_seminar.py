import numpy as np
from PIL import Image
from pathlib import Path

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

    def rgb_yub_rgb(self):
        color = self.color
        
        result1 = self.rgb_to_yuv()


        result2 = self.yuv_to_rgb(result1)

        return result2


path = Path("data/image1.jpg")
image = Image.open(path)
# image.show()

image = image.convert("RGB")
color = np.array(image)


translator = ColorTranslator(color)

result = translator.rgb_yub_rgb()

result = result.astype(np.uint8)
image_result = Image.fromarray(result)

image_result.show()

difference = np.abs(color.astype(float) - result)

print("Diferencia máxima:", np.max(difference))
print("Diferencia media:", np.mean(difference))

# ficar les altres!