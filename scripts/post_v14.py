"""V14 picture finish. Pass native display-referred RGB float32, in original film order."""
import cv2
import numpy as np

import post_v10 as base
from paint_pass import LUMA, smoothstep


def gate(beat, start, up, down, stop):
    return base.smooth(base.prog(beat, start, up)) * (1 - base.smooth(base.prog(beat, down, stop)))


def trim_lights(rgb, threshold, amount):
    """A hue-preserving shoulder before the legacy film print and lens response."""
    peak = rgb.max(axis=2)
    excess = np.maximum(peak - threshold, 0) / (1 - threshold)
    return rgb * (1 - amount * excess * excess)[..., None]


def field_glaze(rgb, frame, beat):
    """A faint elongated mark carried by the actual stalks in the near field."""
    level = gate(beat, 217.8, 218.9, 220.45, 221.45)
    if level == 0:
        return rgb
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (w // 3, h // 3), interpolation=cv2.INTER_AREA)
    # This shot's horizon is above 62% of the sensor. Fade below it and key
    # on straw to exclude the airborne lettering and the cold painted door.
    row = np.linspace(0, 1, small.shape[0], dtype=np.float32)[:, None]
    wheat = smoothstep(0.61, 0.77, row) * smoothstep(0.11, 0.31, small[..., 0] - small[..., 2])
    luminance = small @ LUMA
    along = cv2.GaussianBlur(luminance, (0, 0), sigmaX=0.62, sigmaY=1.9)
    across = cv2.GaussianBlur(luminance, (0, 0), sigmaX=2.8, sigmaY=1.9)
    mark = np.clip(along - across, -0.08, 0.08) * wheat * (0.14 * level)
    return np.clip(rgb + cv2.resize(mark, (w, h), interpolation=cv2.INTER_LINEAR)[..., None], 0, 1)


class Post(base.Post):
    paint_grain_reduction = 0.0

    def __init__(self, height, width, review=False):
        super().__init__(height, width, review=review)
        self.painter = field_glaze

    def process(self, rgb, frame):
        beat = base.bt(frame)
        if base.ART_POST:
            # Tighten the white glare in the collapsing hall and opera. Shadows,
            # fire colour and the pre-set lens hits pass through the original print.
            disaster = gate(beat, 177.4, 178.4, 183.1, 184.5)
            opera = gate(beat, 203.3, 204.5, 211.2, 212.6)
            cube = gate(beat, 223.1, 225.1, 229.2, 230.45)
            if disaster or opera:
                rgb = trim_lights(rgb, 0.53, 0.16 * disaster + 0.12 * opera)
            if cube:
                rgb = trim_lights(rgb, 0.43, 0.20 * cube)
                # Only where red and blue both exceed green. Keep the diffuse
                # silver and straw untouched, preserve a blush in the emblem.
                red, green, blue = cv2.split(rgb)
                spill = np.maximum(np.minimum(red - green, blue - green), 0)
                rgb[..., 0] -= 0.24 * cube * spill
                rgb[..., 1] += 0.22 * cube * spill
                rgb[..., 2] -= 0.24 * cube * spill
        return super().process(rgb, frame)
