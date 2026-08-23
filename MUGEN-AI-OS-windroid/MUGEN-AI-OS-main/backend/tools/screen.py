import base64
import io
import logging
from typing import Optional, Tuple
from PIL import Image, ImageGrab
import pyautogui

logger = logging.getLogger("jarvis.screen")

def take_screenshot(region: Optional[Tuple[int, int, int, int]] = None) -> Image.Image:
    """Capture the screen or a region and return a PIL Image."""
    try:
        # ImageGrab.grab takes bbox as (left, top, right, bottom)
        # But we expect region as (x, y, w, h), let's convert if provided
        bbox = None
        if region:
            x, y, w, h = region
            bbox = (x, y, x + w, y + h)
        return ImageGrab.grab(bbox=bbox)
    except Exception as e:
        logger.error(f"Failed to grab screenshot: {e}")
        # Return a blank 1x1 image as fallback
        return Image.new("RGB", (1, 1))

def screenshot_to_base64(img: Optional[Image.Image] = None, region: Optional[Tuple[int, int, int, int]] = None) -> str:
    """Convert a PIL Image or new screenshot to a base64 JPEG string."""
    try:
        if img is None:
            img = take_screenshot(region)
            
        # Downscale for API speed to reduce upload time massively
        max_width = 1280
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
            
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"screenshot_to_base64 failed: {e}")
        return ""

def screenshot_to_bytes() -> bytes:
    """Capture the screen and return raw PNG bytes."""
    try:
        img = take_screenshot()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception as e:
        logger.error(f"screenshot_to_bytes failed: {e}")
        return b""

def get_screen_size() -> Tuple[int, int]:
    """Return screen width and height."""
    try:
        return pyautogui.size()
    except Exception:
        try:
            img = take_screenshot()
            return img.size
        except Exception:
            return (1920, 1080)

def crop_region(img: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
    """Crop a region from a PIL Image."""
    try:
        return img.crop((x, y, x + w, y + h))
    except Exception as e:
        logger.error(f"crop_region failed: {e}")
        return img
