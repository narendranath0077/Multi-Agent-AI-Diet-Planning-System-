from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


def _normalize_token(value: str) -> str:
    return "_".join(value.strip().lower().replace("-", " ").split())


class UserPlanRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    age: int = Field(ge=13, le=100)
    gender: Literal["male", "female", "other"]
    height_cm: float = Field(ge=120, le=230)
    weight_kg: float = Field(ge=30, le=250)
    activity_level: Literal["sedentary", "light", "moderate", "active", "very_active"]
    goal: Literal["weight_loss", "maintenance", "muscle_gain"]
    dietary_preference: Literal["vegetarian", "eggetarian", "vegan", "non_vegetarian"]
    allergies: list[str] = Field(default_factory=list)
    health_conditions: list[str] = Field(default_factory=list)
    disliked_foods: list[str] = Field(default_factory=list)
    budget_inr_per_month: float | None = Field(default=None, ge=1200, le=60000)
    days: int = Field(default=7, ge=3, le=10)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("allergies", "health_conditions", "disliked_foods")
    @classmethod
    def normalize_list(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for value in values:
            normalized = _normalize_token(value)
            if normalized and normalized not in seen:
                cleaned.append(normalized)
                seen.add(normalized)
        return cleaned


class FeedbackRequest(BaseModel):
    user_id: int | None = Field(default=None, ge=1)
    name: str | None = Field(default=None, min_length=2, max_length=80)
    feedback: str = Field(min_length=5, max_length=1000)
    energy_level: int | None = Field(default=None, ge=1, le=5)
    satiety_level: int | None = Field(default=None, ge=1, le=5)
    adherence_level: int | None = Field(default=None, ge=1, le=5)
    weight_change_kg: float | None = Field(default=None, ge=-20, le=20)

    @field_validator("name")
    @classmethod
    def normalize_optional_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return " ".join(value.split())


class FoodPortion(BaseModel):
    name: str
    portion: str
    calories: int
    protein_g: float
    carbs_g: float
    fats_g: float
    cost_inr: float


class MealPlan(BaseModel):
    meal_type: str
    name: str
    foods: list[FoodPortion]
    calories: int
    protein_g: float
    carbs_g: float
    fats_g: float
    cost_inr: float
    guidance: str


class DayPlan(BaseModel):
    day_index: int
    breakfast: MealPlan
    lunch: MealPlan
    dinner: MealPlan
    snacks: list[MealPlan]
    calories: int
    protein_g: float
    carbs_g: float
    fats_g: float
    cost_inr: float


class PlanSummary(BaseModel):
    bmi: float
    bmi_category: str
    target_calories: int
    daily_budget_inr: float | None
    protein_target_g: float
    medical_focus: list[str]
    plan_notes: list[str]


class DietPlanResponse(BaseModel):
    plan_id: int
    user_id: int
    user_name: str
    revision: int
    generated_at: str
    feedback_applied: bool
    summary: PlanSummary
    days: list[DayPlan]
    rendered_plan: str


class StoredFeedback(BaseModel):
    id: int
    user_id: int
    plan_id: int
    feedback: str
    created_at: str
