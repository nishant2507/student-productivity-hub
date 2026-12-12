"""
analytics.py
------------
Uses Pandas to analyze task records stored in CSV and Matplotlib to
generate live visual productivity charts saved to static/charts/.
"""

from datetime import date
import threading
from pathlib import Path

# Use non-interactive 'Agg' backend so Matplotlib works safely inside Flask
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pandas as pd

from task_manager import (
    CSV_COLUMNS,
    DEFAULT_CSV_PATH,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    ensure_data_file,
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CHARTS_DIR = BASE_DIR / "static" / "charts"

# Lock ensures thread-safe chart rendering when Flask handles concurrent requests
_CHART_LOCK = threading.Lock()

# Cohesive Purple, Blue, and White palette matching the web UI
COLOR_INDIGO = "#4F46E5"
COLOR_PURPLE = "#7C3AED"
COLOR_BLUE = "#3B82F6"
COLOR_LIGHT_BLUE = "#93C5FD"
COLOR_TEAL = "#0EA5E9"
COLOR_SLATE = "#64748B"
COLOR_GRID = "#E2E8F0"
COLOR_BG = "#FFFFFF"
COLOR_TEXT = "#1E293B"


def load_tasks_dataframe(csv_path=DEFAULT_CSV_PATH):
    """
    Load task records into a Pandas DataFrame.
    Safely handles missing files, empty CSVs, and invalid dates.
    """
    path = Path(csv_path)
    ensure_data_file(path)

    try:
        df = pd.read_csv(path, dtype=str)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS)
    except Exception:
        return pd.DataFrame(columns=CSV_COLUMNS)

    if df.empty:
        return pd.DataFrame(columns=CSV_COLUMNS)

    # Ensure all expected columns exist
    for column in CSV_COLUMNS:
        if column not in df.columns:
            df[column] = ""

    df = df[CSV_COLUMNS].copy()
    df["title"] = df["title"].fillna("").str.strip()
    df["category"] = df["category"].fillna("").str.strip().str.title()
    df["priority"] = df["priority"].fillna("").str.strip().str.title()
    df["status"] = df["status"].fillna("Pending").str.strip().str.title()
    df["due_date"] = df["due_date"].fillna("").str.strip()

    # Keep only valid rows so analytics never fail on corrupted data
    df = df[
        (df["title"] != "")
        & (df["category"].isin(VALID_CATEGORIES))
        & (df["priority"].isin(VALID_PRIORITIES))
        & (df["status"].isin(["Pending", "Completed"]))
    ].copy()

    df["due_date_dt"] = pd.to_datetime(df["due_date"], format="%Y-%m-%d", errors="coerce")
    df = df.dropna(subset=["due_date_dt"]).copy()
    return df


