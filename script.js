/**
 * script.js
 * ---------
 * Lightweight vanilla JavaScript for Student Productivity Hub:
 * - Mobile sidebar drawer toggle
 * - Add / Edit / Delete modal dialogs
 * - Client-side validation (empty title, valid date) complementing Flask validation
 * - Auto-submit filter dropdowns and dismissible flash messages
 */

document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("sidebar");
    const sidebarBackdrop = document.getElementById("sidebarBackdrop");
    const openSidebarBtn = document.getElementById("openSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");

    function setSidebarOpen(isOpen) {
        if (!sidebar || !sidebarBackdrop) return;
        sidebar.classList.toggle("open", isOpen);
        sidebarBackdrop.classList.toggle("open", isOpen);
    }

    if (openSidebarBtn) {
        openSidebarBtn.addEventListener("click", () => setSidebarOpen(true));
    }
    if (closeSidebarBtn) {
        closeSidebarBtn.addEventListener("click", () => setSidebarOpen(false));
    }
    if (sidebarBackdrop) {
        sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
    }

    // Modal open & close helpers
    function openModal(modalId) {
        const modal = document.getElementById(modalId);
        if (!modal) return;
        modal.hidden = false;
        const firstInput = modal.querySelector("input[type='text'], input[type='search']");
        if (firstInput) {
            setTimeout(() => firstInput.focus(), 40);
        }
    }

    function closeModal(modalId) {
        const modal = document.getElementById(modalId);
        if (!modal) return;
        modal.hidden = true;
        const errorBox = modal.querySelector(".form-error-msg");
        if (errorBox) {
            errorBox.hidden = true;
            errorBox.textContent = "";
        }
    }

    document.querySelectorAll("[data-open-modal]").forEach((btn) => {
        btn.addEventListener("click", () => {
            setSidebarOpen(false);
            openModal(btn.getAttribute("data-open-modal"));
        });
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
        btn.addEventListener("click", () => {
            closeModal(btn.getAttribute("data-close-modal"));
        });
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            document.querySelectorAll(".modal:not([hidden])").forEach((modal) => {
                closeModal(modal.id);
            });
            setSidebarOpen(false);
        }
    });

    // Populate Edit Task Modal from button data-* attributes
    const editForm = document.getElementById("editTaskForm");
    const editModalTitle = document.getElementById("editTaskModalTitle");
    document.querySelectorAll(".js-edit-task").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (!editForm) return;
            const taskId = btn.dataset.taskId;
            editForm.action = `/tasks/update/${taskId}`;
            if (editModalTitle) {
                editModalTitle.textContent = `Edit Task #${taskId}`;
            }

            document.getElementById("editTitle").value = btn.dataset.title || "";
            document.getElementById("editDescription").value = btn.dataset.description || "";
            document.getElementById("editCategory").value = btn.dataset.category || "Study";
            document.getElementById("editPriority").value = btn.dataset.priority || "Medium";
            document.getElementById("editDueDate").value = btn.dataset.dueDate || "";
            document.getElementById("editStatus").value = btn.dataset.status || "Pending";

            openModal("editTaskModal");
        });
    });

    // Populate Delete Confirmation Modal
    const deleteForm = document.getElementById("deleteTaskForm");
    const deleteConfirmText = document.getElementById("deleteConfirmText");
    document.querySelectorAll(".js-delete-task").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (!deleteForm) return;
            const taskId = btn.dataset.taskId;
            const title = btn.dataset.title || "this task";
            deleteForm.action = `/tasks/delete/${taskId}`;
            if (deleteConfirmText) {
                deleteConfirmText.textContent = `Are you sure you want to permanently delete Task #${taskId} ("${title}")?`;
            }
            openModal("deleteTaskModal");
        });
    });

    // Client-side validation for task forms (Add & Edit)
    document.querySelectorAll("form[data-validate-task]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            const titleInput = form.querySelector("input[name='title']");
            const dueDateInput = form.querySelector("input[name='due_date']");
            const errorBox = form.querySelector(".form-error-msg");

            const title = titleInput ? titleInput.value.trim() : "";
            const dueDate = dueDateInput ? dueDateInput.value.trim() : "";

            let errorMessage = "";
            if (!title) {
                errorMessage = "Please enter a task title before saving.";
            } else if (!/^\d{4}-\d{2}-\d{2}$/.test(dueDate)) {
                errorMessage = "Please choose a valid due date (YYYY-MM-DD).";
            }

            if (errorMessage) {
                event.preventDefault();
                if (errorBox) {
                    errorBox.textContent = errorMessage;
                    errorBox.hidden = false;
                }
            }
        });
    });

    // Auto-submit filter dropdowns on /tasks
    const filterForm = document.getElementById("taskFilterForm");
    if (filterForm) {
        filterForm.querySelectorAll(".auto-filter").forEach((selectEl) => {
            selectEl.addEventListener("change", () => {
                filterForm.submit();
            });
        });
    }

    // Dismissible flash alerts with automatic fade-out
    document.querySelectorAll(".flash-alert").forEach((alertEl) => {
        const closeBtn = alertEl.querySelector(".flash-close");
        if (closeBtn) {
            closeBtn.addEventListener("click", () => alertEl.remove());
        }
        setTimeout(() => {
            if (alertEl.parentElement) {
                alertEl.style.opacity = "0";
                alertEl.style.transition = "opacity 0.25s ease";
                setTimeout(() => alertEl.remove(), 260);
            }
        }, 5500);
    });
});
