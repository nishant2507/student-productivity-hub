"""
app.py
------
Main Flask web application for Student Productivity Hub - Smart Task & Study Tracker.
Connects task_manager.py (CSV CRUD & validation) and analytics.py (Pandas + Matplotlib)
to responsive HTML templates.
"""

from datetime import date
import time
from pathlib import Path

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from analytics import DEFAULT_CHARTS_DIR, analyze_productivity, generate_all_charts
from task_manager import (
    DEFAULT_CSV_PATH,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
    TaskNotFoundError,
    TaskValidationError,
    add_task,
    delete_task,
    ensure_data_file,
    filter_tasks,
    get_task_by_id,
    load_tasks,
    toggle_task_status,
    update_task,
)


def create_app(csv_path=None, charts_dir=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.secret_key = "student-productivity-hub-capstone-secret"

    resolved_csv = Path(csv_path) if csv_path else DEFAULT_CSV_PATH
    resolved_charts = Path(charts_dir) if charts_dir else DEFAULT_CHARTS_DIR

    app.config["CSV_PATH"] = resolved_csv
    app.config["CHARTS_DIR"] = resolved_charts

    # Ensure data/tasks.csv and static/charts/ exist on startup
    ensure_data_file(resolved_csv)
    resolved_charts.mkdir(parents=True, exist_ok=True)

    def _safe_redirect_target(target, fallback="tasks"):
        """Allow redirects only to safe internal paths."""
        if target in ("/", "/tasks", "/analytics"):
            return target
        return url_for(fallback)

    def _wants_json():
        """Detect whether the caller expects a JSON response."""
        return (
            request.is_json
            or request.headers.get("X-Requested-With") == "XMLHttpRequest"
            or request.accept_mimetypes.best == "application/json"
        )

    @app.context_processor
    def inject_global_template_vars():
        """Make common dates and option lists available across all templates."""
        today = date.today()
        return {
            "today_iso": today.isoformat(),
            "today_display": today.strftime("%A, %d %B %Y"),
            "categories": VALID_CATEGORIES,
            "priorities": VALID_PRIORITIES,
            "statuses": VALID_STATUSES,
        }

    @app.route("/")
    def dashboard():
        """Render the main productivity dashboard with summary cards and live charts."""
        summary, charts = generate_all_charts(
            csv_path=app.config["CSV_PATH"],
            charts_dir=app.config["CHARTS_DIR"],
        )
        all_tasks = load_tasks(app.config["CSV_PATH"])
        prioritized_tasks = filter_tasks(all_tasks)
        recent_tasks = prioritized_tasks[:6]

        return render_template(
            "index.html",
            active_page="dashboard",
            summary=summary,
            charts=charts,
            chart_version=int(time.time() * 1000),
            recent_tasks=recent_tasks,
        )

    @app.route("/tasks")
    def tasks_page():
        """Render the task management page with search and filter support."""
        search_query = request.args.get("q", "").strip()
        selected_category = request.args.get("category", "All").strip() or "All"
        selected_priority = request.args.get("priority", "All").strip() or "All"
        selected_status = request.args.get("status", "All").strip() or "All"

        all_tasks = load_tasks(app.config["CSV_PATH"])
        filtered_tasks = filter_tasks(
            all_tasks,
            search_query=search_query,
            category=selected_category,
            priority=selected_priority,
            status=selected_status,
        )
        summary = analyze_productivity(app.config["CSV_PATH"])

        # Optional edit query param fallback if JavaScript is unavailable
        edit_task = None
        edit_id = request.args.get("edit", "").strip()
        if edit_id:
            try:
                edit_task = get_task_by_id(edit_id, app.config["CSV_PATH"])
            except (TaskValidationError, TaskNotFoundError) as exc:
                flash(str(exc), "error")

        return render_template(
            "tasks.html",
            active_page="tasks",
            tasks=filtered_tasks,
            total_unfiltered=len(all_tasks),
            summary=summary,
            search_query=search_query,
            selected_category=selected_category,
            selected_priority=selected_priority,
            selected_status=selected_status,
            edit_task=edit_task,
        )

    @app.route("/tasks/add", methods=["POST"])
    def add_task_route():
        """Validate and store a newly submitted task in tasks.csv."""
        payload = request.get_json(silent=True) if request.is_json else request.form
        next_page = _safe_redirect_target(payload.get("next", "/tasks"), fallback="tasks_page")

        try:
            created = add_task(
                title=payload.get("title", ""),
                description=payload.get("description", ""),
                category=payload.get("category", ""),
                priority=payload.get("priority", ""),
                due_date=payload.get("due_date", ""),
                status=payload.get("status", "Pending"),
                csv_path=app.config["CSV_PATH"],
            )
        except TaskValidationError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 400
            flash(str(exc), "error")
            return redirect(next_page)

        if _wants_json():
            return jsonify({"ok": True, "task": created}), 201

        flash(f"Task #{created['task_id']} '{created['title']}' added successfully!", "success")
        return redirect(next_page)

    @app.route("/tasks/update/<raw_task_id>", methods=["POST"])
    def update_task_route(raw_task_id):
        """Validate and update an existing task in tasks.csv."""
        payload = request.get_json(silent=True) if request.is_json else request.form
        next_page = _safe_redirect_target(payload.get("next", "/tasks"), fallback="tasks_page")

        try:
            updated = update_task(
                task_id=raw_task_id,
                title=payload.get("title", ""),
                description=payload.get("description", ""),
                category=payload.get("category", ""),
                priority=payload.get("priority", ""),
                due_date=payload.get("due_date", ""),
                status=payload.get("status", "Pending"),
                csv_path=app.config["CSV_PATH"],
            )
        except TaskValidationError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 400
            flash(str(exc), "error")
            return redirect(next_page)
        except TaskNotFoundError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 404
            flash(str(exc), "error")
            return redirect(next_page)

        if _wants_json():
            return jsonify({"ok": True, "task": updated}), 200

        flash(f"Task #{updated['task_id']} '{updated['title']}' updated successfully!", "success")
        return redirect(next_page)

    @app.route("/tasks/toggle/<raw_task_id>", methods=["POST"])
    def toggle_task_route(raw_task_id):
        """Toggle a task status between Pending and Completed."""
        payload = request.get_json(silent=True) if request.is_json else request.form
        next_page = _safe_redirect_target(payload.get("next", "/tasks"), fallback="tasks_page")

        try:
            updated = toggle_task_status(raw_task_id, csv_path=app.config["CSV_PATH"])
        except TaskValidationError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 400
            flash(str(exc), "error")
            return redirect(next_page)
        except TaskNotFoundError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 404
            flash(str(exc), "error")
            return redirect(next_page)

        if _wants_json():
            return jsonify({"ok": True, "task": updated}), 200

        flash(
            f"Task #{updated['task_id']} marked as {updated['status']}.",
            "success",
        )
        return redirect(next_page)

    @app.route("/tasks/delete/<raw_task_id>", methods=["POST"])
    def delete_task_route(raw_task_id):
        """Delete a task by ID from tasks.csv."""
        payload = request.get_json(silent=True) if request.is_json else request.form
        next_page = _safe_redirect_target(payload.get("next", "/tasks"), fallback="tasks_page")

        try:
            removed = delete_task(raw_task_id, csv_path=app.config["CSV_PATH"])
        except TaskValidationError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 400
            flash(str(exc), "error")
            return redirect(next_page)
        except TaskNotFoundError as exc:
            if _wants_json():
                return jsonify({"ok": False, "error": str(exc)}), 404
            flash(str(exc), "error")
            return redirect(next_page)

        if _wants_json():
            return jsonify({"ok": True, "deleted": removed}), 200

        flash(f"Task #{removed['task_id']} '{removed['title']}' deleted.", "info")
        return redirect(next_page)

    @app.route("/analytics")
    def analytics_page():
        """Render the Pandas analytics & Matplotlib visual reports page."""
        summary, charts = generate_all_charts(
            csv_path=app.config["CSV_PATH"],
            charts_dir=app.config["CHARTS_DIR"],
        )
        return render_template(
            "analytics.html",
            active_page="analytics",
            summary=summary,
            charts=charts,
            chart_version=int(time.time() * 1000),
        )

    @app.route("/api/tasks", methods=["GET"])
    def api_tasks():
        """Return tasks as JSON (with optional search/category/priority/status filters)."""
        all_tasks = load_tasks(app.config["CSV_PATH"])
        filtered = filter_tasks(
            all_tasks,
            search_query=request.args.get("q", ""),
            category=request.args.get("category", "All"),
            priority=request.args.get("priority", "All"),
            status=request.args.get("status", "All"),
        )
        return jsonify({"ok": True, "count": len(filtered), "tasks": filtered})

    @app.route("/api/analytics", methods=["GET"])
    def api_analytics():
        """Return Pandas productivity summary as JSON."""
        summary = analyze_productivity(app.config["CSV_PATH"])
        return jsonify({"ok": True, "summary": summary})

    @app.route("/favicon.ico")
    def favicon():
        """Avoid 404 flash messages when browsers auto-request /favicon.ico."""
        return "", 204

    @app.errorhandler(404)
    def handle_not_found(_error):
        """Handle unknown URLs gracefully without showing a blank or broken page."""
        if _wants_json():
            return jsonify({"ok": False, "error": "Resource not found."}), 404
        if request.path.endswith((".ico", ".png", ".css", ".js", ".map")):
            return "Not found", 404
        flash("The requested page was not found. Redirected to Dashboard.", "error")
        return redirect(url_for("dashboard"))

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        """Handle invalid HTTP methods gracefully."""
        if _wants_json():
            return jsonify({"ok": False, "error": "Method not allowed."}), 405
        flash("Invalid request method. Please use the buttons on the page.", "error")
        return redirect(url_for("dashboard"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
