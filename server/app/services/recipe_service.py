import logging
import uuid
from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.recipe import Recipe, RecipeCreate, RecipeUpdate

logger = logging.getLogger("pasto")


class RecipeService:
    @staticmethod
    def list_recipes(session: Session, user_id: str) -> list[Recipe]:
        logger.info("Listing recipes for user: %s", user_id)
        statement = select(Recipe).where(Recipe.author_id == user_id)
        recipes = session.exec(statement).all()
        logger.debug("Retrieved %d recipes for user: %s", len(recipes), user_id)
        return recipes

    @staticmethod
    def get_recipe(session: Session, recipe_id: uuid.UUID, user_id: str | None = None) -> Recipe:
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

    @staticmethod
    def create_recipe(session: Session, recipe_in: RecipeCreate, user_id: str) -> Recipe:
        logger.info("Creating new recipe '%s' for user: %s", recipe_in.title, user_id)
        recipe = Recipe.model_validate(recipe_in, update={"author_id": user_id})
        session.add(recipe)
        session.commit()
        session.refresh(recipe)
        logger.info("Successfully created recipe ID '%s' titled '%s'", recipe.id, recipe.title)
        return recipe

    @staticmethod
    def update_recipe(
        session: Session, recipe_id: uuid.UUID, recipe_in: RecipeUpdate, user_id: str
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
