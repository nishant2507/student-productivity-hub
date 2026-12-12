# Capstone Project Report
## Student Productivity Hub – Smart Task & Study Tracker

---

## 1. Introduction

**Student Productivity Hub – Smart Task & Study Tracker** is a full-stack web application designed to help college students manage academic assignments, study sessions, project milestones, and personal tasks in one unified workspace. Built with **Python**, **Flask**, **Pandas**, **Matplotlib**, **CSV storage**, **HTML5**, **CSS3**, and **vanilla JavaScript**, the system combines simple permanent file storage with real-time productivity analytics and visual reporting.

---

## 2. Problem Definition

First-year and undergraduate students frequently manage coursework across multiple subjects simultaneously, each with distinct deadlines and priorities. Common pain points include:
- Scattered reminders across notebooks, messaging apps, and calendars.
- Difficulty identifying urgent, high-priority deadlines before they become overdue.
- Lack of quantitative visibility into how much coursework is completed versus pending across categories such as **Study**, **Assignment**, **Personal**, and **Project**.

The objective of this project is to solve these challenges through a responsive, beginner-friendly web platform that validates user inputs, persists records permanently in `data/tasks.csv`, and dynamically computes metrics and charts from live task data.

---

## 3. System Design

### 3.1 Architecture Overview

The application follows a clean three-layer modular architecture:

1. **Presentation Layer (`templates/` & `static/`)**:
   - `templates/base.html`: Shared sidebar navigation, top header with today's date, flash notification area, and Quick-Add modal.
   - `templates/index.html`: Dashboard overview with 6 KPI cards, progress banner, upcoming deadlines, focus queue, and live charts.
   - `templates/tasks.html`: Full task management view with search bar, category/priority/status filters, task table, Edit modal, and Delete confirmation modal.
   - `templates/analytics.html`: Detailed Pandas breakdown tables and Matplotlib visual charts.
   - `static/css/style.css` & `static/js/script.js`: Purple/blue/white SaaS styling, responsive mobile sidebar drawer, client-side form checks, and modal interactions.

2. **Application & Routing Layer (`app.py`)**:
   - Uses a Flask application factory `create_app(csv_path=None, charts_dir=None)` so the app can run with default production paths or isolated test paths.
   - Exposes HTML routes (`/`, `/tasks`, `/tasks/add`, `/tasks/update/<raw_task_id>`, `/tasks/toggle/<raw_task_id>`, `/tasks/delete/<raw_task_id>`, `/analytics`) and JSON API endpoints (`/api/tasks`, `/api/analytics`).
   - Registers custom `404` and `405` handlers so invalid URLs or methods never produce blank white pages or unhandled crashes.

3. **Data & Analytics Layer (`task_manager.py` & `analytics.py`)**:
   - `task_manager.py`: Manages CSV initialization (`ensure_data_file`), input validation (`validate_task_data`, `parse_task_id`), CRUD operations, and multi-criteria filtering (`filter_tasks`).
   - `analytics.py`: Loads `data/tasks.csv` with Pandas (`load_tasks_dataframe`), calculates productivity metrics (`analyze_productivity`), and renders PNG charts (`generate_all_charts`) using Matplotlib's thread-safe `Agg` backend.

### 3.2 CSV Data Schema (`data/tasks.csv`)

Each task record stores 8 fields:
`task_id,title,description,category,priority,due_date,status,created_at`

- `task_id`: Positive integer auto-incremented on creation.
- `title`: Required string (1–150 characters).
- `description`: Optional string (up to 500 characters).
- `category`: One of `Study`, `Assignment`, `Personal`, `Project`.
- `priority`: One of `High`, `Medium`, `Low`.
- `due_date`: Valid calendar date in `YYYY-MM-DD` format.
- `status`: `Pending` or `Completed`.
- `created_at`: ISO date (`YYYY-MM-DD`) recorded automatically at creation.

---

## 4. Implementation Details

