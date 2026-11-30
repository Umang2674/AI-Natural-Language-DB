# ScholarIQ — AI-Assisted Student Performance Analytics

ScholarIQ is a Streamlit app for exploring synthetic student academic data. With a Gemini API key configured, it uses Google's Gemini Interactions API to interpret natural-language questions and generate SQL. Without a key or when Gemini is unavailable, built-in offline question patterns remain available.

## Features

- Gemini-generated SQL using the Interactions API and `gemini-3.8-flash` by default
- Offline rule-based question patterns as a no-key fallback
- Local SQLite database with 50 reproducible synthetic records
- SQLGlot validation and read-only SQLite execution
- Dashboard metrics and interactive Plotly charts
- Query history, SQL inspection, CSV export, and safe database reset

## Gemini setup

1. Create an API key in [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `.env.example` to `.env`.
3. Set the key and model in `.env`:

   ```dotenv
   GEMINI_API_KEY=your_google_ai_studio_api_key
   GEMINI_MODEL=gemini-3.8-flash
   ```

4. Start the app using the instructions below.

The `.env` file is ignored by Git. Never publish or share your API key. Gemini receives the question and database schema to generate SQL; the student records themselves are not sent to the API. API-backed questions require internet access and are processed by Google. Set `GEMINI_API_KEY` to an empty value to use offline rules only.

## Example questions

With Gemini enabled, users can ask questions in natural language about the fields in the student table. Answers are limited to data represented by the schema; this is not a general-purpose chatbot.

The offline fallback recognises patterns such as:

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

If no API key is configured, a question must match one of these built-in patterns.

## Project architecture

```text
app.py                  Streamlit interface and dashboard
config.py               Local database configuration
database/               SQLite initialization and connection helpers
nlq/
  analytics.py          Read-only dashboard metrics
  config.py             Gemini and database settings
  database.py           Schema and synthetic data generation
  fallback.py           Offline question-to-SQL patterns
  gemini.py             Gemini Interactions API SQL generation
  query_service.py      Query orchestration, validation, and execution
  sql_safety.py         SQLGlot security validation
utils/                  Small compatibility imports
tests/                  Database, query, fallback, and SQL safety tests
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
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m database.init_db
streamlit run app.py
```

Add your API key to `.env` before launching if you want Gemini question generation. The guarded copy command preserves an existing `.env`; edit it rather than replacing it. Or run `.\run.bat` from PowerShell, or `cmd.exe /c run.bat` from Git Bash. The batch launcher creates the virtual environment if needed, installs missing dependencies, initializes SQLite, and starts Streamlit.

## Query safety and privacy

Gemini receives only the natural-language question and the table schema, not student rows. Its response is treated as untrusted input: SQLGlot permits one read-only `SELECT` against `student_performance` and approved columns. Execution uses a read-only SQLite connection, an authorizer, and a 500-row cap. If generated SQL fails validation and a matching offline pattern exists, the app uses that pattern and displays a warning.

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
