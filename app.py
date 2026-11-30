"""Modern Streamlit dashboard for natural-language student data queries."""

from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from config import get_database_path
from nlq.analytics import get_dashboard_metrics, load_dashboard_frame
from nlq.config import get_gemini_settings
from nlq.database import initialize_database
from nlq.query_service import QueryService

st.set_page_config(
    page_title="ScholarIQ",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { --ink:#172033; --muted:#68758a; --line:#e7ebf2; --blue:#315fbd; }
    html, body, [class*="css"] { font-family:'Segoe UI',Arial,sans-serif; }
    .stApp { background:#f6f8fc; color:var(--ink); }
    .block-container { max-width:1360px; padding:1.5rem 2.5rem 3.5rem; }
    h1, h2, h3 { letter-spacing:-.025em; }
    hr { border-color:#e7ebf2; margin:1.35rem 0; }

    [data-testid="stSidebar"] {
        background:#111827;
        border-right:0;
    }
    [data-testid="stSidebar"] * { color:#f4f7fb !important; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { overflow:hidden; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        background:transparent;
        border:1px solid transparent;
        border-radius:10px;
        margin:.12rem 0;
        padding:.7rem .8rem;
        font-weight:600;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background:#315fbd;
        border-color:#4b78d1;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background:#263245;
    }

    .brand { display:flex; align-items:center; gap:.75rem; padding:.25rem .1rem 1.1rem; }
    .brand-mark {
        width:38px; height:38px; border-radius:11px;
        display:grid; place-items:center;
        background:#315fbd; font:800 1.1rem 'Segoe UI',Arial,sans-serif; color:white;
        box-shadow:0 8px 22px rgba(49,95,189,.35);
    }
    .brand-name { font:800 1.05rem 'Segoe UI',Arial,sans-serif; letter-spacing:-.02em; }
    .brand-sub { color:#9da9bc !important; font-size:.75rem; margin-top:-2px; }

    .topbar {
        display:flex; justify-content:space-between; align-items:center;
        background:white; border:1px solid var(--line); border-radius:16px;
        padding:1.1rem 1.35rem; margin:.15rem 0 1.4rem;
        box-shadow:0 5px 18px rgba(30,52,84,.045);
    }
    .topbar h1 { font:800 1.5rem 'Segoe UI',Arial,sans-serif; letter-spacing:-.035em; margin:0; color:#18243a; }
    .topbar p { margin:.18rem 0 0; color:var(--muted); font-size:.88rem; }
    .status-pill {
        background:#edf7f2; color:#20734a !important; border:1px solid #d4eddf;
        border-radius:999px; padding:.42rem .72rem; font-size:.78rem; font-weight:700;
        white-space:nowrap;
    }

    [data-testid="stMetric"] {
        background:white; border:1px solid var(--line); border-radius:14px;
        padding:1.05rem 1.1rem; min-height:116px;
        box-shadow:0 5px 16px rgba(30,52,84,.045);
        transition:transform .16s ease, box-shadow .16s ease;
    }
    [data-testid="stMetric"]:hover {
        transform:translateY(-2px);
        box-shadow:0 10px 24px rgba(30,52,84,.09);
    }
    [data-testid="stMetricLabel"] { color:#657188 !important; font-weight:700; }
    [data-testid="stMetricValue"] { color:#18243a !important; font:800 1.65rem 'Segoe UI',Arial,sans-serif; }

    .panel {
        background:white; border:1px solid var(--line); border-radius:14px;
        padding:1rem 1.05rem .7rem; margin-bottom:1.15rem;
        box-shadow:0 5px 16px rgba(30,52,84,.045);
    }
    .panel-title { color:#26344d; font:800 1rem 'Segoe UI',Arial,sans-serif; margin:.1rem .1rem .65rem; }

    .stButton > button {
        min-height:42px; border:1px solid #d8deea; border-radius:9px;
        background:white; color:#26344d !important; font-weight:700;
        box-shadow:0 2px 6px rgba(30,52,84,.04);
        transition:all .16s ease;
    }
    .stButton > button:hover { border-color:#315fbd; background:#f3f6ff; color:#315fbd !important; }
    .stButton > button[kind="primary"] {
        background:#315fbd; border-color:#315fbd; color:white !important;
    }
    .stButton > button[kind="primary"]:hover { background:#264fa2; color:white !important; }
    .stTextInput input {
        background:white; color:#172033; border:1px solid #cbd4e3;
        border-radius:9px; min-height:46px;
    }
    .stTextInput input::placeholder { color:#8b96a8; }
    div[data-testid="stExpander"], div[data-testid="stDataFrame"] {
        border:1px solid var(--line); border-radius:10px; background:white;
    }
    .stDownloadButton > button {
        background:#eef3fc; color:#315fbd !important; border:1px solid #b9caea;
        border-radius:9px; font-weight:700;
    }
    .small-note { color:#7a8699; font-size:.8rem; }
    .theme-toggle-label {
        color:#b9c4d5 !important; font-size:.78rem; font-weight:700;
        margin:.15rem 0 .25rem;
    }
    [data-testid="stCaptionContainer"], .stCaption { color:#69778d !important; font-size:.88rem !important; }
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size:1rem; line-height:1.55; }
    [data-testid="stMarkdownContainer"] strong { color:#1f2e49; }
    [data-testid="stWidgetLabel"] p { color:#26344d !important; font-size:.95rem !important; font-weight:700; }
    @media (max-width: 760px) {
        .block-container { padding:1rem 1rem 2rem; }
        .topbar { align-items:flex-start; gap:.75rem; padding:.9rem; }
        .topbar h1 { font-size:1.25rem; }
        .status-pill { font-size:.68rem; padding:.35rem .5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

db_path = get_database_path()
initialize_database(db_path)
gemini_api_key, gemini_model = get_gemini_settings()
service = QueryService(
    db_path,
    gemini_api_key=gemini_api_key,
    gemini_model=gemini_model,
)

if "query_history" not in st.session_state:
    st.session_state.query_history = []

with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-mark">S</div>'
        '<div><div class="brand-name">ScholarIQ</div>'
        '<div class="brand-sub">Student intelligence</div></div></div>',
        unsafe_allow_html=True,
    )
    page = st.radio(
        "Main navigation",
        ["Overview", "Ask the database", "Query history", "Database", "About"],
        label_visibility="collapsed",
    )
    st.markdown('<div class="theme-toggle-label">APPEARANCE</div>', unsafe_allow_html=True)
    dark_mode = st.toggle("Dark mode", value=st.session_state.get("dark_mode", False), key="dark_mode")
    st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)
    if gemini_api_key:
        st.info(f"Gemini API mode · {gemini_model}")
    else:
        st.info("Offline mode · add GEMINI_API_KEY to enable Gemini")

if st.session_state.get("dark_mode", False):
    st.markdown(
        """
        <style>
        .stApp { background:#0d1424; color:#edf3ff; }
        .topbar, [data-testid="stMetric"], .panel,
        div[data-testid="stExpander"], div[data-testid="stDataFrame"] {
            background:#172238; border-color:#293954;
            box-shadow:0 8px 22px rgba(0,0,0,.18);
        }
        .topbar h1, .panel-title, [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"], .stMarkdown h1, .stMarkdown h2,
        .stMarkdown h3, .stMarkdown p, .stMarkdown li {
            color:#edf3ff !important;
        }
        .topbar p, .small-note { color:#abb8cd !important; }
        hr { border-color:#293954; }
        [data-testid="stCaptionContainer"], .stCaption { color:#b3bfd1 !important; }
        [data-testid="stMarkdownContainer"] strong,
        [data-testid="stWidgetLabel"] p { color:#edf3ff !important; }
        .stTextInput input { background:#101a2d; color:#edf3ff; border-color:#415270; }
        .stTextInput input::placeholder { color:#9eabc0; }
        .stButton > button {
            background:#1b2942; color:#edf3ff !important; border-color:#3b4d69;
        }
        .stButton > button:hover { background:#243958; color:#dce8ff !important; }
        .stButton > button[kind="primary"] { background:#315fbd; border-color:#5a86dc; color:white !important; }
        [data-testid="stDataFrame"] { color:#edf3ff; }
        </style>
        """,
        unsafe_allow_html=True,
    )

frame = load_dashboard_frame(db_path)
metrics = get_dashboard_metrics(db_path)

st.markdown(
    '<div class="topbar"><div><h1>Student performance</h1>'
    '<p>Academic analytics and natural-language reporting</p></div>'
    '<div class="status-pill">● Synthetic dataset</div></div>',
    unsafe_allow_html=True,
)

chart_layout = {
    "template": "plotly_dark" if st.session_state.get("dark_mode", False) else "plotly_white",
    "height": 315,
    "margin": {"l": 48, "r": 18, "t": 58, "b": 50},
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "#172238" if st.session_state.get("dark_mode", False) else "#ffffff",
    "font": {"family": "Arial", "size": 13, "color": "#dbe6f6" if st.session_state.get("dark_mode", False) else "#536176"},
    "title": {
        "x": 0.03,
        "xanchor": "left",
        "font": {
            "size": 16,
            "color": "#e9f0fb" if st.session_state.get("dark_mode", False) else "#26344d",
        },
    },
}

if page == "Overview":
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students", f"{metrics['total_students']:,}")
    c2.metric("Average score", f"{metrics['average_score']:.1f}")
    c3.metric("Average attendance", f"{metrics['average_attendance']:.1f}%")
    c4.metric("Highest score", f"{metrics['highest_score']:.1f}")

    grade_counts = frame["grade"].value_counts().sort_index().reset_index()
    grade_counts.columns = ["grade", "students"]
    grade_chart = px.bar(
        grade_counts, x="grade", y="students", text="students",
        title="Students by grade",
        color="grade",
        color_discrete_sequence=["#315fbd", "#55a18d", "#dba34a", "#d36d73", "#7b67a8"],
    )
    grade_chart.update_layout(**chart_layout, showlegend=False)
    grade_chart.update_traces(textposition="outside")
    grade_chart.update_xaxes(title=None, showgrid=False)
    grade_chart.update_yaxes(title="Students", dtick=2)

    score_chart = px.histogram(
        frame, x="total_score", nbins=12, title="Score distribution",
        labels={"total_score": "Total score"},
    )
    score_chart.update_layout(**chart_layout)
    score_chart.update_traces(marker_color="#315fbd", marker_line_color="#ffffff", marker_line_width=1)
    score_chart.update_xaxes(title="Score", range=[0, 100], dtick=10)
    score_chart.update_yaxes(title="Students", dtick=2)

    attendance_chart = px.histogram(
        frame, x="attendance_percentage", nbins=12, title="Attendance distribution",
        labels={"attendance_percentage": "Attendance"},
    )
    attendance_chart.update_layout(**chart_layout)
    attendance_chart.update_traces(marker_color="#55a18d", marker_line_color="#ffffff", marker_line_width=1)
    attendance_chart.update_xaxes(title="Attendance %", range=[40, 100], dtick=10)
    attendance_chart.update_yaxes(title="Students", dtick=2)

    scatter_chart = px.scatter(
        frame, x="weekly_self_study_hours", y="total_score",
        color="grade", size="class_participation",
        hover_data={"student_id": True, "attendance_percentage": True},
        title="Study hours vs. score",
        labels={"weekly_self_study_hours": "Study hours / week", "total_score": "Total score"},
        color_discrete_map={"A":"#315fbd","B":"#55a18d","C":"#dba34a","D":"#d36d73","F":"#7b67a8"},
    )
    scatter_chart.update_layout(**chart_layout)
    scatter_chart.update_traces(marker={"opacity":.78,"line":{"width":1,"color":"white"}})
    scatter_chart.update_xaxes(title="Weekly study hours", range=[0,42], dtick=5)
    scatter_chart.update_yaxes(title="Total score", range=[0,100], dtick=10)

    row1_left, row1_right = st.columns(2, gap="large")
    with row1_left:
        st.markdown('<div class="panel"><div class="panel-title">Grade mix</div>', unsafe_allow_html=True)
        st.plotly_chart(grade_chart, use_container_width=True, config={"displayModeBar":False})
        st.markdown("</div>", unsafe_allow_html=True)
    with row1_right:
        st.markdown('<div class="panel"><div class="panel-title">Academic range</div>', unsafe_allow_html=True)
        st.plotly_chart(score_chart, use_container_width=True, config={"displayModeBar":False})
        st.markdown("</div>", unsafe_allow_html=True)

    row2_left, row2_right = st.columns(2, gap="large")
    with row2_left:
        st.markdown('<div class="panel"><div class="panel-title">Attendance health</div>', unsafe_allow_html=True)
        st.plotly_chart(attendance_chart, use_container_width=True, config={"displayModeBar":False})
        st.markdown("</div>", unsafe_allow_html=True)
    with row2_right:
        st.markdown('<div class="panel"><div class="panel-title">Study correlation</div>', unsafe_allow_html=True)
        st.plotly_chart(scatter_chart, use_container_width=True, config={"displayModeBar":False})
        st.markdown("</div>", unsafe_allow_html=True)

elif page == "Ask the database":
    st.markdown('<div class="panel"><div class="panel-title">Ask a question</div>', unsafe_allow_html=True)
    examples = [
        "Show all students",
        "What is the average total score?",
        "How many students got grade A?",
        "Show students with attendance under 75%",
        "Find students studying more than 15 hours",
        "Show the top 10 students",
        "Which student has the max marks?",
        "Show students with high attendance but low scores",
        "What is the relationship between attendance and score?",
    ]
    for start in range(0, len(examples), 2):
        cols = st.columns(2)
        for offset, text in enumerate(examples[start:start+2]):
            if cols[offset].button(text, use_container_width=True, key=f"example_{start}_{offset}"):
                st.session_state.question_input = text

    question = st.text_input(
        "Question",
        key="question_input",
        placeholder="For example: What is the average score for each grade?",
        label_visibility="collapsed",
    )
    submitted = st.button("Run question", type="primary", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if submitted:
        if not question.strip():
            st.error("Enter a question to continue.")
        else:
            status = "Success"
            result = None
            try:
                with st.spinner("Generating a query and checking safety..."):
                    result = service.run(question)
                if result.warning:
                    st.warning(result.warning)
                mode_label = "Gemini" if result.source == "gemini" else "Offline"
                st.success(f"Query complete · {mode_label}")

                result_frame = pd.DataFrame(result.rows, columns=result.columns)
                metric_col, download_col = st.columns([1, 4])
                metric_col.metric("Rows", len(result_frame))
                if not result_frame.empty:
                    download_col.write("")
                    download_col.download_button(
                        "Download CSV",
                        result_frame.to_csv(index=False).encode("utf-8"),
                        "student_query_results.csv",
                        "text/csv",
                        use_container_width=True,
                    )
                    st.dataframe(result_frame, use_container_width=True, hide_index=True)
                else:
                    st.info("The query ran successfully but returned no rows.")
                with st.expander("Inspect generated SQL"):
                    st.code(result.sql, language="sql")
                    st.caption(result.explanation)
            except Exception as error:
                status = "Error"
                st.error(str(error))
            st.session_state.query_history.insert(0, {
                "question": question,
                "sql": result.sql if result else "",
                "source": result.source.title() if result else "Unknown",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": status,
            })

elif page == "Query history":
    st.markdown('<div class="panel"><div class="panel-title">Session query history</div>', unsafe_allow_html=True)
    if st.button("Clear history"):
        st.session_state.query_history = []
    if st.session_state.query_history:
        st.dataframe(
            pd.DataFrame(st.session_state.query_history),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Your submitted queries will appear here.")
    st.markdown("</div>", unsafe_allow_html=True)

elif page == "Database":
    st.markdown('<div class="panel"><div class="panel-title">Database details</div>', unsafe_allow_html=True)
    a, b, c = st.columns(3)
    a.metric("Database", "student_performance.db")
    b.metric("Table", "student_performance")
    c.metric("Records", f"{metrics['total_students']:,}")

    schema = pd.DataFrame([
        ("student_id","INTEGER","Primary key"),
        ("weekly_self_study_hours","REAL","Weekly study hours"),
        ("attendance_percentage","REAL","Attendance percentage"),
        ("class_participation","REAL","Participation score"),
        ("total_score","REAL","Academic score"),
        ("grade","TEXT","A, B, C, D, or F"),
    ], columns=["Column","Data type","Description"])
    st.dataframe(schema, use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel"><div class="panel-title">Reset demo database</div>', unsafe_allow_html=True)
    confirmed = st.checkbox("I confirm that I want to regenerate all demo records.")
    if st.button("Reset database", disabled=not confirmed, type="primary"):
        initialize_database(db_path, reset=True)
        st.success("The database was reset with exactly 50 synthetic records.")
    st.markdown("</div>", unsafe_allow_html=True)

else:
    st.markdown('<div class="panel"><div class="panel-title">About ScholarIQ</div>', unsafe_allow_html=True)
    st.write(
        "ScholarIQ turns plain-English questions into validated, read-only SQLite queries "
        "for student performance analysis. With GEMINI_API_KEY configured, Gemini interprets "
        "questions using the database schema. Without a key, built-in offline patterns remain available."
    )
    st.markdown("""
### How it works
1. Gemini generates SQL from the question and schema, or offline rules handle a supported pattern.
2. SQLGlot validates a single read-only statement before it can run.
3. SQLite executes in read-only mode with a row limit.
4. Results appear as a table and are available as CSV.

Gemini receives the question and table schema, not the database records. API requests
require an internet connection and are sent to Google for processing.

### Supported question types
- Student totals, individual records, and grade counts
- Average, maximum, minimum, and top-N scores
- Score, attendance, study-hour, and participation thresholds
- Grade comparisons and attendance/score relationships

### Safety
Only `student_performance` and its six columns are allowed. Writes, comments,
administrative commands, system tables, and unauthorized objects are rejected.
""")
    st.markdown("</div>", unsafe_allow_html=True)
