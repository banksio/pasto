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


def get_session():
    logger.debug("Opening a new database session...")
    with Session(engine) as session:
        try:
            yield session
        finally:
            logger.debug("Closing database session.")
