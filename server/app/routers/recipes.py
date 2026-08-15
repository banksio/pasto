import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlmodel import Session

from app.auth import get_current_user, get_optional_current_user
from app.db import get_session
from app.models.recipe import RecipeCreate, RecipeResponse, RecipeUpdate
from app.schemas.ocr import CalorieRequest, CalorieResponse, OCRRecipeResponse
from app.services.image_service import ImageService
from app.services.openrouter_service import OpenRouterService
from app.services.recipe_service import RecipeService

logger = logging.getLogger("pasto")

router = APIRouter(prefix="/recipes", tags=["recipes"])


@router.get("/", response_model=list[RecipeResponse])
def list_recipes(
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """List all recipes authored by the authenticated user."""
    return RecipeService.list_recipes(session, current_user["id"])


@router.get("/{recipe_id}", response_model=RecipeResponse)
def get_recipe(
    recipe_id: uuid.UUID,
    session: Session = Depends(get_session),
    current_user: dict | None = Depends(get_optional_current_user),
) -> Any:
    """Get a single recipe's details, verifying user authorship or public status."""
    user_id = current_user["id"] if current_user else None
    return RecipeService.get_recipe(session, recipe_id, user_id)


@router.post("/", response_model=RecipeResponse, status_code=status.HTTP_201_CREATED)
def create_recipe(
    recipe_in: RecipeCreate,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """Create a new recipe, setting the author_id to the active user."""
    return RecipeService.create_recipe(session, recipe_in, current_user["id"])


@router.put("/{recipe_id}", response_model=RecipeResponse)
def update_recipe(
    recipe_id: uuid.UUID,
    recipe_in: RecipeUpdate,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """Update a recipe's fields, validating ownership."""
    return RecipeService.update_recipe(
        session, recipe_id, recipe_in, current_user["id"]
    )


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(
    recipe_id: uuid.UUID,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> None:
    """Delete a recipe, validating ownership."""
    RecipeService.delete_recipe(session, recipe_id, current_user["id"])


@router.post("/ocr", response_model=OCRRecipeResponse)
async def ocr_recipe(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """
    Upload an image of a recipe, send it to OpenRouter for OCR/parsing,
    and return the structured recipe data.
    """
    logger.info(
        "OCR request received from user %s. Filename: '%s'",
        current_user["id"],
        file.filename,
    )
    contents = await file.read()
    image_url, _ = ImageService.prepare_image_for_ocr(
        contents, file.content_type or "image/jpeg"
    )
    return await OpenRouterService.process_recipe_ocr(image_url)


@router.post("/calories", response_model=CalorieResponse)
async def estimate_calories(
    request_in: CalorieRequest,
    current_user: dict = Depends(get_current_user),
) -> Any:
    """
    Given a list of ingredients and servings, query OpenRouter to estimate
    the total calories per serving for the recipe.
    """
    logger.info(
        "Calorie estimation requested by user %s for recipe '%s'",
        current_user["id"],
        request_in.title,
    )
    return await OpenRouterService.estimate_calories(
        request_in.title, request_in.ingredients, request_in.servings
    )
