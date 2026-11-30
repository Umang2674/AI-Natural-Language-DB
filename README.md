# ScholarIQ — Offline Student Performance Analytics

ScholarIQ is a local Streamlit app for asking supported questions about synthetic student academic data. It runs without API keys, remote AI services, or an internet connection after its Python dependencies are installed.

## Features

- Rule-based natural-language question patterns for student data
- Local SQLite database with 50 reproducible synthetic records
- SQLGlot validation and read-only SQLite execution
- Dashboard metrics and interactive Plotly charts
- Query history, SQL inspection, CSV export, and safe database reset
- Fully offline question processing; no API key, external model, or remote service required

## Offline question patterns

Examples the built-in query rules understand:

- Show/list all students
- How many students are there? How many got grade A?
- Show students with grade B
- What is the average total score or attendance?
- What is the average score for each grade?
- What are the max/min marks? Which student has the highest score?
- Show the top 10 students
- Which students scored above 80 or below 60?
- Which students have attendance below 75%?
- Find students studying more than 15 hours per week
- Show students with participation below 5
- Show students with high attendance but low scores
- What is the relationship between attendance and scores?

This is a fixed, local rule-based interface, not a general-purpose language model. If a question does not match a supported pattern, rephrase it using one of these examples or categories.

## Project architecture

```text
app.py                  Streamlit interface and dashboard
config.py               Local database configuration
database/               SQLite initialization and connection helpers
nlq/
  analytics.py          Read-only dashboard metrics
  database.py           Schema and synthetic data generation
  fallback.py           Offline question-to-SQL patterns
  query_service.py      Validation and read-only query execution
  sql_safety.py         SQLGlot security validation
utils/                  Small compatibility imports
tests/                  Database, fallback, and SQL safety tests
```

## Database schema

| Column | Type | Description |
|---|---|---|
| student_id | INTEGER | Primary key, 1–50 |
| weekly_self_study_hours | REAL | 1–40 hours |
| attendance_percentage | REAL | 40–100 percent |
| class_participation | REAL | 1–10 |
| total_score | REAL | 0–100 |
| grade | TEXT | A (90+), B (80+), C (70+), D (60+), F |

The database is `database/student_performance.db`. Records are synthetic and use a fixed random seed. Initialization does not overwrite existing data; the Database page provides a confirmed reset option.

## Windows setup and run

In PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m database.init_db
streamlit run app.py
```

Or run `.\run.bat` from PowerShell, or `cmd.exe /c run.bat` from Git Bash. The batch launcher creates the virtual environment if needed, installs missing dependencies, initializes SQLite, and starts Streamlit.

## Query safety

Offline rules produce fixed query templates with numeric thresholds parsed from the question. SQLGlot permits one read-only SELECT against only `student_performance` and its approved columns. Execution uses a read-only SQLite connection, an authorizer, and a 500-row cap.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Screenshots

Add screenshots here:

- `screenshots/dashboard.png`
- `screenshots/ask_question.png`
- `screenshots/database_information.png`

## Future improvements

- More offline question patterns and flexible phrasing
- Larger configurable local datasets
- Saved reports and additional visualizations
- On-device language models for broader offline language understanding
