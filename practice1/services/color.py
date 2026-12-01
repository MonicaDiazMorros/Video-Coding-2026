import numpy as np


#Task 2
class ColorTranslator:
    def __init__(self, color=None):
        if color is not None:
            self.color = np.array(color, dtype = float)

    def rgb_to_yuv(self):
        color = self.color  #color in RGB format
        yuv = np.array(color) #change the type of color to array
        yuv[...,0] = 0.257*color[...,0] + 0.504*color[...,1] + 0.098*color[...,2] + 16
        yuv[...,1]  = -0.148*color[...,0] - 0.291*color[...,1] + 0.439*color[...,2] + 128
        yuv[...,2] = 0.439*color[...,0] -0.368*color[...,1] -0.071*color[...,2] + 128
        return yuv


    def yuv_to_rgb(self, color):
        color = np.asarray(color, dtype=float) #color in YUV format
        rgb = np.array(color) #change the type of color to array
        rgb[...,0] = np.clip((1.164*(color[...,0]-16) + 1.596*(color[...,2]-128)), 0, 255)
        rgb[...,1]  = np.clip((1.164*(color[...,0]-16) - 0.813*(color[...,2]-128) -0.391*(color[...,1]-128)), 0, 255)
        rgb[...,2] = np.clip((1.164*(color[...,0]-16) + 2.018*(color[...,1]-128)), 0, 255)
        return rgb

    def rgb_yuv_rgb(self):
        color = self.color  #color in RGB format
        result1 = self.rgb_to_yuv()  #convert to YUV
        result2 = self.yuv_to_rgb(result1) #convert back to RGB
        return result2