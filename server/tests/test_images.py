import io
from unittest.mock import patch

from PIL import Image

from app.config import settings
from app.services.image_transcoder import ImageTranscoder


def create_sample_jpeg_bytes() -> bytes:
    img = Image.new("RGB", (200, 200), color="red")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_image_transcoder_generates_variants_and_lqip():
    jpeg_bytes = create_sample_jpeg_bytes()
    results, lqip = ImageTranscoder.process_and_extract_metadata(jpeg_bytes)

    assert "jpg" in results
    assert len(results["jpg"]) > 0

    assert "thumb.jpg" in results or "thumb" in results
    assert lqip.startswith("data:image/jpeg;base64,")

    if settings.enable_avif_transcoding:
        assert "avif" in results
        assert len(results["avif"]) > 0


def test_image_transcoder_avif_deprecation_flag():
    jpeg_bytes = create_sample_jpeg_bytes()
    with patch.object(settings, "enable_avif_transcoding", False):
        results = ImageTranscoder.transcode_image(jpeg_bytes)
        assert "jpg" in results
        assert "avif" not in results


def test_upload_image_api_endpoint(client):
    jpeg_bytes = create_sample_jpeg_bytes()

    with patch(
        "app.services.storage_service.StorageService.store_image_variants"
    ) as mock_store:
        response = client.post(
            "/api/v1/images/upload",
            files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
        )

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert "url" in data
        assert "thumbnail_url" in data
        assert "image_thumbnail" in data
        assert data["image_thumbnail"].startswith("data:image/jpeg;base64,")
        assert "variants" in data
        assert "jpg" in data["variants"]
        assert mock_store.called


def test_get_image_headers_and_etag(client):
    sample_bytes = create_sample_jpeg_bytes()
    with patch(
        "app.services.storage_service.StorageService.get_image_variant",
        return_value=(sample_bytes, "image/jpeg"),
    ):
        response = client.get("/api/v1/images/test-id.jpg")
        assert response.status_code == 200
        assert "s-maxage=31536000" in response.headers["Cache-Control"]
        assert response.headers["ETag"] == '"test-id-jpg"'

        # Revalidation test (If-None-Match)
        reval_res = client.get(
            "/api/v1/images/test-id.jpg", headers={"if-none-match": '"test-id-jpg"'}
        )
        assert reval_res.status_code == 304


def test_get_image_thumbnail_endpoint(client):
    sample_bytes = create_sample_jpeg_bytes()
    with patch(
        "app.services.storage_service.StorageService.get_image_variant",
        return_value=(sample_bytes, "image/jpeg"),
    ):
        response = client.get("/api/v1/images/test-id/thumb")
        assert response.status_code == 200
        assert "s-maxage=31536000" in response.headers["Cache-Control"]
