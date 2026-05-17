from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from itertools import product
from collections import Counter
from typing import Iterable

from config import (
    ACTIVITY_FACTORS,
    CALORIE_TOLERANCE,
    GOAL_CALORIE_ADJUSTMENT,
    GOAL_PROTEIN_FACTOR,
    MAX_GENERATION_ATTEMPTS,
    MEAL_SPLITS,
)
from core.llms import render_plan_text
from core.schemas import DayPlan, DietPlanResponse, FoodPortion, MealPlan, PlanSummary, UserPlanRequest
from core.state import GenerationState, NutritionTargets
from database.db import get_all_plan_signatures, get_latest_plan_for_user, get_plan_history
from services.catalog import (
    ALL_FOODS,
    BREAKFAST_BASES,
    BREAKFAST_PROTEINS,
    FRUITS,
    GRAINS,
    MEDICAL_RULES,
    PROTEINS,
    SIDES,
    SNACKS,
    TOPPERS,
    VEGGIES,
    Food,
)

ALLERGY_TAG_ALIASES = {
    "milk": "dairy",
    "curd": "dairy",
    "yogurt": "dairy",
    "yoghurt": "dairy",
    "cheese": "dairy",
    "paneer": "dairy",
    "soybean": "soy",
    "tree_nut": "tree_nut",
    "nuts": "tree_nut",
    "nut": "tree_nut",
    "egg": "egg",
    "eggs": "egg",
    "fish": "fish",
    "gluten": "gluten",
}

PREFERENCE_KEYWORDS = {
    "south indian": {"idli", "dosa", "upma", "sambar", "poha"},
    "north indian": {"roti", "rajma", "chole", "paneer"},
    "high protein": {"protein"},
    "light dinner": {"light_dinner"},
    "less dairy": {"less_dairy"},
    "more variety": {"variety"},
    "less spicy": {"less_spicy"},
}


@dataclass(slots=True)
class MealCandidate:
    meal_type: str
    name: str
    foods: list[Food]
    guidance: str
    calories: int = field(init=False)
    protein_g: float = field(init=False)
    carbs_g: float = field(init=False)
    fats_g: float = field(init=False)
    cost_inr: float = field(init=False)

    def __post_init__(self) -> None:
        self.calories = sum(food.calories for food in self.foods)
        self.protein_g = round(sum(food.protein_g for food in self.foods), 1)
        self.carbs_g = round(sum(food.carbs_g for food in self.foods), 1)
        self.fats_g = round(sum(food.fats_g for food in self.foods), 1)
        self.cost_inr = round(sum(food.cost_inr for food in self.foods) * 0.72, 1)

    def to_schema(self) -> MealPlan:
        return MealPlan(
            meal_type=self.meal_type,
            name=self.name,
            foods=[
                FoodPortion(
                    name=food.name,
                    portion=food.portion,
                    calories=food.calories,
                    protein_g=food.protein_g,
                    carbs_g=food.carbs_g,
                    fats_g=food.fats_g,
                    cost_inr=round(food.cost_inr * 0.72, 1),
                )
                for food in self.foods
            ],
            calories=self.calories,
            protein_g=self.protein_g,
            carbs_g=self.carbs_g,
            fats_g=self.fats_g,
            cost_inr=self.cost_inr,
            guidance=self.guidance,
        )


