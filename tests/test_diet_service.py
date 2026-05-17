from __future__ import annotations

import unittest
import importlib
from pathlib import Path
from uuid import uuid4
import tempfile

from fastapi.testclient import TestClient

import config
import database.db as db_module
from core.schemas import FeedbackRequest, UserPlanRequest
from services.diet_service import DietPlanService


class DietServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        db_path = Path(tempfile.gettempdir()) / f"diet_test_{uuid4().hex}.db"
        config.DB_PATH = db_path
        db_module.DB_PATH = db_path
        self.service = DietPlanService()
        app_module = importlib.import_module("app")
        app_module.service = self.service
        self.client = TestClient(app_module.app)

    def test_feedback_creates_different_plan_for_same_user(self) -> None:
        request = UserPlanRequest(
            name="Riya Singh",
            age=29,
            gender="female",
            height_cm=165,
            weight_kg=68,
            activity_level="moderate",
            goal="weight_loss",
            dietary_preference="vegetarian",
            allergies=[],
            health_conditions=["pcos"],
            disliked_foods=["bhindi"],
            budget_inr_per_month=7000,
            days=5,
        )
        first = self.service.create_plan(request)
        revised = self.service.submit_feedback(
            FeedbackRequest(
                name="Riya Singh",
                feedback="Breakfast felt repetitive and I was hungry by evening.",
                energy_level=2,
                satiety_level=2,
                adherence_level=3,
            )
        )
        self.assertNotEqual(first.plan_id, revised.plan_id)
        self.assertNotEqual(first.rendered_plan, revised.rendered_plan)

    def test_different_users_do_not_get_same_plan(self) -> None:
        first = self.service.create_plan(
            UserPlanRequest(
                name="Aman Verma",
                age=31,
                gender="male",
                height_cm=178,
                weight_kg=79,
                activity_level="active",
                goal="muscle_gain",
                dietary_preference="non_vegetarian",
                allergies=[],
                health_conditions=[],
                disliked_foods=[],
                budget_inr_per_month=9000,
                days=4,
            )
        )
        second = self.service.create_plan(
            UserPlanRequest(
                name="Neha Rao",
                age=27,
                gender="female",
                height_cm=160,
                weight_kg=58,
                activity_level="light",
                goal="maintenance",
                dietary_preference="vegetarian",
                allergies=[],
                health_conditions=[],
                disliked_foods=[],
                budget_inr_per_month=7000,
                days=4,
            )
        )
        self.assertNotEqual(first.rendered_plan, second.rendered_plan)

    def test_generated_plan_is_human_readable(self) -> None:
        plan = self.service.create_plan(
            UserPlanRequest(
                name="Kabir Das",
                age=35,
                gender="male",
                height_cm=172,
                weight_kg=74,
                activity_level="moderate",
                goal="maintenance",
                dietary_preference="eggetarian",
                allergies=["peanut"],
                health_conditions=["high_cholesterol"],
                disliked_foods=[],
                budget_inr_per_month=9000,
                days=3,
            )
        )
        self.assertIn("Diet Plan for Kabir Das", plan.rendered_plan)
        self.assertTrue(plan.days[0].breakfast.foods)

    def test_api_create_feedback_and_download_flow(self) -> None:
        create_response = self.client.post(
            "/plans",
            json={
                "name": "Riya Singh",
                "age": 29,
                "gender": "female",
                "height_cm": 165,
                "weight_kg": 68,
                "activity_level": "moderate",
                "goal": "weight_loss",
                "dietary_preference": "vegetarian",
                "allergies": [],
                "health_conditions": ["pcos"],
                "disliked_foods": ["bhindi"],
                "budget_inr_per_month": 7000,
                "days": 5,
            },
        )
        self.assertEqual(create_response.status_code, 200)
        created_plan = create_response.json()
        self.assertIn("plan_id", created_plan)

        latest_response = self.client.get("/users/latest-plan", params={"name": "Riya Singh"})
        self.assertEqual(latest_response.status_code, 200)
        self.assertEqual(latest_response.json()["plan_id"], created_plan["plan_id"])

        feedback_response = self.client.post(
            "/feedback",
            json={
                "name": "Riya Singh",
                "feedback": "Breakfast felt repetitive and I was hungry by evening.",
                "energy_level": 2,
                "satiety_level": 2,
                "adherence_level": 3,
            },
        )
        self.assertEqual(feedback_response.status_code, 200)
        self.assertNotEqual(feedback_response.json()["plan_id"], created_plan["plan_id"])

        download_response = self.client.get(f"/plans/{created_plan['plan_id']}/download")
        self.assertEqual(download_response.status_code, 200)
        self.assertEqual(download_response.headers["content-type"], "application/pdf")

    def test_allergy_tags_are_respected_in_generated_plan(self) -> None:
        response = self.client.post(
            "/plans",
            json={
                "name": "Sara Khan",
                "age": 24,
                "gender": "female",
                "height_cm": 168,
                "weight_kg": 62,
                "activity_level": "very_active",
                "goal": "muscle_gain",
                "dietary_preference": "vegan",
                "allergies": ["soy", "tree nut"],
                "health_conditions": [],
                "disliked_foods": ["quinoa"],
                "budget_inr_per_month": 12000,
                "days": 4,
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        serialized = str(payload).lower()
        self.assertNotIn("tofu", serialized)
        self.assertNotIn("almond", serialized)

    def test_constrained_weight_loss_profile_still_generates_plan(self) -> None:
        response = self.client.post(
            "/plans",
            json={
                "name": "Pooja Menon",
                "age": 46,
                "gender": "female",
                "height_cm": 162,
                "weight_kg": 71,
                "activity_level": "sedentary",
                "goal": "weight_loss",
                "dietary_preference": "eggetarian",
                "allergies": [],
                "health_conditions": ["pcos", "high_cholesterol"],
                "disliked_foods": ["paneer"],
                "budget_inr_per_month": 7500,
                "days": 4,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["days"][0]["protein_g"], 80)

    def test_low_budget_profile_gets_best_effort_plan_instead_of_error(self) -> None:
        response = self.client.post(
            "/plans",
            json={
                "name": "Budget Friendly",
                "age": 29,
                "gender": "female",
                "height_cm": 165,
                "weight_kg": 68,
                "activity_level": "moderate",
                "goal": "weight_loss",
                "dietary_preference": "vegetarian",
                "allergies": [],
                "health_conditions": ["pcos"],
                "disliked_foods": ["bhindi"],
                "budget_inr_per_month": 5000,
                "days": 5,
            },
        )
        self.assertEqual(response.status_code, 200)
        plan_notes = " ".join(response.json()["summary"]["plan_notes"]).lower()
        self.assertIn("budget is quite tight", plan_notes)

    def test_notes_influence_breakfast_style_and_snack_variety(self) -> None:
        plan = self.service.create_plan(
            UserPlanRequest(
                name="Nikhil Rao",
                age=30,
                gender="male",
                height_cm=175,
                weight_kg=74,
                activity_level="moderate",
                goal="maintenance",
                dietary_preference="vegetarian",
                allergies=[],
                health_conditions=[],
                disliked_foods=[],
                budget_inr_per_month=8000,
                days=5,
                notes="prefer south indian breakfasts and more variety in snacks",
            )
        )
        breakfasts = " ".join(day.breakfast.name.lower() for day in plan.days)
        snacks = [snack.name for day in plan.days for snack in day.snacks]
        self.assertTrue(any(word in breakfasts for word in ["idli", "upma", "poha", "dosa"]))
        self.assertGreaterEqual(len(set(snacks)), 4)

    def test_downloaded_pdf_has_structured_pdf_bytes(self) -> None:
        plan = self.service.create_plan(
            UserPlanRequest(
                name="PDF User",
                age=28,
                gender="female",
                height_cm=164,
                weight_kg=61,
                activity_level="light",
                goal="maintenance",
                dietary_preference="vegetarian",
                allergies=[],
                health_conditions=[],
                disliked_foods=[],
                budget_inr_per_month=7000,
                days=4,
            )
        )
        filename, pdf_bytes = self.service.download_plan_pdf(plan.plan_id)
        self.assertTrue(filename.endswith(".pdf"))
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