- **Permanent CSV Persistence**: `ensure_data_file()` automatically creates the `data/` directory and writes the header row if `data/tasks.csv` is missing or 0 bytes. `load_tasks()` and `save_tasks()` use Python's `csv.DictReader` and `csv.DictWriter` with UTF-8 encoding. Eight clearly labelled `[Sample]` tasks are pre-loaded for immediate demonstration.
- **Validation & Domain Exceptions**: Custom exceptions `TaskValidationError` and `TaskNotFoundError` separate validation failures from missing records. Both HTML form submissions (via `flash()` messages) and JSON requests (via HTTP `400`/`404` responses) report clear, human-readable messages.
- **Thread-Safe Chart Rendering**: `analytics.py` configures `matplotlib.use("Agg")` before importing `pyplot`, protects PNG file rendering with a `threading.Lock()`, closes every Matplotlib figure via `plt.close(fig)` to prevent memory leaks, and appends a timestamp query parameter (`?v={{ chart_version }}`) in templates so browsers always display the newest charts.

---

## 5. Data Analysis

Pandas (`load_tasks_dataframe` and `analyze_productivity`) processes the stored CSV data dynamically on each request:
- **Overall Totals**: Counts `total_tasks`, `completed_tasks`, `pending_tasks`, `high_priority_tasks`, and `high_priority_pending`.
- **Completion Percentage**: Computes `round((completed_tasks / total_tasks) * 100, 1)` (returning `0.0` when there are no tasks).
- **Category-Wise Productivity**: Filters the DataFrame across `Study`, `Assignment`, `Personal`, and `Project` to calculate total, completed, pending, and completion rate (`%`) per category.
- **Priority-Wise Workload**: Aggregates task counts across `High`, `Medium`, and `Low` priorities.
- **Upcoming Deadlines**: Parses `due_date` into `pd.Timestamp`, computes `days_remaining = due_date_dt - today`, counts `overdue_tasks`, and lists all pending tasks due within 7 days (or overdue), sorted chronologically.

Matplotlib generates three live charts in `static/charts/`:
1. `status_pie.png`: Donut chart of Completed vs Pending tasks with center completion percentage.
2. `category_bar.png`: Grouped bar chart of Completed vs Pending tasks per category with integer Y-axis ticks.
3. `productivity_overview.png`: Two-panel figure displaying stacked Priority Workload (left) and Category Completion Rate `%` (right).

If the CSV contains 0 tasks, `_save_empty_chart()` renders clean placeholder PNGs rather than failing or displaying broken image icons.

---

## 6. Testing and Exception Handling

To avoid fabricating results, this section strictly separates **actual tests executed during development** from **proposed manual verification tests**.

### 6.1 Actual Executed Tests (Verified)

#### A. Automated Pytest Suite (`tests/test_app.py`)
Command executed:
`student_productivity_hub\.venv\Scripts\python.exe -m pytest student_productivity_hub\tests\test_app.py -v`

Result observed: **7 passed in 7.83s** (0 failed, 0 skipped):
1. `test_missing_data_file_auto_created` — **PASSED**: Verified missing `tasks.csv` is auto-created with valid CSV headers and returns `[]`.
2. `test_empty_csv_file_handled_gracefully` — **PASSED**: Verified a 0-byte CSV file returns `[]`, `completion_percentage == 0.0`, and generates valid PNG placeholder charts without raising `EmptyDataError`.
3. `test_validation_rejects_empty_title_invalid_date_priority_and_missing_fields` — **PASSED**: Verified `TaskValidationError` is raised for whitespace-only titles, impossible dates (`2026-02-30`), wrong date formats (`12/20/2026`), empty required fields, invalid priority (`Critical`), and invalid category (`Entertainment`).
4. `test_invalid_task_id_and_missing_task_id` — **PASSED**: Verified `TaskValidationError` for non-numeric (`"abc"`) and non-positive (`"0"`) task IDs, and `TaskNotFoundError` for nonexistent ID (`999`).
5. `test_crud_persistence_and_filtering` — **PASSED**: Verified task creation, update, status toggle, keyword search (`"3NF"`), category/priority/status filtering, deletion, and reloading from CSV.
6. `test_pandas_analytics_and_matplotlib_charts` — **PASSED**: Verified Pandas totals (`4` total, `1` completed, `3` pending, `25.0%` completion, `1` overdue, `2` upcoming) and verified all three PNG charts are created with valid PNG signatures (`\x89PNG`).
7. `test_flask_routes_and_error_responses` — **PASSED**: Verified HTTP `200` on `/`, `/tasks`, `/analytics`; form POST persistence across a fresh `create_app()` restart; HTTP `400` JSON on invalid payload; HTTP `404` JSON on missing task ID; and HTTP `400` JSON on non-numeric delete ID.

