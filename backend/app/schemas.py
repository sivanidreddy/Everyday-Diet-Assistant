from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class RoutineEntry(StrictModel):
    time: str = Field(max_length=40)
    title: str = Field(max_length=100)
    details: str = Field(max_length=1000)

class Profile(StrictModel):
    name: str = Field(default='', max_length=80)
    allergies: list[str] = Field(default_factory=list, max_length=30)
    intolerances: list[str] = Field(default_factory=list, max_length=30)
    avoid: list[str] = Field(default_factory=list, max_length=50)
    likes: list[str] = Field(default_factory=list, max_length=50)
    vegetarian: bool = False
    cooking_minutes: int = Field(default=30, ge=5, le=180)
    household_size: int = Field(default=1, ge=1, le=12)
    equipment: str = Field(default='', max_length=300)
    goals: str = Field(default='', max_length=1000)
    clinician_constraints: str = Field(default='', max_length=1000)
    confirmed: bool = False
    stores: dict[str, str] = Field(default_factory=dict)
    health_notes: str = Field(default='', max_length=2000)
    medication_notes: str = Field(default='', max_length=1000)
    routine: list[RoutineEntry] = Field(default_factory=list, max_length=20)
    routine_source: str = Field(default='', max_length=500)
    routine_reviewed: bool = False
    open_questions: list[str] = Field(default_factory=list, max_length=20)
    preparation_notes: str = Field(default='', max_length=1000)
    pantry_demo: bool = False
    preferred_meals: dict[Literal['breakfast','lunch','dinner'], str] = Field(default_factory=dict)
    daily_supplies: dict[str, float] = Field(default_factory=dict, max_length=20)

class Command(StrictModel):
    request_id: str = Field(min_length=8, max_length=100)
    expected_revision: int = Field(ge=0)
    operation: Literal['profile','pantry','plan','replace','purchase','cook','eat','store','aisle','prep','undo']
    arguments: dict = Field(default_factory=dict)

class PantryInput(StrictModel):
    ingredient_id: str
    quantity: float = Field(ge=0, le=1000000, allow_inf_nan=False)

class PurchaseInput(PantryInput):
    quantity: float = Field(gt=0, le=1000000, allow_inf_nan=False)

class PlanInput(StrictModel):
    days: int = Field(default=3, ge=1, le=3)
    start_date: str | None = None
    recipe_ids: list[str] = Field(default_factory=list, max_length=9)

class ReplaceInput(StrictModel):
    meal_id: str
    recipe_id: str | None = None
    max_minutes: int | None = Field(default=None, ge=5, le=180)
    missing_ingredient: str | None = None

class MealInput(StrictModel):
    meal_id: str

class EatInput(StrictModel):
    meal_id: str | None = None
    description: str = Field(default='', max_length=500)

class StoreInput(StrictModel):
    store: str
    ingredient_id: str | None = None

class AisleInput(StrictModel):
    ingredient_id: str
    store: str
    product: str = Field(min_length=1, max_length=150)
    aisle: str = Field(min_length=1, max_length=40)
    source: str = Field(min_length=1, max_length=300)
    checked_on: str

class PrepInput(StrictModel):
    meal_id: str
    done: bool

class ChatInput(StrictModel):
    message: str = Field(min_length=1, max_length=4000)
    request_id: str = Field(min_length=8, max_length=100)
    expected_revision: int = Field(ge=0)

class ResearchInput(StrictModel):
    query: str = Field(min_length=1,max_length=2000)

class PantryQuery(StrictModel):
    ingredient_id: str | None = None

class Decision(StrictModel):
    tool: Literal['create_plan','replace_meal','record_purchase','set_pantry','log_meal','assign_store','mark_cooked','read_pantry','search_research','read_plan','read_profile','clarify','help']
    arguments: dict = Field(default_factory=dict)
    question: str = Field(default='',max_length=400)
