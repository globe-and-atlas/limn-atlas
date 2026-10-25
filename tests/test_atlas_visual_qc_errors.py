"""Regression check for a WMS error returned as HTTP 200 image/png."""

from io import BytesIO
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "execution"))
from qc_atlas_visual_alignment import looks_like_true_color_error  # noqa: E402


def png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


error_image = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
ImageDraw.Draw(error_image).rectangle((0, 0, 99, 9), fill=(255, 0, 0, 255))
assert looks_like_true_color_error(png_bytes(error_image))

normal_image = Image.new("RGBA", (100, 100), (120, 80, 40, 255))
assert not looks_like_true_color_error(png_bytes(normal_image))

print("In-image WMS diagnostic detection passed.")
