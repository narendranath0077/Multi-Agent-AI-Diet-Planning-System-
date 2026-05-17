from __future__ import annotations

import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("DIET_API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Diet Planner", page_icon=":green_salad:", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --sand: #f6efe4;
        --paper: #fffaf2;
        --panel: #fffdf9;
        --ink: #1f2933;
        --muted: #66788a;
        --accent: #bf5a24;
        --accent-soft: #f3dfcf;
        --line: #e5d3bf;
    }
    .stApp {
        background:
            radial-gradient(circle at top right, rgba(191, 90, 36, 0.10), transparent 24%),
            linear-gradient(180deg, #fbf6ef 0%, #f3ece2 100%);
    }
    .hero {
        background: linear-gradient(135deg, rgba(255, 248, 236, 0.97), rgba(244, 220, 202, 0.95));
        border: 1px solid var(--line);
        border-radius: 28px;
        padding: 28px 30px;
        margin-bottom: 18px;
    }
    .hero-kicker {
        color: var(--accent);
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.14em;
    }
    .hero-title {
        color: var(--ink);
        font-size: 2.4rem;
        line-height: 1.05;
        font-weight: 800;
        margin: 0.45rem 0;
    }
    .hero-copy {
        color: var(--muted);
        font-size: 1rem;
        max-width: 760px;
    }
    .section-card {
        background: rgba(255, 253, 248, 0.9);
        border: 1px solid var(--line);
        border-radius: 24px;
        padding: 18px 20px 8px;
        margin-bottom: 16px;
    }
    .mini-label {
        color: var(--accent);
        text-transform: uppercase;
        letter-spacing: .12em;
        font-size: .72rem;
        font-weight: 700;
        margin-bottom: .4rem;
    }
    .plan-shell {
        background: rgba(255, 253, 248, 0.88);
        border: 1px solid var(--line);
        border-radius: 26px;
        padding: 18px;
        margin-top: 14px;
    }
    .plan-meal {
        background: white;
        border: 1px solid #eadcca;
        border-radius: 18px;
        padding: 14px 16px;
        margin: 10px 0;
    }
    .plan-type {
        color: var(--accent);
        text-transform: uppercase;
        font-size: .7rem;
        letter-spacing: .12em;
        font-weight: 700;
        margin-bottom: 6px;
    }
    .plan-name {
        color: var(--ink);
        font-size: 1.02rem;
        font-weight: 700;
        margin-bottom: 6px;
    }
    .plan-meta {
        color: var(--muted);
        font-size: .88rem;
        margin-bottom: 8px;
    }
    .food-line {
        color: var(--ink);
        font-size: .92rem;
        margin: 4px 0;
    }
    .guide {
        color: #5c4a3d;
        font-size: .88rem;
        border-top: 1px dashed #e5d3bf;
        margin-top: 8px;
        padding-top: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Agentic Nutrition Planner</div>
      <div class="hero-title">Build diet plans that feel usable, not generic.</div>
      <div class="hero-copy">
        Generate, review, refine, and download diet plans with calorie, protein, budget,
        allergy, dislike, and condition-aware logic.
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def show_api_error(response: requests.Response) -> None:
    try:
        payload = response.json()
    except ValueError:
        st.error(response.text)
        return
    detail = payload.get("detail")
    st.error(detail if isinstance(detail, str) else str(payload))


def post_json(path: str, payload: dict) -> dict | None:
    try:
        response = requests.post(f"{API_BASE_URL}{path}", json=payload, timeout=60)
    except requests.RequestException as exc:
        st.error(f"Could not reach the backend: {exc}")
        return None
    if response.ok:
        return response.json()
    show_api_error(response)
    return None


def render_plan(plan: dict) -> None:
    st.session_state["latest_plan"] = plan
    st.markdown('<div class="plan-shell">', unsafe_allow_html=True)
    top1, top2, top3, top4 = st.columns(4)
    top1.metric("Calories", f"{plan['summary']['target_calories']} kcal")
    top2.metric("Protein", f"{plan['summary']['protein_target_g']:.1f} g")
    top3.metric("BMI", f"{plan['summary']['bmi']:.1f}")
    budget_value = (
        f"INR {plan['summary']['daily_budget_inr']:.0f}"
        if plan["summary"]["daily_budget_inr"] is not None
        else "Flexible"
    )
    top4.metric("Daily Budget", budget_value)

    st.subheader(f"{plan['user_name']} • Revision {plan['revision']}")
    if plan["summary"]["plan_notes"]:
        for note in plan["summary"]["plan_notes"]:
            st.info(note)

    summary_tab, daily_tab, raw_tab = st.tabs(["Overview", "Daily Plan", "Rendered Text"])

    with summary_tab:
        st.markdown("### Plan Snapshot")
        for day in plan["days"]:
            st.markdown(
                f"**Day {day['day_index']}**: {day['calories']} kcal, "
                f"{day['protein_g']:.1f} g protein, INR {day['cost_inr']:.0f}"
            )

    with daily_tab:
        for day in plan["days"]:
            with st.expander(
                f"Day {day['day_index']} • {day['calories']} kcal • {day['protein_g']:.1f} g protein",
                expanded=day["day_index"] == 1,
            ):
                for meal in [day["breakfast"], day["lunch"], day["dinner"], *day["snacks"]]:
                    st.markdown(
                        f"""
                        <div class="plan-meal">
                          <div class="plan-type">{meal['meal_type']}</div>
                          <div class="plan-name">{meal['name']}</div>
                          <div class="plan-meta">{meal['calories']} kcal • Protein {meal['protein_g']:.1f} g • Cost INR {meal['cost_inr']:.0f}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                    for food in meal["foods"]:
                        st.markdown(
                            f"<div class='food-line'>• {food['name']} ({food['portion']}) — {food['calories']} kcal, Protein {food['protein_g']:.1f} g</div>",
                            unsafe_allow_html=True,
                        )
                    st.markdown(f"<div class='guide'>{meal['guidance']}</div></div>", unsafe_allow_html=True)

    with raw_tab:
        st.code(plan["rendered_plan"], language="text")

    action1, action2 = st.columns(2)
    action1.link_button("Open formatted plan view", f"{API_BASE_URL}/plans/{plan['plan_id']}/view", use_container_width=True)
    action2.link_button("Download PDF", f"{API_BASE_URL}/plans/{plan['plan_id']}/download", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


planner_col, preview_col = st.columns([1.05, 0.95], gap="large")

with planner_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="mini-label">Create Plan</div>', unsafe_allow_html=True)
    with st.form("create-plan"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name", placeholder="Aarav Sharma")
        age = c2.number_input("Age", min_value=13, max_value=100, value=28)

        c3, c4, c5 = st.columns(3)
        gender = c3.selectbox("Gender", ["male", "female", "other"])
        height_cm = c4.number_input("Height (cm)", min_value=120.0, max_value=230.0, value=170.0)
        weight_kg = c5.number_input("Weight (kg)", min_value=30.0, max_value=250.0, value=70.0)

        c6, c7, c8 = st.columns(3)
        activity_level = c6.selectbox("Activity", ["sedentary", "light", "moderate", "active", "very_active"])
        goal = c7.selectbox("Goal", ["weight_loss", "maintenance", "muscle_gain"])
        days = c8.slider("Plan days", min_value=3, max_value=10, value=7)

        dietary_preference = st.selectbox("Diet preference", ["vegetarian", "eggetarian", "vegan", "non_vegetarian"])

        c9, c10 = st.columns(2)
        allergies = c9.text_input("Allergies", placeholder="peanut, soy")
        dislikes = c10.text_input("Disliked foods", placeholder="bhindi, tofu")
        conditions = st.text_input("Health conditions", placeholder="diabetes, pcos")
        budget = st.number_input("Monthly budget in INR", min_value=0.0, value=7000.0, step=500.0)
        notes = st.text_area(
            "Preferences and notes",
            placeholder="Example: prefer South Indian breakfasts, lighter dinners, more variety in snacks.",
        )
        submitted = st.form_submit_button("Generate Plan", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if submitted:
        if not name.strip():
            st.error("Please enter a name before generating a plan.")
        else:
            payload = {
                "name": name,
                "age": age,
                "gender": gender,
                "height_cm": height_cm,
                "weight_kg": weight_kg,
                "activity_level": activity_level,
                "goal": goal,
                "dietary_preference": dietary_preference,
                "allergies": [item.strip() for item in allergies.split(",") if item.strip()],
                "health_conditions": [item.strip() for item in conditions.split(",") if item.strip()],
                "disliked_foods": [item.strip() for item in dislikes.split(",") if item.strip()],
                "budget_inr_per_month": budget or None,
                "days": days,
                "notes": notes or None,
            }
            plan = post_json("/plans", payload)
            if plan is not None:
                st.session_state["latest_plan"] = plan

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="mini-label">Refine Plan</div>', unsafe_allow_html=True)
    with st.form("feedback"):
        feedback_name = st.text_input("Existing user name", placeholder="Aarav Sharma")
        feedback_text = st.text_area(
            "Feedback",
            placeholder="Example: breakfast felt repetitive, I want more South Indian meals, and evening hunger is still high.",
        )
        f1, f2, f3 = st.columns(3)
        energy_level = f1.slider("Energy", 1, 5, 3)
        satiety_level = f2.slider("Satiety", 1, 5, 3)
        adherence_level = f3.slider("Adherence", 1, 5, 3)
        feedback_submit = st.form_submit_button("Apply Feedback", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if feedback_submit:
        if not feedback_name.strip():
            st.error("Enter the existing user name before sending feedback.")
        elif not feedback_text.strip():
            st.error("Please enter feedback before submitting.")
        else:
            plan = post_json(
                "/feedback",
                {
                    "name": feedback_name,
                    "feedback": feedback_text,
                    "energy_level": energy_level,
                    "satiety_level": satiety_level,
                    "adherence_level": adherence_level,
                },
            )
            if plan is not None:
                st.session_state["latest_plan"] = plan

with preview_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="mini-label">Preview</div>', unsafe_allow_html=True)
    if "latest_plan" in st.session_state:
        render_plan(st.session_state["latest_plan"])
    else:
        st.markdown(
            """
            Use the form to generate a plan. This panel will then show:
            - a clean summary of the calorie, protein, BMI, and budget targets
            - a readable day-by-day layout
            - links to the formatted web view and PDF export
            """
        )
    st.markdown("</div>", unsafe_allow_html=True)