def analyze_productivity(csv_path=DEFAULT_CSV_PATH, reference_date=None):
    """
    Analyze student task records using Pandas and return summary metrics,
    category breakdown, priority breakdown, and upcoming deadlines.
    """
    today = reference_date or date.today()
    today_ts = pd.Timestamp(today)
    df = load_tasks_dataframe(csv_path)

    total_tasks = int(len(df))
    if total_tasks == 0:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "pending_tasks": 0,
            "high_priority_tasks": 0,
            "high_priority_pending": 0,
            "overdue_tasks": 0,
            "completion_percentage": 0.0,
            "category_breakdown": [
                {"category": cat, "total": 0, "completed": 0, "pending": 0, "completion_rate": 0.0}
                for cat in VALID_CATEGORIES
            ],
            "priority_breakdown": [
                {"priority": pri, "total": 0, "completed": 0, "pending": 0}
                for pri in VALID_PRIORITIES
            ],
            "upcoming_deadlines": [],
            "upcoming_count": 0,
        }

    completed_tasks = int((df["status"] == "Completed").sum())
    pending_tasks = int((df["status"] == "Pending").sum())
    high_priority_tasks = int((df["priority"] == "High").sum())
    high_priority_pending = int(
        ((df["priority"] == "High") & (df["status"] == "Pending")).sum()
    )
    completion_percentage = round((completed_tasks / total_tasks) * 100, 1)

    # Category-wise breakdown using Pandas filtering/aggregation
    category_breakdown = []
    for category in VALID_CATEGORIES:
        cat_df = df[df["category"] == category]
        cat_total = int(len(cat_df))
        cat_completed = int((cat_df["status"] == "Completed").sum())
        cat_pending = int((cat_df["status"] == "Pending").sum())
        cat_rate = round((cat_completed / cat_total) * 100, 1) if cat_total > 0 else 0.0
        category_breakdown.append(
            {
                "category": category,
                "total": cat_total,
                "completed": cat_completed,
                "pending": cat_pending,
                "completion_rate": cat_rate,
            }
        )

    # Priority-wise breakdown using Pandas filtering/aggregation
    priority_breakdown = []
    for priority in VALID_PRIORITIES:
        pri_df = df[df["priority"] == priority]
        priority_breakdown.append(
            {
                "priority": priority,
                "total": int(len(pri_df)),
                "completed": int((pri_df["status"] == "Completed").sum()),
                "pending": int((pri_df["status"] == "Pending").sum()),
            }
        )

    # Identify overdue and upcoming deadlines (Pending tasks due within next 7 days or overdue)
    pending_df = df[df["status"] == "Pending"].copy()
    pending_df["days_remaining"] = (pending_df["due_date_dt"] - today_ts).dt.days
    overdue_tasks = int((pending_df["days_remaining"] < 0).sum())

    upcoming_df = pending_df[pending_df["days_remaining"] <= 7].sort_values(
        by=["due_date_dt", "priority"], ascending=[True, True]
    )

    upcoming_deadlines = []
    for _, row in upcoming_df.iterrows():
        days = int(row["days_remaining"])
        if days < 0:
            due_badge = f"Overdue by {abs(days)}d"
            urgency_class = "overdue"
        elif days == 0:
            due_badge = "Due Today"
            urgency_class = "today"
        elif days == 1:
            due_badge = "Due Tomorrow"
            urgency_class = "soon"
        else:
            due_badge = f"In {days} days"
            urgency_class = "upcoming"

        upcoming_deadlines.append(
            {
                "task_id": int(row["task_id"]) if str(row["task_id"]).isdigit() else row["task_id"],
                "title": row["title"],
                "category": row["category"],
                "priority": row["priority"],
                "due_date": row["due_date"],
                "days_remaining": days,
                "due_badge": due_badge,
                "urgency_class": urgency_class,
            }
        )

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "high_priority_tasks": high_priority_tasks,
        "high_priority_pending": high_priority_pending,
        "overdue_tasks": overdue_tasks,
        "completion_percentage": completion_percentage,
        "category_breakdown": category_breakdown,
        "priority_breakdown": priority_breakdown,
        "upcoming_deadlines": upcoming_deadlines,
        "upcoming_count": len(upcoming_deadlines),
    }


def _save_empty_chart(output_path, title, message):
    """Render a clean empty-state chart so no broken image ever appears."""
    fig, ax = plt.subplots(figsize=(6.2, 4.2), dpi=150)
    fig.patch.set_facecolor(COLOR_BG)
    ax.set_facecolor("#F8FAFC")
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        fontsize=11,
        color=COLOR_SLATE,
        fontweight="medium",
    )
    ax.set_title(title, fontsize=13, fontweight="bold", color=COLOR_TEXT, pad=12)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(COLOR_GRID)
    plt.tight_layout()
    fig.savefig(output_path, facecolor=COLOR_BG)
    plt.close(fig)


