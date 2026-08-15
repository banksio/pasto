import logging

from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

logger = logging.getLogger("pasto")

# For SQLite, check_same_thread=False is required for multi-threaded access
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

logger.info(
    "Initializing SQLModel engine with database URL: %s",
    settings.database_url.split("@")[-1],
)  # avoid logging password if present
engine = create_engine(settings.database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    logger.info("Creating database tables if they do not exist...")
    try:
        SQLModel.metadata.create_all(engine)
        # Self-healing column migration for SQLite
        from sqlalchemy import text

        with engine.connect() as conn:
            try:
                conn.execute(text("SELECT calories_per_serving FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding calories_per_serving column to recipe table...")
                conn.execute(
                    text("ALTER TABLE recipe ADD COLUMN calories_per_serving INTEGER")
                )
                conn.commit()
                logger.info("Added calories_per_serving column successfully.")

            try:
                conn.execute(text("SELECT is_public FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding is_public column to recipe table...")
                conn.execute(
                    text("ALTER TABLE recipe ADD COLUMN is_public BOOLEAN DEFAULT 0")
                )
                conn.commit()
                logger.info("Added is_public column successfully.")

            try:
                conn.execute(text("SELECT thumbnail_url FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding thumbnail_url column to recipe table...")
                conn.execute(
                    text("ALTER TABLE recipe ADD COLUMN thumbnail_url VARCHAR")
                )
                conn.commit()
                logger.info("Added thumbnail_url column successfully.")

            try:
                conn.execute(text("SELECT image_thumbnail FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding image_thumbnail column to recipe table...")
                conn.execute(text("ALTER TABLE recipe ADD COLUMN image_thumbnail TEXT"))
                conn.commit()
                logger.info("Added image_thumbnail column successfully.")
        logger.info("Database tables verified successfully.")
    except Exception as e:
        logger.critical(
            "Failed to initialize database tables: %s", str(e), exc_info=True
        )
        raise


def backfill_recipe_images() -> None:
    """
    Scans recipes in the database and automatically backfills/ingests missing thumbnails
    and micro-LQIPs for any recipes that have image_url.
    """
    from sqlmodel import select
    from app.models.recipe import Recipe
    from app.services.recipe_service import RecipeService

    logger.info("Checking for recipes requiring image backfill / thumbnail generation...")
    try:
        with Session(engine) as session:
            recipes = session.exec(select(Recipe)).all()
            updated_count = 0
            for recipe in recipes:
                if not recipe.image_url:
                    continue
                needs_backfill = (
                    recipe.image_thumbnail is None
                    or recipe.thumbnail_url is None
                    or recipe.image_url.startswith(("http://", "https://", "data:"))
                )
                if needs_backfill:
                    try:
                        img_url, thumb_url, lqip = RecipeService._ingest_image_if_needed(
                            recipe.image_url, recipe.thumbnail_url, recipe.image_thumbnail
                        )
                        changed = False
                        if img_url and img_url != recipe.image_url:
                            recipe.image_url = img_url
                            changed = True
                        if thumb_url and thumb_url != recipe.thumbnail_url:
                            recipe.thumbnail_url = thumb_url
                            changed = True
                        if lqip and lqip != recipe.image_thumbnail:
                            recipe.image_thumbnail = lqip
                            changed = True
                        if changed:
                            session.add(recipe)
                            updated_count += 1
                    except Exception as err:
                        logger.warning(
                            "Failed to backfill image for recipe '%s' (%s): %s",
                            recipe.title,
                            recipe.id,
                            str(err),
                        )
            if updated_count > 0:
                session.commit()
                logger.info(
                    "Successfully backfilled %d recipes with thumbnails and micro-LQIPs.",
                    updated_count,
                )
            else:
                logger.info("All recipe images are up to date.")
    except Exception as e:
        logger.warning("Recipe image backfill check encountered an error: %s", str(e))


def get_session():
    logger.debug("Opening a new database session...")
    with Session(engine) as session:
        try:
            yield session
        finally:
            logger.debug("Closing database session.")
