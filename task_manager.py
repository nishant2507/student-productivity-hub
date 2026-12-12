"""
task_manager.py
---------------
Handles all task validation, CRUD operations (Create, Read, Update, Delete),
searching, filtering, and permanent CSV file storage for the
Student Productivity Hub application.
"""

import csv
from datetime import date, datetime
from pathlib import Path

# Default path to the CSV data file inside the project directory
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CSV_PATH = BASE_DIR / "data" / "tasks.csv"

# Column headers used in tasks.csv
CSV_COLUMNS = [
    "task_id",
    "title",
    "description",
    "category",
    "priority",
    "due_date",
    "status",
    "created_at",
]

# Allowed field values for strict validation
VALID_CATEGORIES = ("Study", "Assignment", "Personal", "Project")
VALID_PRIORITIES = ("High", "Medium", "Low")
VALID_STATUSES = ("Pending", "Completed")

# Priority order used when sorting tasks (lower number = higher urgency)
PRIORITY_ORDER = {"High": 1, "Medium": 2, "Low": 3}


class TaskValidationError(ValueError):
    """Raised when user-submitted task data or a task ID fails validation."""


class TaskNotFoundError(LookupError):
    """Raised when a requested task ID does not exist in storage."""


def ensure_data_file(csv_path=DEFAULT_CSV_PATH):
    """
    Ensure the data directory and tasks.csv file exist.
    If the file does not exist or is completely empty (0 bytes),
    create it with the required CSV header row.
    """
    path = Path(csv_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists() or path.stat().st_size == 0:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
            writer.writeheader()


def parse_task_id(raw_id):
    """
    Validate and convert a raw task ID into a positive integer.
    Raises TaskValidationError if the ID is missing or not a positive integer.
    """
    if raw_id is None or str(raw_id).strip() == "":
        raise TaskValidationError("Task ID is required.")

    try:
        task_id = int(str(raw_id).strip())
    except ValueError as exc:
        raise TaskValidationError(
            f"Invalid task ID '{raw_id}'. Task ID must be a positive number."
        ) from exc

    if task_id <= 0:
        raise TaskValidationError(
            f"Invalid task ID '{raw_id}'. Task ID must be greater than zero."
        )

    return task_id


def validate_task_data(title, description, category, priority, due_date, status="Pending"):
    """
    Validate all task fields and return a cleaned dictionary of values.
    Raises TaskValidationError with a clear message if any field is invalid.
    """
    clean_title = (title or "").strip()
    clean_description = (description or "").strip()
    clean_category = (category or "").strip().title()
    clean_priority = (priority or "").strip().title()
    clean_due_date = (due_date or "").strip()
    clean_status = (status or "Pending").strip().title()

    # Check required fields
    missing_fields = []
    if not clean_title:
        missing_fields.append("Task Title")
    if not clean_category:
        missing_fields.append("Category")
    if not clean_priority:
        missing_fields.append("Priority")
    if not clean_due_date:
        missing_fields.append("Due Date")

    if missing_fields:
        if len(missing_fields) == 1 and missing_fields[0] == "Task Title":
            raise TaskValidationError("Task title cannot be empty.")
        raise TaskValidationError(
            f"Missing required field(s): {', '.join(missing_fields)}."
        )

    if len(clean_title) > 150:
        raise TaskValidationError("Task title must be 150 characters or fewer.")

    if len(clean_description) > 500:
        raise TaskValidationError("Description must be 500 characters or fewer.")

    if clean_category not in VALID_CATEGORIES:
        raise TaskValidationError(
            f"Invalid category '{category}'. Allowed values: {', '.join(VALID_CATEGORIES)}."
        )

    if clean_priority not in VALID_PRIORITIES:
        raise TaskValidationError(
            f"Invalid priority '{priority}'. Allowed values: {', '.join(VALID_PRIORITIES)}."
        )

    if clean_status not in VALID_STATUSES:
        raise TaskValidationError(
            f"Invalid status '{status}'. Allowed values: {', '.join(VALID_STATUSES)}."
        )

    # Strictly validate YYYY-MM-DD format
    try:
        datetime.strptime(clean_due_date, "%Y-%m-%d")
    except ValueError as exc:
        raise TaskValidationError(
            f"Invalid due date '{due_date}'. Please enter a valid date in YYYY-MM-DD format."
        ) from exc

    return {
        "title": clean_title,
        "description": clean_description,
        "category": clean_category,
        "priority": clean_priority,
        "due_date": clean_due_date,
        "status": clean_status,
    }


def load_tasks(csv_path=DEFAULT_CSV_PATH):
    """
    Read all valid tasks from the CSV file.
    Automatically handles missing files, empty CSVs, or malformed rows without crashing.
    """
    path = Path(csv_path)
    ensure_data_file(path)

    tasks = []
    try:
        with path.open("r", newline="", encoding="utf-8") as file:
            content = file.read().strip()
            if not content:
                # Re-write header if file contained only whitespace
                ensure_data_file(path)
                return []

        with path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames:
                return []

            for row in reader:
                if not row:
                    continue
                try:
                    task_id = parse_task_id(row.get("task_id"))
                    cleaned = validate_task_data(
                        title=row.get("title", ""),
                        description=row.get("description", ""),
                        category=row.get("category", ""),
                        priority=row.get("priority", ""),
                        due_date=row.get("due_date", ""),
                        status=row.get("status", "Pending"),
                    )
                    created_at = (row.get("created_at") or date.today().isoformat()).strip()
                    tasks.append(
                        {
                            "task_id": task_id,
                            "title": cleaned["title"],
                            "description": cleaned["description"],
                            "category": cleaned["category"],
                            "priority": cleaned["priority"],
                            "due_date": cleaned["due_date"],
                            "status": cleaned["status"],
                            "created_at": created_at,
                        }
                    )
                except TaskValidationError:
                    # Skip corrupted/incomplete CSV row instead of crashing the app
                    continue
    except OSError as exc:
        raise RuntimeError(f"Unable to read task data file: {exc}") from exc

    return tasks


def save_tasks(tasks, csv_path=DEFAULT_CSV_PATH):
    """Write the complete list of tasks back to the CSV file."""
    path = Path(csv_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for task in tasks:
            writer.writerow(
                {
                    "task_id": task["task_id"],
                    "title": task["title"],
                    "description": task["description"],
                    "category": task["category"],
                    "priority": task["priority"],
                    "due_date": task["due_date"],
                    "status": task["status"],
                    "created_at": task["created_at"],
                }
            )


def get_task_by_id(task_id, csv_path=DEFAULT_CSV_PATH):
    """Retrieve a single task by ID or raise TaskNotFoundError."""
    parsed_id = parse_task_id(task_id)
    tasks = load_tasks(csv_path)
    for task in tasks:
        if task["task_id"] == parsed_id:
            return task
    raise TaskNotFoundError(f"Task #{parsed_id} was not found.")


def add_task(
    title,
    description,
    category,
    priority,
    due_date,
    status="Pending",
    csv_path=DEFAULT_CSV_PATH,
):
    """Validate inputs, assign a new unique Task ID, and save the task to CSV."""
    cleaned = validate_task_data(title, description, category, priority, due_date, status)
    tasks = load_tasks(csv_path)
    next_id = max((task["task_id"] for task in tasks), default=0) + 1

    new_task = {
        "task_id": next_id,
        "title": cleaned["title"],
        "description": cleaned["description"],
        "category": cleaned["category"],
        "priority": cleaned["priority"],
        "due_date": cleaned["due_date"],
        "status": cleaned["status"],
        "created_at": date.today().isoformat(),
    }
    tasks.append(new_task)
    save_tasks(tasks, csv_path)
    return new_task


def update_task(
    task_id,
    title,
    description,
    category,
    priority,
    due_date,
    status="Pending",
    csv_path=DEFAULT_CSV_PATH,
):
    """Update an existing task by ID and persist changes to CSV."""
    parsed_id = parse_task_id(task_id)
    cleaned = validate_task_data(title, description, category, priority, due_date, status)
    tasks = load_tasks(csv_path)

    for index, task in enumerate(tasks):
        if task["task_id"] == parsed_id:
            updated_task = {
                "task_id": parsed_id,
                "title": cleaned["title"],
                "description": cleaned["description"],
                "category": cleaned["category"],
                "priority": cleaned["priority"],
                "due_date": cleaned["due_date"],
                "status": cleaned["status"],
                "created_at": task["created_at"],
            }
            tasks[index] = updated_task
            save_tasks(tasks, csv_path)
            return updated_task

    raise TaskNotFoundError(f"Task #{parsed_id} was not found.")


def toggle_task_status(task_id, csv_path=DEFAULT_CSV_PATH):
    """Toggle a task between 'Pending' and 'Completed'."""
    parsed_id = parse_task_id(task_id)
    tasks = load_tasks(csv_path)

    for task in tasks:
        if task["task_id"] == parsed_id:
            task["status"] = "Completed" if task["status"] == "Pending" else "Pending"
            save_tasks(tasks, csv_path)
            return task

    raise TaskNotFoundError(f"Task #{parsed_id} was not found.")


def delete_task(task_id, csv_path=DEFAULT_CSV_PATH):
    """Delete a task by ID from the CSV file and return the removed record."""
    parsed_id = parse_task_id(task_id)
    tasks = load_tasks(csv_path)

    for index, task in enumerate(tasks):
        if task["task_id"] == parsed_id:
            removed = tasks.pop(index)
            save_tasks(tasks, csv_path)
            return removed

    raise TaskNotFoundError(f"Task #{parsed_id} was not found.")


def filter_tasks(tasks, search_query="", category="All", priority="All", status="All"):
    """
    Filter tasks by search keyword, category, priority, and status,
    then sort by status (Pending first), due_date, and priority.
    """
    query = (search_query or "").strip().lower()
    selected_category = (category or "All").strip()
    selected_priority = (priority or "All").strip()
    selected_status = (status or "All").strip()

    filtered = []
    for task in tasks:
        if selected_category != "All" and task["category"] != selected_category:
            continue
        if selected_priority != "All" and task["priority"] != selected_priority:
            continue
        if selected_status != "All" and task["status"] != selected_status:
            continue

        if query:
            searchable = (
                f"{task['task_id']} {task['title']} {task['description']} {task['category']}"
            ).lower()
            if query not in searchable:
                continue

        filtered.append(task)

    # Sort Pending tasks ahead of Completed tasks, then earliest due date, then priority
    filtered.sort(
        key=lambda t: (
            0 if t["status"] == "Pending" else 1,
            t["due_date"],
            PRIORITY_ORDER.get(t["priority"], 9),
            t["task_id"],
        )
    )
    return filtered
