import base64
import io
import logging

from PIL import Image

logger = logging.getLogger("pasto")


class ImageService:
    @staticmethod
    def prepare_image_for_ocr(
        contents: bytes, original_mime_type: str = "image/jpeg"
    ) -> tuple[str, str]:
        """
        Strips EXIF metadata from image bytes using Pillow, and converts to a base64 data URL.
        Returns a tuple of (data_url, mime_type).
        """
        mime_type = original_mime_type or "image/jpeg"
        try:
            logger.debug("Stripping EXIF metadata using Pillow...")
            image = Image.open(io.BytesIO(contents))
            image_format = image.format or "JPEG"

            output_bytes = io.BytesIO()
            # Saving without explicit exif parameter strips EXIF metadata
            image.save(output_bytes, format=image_format)
            stripped_contents = output_bytes.getvalue()

            logger.debug(
                "EXIF stripped successfully. Size changed from %d to %d bytes",
                len(contents),
                len(stripped_contents),
            )
            contents = stripped_contents
        except Exception as err:
            logger.warning(
                "Failed to strip EXIF metadata using Pillow, using original image: %s",
                str(err),
            )

        base64_data = base64.b64encode(contents).decode("utf-8")
        image_url = f"data:{mime_type};base64,{base64_data}"
        return image_url, mime_type
