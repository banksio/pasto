import logging

import boto3
from botocore.exceptions import ClientError

from app.config import settings

logger = logging.getLogger("pasto")


class StorageService:
    """
    Manages interaction with Garage S3 object storage using boto3.
    Stores and retrieves image variants (.jxl, .avif, .jpg, .thumb.jpg).
    """

    _s3_client = None

    @classmethod
    def get_client(cls):
        if cls._s3_client is None:
            cls._s3_client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                region_name=settings.s3_region,
            )
        return cls._s3_client

    @classmethod
    def ensure_bucket_exists(cls) -> None:
        client = cls.get_client()
        try:
            client.head_bucket(Bucket=settings.s3_bucket_name)
            logger.info("S3 bucket '%s' exists.", settings.s3_bucket_name)
        except ClientError:
            try:
                logger.info(
                    "S3 bucket '%s' does not exist. Creating...",
                    settings.s3_bucket_name,
                )
                client.create_bucket(Bucket=settings.s3_bucket_name)
            except Exception as err:
                logger.warning(
                    "Could not auto-create S3 bucket '%s': %s",
                    settings.s3_bucket_name,
                    str(err),
                )

    @classmethod
    def store_image_variants(cls, image_id: str, variants: dict[str, bytes]) -> None:
        client = cls.get_client()
        cls.ensure_bucket_exists()

        mime_types = {
            "jxl": "image/jxl",
            "avif": "image/avif",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
            "webp": "image/webp",
            "thumb": "image/jpeg",
            "thumb.jpg": "image/jpeg",
        }

        # Store unique files
        seen_keys = set()
        for ext, content_bytes in variants.items():
            key = (
                f"{image_id}.{ext}"
                if not ext.startswith("thumb")
                else f"{image_id}.thumb.jpg"
            )
            if key in seen_keys:
                continue
            seen_keys.add(key)
            mime = mime_types.get(ext.lower(), "image/jpeg")
            logger.info(
                "Uploading object '%s' (%d bytes) to S3...", key, len(content_bytes)
            )
            client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=key,
                Body=content_bytes,
                ContentType=mime,
            )

    @classmethod
    def get_image_variant(cls, image_id: str, ext: str) -> tuple[bytes, str]:
        client = cls.get_client()
        clean_ext = ext.lower()
        if clean_ext in ("thumb", "thumb.jpg"):
            key = f"{image_id}.thumb.jpg"
            mime = "image/jpeg"
        else:
            key = f"{image_id}.{clean_ext}"
            mime_types = {
                "jxl": "image/jxl",
                "avif": "image/avif",
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "png": "image/png",
                "webp": "image/webp",
            }
            mime = mime_types.get(clean_ext, "image/jpeg")

        try:
            response = client.get_object(Bucket=settings.s3_bucket_name, Key=key)
            object_bytes = response["Body"].read()
            content_type = response.get("ContentType", mime)
            return object_bytes, content_type
        except ClientError as err:
            logger.error("Failed to fetch object '%s' from S3: %s", key, str(err))
            raise FileNotFoundError(f"Image variant '{key}' not found in S3.") from err
