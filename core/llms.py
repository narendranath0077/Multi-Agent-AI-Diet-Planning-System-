from __future__ import annotations

from html import escape

from core.schemas import DietPlanResponse


def render_plan_text(plan: DietPlanResponse) -> str:
    lines = [
        f"Diet Plan for {plan.user_name}",
        "=" * 48,
        f"Plan revision: {plan.revision}",
        f"Target calories: {plan.summary.target_calories} kcal",
        f"Protein target: {plan.summary.protein_target_g:.1f} g",
        f"BMI: {plan.summary.bmi:.1f} ({plan.summary.bmi_category})",
    ]
    if plan.summary.daily_budget_inr is not None:
        lines.append(f"Daily budget: INR {plan.summary.daily_budget_inr:.0f}")
    if plan.summary.medical_focus:
        lines.append("Medical focus: " + ", ".join(plan.summary.medical_focus))
    if plan.summary.plan_notes:
        lines.append("Coach notes: " + " | ".join(plan.summary.plan_notes))

    for day in plan.days:
        lines.append("")
        lines.append("-" * 48)
        lines.append(
            f"Day {day.day_index}: {day.calories} kcal | Protein {day.protein_g:.1f} g | Cost INR {day.cost_inr:.0f}"
        )
        lines.extend(_meal_lines(day.breakfast))
        lines.extend(_meal_lines(day.lunch))
        lines.extend(_meal_lines(day.dinner))
        for snack in day.snacks:
            lines.extend(_meal_lines(snack))

    return "\n".join(lines)


