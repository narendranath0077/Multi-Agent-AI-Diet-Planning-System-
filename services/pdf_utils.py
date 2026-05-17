from __future__ import annotations

from core.schemas import DietPlanResponse


PAGE_WIDTH = 595
PAGE_HEIGHT = 842
LEFT = 46
RIGHT = 549
TOP = 796
BOTTOM = 48


def build_plan_pdf(plan: DietPlanResponse) -> bytes:
    pages: list[list[str]] = []
    commands: list[str] = []
    y = TOP

    def new_page() -> None:
        nonlocal commands, y
        if commands:
            pages.append(commands)
        commands = []
        y = TOP

    def ensure_space(height: int) -> None:
        nonlocal y
        if y - height < BOTTOM:
            new_page()

    def draw_text(text: str, x: int, size: int = 11, leading: int = 14) -> None:
        nonlocal y
        escaped = _escape(text)
        commands.extend(
            [
                "BT",
                f"/F1 {size} Tf",
                f"{x} {y} Td",
                f"{leading} TL",
                f"({escaped}) Tj",
                "ET",
            ]
        )
        y -= leading

    def draw_wrapped(text: str, x: int, width: int, size: int = 11, leading: int = 14) -> None:
        for line in _wrap(text, width, size):
            ensure_space(leading + 4)
            draw_text(line, x, size=size, leading=leading)

    def draw_rule() -> None:
        nonlocal y
        ensure_space(10)
        commands.extend([f"{LEFT} {y} m", f"{RIGHT} {y} l", "S"])
        y -= 12

    def draw_header_box(title: str, subtitle: str) -> None:
        nonlocal y
        ensure_space(110)
        commands.extend(
            [
                "0.95 0.89 0.82 rg",
                f"{LEFT} {y-68} {RIGHT-LEFT} 78 re",
                "f",
                "0 0 0 rg",
            ]
        )
        draw_text(title, LEFT + 14, size=22, leading=28)
        draw_text(subtitle, LEFT + 14, size=11, leading=15)
        y -= 20

    new_page()
    draw_header_box(
        f"Diet Plan for {plan.user_name}",
        f"Revision {plan.revision} | Target {plan.summary.target_calories} kcal | Protein {plan.summary.protein_target_g:.1f} g",
    )
    draw_text(
        f"BMI {plan.summary.bmi:.1f} ({plan.summary.bmi_category})"
        + (
            f" | Daily budget INR {plan.summary.daily_budget_inr:.0f}"
            if plan.summary.daily_budget_inr is not None
            else ""
        ),
        LEFT,
        size=11,
        leading=15,
    )
    if plan.summary.medical_focus:
        draw_text(f"Medical focus: {', '.join(plan.summary.medical_focus)}", LEFT, size=11, leading=15)
    draw_rule()

    if plan.summary.plan_notes:
        draw_text("Coach Notes", LEFT, size=15, leading=20)
        for note in plan.summary.plan_notes:
            draw_wrapped(f"- {note}", LEFT + 8, 92, size=11, leading=14)
        y -= 6
        draw_rule()

    for day in plan.days:
        ensure_space(120)
        draw_text(f"Day {day.day_index}", LEFT, size=16, leading=20)
        draw_text(
            f"{day.calories} kcal | Protein {day.protein_g:.1f} g | Carbs {day.carbs_g:.1f} g | Fat {day.fats_g:.1f} g | Cost INR {day.cost_inr:.0f}",
            LEFT,
            size=10,
            leading=14,
        )
        y -= 4
        for meal in [day.breakfast, day.lunch, day.dinner, *day.snacks]:
            ensure_space(90)
            draw_text(f"{meal.meal_type.title()}: {meal.name}", LEFT + 6, size=13, leading=18)
            draw_text(
                f"{meal.calories} kcal | Protein {meal.protein_g:.1f} g | Cost INR {meal.cost_inr:.0f}",
                LEFT + 10,
                size=10,
                leading=13,
            )
            for food in meal.foods:
                draw_wrapped(
                    f"- {food.name} ({food.portion}) | {food.calories} kcal | Protein {food.protein_g:.1f} g",
                    LEFT + 16,
                    88,
                    size=10,
                    leading=12,
                )
            draw_wrapped(f"Guidance: {meal.guidance}", LEFT + 16, 88, size=10, leading=12)
            y -= 6
        draw_rule()

    if commands:
        pages.append(commands)

    return _assemble_pdf(pages)


def _wrap(text: str, width: int, size: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    max_chars = max(24, int(width * (1.75 if size <= 10 else 1.55)))
    for word in words[1:]:
        proposal = f"{current} {word}"
        if len(proposal) <= max_chars:
            current = proposal
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _assemble_pdf(pages: list[list[str]]) -> bytes:
    objects: list[bytes] = []
    page_ids: list[int] = []
    font_regular_id = 3 + len(pages) * 2

    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj")
    objects.append(b"2 0 obj << /Type /Pages /Count 0 /Kids [] >> endobj")

    for index, page_commands in enumerate(pages):
        content = "\n".join(page_commands).encode("latin-1", "replace")
        page_id = 3 + index * 2
        content_id = page_id + 1
        page_ids.append(page_id)
        objects.append(
            (
                f"{page_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                f"/Contents {content_id} 0 R /Resources << /Font << /F1 {font_regular_id} 0 R >> >> >> endobj"
            ).encode("latin-1")
        )
        objects.append(
            f"{content_id} 0 obj << /Length {len(content)} >> stream\n".encode("latin-1")
            + content
            + b"\nendstream endobj"
        )

    objects[1] = (
        f"2 0 obj << /Type /Pages /Count {len(page_ids)} /Kids [{' '.join(f'{page_id} 0 R' for page_id in page_ids)}] >> endobj"
    ).encode("latin-1")
    objects.append(f"{font_regular_id} 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj".encode("latin-1"))

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
        pdf.extend(b"\n")

    xref_start = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        (
            f"trailer << /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_start}\n%%EOF"
        ).encode("latin-1")
    )
    return bytes(pdf)
