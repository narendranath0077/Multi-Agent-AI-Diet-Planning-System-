from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class NutritionTargets:
    bmi: float
    bmi_category: str
    target_calories: int
    protein_target_g: float
    daily_budget_inr: float | None
    medical_focus: list[str] = field(default_factory=list)
    plan_notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class GenerationState:
    user_id: int
    revision: int
    feedback_applied: bool
    prior_plan_signatures: set[str] = field(default_factory=set)
    prior_meal_names: set[str] = field(default_factory=set)
    global_plan_signatures: set[str] = field(default_factory=set)
