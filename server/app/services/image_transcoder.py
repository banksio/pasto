import io
import logging
import subprocess
import tempfile
import numpy as np
from PIL import Image

try:
    import imagecodecs
except ImportError:
    imagecodecs = None

try:
    import pillow_avif  # noqa: F401
    AVIF_AVAILABLE = True
except ImportError:
    AVIF_AVAILABLE = False

from app.config import settings

logger = logging.getLogger("pasto")


class ImageTranscoder:
    """
    Transcodes standard uploaded images (JPEG/PNG/etc.) into:
    - JPEG-XL (.jxl) via imagecodecs or cjxl CLI tool
    - AVIF (.avif) via pillow-avif-plugin (if enabled and available)
    - JPEG (.jpg) progressive fallback
    """

    @staticmethod
    def transcode_image(contents: bytes, max_dim: int = 2048) -> dict[str, bytes]:
        logger.info("Transcoding image (%d bytes)...", len(contents))
        img = Image.open(io.BytesIO(contents))

        # Convert palette/alpha images to RGB for standard encoding
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Resize if dimensions exceed max_dim
        width, height = img.size
        if width > max_dim or height > max_dim:
            ratio = min(max_dim / width, max_dim / height)
            new_size = (int(width * ratio), int(height * ratio))
            logger.info("Resizing image from %dx%d to %dx%d", width, height, *new_size)
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        results: dict[str, bytes] = {}

        # 1. Transcode to JPEG-XL (JXL)
        if imagecodecs is not None and hasattr(imagecodecs, "jpegxl_encode"):
            try:
                arr = np.array(img)
                jxl_bytes = imagecodecs.jpegxl_encode(arr, level=90)
                results["jxl"] = jxl_bytes
                logger.info("JXL encoding successful via imagecodecs: %d bytes", len(jxl_bytes))
            except Exception as err:
                logger.warning("imagecodecs JXL encoding failed, trying cjxl CLI fallback: %s", err)

        if "jxl" not in results:
            try:
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as in_file, \
                     tempfile.NamedTemporaryFile(suffix=".jxl", delete=False) as out_file:
                    img.save(in_file.name, format="JPEG", quality=90)
                    in_path = in_file.name
                    out_path = out_file.name

                subprocess.run(
                    ["cjxl", in_path, out_path, "-q", "85"],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                with open(out_path, "rb") as f:
                    jxl_bytes = f.read()
                    results["jxl"] = jxl_bytes
                logger.info("JXL encoding successful via cjxl CLI: %d bytes", len(jxl_bytes))
            except Exception as err:
                logger.error("Failed to encode JPEG-XL image via cjxl CLI: %s", str(err))

        # 2. Transcode to AVIF (Modular: can be enabled/disabled via config or removed)
        if settings.enable_avif_transcoding and AVIF_AVAILABLE:
            try:
                avif_buf = io.BytesIO()
                img.save(avif_buf, format="AVIF", quality=80)
                avif_bytes = avif_buf.getvalue()
                results["avif"] = avif_bytes
                logger.info("AVIF encoding successful: %d bytes", len(avif_bytes))
            except Exception as err:
                logger.error("Failed to encode AVIF image: %s", str(err))

        # 3. Transcode to progressive JPEG fallback
        try:
            jpg_buf = io.BytesIO()
            img.save(jpg_buf, format="JPEG", quality=85, progressive=True)
            jpg_bytes = jpg_buf.getvalue()
            results["jpg"] = jpg_bytes
            logger.info("Progressive JPEG encoding successful: %d bytes", len(jpg_bytes))
        except Exception as err:
            logger.error("Failed to encode progressive JPEG image: %s", str(err))

        if not results:
            raise ValueError("Failed to encode image into any supported format.")

        return results

