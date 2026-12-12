# Student Productivity Hub – Smart Task & Study Tracker

**Student Productivity Hub** is a full-stack Python web application built with **Flask**, **Pandas**, **Matplotlib**, and **CSV file storage** to help college students organize assignments, study schedules, project milestones, and personal deadlines while visualizing their productivity.

---

## 1. Problem Statement

College students juggle multiple concurrent responsibilities: lab assignments, exam revision, capstone projects, and personal errands. Relying on scattered sticky notes or unorganized to-do lists makes it hard to track upcoming deadlines, prioritize urgent work, or measure study consistency over time. Students need a clean, centralized, beginner-friendly productivity system that permanently saves tasks and converts raw task records into clear visual insights.

---

## 2. Objectives

- Provide an intuitive, responsive web dashboard for managing student tasks across **Study**, **Assignment**, **Personal**, and **Project** categories.
- Support complete **CRUD** operations (**Create, Read, Update, Delete**), search, multi-criteria filtering, and one-click task completion toggling.
- Store all task data permanently in a structured CSV file (`data/tasks.csv`) without requiring an external database server.
- Perform real-time data analysis using **Pandas** (completion rates, category breakdown, priority workload, and upcoming deadlines).
- Generate dynamic visual charts using **Matplotlib** (`status_pie.png`, `category_bar.png`, `productivity_overview.png`) from live application data.
- Validate all user inputs and handle edge cases (empty fields, invalid dates, bad IDs, missing/empty CSV files) gracefully without crashing.

---

## 3. Technologies Used

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend** | Python 3.15, Flask 3.1.3 | Routing, request handling, template rendering, JSON APIs |
| **Data Analysis** | Pandas 3.1.2 | CSV DataFrame ingestion, grouping, percentage & deadline calculation |
| **Visualization** | Matplotlib 3.11.2 (`Agg` backend) | Dynamic PNG charts saved to `static/charts/` |
| **Storage** | CSV (`data/tasks.csv`) | Human-readable, permanent local storage |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Responsive SaaS layout, modals, client-side validation, auto-filters |
| **Testing** | Pytest 9.2.0 | Automated unit and Flask integration test suite |

---

## 4. Features

- **Productivity Dashboard (`/`)**:
  - Personalized welcome banner with today's date and overall completion progress bar.
  - 6 live KPI cards: **Total Tasks**, **Completed Tasks**, **Pending Tasks**, **High Priority Tasks**, **Completion Percentage**, and **Upcoming Deadlines** (due within 7 days or overdue).
  - Live Matplotlib **Productivity Overview** and **Completion Split** charts.
  - **Upcoming Deadlines** alert list and **Focus Queue** with instant status toggle.
- **Task Manager (`/tasks`)**:
  - **Add** new tasks via the Quick-Add modal (Title, Description, Category, Priority, Due Date).
  - **View** all tasks with Task ID, description, category/priority/status badges, due date, and creation date.
  - **Update** existing tasks using the pre-filled Edit modal.
  - **Delete** tasks safely with a confirmation modal.
  - **Search** by Task ID, title, description, or category keyword.
  - **Filter** by Category (`Study`, `Assignment`, `Personal`, `Project`), Priority (`High`, `Medium`, `Low`), and Status (`Pending`, `Completed`).
  - **Mark Completed / Pending** with one click.
- **Analytics & Reports (`/analytics`)**:
  - Pandas-computed category-wise completion rates and priority workload tables.
  - 3 live Matplotlib charts rendered from current CSV records.
  - Upcoming and overdue deadline breakdown.
- **JSON API Endpoints**:
  - `GET /api/tasks` — returns filtered task records as JSON.
  - `GET /api/analytics` — returns the Pandas productivity summary as JSON.

---

## 5. Project Structure

```text
student_productivity_hub/
├── app.py                      # Flask routes, error handlers, app factory
├── task_manager.py             # CSV storage, input validation, CRUD & filtering
├── analytics.py                # Pandas analysis & Matplotlib chart generation
├── requirements.txt            # Python package dependencies
├── README.md                   # Project overview & setup guide
├── report.md                   # Formal capstone project report
├── data/
│   └── tasks.csv               # Permanent CSV database (with 8 [Sample] tasks)
├── static/
│   ├── css/
│   │   └── style.css           # Purple/blue/white responsive SaaS stylesheet
│   ├── js/
│   │   └── script.js           # Sidebar drawer, modals, validation & UI helpers
│   └── charts/                 # Generated Matplotlib PNG charts
│       ├── status_pie.png
│       ├── category_bar.png
│       └── productivity_overview.png
├── templates/
│   ├── base.html               # Shared sidebar, topbar, flash messages, Add modal
│   ├── index.html              # Dashboard overview page
│   ├── tasks.html              # Task management page
│   └── analytics.html          # Analytics & visual reports page
└── tests/
    └── test_app.py             # Automated pytest suite
```

---

## 6. Installation & How to Run (Windows / VS Code)

1. **Open the project folder** `student_productivity_hub` in VS Code (`File -> Open Folder...`).
2. **Open the VS Code Integrated Terminal** (`Ctrl + ~`).
3. **Create and activate a virtual environment** (skip creation if `.venv` already exists):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
4. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
5. **Run the Flask application**:
   ```powershell
   python app.py
   ```
6. **Open in your browser**:
   Navigate to `http://127.0.0.1:5000`

### Running Automated Tests

```powershell
pytest tests/test_app.py -v
```

---

## 7. Example Outputs (Observed on Sample Dataset)

With the 8 pre-loaded `[Sample]` records in `data/tasks.csv` (as of `2026-12-12`), `/api/analytics` reports:

- **Total Tasks**: `8`
- **Completed Tasks**: `3`
- **Pending Tasks**: `5`
- **High Priority Tasks**: `3` (`3` pending)
- **Completion Percentage**: `37.5%`
- **Upcoming Deadlines (within 7 days)**: `5`
- **Category Breakdown**:
  - `Study`: 2 total (0 completed, 2 pending, `0.0%`)
  - `Assignment`: 2 total (0 completed, 2 pending, `0.0%`)
  - `Personal`: 2 total (2 completed, 0 pending, `100.0%`)
  - `Project`: 2 total (1 completed, 1 pending, `50.0%`)

Generated chart files in `static/charts/`:
- `status_pie.png` — Donut chart comparing Completed (`37.5%`) vs Pending (`62.5%`).
- `category_bar.png` — Grouped bar chart comparing Completed vs Pending counts per category.
- `productivity_overview.png` — Two-panel chart showing Workload by Priority and Completion Rate by Category.