def generate_status_pie_chart(summary, output_path):
    """Generate a donut/pie chart showing Completed vs Pending tasks."""
    completed = summary["completed_tasks"]
    pending = summary["pending_tasks"]
    total = summary["total_tasks"]

    if total == 0:
        _save_empty_chart(
            output_path,
            "Completed vs Pending Tasks",
            "No tasks recorded yet.\nAdd your first task to view completion breakdown.",
        )
        return

    labels = []
    values = []
    colors = []
    if completed > 0:
        labels.append(f"Completed ({completed})")
        values.append(completed)
        colors.append(COLOR_INDIGO)
    if pending > 0:
        labels.append(f"Pending ({pending})")
        values.append(pending)
        colors.append(COLOR_LIGHT_BLUE)

    fig, ax = plt.subplots(figsize=(6.2, 4.2), dpi=150)
    fig.patch.set_facecolor(COLOR_BG)
    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        colors=colors,
        autopct="%1.1f%%",
        startangle=140,
        pctdistance=0.76,
        wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 2.5},
        textprops={"fontsize": 10, "color": COLOR_TEXT, "fontweight": "semibold"},
    )
    for autotext in autotexts:
        autotext.set_color("#FFFFFF" if len(values) == 1 or autotext.get_text() else COLOR_TEXT)
    # Improve contrast on light blue wedge text
    for idx, autotext in enumerate(autotexts):
        if colors[idx] == COLOR_INDIGO:
            autotext.set_color("#FFFFFF")
        else:
            autotext.set_color("#1E3A8A")

    ax.text(
        0,
        0,
        f"{summary['completion_percentage']}%\nDone",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color=COLOR_TEXT,
    )
    ax.set_title("Completed vs Pending Tasks", fontsize=13, fontweight="bold", color=COLOR_TEXT, pad=12)
    ax.axis("equal")
    plt.tight_layout()
    fig.savefig(output_path, facecolor=COLOR_BG)
    plt.close(fig)