class DietPlanningAgent:
    def generate_plan(self, user_row, request: UserPlanRequest, feedback_rows) -> DietPlanResponse:
        state = self._build_state(user_row, feedback_rows)
        targets = self._targets(request)
        feedback_summary = " ".join(row["feedback"] for row in feedback_rows).lower()
        preference_text = " ".join(part for part in [request.notes or "", feedback_summary] if part).lower()
        last_error: ValueError | None = None

        for attempt in range(MAX_GENERATION_ATTEMPTS):
            plan = self._build_plan(request, targets, state, feedback_summary, preference_text, attempt)
            signature = self.plan_signature(plan)
            if signature in state.global_plan_signatures or signature in state.prior_plan_signatures:
                continue
            try:
                self._validate_plan(plan, request, targets)
            except ValueError as exc:
                last_error = exc
                continue
            return plan

        if last_error is not None:
            raise ValueError(f"Could not generate a valid diet plan after {MAX_GENERATION_ATTEMPTS} attempts: {last_error}")
        raise ValueError("Could not generate a unique diet plan. Increase meal diversity or attempts.")

    def plan_signature(self, plan: DietPlanResponse) -> str:
        names = [
            meal.name
            for day in plan.days
            for meal in [day.breakfast, day.lunch, day.dinner, *day.snacks]
        ]
        return hashlib.sha256("|".join(names).encode("utf-8")).hexdigest()

    def _build_state(self, user_row, feedback_rows) -> GenerationState:
        history = get_plan_history(user_row["id"])
        latest = get_latest_plan_for_user(user_row["id"])
        prior_signatures = {row["plan_signature"] for row in history}
        prior_meal_names: set[str] = set()
        for row in history:
            payload = json.loads(row["plan_json"])
            for day in payload["days"]:
                prior_meal_names.update([day["breakfast"]["name"], day["lunch"]["name"], day["dinner"]["name"]])
                prior_meal_names.update(snack["name"] for snack in day["snacks"])
        return GenerationState(
            user_id=user_row["id"],
            revision=(latest["revision"] + 1) if latest else 1,
            feedback_applied=bool(feedback_rows),
            prior_plan_signatures=prior_signatures,
            prior_meal_names=prior_meal_names,
            global_plan_signatures=get_all_plan_signatures(),
        )

    def _targets(self, request: UserPlanRequest) -> NutritionTargets:
        height_m = request.height_cm / 100
        bmi = round(request.weight_kg / (height_m * height_m), 1)
        bmi_category = "underweight" if bmi < 18.5 else "normal" if bmi < 25 else "overweight" if bmi < 30 else "obese"

        bmr = 10 * request.weight_kg + 6.25 * request.height_cm - 5 * request.age
        bmr += 5 if request.gender == "male" else -161 if request.gender == "female" else -78
        calories = int(bmr * ACTIVITY_FACTORS[request.activity_level] + GOAL_CALORIE_ADJUSTMENT[request.goal])
        calories = max(calories, 1500)
        protein_target = round(min(request.weight_kg * GOAL_PROTEIN_FACTOR[request.goal], calories * 0.28 / 4), 1)
        daily_budget = round(request.budget_inr_per_month / 30, 1) if request.budget_inr_per_month else None
        recommended_budget = round(calories * 0.105, 1)

        medical_focus: list[str] = []
        plan_notes = ["Meals rotate by revision and feedback so plans stay dynamic."]
        if daily_budget is not None and daily_budget < recommended_budget:
            plan_notes.append(
                f"Your stated budget is quite tight for a {calories} kcal plan, so the plan may run closer to INR {recommended_budget:.0f} per day."
            )
        for condition in request.health_conditions:
            rule = MEDICAL_RULES.get(condition)
            if rule:
                medical_focus.append(condition)
                plan_notes.extend(rule["notes"])
        return NutritionTargets(
            bmi=bmi,
            bmi_category=bmi_category,
            target_calories=calories,
            protein_target_g=protein_target,
            daily_budget_inr=daily_budget,
            medical_focus=medical_focus,
            plan_notes=plan_notes,
        )

    def _build_plan(
        self,
        request: UserPlanRequest,
        targets: NutritionTargets,
        state: GenerationState,
        feedback_summary: str,
        preference_text: str,
        attempt: int,
    ) -> DietPlanResponse:
        seed_payload = {
            "name": request.name.lower(),
            "goal": request.goal,
            "revision": state.revision,
            "feedback": feedback_summary,
            "attempt": attempt,
        }
        seed = int(hashlib.sha256(json.dumps(seed_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16], 16)
        rng = random.Random(seed)

        breakfasts = self._breakfast_candidates(request, feedback_summary)
        lunches = self._main_meal_candidates(request, "lunch", feedback_summary)
        dinners = self._main_meal_candidates(request, "dinner", feedback_summary)
        snacks = self._snack_candidates(request, feedback_summary)

        used_names = set(state.prior_meal_names)
        usage_counts: Counter[str] = Counter()
        snack_usage_counts: Counter[str] = Counter()
        days: list[DayPlan] = []
        allow_core_reuse = targets.target_calories <= 1600
        for index in range(1, request.days + 1):
            breakfast = self._pick_candidate(
                breakfasts,
                targets.target_calories * MEAL_SPLITS["breakfast"],
                targets.protein_target_g * MEAL_SPLITS["breakfast"],
                used_names,
                rng,
                targets.daily_budget_inr * MEAL_SPLITS["breakfast"] if targets.daily_budget_inr else None,
                allow_reuse=allow_core_reuse,
                usage_counts=usage_counts,
                preference_text=preference_text,
                repeat_penalty=9.0,
            )
            lunch = self._pick_candidate(
                lunches,
                targets.target_calories * MEAL_SPLITS["lunch"],
                targets.protein_target_g * MEAL_SPLITS["lunch"],
                used_names,
                rng,
                targets.daily_budget_inr * MEAL_SPLITS["lunch"] if targets.daily_budget_inr else None,
                allow_reuse=allow_core_reuse,
                usage_counts=usage_counts,
                preference_text=preference_text,
                repeat_penalty=7.0,
            )
            dinner = self._pick_candidate(
                dinners,
                targets.target_calories * MEAL_SPLITS["dinner"],
                targets.protein_target_g * MEAL_SPLITS["dinner"],
                used_names,
                rng,
                targets.daily_budget_inr * MEAL_SPLITS["dinner"] if targets.daily_budget_inr else None,
                allow_reuse=allow_core_reuse,
                usage_counts=usage_counts,
                preference_text=preference_text,
                repeat_penalty=8.5,
            )
            snack_items = [
                self._pick_candidate(
                    snacks,
                    targets.target_calories * MEAL_SPLITS["snacks"],
                    targets.protein_target_g * MEAL_SPLITS["snacks"],
                    used_names,
                    rng,
                    targets.daily_budget_inr * MEAL_SPLITS["snacks"] if targets.daily_budget_inr else None,
                    allow_reuse=True,
                    usage_counts=usage_counts,
                    preference_text=preference_text,
                    repeat_penalty=16.0,
                    exclude_names=set(snack_usage_counts),
                )
            ]
            snack_usage_counts[snack_items[0].name] += 1
            day_meals = [breakfast, lunch, dinner, *snack_items]
            current_calories = sum(meal.calories for meal in day_meals)
            current_protein = sum(meal.protein_g for meal in day_meals)
            while len(snack_items) < 3 and (
                current_calories < targets.target_calories * 0.88
                or (current_protein < targets.protein_target_g * 0.9 and current_calories < targets.target_calories * 1.08)
            ):
                extra_snack = self._pick_candidate(
                    snacks,
                    max(targets.target_calories - current_calories, targets.target_calories * 0.06),
                    max(targets.protein_target_g - current_protein, targets.protein_target_g * 0.06),
                    used_names,
                    rng,
                    targets.daily_budget_inr * 0.08 if targets.daily_budget_inr else None,
                    allow_reuse=True,
                    usage_counts=usage_counts,
                    preference_text=preference_text,
                    repeat_penalty=18.0,
                    exclude_names={*snack_usage_counts.keys(), *(snack.name for snack in snack_items)},
                )
                snack_items.append(extra_snack)
                snack_usage_counts[extra_snack.name] += 1
                day_meals.append(extra_snack)
                current_calories = sum(meal.calories for meal in day_meals)
                current_protein = sum(meal.protein_g for meal in day_meals)
            days.append(
                DayPlan(
                    day_index=index,
                    breakfast=breakfast.to_schema(),
                    lunch=lunch.to_schema(),
                    dinner=dinner.to_schema(),
                    snacks=[snack.to_schema() for snack in snack_items],
                    calories=sum(meal.calories for meal in day_meals),
                    protein_g=round(sum(meal.protein_g for meal in day_meals), 1),
                    carbs_g=round(sum(meal.carbs_g for meal in day_meals), 1),
                    fats_g=round(sum(meal.fats_g for meal in day_meals), 1),
                    cost_inr=round(sum(meal.cost_inr for meal in day_meals), 1),
                )
            )

        plan = DietPlanResponse(
            plan_id=0,
            user_id=state.user_id,
            user_name=request.name,
            revision=state.revision,
            generated_at="generated_on_save",
            feedback_applied=state.feedback_applied,
            summary=PlanSummary(
                bmi=targets.bmi,
                bmi_category=targets.bmi_category,
                target_calories=targets.target_calories,
                daily_budget_inr=targets.daily_budget_inr,
                protein_target_g=targets.protein_target_g,
                medical_focus=targets.medical_focus,
                plan_notes=targets.plan_notes,
            ),
            days=days,
            rendered_plan="",
        )
        return plan.model_copy(update={"rendered_plan": render_plan_text(plan)})

    def _pick_candidate(
        self,
        candidates: list[MealCandidate],
        target_calories: float,
        target_protein: float,
        used_names: set[str],
        rng: random.Random,
        target_cost: float | None,
        allow_reuse: bool = False,
        usage_counts: Counter[str] | None = None,
        preference_text: str = "",
        repeat_penalty: float = 10.0,
        exclude_names: set[str] | None = None,
    ) -> MealCandidate:
        usage_counts = usage_counts or Counter()
        exclude_names = exclude_names or set()
        ranked = sorted(
            (
                meal
                for meal in candidates
                if meal.name not in exclude_names or len(exclude_names) >= len(candidates)
            ),
            key=lambda meal: self._candidate_score(
                meal=meal,
                target_calories=target_calories,
                target_protein=target_protein,
                target_cost=target_cost,
                used_names=used_names,
                allow_reuse=allow_reuse,
                usage_count=usage_counts[meal.name],
                repeat_penalty=repeat_penalty,
                preference_text=preference_text,
                noise=rng.random(),
            ),
        )
        choice_pool = ranked[: max(3, min(6, len(ranked)))]
        choice = rng.choice(choice_pool)
        if not allow_reuse:
            used_names.add(choice.name)
        usage_counts[choice.name] += 1
        return choice

    def _candidate_score(
        self,
        meal: MealCandidate,
        target_calories: float,
        target_protein: float,
        target_cost: float | None,
        used_names: set[str],
        allow_reuse: bool,
        usage_count: int,
        repeat_penalty: float,
        preference_text: str,
        noise: float,
    ) -> tuple[float, float]:
        score = abs(meal.calories - target_calories) * 1.25
        score += abs(meal.protein_g - target_protein) * 11
        if target_cost is not None:
            score += abs(meal.cost_inr - target_cost) * 1.8
            if meal.cost_inr > target_cost:
                score += (meal.cost_inr - target_cost) * 2.4
        if not allow_reuse and meal.name in used_names:
            score += 40
        score += usage_count * repeat_penalty
        score -= self._preference_bonus(meal, preference_text)
        return score, noise

    def _validate_plan(self, plan: DietPlanResponse, request: UserPlanRequest, targets: NutritionTargets) -> None:
        avoid_keywords = set(request.allergies + request.disliked_foods)
        avoid_tags = self._avoid_tags(request.health_conditions)
        for day in plan.days:
            if abs(day.calories - targets.target_calories) > targets.target_calories * CALORIE_TOLERANCE:
                raise ValueError(f"Day {day.day_index} calories are outside tolerance")
            if day.protein_g < targets.protein_target_g * 0.82:
                raise ValueError(f"Day {day.day_index} protein is too low")
            budget_limit = self._budget_limit(targets)
            if budget_limit is not None and day.cost_inr > budget_limit:
                raise ValueError(f"Day {day.day_index} exceeds budget")
            for meal in [day.breakfast, day.lunch, day.dinner, *day.snacks]:
                if any(keyword in meal.name.lower() for keyword in avoid_keywords):
                    raise ValueError(f"Meal {meal.name} violates allergy/dislike rule")
                for food in meal.foods:
                    source = self._find_food(food.name)
                    if any(keyword in food.name.lower() for keyword in avoid_keywords) or source.tags & avoid_tags:
                        raise ValueError(f"Food {food.name} violates diet rules")

    def _breakfast_candidates(self, request: UserPlanRequest, feedback_summary: str) -> list[MealCandidate]:
        guidance = "Eat breakfast within 90 minutes of waking and hydrate alongside it."
        if "bored" in feedback_summary or "same" in feedback_summary:
            guidance = "This breakfast changes flavor and texture from the previous plan."
        return [
            MealCandidate(
                "breakfast",
                f"{base.name} with {protein.name.lower()} and {fruit.name.lower()}",
                [base, protein, fruit, topper],
                guidance,
            )
            for base, protein, fruit, topper in product(
                self._filtered(BREAKFAST_BASES, request),
                self._filtered(BREAKFAST_PROTEINS, request),
                self._filtered(FRUITS, request),
                self._filtered(TOPPERS, request),
            )
        ]

    def _main_meal_candidates(self, request: UserPlanRequest, meal_type: str, feedback_summary: str) -> list[MealCandidate]:
        candidates: list[MealCandidate] = []
        lighter = meal_type == "dinner"
        for grain, protein, veg, side in product(
            self._filtered(GRAINS, request),
            self._filtered(PROTEINS, request),
            self._filtered(VEGGIES, request),
            self._filtered(SIDES, request),
        ):
            if lighter and grain.name == "Brown rice":
                continue
            guidance = "Keep this meal slow-paced and finish with a short walk if possible."
            if "hungry" in feedback_summary or "low energy" in feedback_summary:
                guidance = "This meal leans on steady carbs and stronger protein to improve fullness."
            candidates.append(
                MealCandidate(
                    meal_type,
                    f"{protein.name} with {grain.name.lower()}, {veg.name.lower()}, and {side.name.lower()}",
                    [grain, protein, veg, side],
                    guidance,
                )
            )
            if request.goal == "weight_loss":
                candidates.append(
                    MealCandidate(
                        meal_type,
                        f"{protein.name} with {veg.name.lower()} and {side.name.lower()}",
                        [protein, veg, side],
                        "This lighter plate trims calories while keeping protein and vegetables high.",
                    )
                )
        return candidates

    def _snack_candidates(self, request: UserPlanRequest, feedback_summary: str) -> list[MealCandidate]:
        candidates = [
            MealCandidate("snack", snack.name, [snack], "Use this between major meals instead of skipping and overeating later.")
            for snack in self._filtered(SNACKS, request)
        ]
        for snack, fruit in product(self._filtered(SNACKS, request), self._filtered(FRUITS, request)):
            guidance = "Pairing snack protein with fruit supports satiety without making the plan feel restrictive."
            if "craving" in feedback_summary:
                guidance = "This snack pairing is chosen to help with cravings using more protein and volume."
            candidates.append(MealCandidate("snack", f"{snack.name} with {fruit.name.lower()}", [snack, fruit], guidance))
        return candidates

    def _preference_bonus(self, meal: MealCandidate, preference_text: str) -> float:
        if not preference_text:
            return 0.0

        normalized = preference_text.lower()
        bonus = 0.0
        meal_text = self._normalize_name(meal.name)
        meal_tags = {tag for food in meal.foods for tag in food.tags}

        if "high protein" in normalized:
            bonus += min(meal.protein_g, 30) * 0.7
        if "light dinner" in normalized and meal.meal_type == "dinner" and meal.calories <= 420:
            bonus += 8
        if "less dairy" in normalized and "dairy" in meal_tags:
            bonus -= 18
        if "more variety" in normalized:
            bonus += len({food.name for food in meal.foods}) * 1.4

        for phrase, keywords in PREFERENCE_KEYWORDS.items():
            if phrase not in normalized or phrase in {"high protein", "light dinner", "less dairy", "more variety"}:
                continue
            if any(keyword.replace(" ", "_") in meal_text for keyword in keywords):
                bonus += 10

        if "breakfast" in normalized and meal.meal_type == "breakfast":
            bonus += 4
        if "snack" in normalized and meal.meal_type == "snack":
            bonus += 3
        return bonus

    def _filtered(self, foods: Iterable[Food], request: UserPlanRequest) -> list[Food]:
        avoid_keywords = set(request.allergies + request.disliked_foods)
        avoid_tags = self._avoid_tags(request.health_conditions) | self._preference_avoid_tags(request)
        result = []
        for food in foods:
            if request.dietary_preference not in food.diets:
                continue
            normalized_name = self._normalize_name(food.name)
            if any(keyword in normalized_name for keyword in avoid_keywords):
                continue
            if food.tags & avoid_tags:
                continue
            result.append(food)
        if not result:
            raise ValueError(f"No foods available after filtering for {request.dietary_preference}.")
        return result

    def _avoid_tags(self, conditions: list[str]) -> set[str]:
        tags: set[str] = set()
        for condition in conditions:
            tags |= MEDICAL_RULES.get(condition, {}).get("avoid_tags", set())
        return tags

    def _preference_avoid_tags(self, request: UserPlanRequest) -> set[str]:
        tags: set[str] = set()
        for item in [*request.allergies, *request.disliked_foods]:
            tags.add(item)
            alias = ALLERGY_TAG_ALIASES.get(item)
            if alias:
                tags.add(alias)
        return tags

    def _normalize_name(self, value: str) -> str:
        return "_".join(value.strip().lower().replace("-", " ").split())

    def _find_food(self, name: str) -> Food:
        for food in ALL_FOODS:
            if food.name == name:
                return food
        raise KeyError(name)

    def _budget_limit(self, targets: NutritionTargets) -> float | None:
        if targets.daily_budget_inr is None:
            return None
        practical_minimum = targets.target_calories * 0.105
        if targets.daily_budget_inr < practical_minimum:
            return None
        return targets.daily_budget_inr * 1.2
