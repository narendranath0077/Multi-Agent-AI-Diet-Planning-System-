from __future__ import annotations

import json

from fastapi import HTTPException

from core.schemas import DietPlanResponse, FeedbackRequest, UserPlanRequest
from database.db import (
    get_feedback_for_user,
    get_latest_plan_for_user,
    get_plan,
    get_user_by_ref,
    init_db,
    save_feedback,
    save_plan,
    update_plan_payload,
    upsert_user,
)
from diet_agent import DietPlanningAgent
from services.pdf_utils import build_plan_pdf


class DietPlanService:
    def __init__(self) -> None:
        init_db()
        self.agent = DietPlanningAgent()

    def create_plan(self, request: UserPlanRequest) -> DietPlanResponse:
        user_row = upsert_user(request.model_dump())
        feedback_rows = get_feedback_for_user(user_row["id"])
        response = self.agent.generate_plan(user_row=user_row, request=request, feedback_rows=feedback_rows)
        plan_id = save_plan(
            user_id=response.user_id,
            revision=response.revision,
            request_snapshot=request.model_dump(),
            rendered_plan=response.rendered_plan,
            plan_signature=self.agent.plan_signature(response),
            plan_payload=response.model_dump(),
            feedback_applied=response.feedback_applied,
        )
        stored_response = response.model_copy(update={"plan_id": plan_id})
        update_plan_payload(plan_id, stored_response.model_dump())
        return stored_response

    def submit_feedback(self, request: FeedbackRequest) -> DietPlanResponse:
        user_row = get_user_by_ref(user_id=request.user_id, name=request.name)
        if user_row is None:
            raise HTTPException(status_code=404, detail="User not found")

        latest_plan = get_latest_plan_for_user(user_row["id"])
        if latest_plan is None:
            raise HTTPException(status_code=404, detail="No plan found for this user")

        save_feedback(
            user_id=user_row["id"],
            plan_id=latest_plan["id"],
            feedback=request.feedback,
            energy_level=request.energy_level,
            satiety_level=request.satiety_level,
            adherence_level=request.adherence_level,
            weight_change_kg=request.weight_change_kg,
        )

        latest_request = UserPlanRequest(**json.loads(latest_plan["request_snapshot_json"]))
        feedback_rows = get_feedback_for_user(user_row["id"])
        response = self.agent.generate_plan(user_row=user_row, request=latest_request, feedback_rows=feedback_rows)
        plan_id = save_plan(
            user_id=response.user_id,
            revision=response.revision,
            request_snapshot=latest_request.model_dump(),
            rendered_plan=response.rendered_plan,
            plan_signature=self.agent.plan_signature(response),
            plan_payload=response.model_dump(),
            feedback_applied=True,
        )
        stored_response = response.model_copy(update={"plan_id": plan_id, "feedback_applied": True})
        update_plan_payload(plan_id, stored_response.model_dump())
        return stored_response

    def get_plan_response(self, plan_id: int) -> DietPlanResponse:
        plan_row = get_plan(plan_id)
        if plan_row is None:
            raise HTTPException(status_code=404, detail="Plan not found")
        return DietPlanResponse(**json.loads(plan_row["plan_json"]))

    def get_latest_plan_for_user(self, user_id: int | None = None, name: str | None = None) -> DietPlanResponse:
        user_row = get_user_by_ref(user_id=user_id, name=name)
        if user_row is None:
            raise HTTPException(status_code=404, detail="User not found")
        plan_row = get_latest_plan_for_user(user_row["id"])
        if plan_row is None:
            raise HTTPException(status_code=404, detail="Plan not found")
        return DietPlanResponse(**json.loads(plan_row["plan_json"]))

    def download_plan_pdf(self, plan_id: int) -> tuple[str, bytes]:
        plan = self.get_plan_response(plan_id)
        filename = f"diet-plan-{plan.user_name.lower().replace(' ', '-')}-rev-{plan.revision}.pdf"
        return filename, build_plan_pdf(plan)
