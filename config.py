import os
import sqlite3
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _supports_sqlite(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".sqlite_probe.db"
        conn = sqlite3.connect(probe)
        conn.execute("CREATE TABLE IF NOT EXISTS probe (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()
        probe.unlink(missing_ok=True)
        return True
    except (OSError, sqlite3.Error):
        return False


def resolve_db_path() -> Path:
    env_path = os.getenv("DIET_DB_PATH")
    if env_path:
        return Path(env_path)

    candidates = []
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "diet_planner" / "diet_plans.db")
    candidates.append(Path(tempfile.gettempdir()) / "diet_planner" / "diet_plans.db")
    candidates.append(BASE_DIR / ".data" / "diet_plans.db")

    for candidate in candidates:
        if _supports_sqlite(candidate.parent):
            return candidate

    return BASE_DIR / "diet_plans.db"


DB_PATH = resolve_db_path()

APP_TITLE = "Agentic Diet Planning System"
CALORIE_TOLERANCE = 0.18
MAX_GENERATION_ATTEMPTS = 20
DEFAULT_PLAN_DAYS = 7

ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}

MEAL_SPLITS = {
    "breakfast": 0.25,
    "lunch": 0.35,
    "dinner": 0.28,
    "snacks": 0.12,
}

GOAL_CALORIE_ADJUSTMENT = {
    "weight_loss": -350,
    "maintenance": 0,
    "muscle_gain": 250,
}

GOAL_PROTEIN_FACTOR = {
    "weight_loss": 1.8,
    "maintenance": 1.4,
    "muscle_gain": 2.0,
}
