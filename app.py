from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, Response

from config import APP_TITLE
from core.llms import render_plan_html
from core.schemas import DietPlanResponse, FeedbackRequest, UserPlanRequest
from services.diet_service import DietPlanService

app = FastAPI(title=APP_TITLE, version="1.0.0")
service = DietPlanService()


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Diet planning API is running"}


@app.post("/plans", response_model=DietPlanResponse)
def create_plan(request: UserPlanRequest) -> DietPlanResponse:
    try:
        return service.create_plan(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/plans/{plan_id}", response_model=DietPlanResponse)
def get_plan(plan_id: int) -> DietPlanResponse:
    return service.get_plan_response(plan_id)


@app.get("/plans/{plan_id}/view", response_class=HTMLResponse)
def view_plan(plan_id: int) -> HTMLResponse:
    plan = service.get_plan_response(plan_id)
    return HTMLResponse(render_plan_html(plan))


@app.get("/users/latest-plan", response_model=DietPlanResponse)
def latest_plan(user_id: int | None = Query(default=None), name: str | None = Query(default=None)) -> DietPlanResponse:
    return service.get_latest_plan_for_user(user_id=user_id, name=name)


@app.post("/feedback", response_model=DietPlanResponse)
def submit_feedback(request: FeedbackRequest) -> DietPlanResponse:
    try:
        return service.submit_feedback(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/plans/{plan_id}/download")
def download_plan(plan_id: int) -> Response:
    filename, pdf_bytes = service.download_plan_pdf(plan_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
