import base64
import logging
import uuid

import httpx
from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.recipe import Recipe, RecipeCreate, RecipeUpdate
from app.services.image_transcoder import ImageTranscoder
from app.services.storage_service import StorageService

logger = logging.getLogger("pasto")


class RecipeService:
    @staticmethod
    def _ingest_image_if_needed(
        image_url: str | None,
        thumbnail_url: str | None = None,
        image_thumbnail: str | None = None,
    ) -> tuple[str | None, str | None, str | None]:
        """
        If image_url is a data URL or external URL, downloads/decodes the image,
        transcodes it into all variants, saves to Garage S3, and returns
        (persisted_image_url, thumbnail_url, micro_lqip).
        """
        if not image_url or not image_url.strip():
            return None, None, None

        clean_url = image_url.strip()

        # 1. Base64 Data URL ingestion
        if clean_url.startswith("data:image/"):
            try:
                _header, encoded = clean_url.split(",", 1)
                image_bytes = base64.b64decode(encoded)
                if image_bytes:
                    image_id = str(uuid.uuid4())
                    variants, lqip = ImageTranscoder.process_and_extract_metadata(
                        image_bytes
                    )
                    StorageService.store_image_variants(image_id, variants)
                    persisted_url = f"/api/v1/images/{image_id}"
                    persisted_thumb = f"/api/v1/images/{image_id}.thumb.jpg"
                    logger.info(
                        "Ingested data URL image into backend S3 as '%s'", persisted_url
                    )
                    return persisted_url, persisted_thumb, lqip
            except Exception as err:
                logger.warning("Failed to ingest data URL image: %s", str(err))
                return clean_url, thumbnail_url, image_thumbnail

        # 2. External HTTP/HTTPS URL ingestion
        if clean_url.startswith(("http://", "https://")):
            try:
                # Do a quick fetch of external image to persist in local S3
                with httpx.Client(timeout=5.0, follow_redirects=True) as client:
                    resp = client.get(clean_url)
                    if resp.status_code == 200 and resp.content:
                        image_id = str(uuid.uuid4())
                        variants, lqip = ImageTranscoder.process_and_extract_metadata(
                            resp.content
                        )
                        StorageService.store_image_variants(image_id, variants)
                        persisted_url = f"/api/v1/images/{image_id}"
                        persisted_thumb = f"/api/v1/images/{image_id}.thumb.jpg"
                        logger.info(
                            "Ingested external image '%s' into backend S3 as '%s'",
                            clean_url,
                            persisted_url,
                        )
                        return persisted_url, persisted_thumb, lqip
            except Exception as err:
                logger.debug(
                    "Failed to ingest external image '%s' (fallback to original URL): %s",
                    clean_url,
                    str(err),
                )
                return clean_url, thumbnail_url, image_thumbnail

        # 3. Already hosted on backend
        if clean_url.startswith("/api/v1/images/"):
            if not thumbnail_url:
                clean_base = clean_url.split(".")[0] if "." in clean_url else clean_url
                thumbnail_url = f"{clean_base}.thumb.jpg"
            return clean_url, thumbnail_url, image_thumbnail

        return clean_url, thumbnail_url, image_thumbnail

    @staticmethod
    def list_recipes(session: Session, user_id: str) -> list[Recipe]:
        logger.info("Listing recipes for user: %s", user_id)
        statement = select(Recipe).where(Recipe.author_id == user_id)
        recipes = session.exec(statement).all()
        logger.debug("Retrieved %d recipes for user: %s", len(recipes), user_id)
        return list(recipes)

    @staticmethod
    def get_recipe(
        session: Session, recipe_id: uuid.UUID, user_id: str | None = None
    ) -> Recipe:
        logger.info("Retrieving recipe ID '%s' for user: %s", recipe_id, user_id)
        recipe = session.get(Recipe, recipe_id)
        if not recipe:
            logger.warning("Recipe not found: ID '%s'", recipe_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
            )
        if recipe.is_public:
            return recipe
        if not user_id or recipe.author_id != user_id:
            logger.warning(
                "Unauthorized access: User %s attempted to retrieve non-public recipe %s owned by %s",
                user_id,
                recipe_id,
                recipe.author_id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this recipe",
            )
        return recipe

    @classmethod
    def create_recipe(
        cls, session: Session, recipe_in: RecipeCreate, user_id: str
    ) -> Recipe:
        logger.info("Creating new recipe '%s' for user: %s", recipe_in.title, user_id)
        recipe = Recipe.model_validate(recipe_in, update={"author_id": user_id})

        # Process / ingest image into S3 if needed
        img_url, thumb_url, lqip = cls._ingest_image_if_needed(
            recipe.image_url, recipe.thumbnail_url, recipe.image_thumbnail
        )
        recipe.image_url = img_url
        recipe.thumbnail_url = thumb_url
        if lqip and not recipe.image_thumbnail:
            recipe.image_thumbnail = lqip

        session.add(recipe)
        session.commit()
        session.refresh(recipe)
        logger.info(
            "Successfully created recipe ID '%s' titled '%s'", recipe.id, recipe.title
        )
        return recipe

    @classmethod
    def update_recipe(
        cls,
        session: Session,
        recipe_id: uuid.UUID,
        recipe_in: RecipeUpdate,
        user_id: str,
    ) -> Recipe:
        logger.info("Updating recipe ID '%s' for user: %s", recipe_id, user_id)
        recipe = session.get(Recipe, recipe_id)
        if not recipe:
            logger.warning("Recipe not found for update: ID '%s'", recipe_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
            )
        if recipe.author_id != user_id:
            logger.warning(
                "Unauthorized update attempt: User %s tried to edit recipe %s owned by %s",
                user_id,
                recipe_id,
                recipe.author_id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this recipe",
            )
        update_data = recipe_in.model_dump(exclude_unset=True)

        if "image_url" in update_data:
            img_url, thumb_url, lqip = cls._ingest_image_if_needed(
                update_data["image_url"],
                update_data.get("thumbnail_url", recipe.thumbnail_url),
                update_data.get("image_thumbnail", recipe.image_thumbnail),
            )
            update_data["image_url"] = img_url
            update_data["thumbnail_url"] = thumb_url
            if lqip and not update_data.get("image_thumbnail"):
                update_data["image_thumbnail"] = lqip

        for key, value in update_data.items():
            setattr(recipe, key, value)

        session.add(recipe)
        session.commit()
        session.refresh(recipe)
        logger.info("Successfully updated recipe ID '%s'", recipe.id)
        return recipe

    @staticmethod
    def delete_recipe(session: Session, recipe_id: uuid.UUID, user_id: str) -> None:
        logger.info("Deleting recipe ID '%s' for user: %s", recipe_id, user_id)
        recipe = session.get(Recipe, recipe_id)
        if not recipe:
            logger.warning("Recipe not found for deletion: ID '%s'", recipe_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found"
            )
        if recipe.author_id != user_id:
            logger.warning(
                "Unauthorized deletion attempt: User %s tried to delete recipe %s owned by %s",
                user_id,
                recipe_id,
                recipe.author_id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this recipe",
            )
        session.delete(recipe)
        session.commit()
        logger.info("Successfully deleted recipe ID '%s'", recipe_id)
