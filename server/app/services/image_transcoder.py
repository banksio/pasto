import base64
import io
import logging
import subprocess
import tempfile

import numpy as np
from PIL import Image

try:
    import imagecodecs  # type: ignore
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
    - JPEG-XL (.jxl) via imagecodecs or cjxl CLI tool (when available)
    - AVIF (.avif) via pillow-avif-plugin (if enabled and available)
    - Progressive JPEG (.jpg) full-resolution fallback
    - Thumbnail JPEG (.thumb.jpg) optimized for fast cards and local caching (~480px)
    - Micro-LQIP (Low Quality Image Placeholder, base64 data URL ~32px)
    """

    @staticmethod
    def generate_lqip(img: Image.Image) -> str:
        """
        Generates a tiny base64-encoded Low Quality Image Placeholder (LQIP)
        for instant frame-0 rendering with 0ms delay.
        """
        try:
            # Maintain aspect ratio with max width/height of 32px
            w, h = img.size
            ratio = min(32 / max(w, 1), 32 / max(h, 1))
            thumb_size = (max(int(w * ratio), 1), max(int(h * ratio), 1))

            small_img = img.resize(thumb_size, Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            small_img.save(buf, format="JPEG", quality=50, optimize=True)
            encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{encoded}"
        except Exception as err:
            logger.warning("Failed to generate micro-LQIP: %s", str(err))
            return ""

    @classmethod
    def transcode_image(
        cls, contents: bytes, max_dim: int = 2048, thumb_dim: int = 480
    ) -> dict[str, bytes]:
        logger.info("Transcoding image (%d bytes)...", len(contents))
        img = Image.open(io.BytesIO(contents))

        # Convert palette/alpha images to RGB for standard encoding
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Resize full image if dimensions exceed max_dim
        width, height = img.size
        if width > max_dim or height > max_dim:
            ratio = min(max_dim / width, max_dim / height)
            new_size = (int(width * ratio), int(height * ratio))
            logger.info("Resizing image from %dx%d to %dx%d", width, height, *new_size)
            full_img = img.resize(new_size, Image.Resampling.LANCZOS)
        else:
            full_img = img

        results: dict[str, bytes] = {}

        # 1. Transcode to JPEG-XL (JXL) - if encoder is available
        if imagecodecs is not None and hasattr(imagecodecs, "jpegxl_encode"):
            try:
                arr = np.array(full_img)
                jxl_bytes = imagecodecs.jpegxl_encode(arr, level=90)
                results["jxl"] = jxl_bytes
                logger.info(
                    "JXL encoding successful via imagecodecs: %d bytes", len(jxl_bytes)
                )
            except Exception as err:
                logger.warning(
                    "imagecodecs JXL encoding failed, trying cjxl CLI fallback: %s", err
                )

        if "jxl" not in results:
            try:
                with (
                    tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as in_file,
                    tempfile.NamedTemporaryFile(
                        suffix=".jxl", delete=False
                    ) as out_file,
                ):
                    full_img.save(in_file.name, format="JPEG", quality=90)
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
                logger.info(
                    "JXL encoding successful via cjxl CLI: %d bytes", len(jxl_bytes)
                )
            except Exception as err:
                logger.debug("JPEG-XL encoding via cjxl CLI unavailable: %s", str(err))

        # 2. Transcode to AVIF (Modular: can be enabled/disabled via config or removed)
        if settings.enable_avif_transcoding and AVIF_AVAILABLE:
            try:
                avif_buf = io.BytesIO()
                full_img.save(avif_buf, format="AVIF", quality=80)
                avif_bytes = avif_buf.getvalue()
                results["avif"] = avif_bytes
                logger.info("AVIF encoding successful: %d bytes", len(avif_bytes))
            except Exception as err:
                logger.error("Failed to encode AVIF image: %s", str(err))

        # 3. Transcode to progressive JPEG fallback
        try:
            jpg_buf = io.BytesIO()
            full_img.save(jpg_buf, format="JPEG", quality=85, progressive=True)
            jpg_bytes = jpg_buf.getvalue()
            results["jpg"] = jpg_bytes
            logger.info(
                "Progressive JPEG encoding successful: %d bytes", len(jpg_bytes)
            )
        except Exception as err:
            logger.error("Failed to encode progressive JPEG image: %s", str(err))

        # 4. Generate Thumbnail (~480px progressive JPEG for low-overhead local caching and cards)
        try:
            w, h = img.size
            if w > thumb_dim or h > thumb_dim:
                ratio = min(thumb_dim / w, thumb_dim / h)
                thumb_size = (int(w * ratio), int(h * ratio))
                thumb_img = img.resize(thumb_size, Image.Resampling.LANCZOS)
            else:
                thumb_img = img

            thumb_buf = io.BytesIO()
            thumb_img.save(
                thumb_buf, format="JPEG", quality=75, progressive=True, optimize=True
            )
            thumb_bytes = thumb_buf.getvalue()
            results["thumb.jpg"] = thumb_bytes
            results["thumb"] = thumb_bytes
            logger.info(
                "Thumbnail JPEG encoding successful: %d bytes", len(thumb_bytes)
            )
        except Exception as err:
            logger.error("Failed to encode thumbnail image: %s", str(err))

        if not results:
            raise ValueError("Failed to encode image into any supported format.")

        return results

    @classmethod
    def process_and_extract_metadata(
        cls, contents: bytes
    ) -> tuple[dict[str, bytes], str]:
        """
        Processes image contents, returns (variants_dict, lqip_base64).
        """
        img = Image.open(io.BytesIO(contents))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        lqip = cls.generate_lqip(img)
        variants = cls.transcode_image(contents)
        return variants, lqip