#### B. Live Flask Server Endpoint Probe
Executed by starting `app.py` against the sample `data/tasks.csv` and querying endpoints over `http://127.0.0.1:5000`:
- `GET /` -> `200` (`28311` bytes)
- `GET /tasks` -> `200` (`50203` bytes)
- `GET /tasks?q=Sample&category=Study&priority=High` -> `200` (`23571` bytes)
- `GET /analytics` -> `200` (`21786` bytes)
- `GET /api/tasks` -> `200` (`2747` bytes)
- `GET /api/analytics` -> `200` (`2731` bytes)
- `GET /static/css/style.css` -> `200` (`28215` bytes)
- `GET /static/js/script.js` -> `200` (`6531` bytes)
- `GET /static/charts/status_pie.png` -> `200` (`42246` bytes)
- `GET /static/charts/category_bar.png` -> `200` (`33747` bytes)
- `GET /static/charts/productivity_overview.png` -> `200` (`52850` bytes)

Visual inspection of the generated PNG charts confirmed clean labels, legible legends, and integer Y-axis ticks.

### 6.2 Proposed Manual & Browser Tests (Not Yet Executed in Interactive Browser)

The following interactive UI checks are proposed for final demonstration in a desktop/mobile browser:
- **Mobile Responsive Drawer**: Open `http://127.0.0.1:5000` in Chrome/Edge DevTools at `375x812` width and verify the hamburger button opens/closes the sidebar drawer smoothly without horizontal overflow.
- **Interactive Modal UX**: Click `+ Add New Task`, `+ Quick Task`, `Edit`, and `Delete` buttons in the browser to confirm client-side validation messages, modal focus behavior, and `Escape` key dismissal.
- **Browser Restart Persistence**: Add a task via the web form, stop `python app.py` (`Ctrl+C`), restart `python app.py`, and refresh `/tasks` to visually confirm the record persists in the UI.

---

## 7. Results

On the 8 pre-loaded `[Sample]` tasks in `data/tasks.csv` (evaluated against `2026-12-12`), the live system produced the following verified Pandas analytics output:
- **Total Tasks**: `8`
- **Completed Tasks**: `3` (`37.5%`)
- **Pending Tasks**: `5` (`62.5%`)
- **High Priority Tasks**: `3` (`3` pending)
- **Overdue Tasks**: `0`
- **Upcoming Deadlines (within 7 days)**: `5` (`Task #2`, `#1`, `#7`, `#4`, `#6`)
- **Category Completion Rates**: `Study: 0.0%`, `Assignment: 0.0%`, `Personal: 100.0%`, `Project: 50.0%`.

All pages render with zero Python exceptions, all static assets and Matplotlib PNGs load with HTTP `200`, and all 7 automated tests pass.

---

## 8. Conclusion

**Student Productivity Hub – Smart Task & Study Tracker** achieves all core capstone objectives: a clean, beginner-friendly Flask backend, reliable CSV persistence, real-time Pandas data analysis, dynamic Matplotlib visualizations, thorough validation/error handling, and a modern purple/blue/white responsive SaaS interface. The codebase is modular and well-commented, making it straightforward for a first-year BTech student to understand, extend, and demonstrate during a college viva.

---

## 9. Future Improvements

- **User Authentication & Multi-User Support**: Add Flask-Login and per-user SQLite or PostgreSQL storage so multiple students can maintain separate accounts.
- **Pomodoro Study Timer**: Integrate a built-in 25/5-minute focus timer linked to individual tasks to log actual study hours.
- **Weekly Productivity Trends**: Track completion timestamps to plot weekly/monthly productivity trend lines in Matplotlib.
- **Calendar & Email Reminders**: Export `.ics` calendar events or send automated deadline notifications via SMTP.
- **CSV / PDF Report Export**: Allow students to download filtered task lists or formatted monthly analytics reports directly from `/analytics`.
