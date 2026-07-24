from pydantic import BaseModel


class OCRIngredient(BaseModel):
    quantity: float | int | None = None
    unit: str = ""
    name: str


class OCRRecipeResponse(BaseModel):
    title: str
    description: str | None = None
    prep_time_minutes: int | None = None
    cook_time_minutes: int | None = None
    servings: int | None = None
    calories_per_serving: int | None = None
    ingredients: list[OCRIngredient] = []
    instructions: list[str] = []


class CalorieRequest(BaseModel):
    title: str
    ingredients: list[str]
    servings: int | None = None


class CalorieResponse(BaseModel):
    calories_per_serving: int | None = None
