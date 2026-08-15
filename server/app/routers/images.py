import logging
import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)

from app.auth import get_current_user
from app.config import settings
from app.services.image_transcoder import ImageTranscoder
from app.services.storage_service import StorageService

logger = logging.getLogger("pasto")

router = APIRouter(prefix="/images", tags=["images"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Upload a standard image (JPEG/PNG/etc.). The backend transcodes it into JPEG-XL (.jxl),
    AVIF (.avif), progressive JPEG (.jpg), and thumbnail JPEG (.thumb.jpg), generates a
    micro-LQIP placeholder, and stores the variants in Garage S3.
    """
    logger.info(
        "Image upload request from user %s (filename: '%s')",
        current_user["id"],
        file.filename,
    )
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty image file uploaded.",
        )

    try:
        variants, lqip = ImageTranscoder.process_and_extract_metadata(contents)
    except Exception as err:
        logger.error("Failed to transcode image: %s", str(err))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process image: {err!s}",
        ) from err

    image_id = str(uuid.uuid4())

    try:
        StorageService.store_image_variants(image_id, variants)
    except Exception as err:
        logger.error("Failed to store image in Garage S3: %s", str(err))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to store image in object storage: {err!s}",
        ) from err

    base_url = f"/api/v1/images/{image_id}"
    variant_urls = {
        ext: f"{base_url}.{ext}"
        if not ext.startswith("thumb")
        else f"{base_url}.thumb.jpg"
        for ext in variants.keys()
    }

    return {
        "id": image_id,
        "url": base_url,
        "thumbnail_url": f"{base_url}.thumb.jpg",
        "image_thumbnail": lqip,
        "variants": variant_urls,
    }


@router.get("/{image_id}/thumb")
async def get_image_thumbnail(image_id: str, request: Request) -> Response:
    """
    Direct endpoint for fetching the low-overhead ~480px thumbnail variant.
    """
    return await get_image_by_extension(image_id, "thumb.jpg", request)


@router.get("/{image_id}")
async def get_image_negotiated(image_id: str, request: Request) -> Response:
    """
    Content-negotiation endpoint. Selects and serves the best format (.jxl, .avif, or .jpg)
    supported by the requesting browser based on the Accept header.
    """
    # Remove file extension if caller accidentally included it
    if "." in image_id:
        clean_id, ext = image_id.rsplit(".", 1)
        if clean_id.endswith(".thumb"):
            return await get_image_by_extension(clean_id[:-6], "thumb.jpg", request)
        return await get_image_by_extension(clean_id, ext, request)

    accept_header = request.headers.get("accept", "").lower()

    # Format preference order: JXL -> AVIF (if enabled) -> JPG fallback
    preferred_formats = ["jpg"]
    if settings.enable_avif_transcoding and "image/avif" in accept_header:
        preferred_formats.insert(0, "avif")
    if "image/jxl" in accept_header:
        preferred_formats.insert(0, "jxl")

    for fmt in preferred_formats:
        try:
            etag = f'"{image_id}-{fmt}"'
            cache_headers = {
                "Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable",
                "ETag": etag,
                "Vary": "Accept",
            }
            if request.headers.get("if-none-match") == etag:
                return Response(
                    status_code=status.HTTP_304_NOT_MODIFIED, headers=cache_headers
                )

            content_bytes, mime_type = StorageService.get_image_variant(image_id, fmt)
            return Response(
                content=content_bytes,
                media_type=mime_type,
                headers=cache_headers,
            )
        except FileNotFoundError:
            continue

    raise HTTPException(status_code=404, detail="Image not found.")


@router.get("/{image_id}.{ext}")
async def get_image_by_extension(image_id: str, ext: str, request: Request) -> Response:
    """
    Direct access endpoint for specific format variants (.jxl, .avif, .jpg, .thumb.jpg).
    """
    # Handle composite extensions like foo.thumb.jpg
    if image_id.endswith(".thumb"):
        image_id = image_id[:-6]
        ext = "thumb.jpg"

    ext = ext.lower()
    if ext not in (
        "jxl",
        "avif",
        "jpg",
        "jpeg",
        "png",
        "webp",
        "thumb",
        "thumb.jpg",
        "thumb.webp",
    ):
        raise HTTPException(status_code=400, detail="Unsupported image extension.")

    try:
        etag = f'"{image_id}-{ext.replace(".", "-")}"'
        cache_headers = {
            "Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable",
            "ETag": etag,
        }
        if request and request.headers.get("if-none-match") == etag:
            return Response(
                status_code=status.HTTP_304_NOT_MODIFIED, headers=cache_headers
            )

        content_bytes, mime_type = StorageService.get_image_variant(image_id, ext)
        return Response(
            content=content_bytes,
            media_type=mime_type,
            headers=cache_headers,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Image variant .{ext} not found.")
