import logging
from sqlmodel import SQLModel, create_engine, Session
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
        with Session(engine) as session:
            from sqlalchemy import text
            try:
                session.execute(text("SELECT calories_per_serving FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding calories_per_serving column to recipe table...")
                session.rollback()
                session.execute(text("ALTER TABLE recipe ADD COLUMN calories_per_serving INTEGER"))
                session.commit()
                logger.info("Added calories_per_serving column successfully.")

            try:
                session.execute(text("SELECT is_public FROM recipe LIMIT 1"))
            except Exception:
                logger.info("Adding is_public column to recipe table...")
                session.rollback()
                session.execute(text("ALTER TABLE recipe ADD COLUMN is_public BOOLEAN DEFAULT 0"))
                session.commit()
                logger.info("Added is_public column successfully.")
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
