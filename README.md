# Agentic Diet Planning System

This repo now includes:

- `FastAPI` backend for plan generation, viewing, feedback, and PDF download
- `Streamlit` frontend wired to the backend
- `SQLite` persistence for users, plans, and feedback
- A deterministic nutrition planner that adapts to calories, protein, budget, allergies, dislikes, and health conditions
- Tests that check plan variation across users and after feedback

## Run

```bash
pip install -r requirements.txt
python -m uvicorn app:app --reload
python -m streamlit run streamlit_app.py
python -m unittest discover -s tests -v
```

If your repo is inside a synced folder like OneDrive, set `DIET_DB_PATH` to a normal local path before starting the app.
