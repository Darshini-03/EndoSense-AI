
from PIL import Image
import numpy as np

def analyze_skin_image(image_path):
    """
    Basic image quality and colour analysis.
    Does not diagnose PCOS or hormonal conditions.
    """

    image = Image.open(image_path).convert("RGB")
    image = image.resize((256, 256))

    pixels = np.asarray(image, dtype=float)

    brightness = float(pixels.mean())
    contrast = float(pixels.std())

    return {
        "status": "image_analysis_completed",
        "image_width": 256,
        "image_height": 256,
        "average_brightness": round(brightness, 2),
        "image_contrast": round(contrast, 2),
        "quality_note": (
            "Image properties only. No acne, facial hair, "
            "skin disease or PCOS diagnosis is generated."
        ),
        "disclaimer": (
            "This experimental feature is not a medical test."
        )
    }
