import uuid
from datetime import datetime, timezone
from typing import Any
from sqlmodel import SQLModel, Field
import sqlalchemy as sa


class RecipeBase(SQLModel):
    title: str = Field(index=True)
    description: str | None = Field(default=None)
    prep_time_minutes: int | None = Field(default=None)
    cook_time_minutes: int | None = Field(default=None)
    servings: int | None = Field(default=None)
    image_url: str | None = Field(default=None)
    calories_per_serving: int | None = Field(default=None)

    # Store lists as JSON in SQLite / relational DBs
    ingredients: list[Any] = Field(default=[], sa_type=sa.JSON)
    instructions: list[str] = Field(default=[], sa_type=sa.JSON)

    is_public: bool = Field(default=False)


class Recipe(RecipeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    author_id: str = Field(index=True)  # Mapped to the Pocket ID user ID
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=sa.Column(sa.DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=sa.Column(
            sa.DateTime(timezone=True),
            nullable=False,
            onupdate=lambda: datetime.now(timezone.utc),
        ),
    )


class RecipeCreate(RecipeBase):
    pass


class RecipeUpdate(SQLModel):
    title: str | None = None
    description: str | None = None
    prep_time_minutes: int | None = None
    cook_time_minutes: int | None = None
    servings: int | None = None
    image_url: str | None = None
    calories_per_serving: int | None = None
    ingredients: list[Any] | None = None
    instructions: list[str] | None = None
    is_public: bool | None = None


class RecipeResponse(RecipeBase):
    id: uuid.UUID
    author_id: str
    created_at: datetime
    updated_at: datetime
