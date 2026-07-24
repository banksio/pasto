# ==============================================================================
# FUTURE EXTENSIBILITY: MEAL SCHEDULING SYSTEM
# ==============================================================================
#
# This model represents the future table schema for meal scheduling features.
# To activate it:
# 1. Uncomment the model definition below.
# 2. Add 'from app.models.schedule import MealSchedule' to main.py or db imports
#    so SQLModel metadata registers it.
# 3. Create a migrations script or run create_db_and_tables().
#

"""
class MealSchedule(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # Link to the scheduled recipe
    recipe_id: uuid.UUID = Field(foreign_key="recipe.id", index=True)

    # Pocket ID user identity who scheduled this meal
    user_id: str = Field(index=True)

    # The calendar date for the schedule
    scheduled_date: date = Field(index=True)

    # Categorization: breakfast, lunch, dinner, snack, prep, etc.
    meal_type: str = Field(default="dinner")

    # Optional override for servings specific to this meal
    servings: int | None = Field(default=None)

    # Custom cooking notes for the specific scheduled day
    notes: str | None = Field(default=None)
"""