def generate_category_bar_chart(summary, output_path):
    """Generate a grouped bar chart showing category-wise Completed vs Pending tasks."""
    breakdown = summary["category_breakdown"]
    categories = [item["category"] for item in breakdown]
    completed_counts = [item["completed"] for item in breakdown]
    pending_counts = [item["pending"] for item in breakdown]

    if summary["total_tasks"] == 0:
        _save_empty_chart(
            output_path,
            "Category-Wise Task Distribution",
            "No tasks recorded yet.\nTasks by category will appear here.",
        )
        return

    fig, ax = plt.subplots(figsize=(6.6, 4.2), dpi=150)
    fig.patch.set_facecolor(COLOR_BG)
    ax.set_facecolor(COLOR_BG)

    x_positions = range(len(categories))
    bar_width = 0.35

    bars_completed = ax.bar(
        [x - bar_width / 2 for x in x_positions],
        completed_counts,
        width=bar_width,
        label="Completed",
        color=COLOR_PURPLE,
        zorder=3,
    )
    bars_pending = ax.bar(
        [x + bar_width / 2 for x in x_positions],
        pending_counts,
        width=bar_width,
        label="Pending",
        color=COLOR_BLUE,
        zorder=3,
    )

    # Add integer labels above bars
    for bar in list(bars_completed) + list(bars_pending):
        height = bar.get_height()
        if height > 0:
            ax.annotate(
                f"{int(height)}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="semibold",
                color=COLOR_TEXT,
            )

    max_count = max(completed_counts + pending_counts + [1])
    ax.set_ylim(0, max_count + 1)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xticks(list(x_positions))
    ax.set_xticklabels(categories, fontsize=10, color=COLOR_TEXT, fontweight="medium")
    ax.set_ylabel("Number of Tasks", fontsize=10, color=COLOR_SLATE)
    ax.set_title("Category-Wise Tasks (Completed vs Pending)", fontsize=13, fontweight="bold", color=COLOR_TEXT, pad=12)
    ax.yaxis.grid(True, linestyle="--", alpha=0.6, color=COLOR_GRID, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(COLOR_GRID)
    ax.spines["bottom"].set_color(COLOR_GRID)
    ax.legend(frameon=False, loc="upper right")

    plt.tight_layout()
    fig.savefig(output_path, facecolor=COLOR_BG)
    plt.close(fig)


def generate_productivity_overview_chart(summary, output_path):
    """
    Generate a 2-panel productivity overview chart:
    Left: Priority-wise task load (Completed vs Pending)
    Right: Completion percentage across categories
    """
    if summary["total_tasks"] == 0:
        _save_empty_chart(
            output_path,
            "Productivity Overview",
            "No tasks recorded yet.\nPriority & completion insights will appear here.",
        )
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=150)
    fig.patch.set_facecolor(COLOR_BG)

    # --- Panel 1: Priority Breakdown (Stacked Horizontal or Vertical Bar) ---
    pri_data = summary["priority_breakdown"]
    priorities = [item["priority"] for item in pri_data]
    pri_completed = [item["completed"] for item in pri_data]
    pri_pending = [item["pending"] for item in pri_data]

    ax1.set_facecolor(COLOR_BG)
    x_pos = range(len(priorities))
    ax1.bar(x_pos, pri_completed, width=0.48, label="Completed", color=COLOR_INDIGO, zorder=3)
    ax1.bar(
        x_pos,
        pri_pending,
        width=0.48,
        bottom=pri_completed,
        label="Pending",
        color=COLOR_LIGHT_BLUE,
        zorder=3,
    )

    for idx in x_pos:
        total_pri = pri_completed[idx] + pri_pending[idx]
        if total_pri > 0:
            ax1.annotate(
                f"{total_pri}",
                xy=(idx, total_pri),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="semibold",
                color=COLOR_TEXT,
            )

    max_pri = max([c + p for c, p in zip(pri_completed, pri_pending)] + [1])
    ax1.set_ylim(0, max_pri + 1)
    ax1.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax1.set_xticks(list(x_pos))
    ax1.set_xticklabels(priorities, fontsize=10, color=COLOR_TEXT, fontweight="medium")
    ax1.set_ylabel("Tasks", fontsize=10, color=COLOR_SLATE)
    ax1.set_title("Workload by Priority", fontsize=12, fontweight="bold", color=COLOR_TEXT, pad=10)
    ax1.yaxis.grid(True, linestyle="--", alpha=0.6, color=COLOR_GRID, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_color(COLOR_GRID)
    ax1.spines["bottom"].set_color(COLOR_GRID)
    ax1.legend(frameon=False, loc="upper right", fontsize=9)

    # --- Panel 2: Category Completion Rate (%) ---
    cat_data = summary["category_breakdown"]
    categories = [item["category"] for item in cat_data]
    rates = [item["completion_rate"] for item in cat_data]

    ax2.set_facecolor(COLOR_BG)
    y_pos = range(len(categories))
    bar_colors = [COLOR_PURPLE, COLOR_INDIGO, COLOR_BLUE, COLOR_TEAL]
    bars = ax2.barh(list(y_pos), rates, height=0.52, color=bar_colors, zorder=3)

    for bar, rate in zip(bars, rates):
        ax2.annotate(
            f"{rate:.0f}%",
            xy=(rate, bar.get_y() + bar.get_height() / 2),
            xytext=(5, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=9,
            fontweight="semibold",
            color=COLOR_TEXT,
        )

    ax2.set_xlim(0, 118)
    ax2.set_yticks(list(y_pos))
    ax2.set_yticklabels(categories, fontsize=10, color=COLOR_TEXT, fontweight="medium")
    ax2.invert_yaxis()
    ax2.set_xlabel("Completion Rate (%)", fontsize=10, color=COLOR_SLATE)
    ax2.set_title("Completion Rate by Category", fontsize=12, fontweight="bold", color=COLOR_TEXT, pad=10)
    ax2.xaxis.grid(True, linestyle="--", alpha=0.6, color=COLOR_GRID, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color(COLOR_GRID)
    ax2.spines["bottom"].set_color(COLOR_GRID)

    plt.tight_layout(pad=1.6)
    fig.savefig(output_path, facecolor=COLOR_BG)
    plt.close(fig)


def generate_all_charts(csv_path=DEFAULT_CSV_PATH, charts_dir=DEFAULT_CHARTS_DIR, reference_date=None):
    """
    Run Pandas productivity analysis and regenerate all Matplotlib chart PNGs
    using live task data. Returns the analysis summary dictionary and chart filenames.
    """
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = analyze_productivity(csv_path=csv_path, reference_date=reference_date)

    pie_path = out_dir / "status_pie.png"
    bar_path = out_dir / "category_bar.png"
    overview_path = out_dir / "productivity_overview.png"

    with _CHART_LOCK:
        generate_status_pie_chart(summary, pie_path)
        generate_category_bar_chart(summary, bar_path)
        generate_productivity_overview_chart(summary, overview_path)

    return summary, {
        "status_pie": "charts/status_pie.png",
        "category_bar": "charts/category_bar.png",
        "productivity_overview": "charts/productivity_overview.png",
    }