def render_plan_html(plan: DietPlanResponse) -> str:
    sections: list[str] = [
        "<html><head><style>"
        ":root{--bg:#f6f1e8;--ink:#1f2937;--muted:#52606d;--panel:#fffdf8;--line:#d9ccb8;--accent:#c4692d;--accent-soft:#f4dcc8;}"
        "body{font-family:Segoe UI,Arial,sans-serif;padding:28px;background:linear-gradient(180deg,#f9f4eb 0%,#f3ece2 100%);color:var(--ink);}"
        ".sheet{max-width:1020px;margin:0 auto;background:var(--panel);border:1px solid var(--line);border-radius:24px;overflow:hidden;box-shadow:0 24px 60px rgba(68,46,24,.12);}"
        ".hero{padding:32px 36px;background:linear-gradient(135deg,#fff8ef 0%,#f3dfca 100%);border-bottom:1px solid var(--line);}"
        ".eyebrow{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);font-weight:700;}"
        "h1{margin:10px 0 8px;font-size:34px;line-height:1.1;} h2{margin:0 0 14px;font-size:24px;} h3{margin:0 0 8px;font-size:18px;}"
        ".meta{color:var(--muted);font-size:15px;line-height:1.6;}"
        ".summary{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:22px 36px;border-bottom:1px solid var(--line);background:#fffaf3;}"
        ".metric{background:white;border:1px solid var(--line);border-radius:18px;padding:14px 16px;}"
        ".metric strong{display:block;font-size:22px;margin-top:6px;}"
        ".notes{padding:24px 36px 10px;}"
        ".note{background:var(--accent-soft);border-left:4px solid var(--accent);padding:14px 16px;border-radius:14px;margin-bottom:10px;}"
        ".days{padding:0 24px 24px;}"
        ".day{border:1px solid var(--line);border-radius:22px;padding:22px;margin:18px 0;background:white;}"
        ".dayhead{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;border-bottom:1px solid #eee1cf;padding-bottom:12px;margin-bottom:16px;}"
        ".daystats{color:var(--muted);font-size:14px;line-height:1.6;text-align:right;}"
        ".meal-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;}"
        ".meal{border:1px solid #eee1cf;border-radius:18px;padding:16px;background:#fffdfa;}"
        ".meal-type{display:inline-block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);font-weight:700;margin-bottom:8px;}"
        ".meal-meta{font-size:14px;color:var(--muted);margin-bottom:8px;}"
        "ul{margin:10px 0 0 18px;padding:0;} li{margin:5px 0;}"
        ".guidance{margin-top:10px;padding-top:10px;border-top:1px dashed #dfd1be;color:#5b4a3e;font-size:14px;line-height:1.5;}"
        "@media (max-width:760px){body{padding:12px}.summary,.notes{padding:18px}.days{padding:0 12px 18px}.summary,.meal-grid{grid-template-columns:1fr}.dayhead{display:block}.daystats{text-align:left;margin-top:10px}}"
        "</style></head><body><div class='sheet'>"
    ]
    sections.append("<section class='hero'>")
    sections.append("<div class='eyebrow'>Dynamic Diet Plan</div>")
    sections.append(f"<h1>{escape(plan.user_name)}'s Meal Plan</h1>")
    sections.append(
        "<div class='meta'>"
        f"Revision {plan.revision} | Target {plan.summary.target_calories} kcal | "
        f"Protein {plan.summary.protein_target_g:.1f} g | BMI {plan.summary.bmi:.1f} ({escape(plan.summary.bmi_category)})"
        "</div>"
    )
    sections.append("</section>")
    sections.append("<section class='summary'>")
    sections.append(_metric_card("Calories", f"{plan.summary.target_calories} kcal"))
    sections.append(_metric_card("Protein", f"{plan.summary.protein_target_g:.1f} g"))
    sections.append(_metric_card("BMI", f"{plan.summary.bmi:.1f}"))
    sections.append(_metric_card("Budget", f"INR {plan.summary.daily_budget_inr:.0f}" if plan.summary.daily_budget_inr is not None else "Flexible"))
    sections.append("</section>")
    if plan.summary.plan_notes:
        sections.append("<section class='notes'>")
        for note in plan.summary.plan_notes:
            sections.append(f"<div class='note'>{escape(note)}</div>")
        sections.append("</section>")
    sections.append("<section class='days'>")
    for day in plan.days:
        sections.append("<article class='day'>")
        sections.append(
            "<div class='dayhead'>"
            f"<div><h2>Day {day.day_index}</h2><div class='meta'>A balanced day with meals organized for readability.</div></div>"
            f"<div class='daystats'>{day.calories} kcal<br>Protein {day.protein_g:.1f} g<br>Carbs {day.carbs_g:.1f} g<br>Fat {day.fats_g:.1f} g<br>Cost INR {day.cost_inr:.0f}</div>"
            "</div>"
        )
        sections.append("<div class='meal-grid'>")
        for meal in [day.breakfast, day.lunch, day.dinner, *day.snacks]:
            sections.append(_meal_card_html(meal))
        sections.append("</div></article>")
    sections.append("</section></div></body></html>")
    return "".join(sections)


def _meal_lines(meal) -> list[str]:
    lines = [
        f"{meal.meal_type.title()}: {meal.name} | {meal.calories} kcal | Protein {meal.protein_g:.1f} g",
    ]
    for food in meal.foods:
        lines.append(
            f"  - {food.name} ({food.portion}) | {food.calories} kcal | Protein {food.protein_g:.1f} g"
        )
    lines.append(f"  Guidance: {meal.guidance}")
    return lines


def _metric_card(label: str, value: str) -> str:
    return f"<div class='metric'><span>{escape(label)}</span><strong>{escape(value)}</strong></div>"


def _meal_card_html(meal) -> str:
    items = "".join(
        f"<li>{escape(food.name)} ({escape(food.portion)}) - {food.calories} kcal, Protein {food.protein_g:.1f} g</li>"
        for food in meal.foods
    )
    return (
        "<div class='meal'>"
        f"<div class='meal-type'>{escape(meal.meal_type)}</div>"
        f"<h3>{escape(meal.name)}</h3>"
        f"<div class='meal-meta'>{meal.calories} kcal | Protein {meal.protein_g:.1f} g | Cost INR {meal.cost_inr:.0f}</div>"
        f"<ul>{items}</ul>"
        f"<div class='guidance'>{escape(meal.guidance)}</div>"
        "</div>"
    )
