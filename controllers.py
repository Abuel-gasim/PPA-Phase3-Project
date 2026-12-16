from datetime import datetime
from typing import List, Optional, Tuple

from models import (
    Appointment,
    Budget,
    Dashboard,
    Event,
    Expense,
    INotifier,
    PersonalGoal,
    Task,
    User,
)
from storage import IStorage


# ------------------------------------------------------------------------------
# 1. AuthController (FR1)
# ------------------------------------------------------------------------------
class AuthController:
    """Handles registration, login, 5-attempt lock, profile update, and password change."""

    def __init__(self, storage: IStorage):
        self._storage = storage
        self._current_user: Optional[User] = None

    @property
    def current_user(self) -> Optional[User]:
        return self._current_user

    def _get_users(self):
        data = self._storage.load_all()
        return [User.from_dict(u) for u in data["users"]], data

    def _save_users(self, users: List[User], data: dict):
        data["users"] = [u.to_dict() for u in users]
        self._storage.save_all(data)

    def register(self, full_name: str, email: str, password: str) -> Tuple[bool, str]:
        if not full_name.strip() or "@" not in email:
            return False, "Invalid name or email format."
        if len(password) < 8:
            return False, "Password must be at least 8 characters long."

        users, data = self._get_users()
        norm_email = email.lower().strip()
        if any(u.email == norm_email for u in users):
            return False, "This email is already registered."

        new_id = max((u.user_id for u in users), default=0) + 1
        user = User(new_id, full_name.strip(), norm_email, User.hash_password(password))
        users.append(user)
        self._save_users(users, data)
        return True, f"Account created successfully for {user.full_name}."

    def login(self, email: str, password: str) -> Tuple[bool, str]:
        users, data = self._get_users()
        user = next((u for u in users if u.email == email.lower().strip()), None)

        if user is None:
            return False, "Invalid email or password."
        if user.is_locked:
            return False, "Account is locked due to 5 consecutive failed login attempts."

        if user.verify_password(password):
            user.reset_failed_logins()
            self._save_users(users, data)
            self._current_user = user
            return True, f"Welcome back, {user.full_name}!"

        attempts = user.record_failed_login()
        self._save_users(users, data)
        if user.is_locked:
            return False, "Account locked after 5 consecutive failed login attempts."
        return False, f"Invalid email or password. ({User.MAX_FAILED_ATTEMPTS - attempts} attempt(s) left)"

    def logout(self) -> None:
        self._current_user = None

    def update_profile(self, full_name: str, email: str) -> Tuple[bool, str]:
        if not self._current_user:
            return False, "Please log in first."
        users, data = self._get_users()
        norm_email = email.lower().strip()
        if any(u.email == norm_email and u.user_id != self._current_user.user_id for u in users):
            return False, "Email is already used by another account."

        target = next(u for u in users if u.user_id == self._current_user.user_id)
        if not target.update_profile(full_name, norm_email):
            return False, "Invalid profile details."
        self._save_users(users, data)
        self._current_user = target
        return True, "Profile updated successfully."

    def change_password(self, old_password: str, new_password: str) -> Tuple[bool, str]:
        if not self._current_user:
            return False, "Please log in first."
        users, data = self._get_users()
        target = next(u for u in users if u.user_id == self._current_user.user_id)
        if not target.change_password(old_password, new_password):
            return False, "Old password is incorrect or new password is shorter than 8 characters."
        self._save_users(users, data)
        self._current_user = target
        return True, "Password changed successfully."


# ------------------------------------------------------------------------------
# 2. ScheduleController (FR2 - Appointments & Tasks)
# ------------------------------------------------------------------------------
class ScheduleController:
    """Handles Appointments (overlap warnings) and Tasks (priority & auto-Overdue)."""

    def __init__(self, storage: IStorage, notifier: INotifier):
        self._storage = storage
        self._notifier = notifier

    # --- Appointments ---
    def get_user_appointments(self, user_id: int) -> List[Appointment]:
        data = self._storage.load_all()
        return [Appointment.from_dict(a) for a in data["appointments"] if a["user_id"] == user_id]

    def create_appointment(
        self,
        user: User,
        title: str,
        description: str,
        date: str,
        start_time: str,
        end_time: str,
        location: str = "",
        force_save: bool = False,
    ) -> Tuple[bool, str, Optional[Appointment]]:
        data = self._storage.load_all()
        all_appts = [Appointment.from_dict(a) for a in data["appointments"]]
        new_id = max((a.item_id for a in all_appts), default=0) + 1

        appt = Appointment(new_id, user.user_id, title, description, date, start_time, end_time, location)
        if not appt.validate():
            return False, "Invalid appointment details (date YYYY-MM-DD and start < end HH:MM).", None

        conflict = next((ex for ex in all_appts if ex.user_id == user.user_id and appt.check_conflict(ex)), None)
        if conflict and not force_save:
            warning = (
                f"Schedule Conflict Warning: Overlaps with '{conflict.title}' "
                f"({conflict.date} {conflict.start_time}-{conflict.end_time})."
            )
            self._notifier.send_alert(user, warning)
            return False, warning, appt

        all_appts.append(appt)
        data["appointments"] = [a.to_dict() for a in all_appts]
        self._storage.save_all(data)
        return True, "Appointment saved successfully.", appt

    def cancel_appointment(self, user_id: int, appt_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        all_appts = [Appointment.from_dict(a) for a in data["appointments"]]
        target = next((a for a in all_appts if a.item_id == appt_id and a.user_id == user_id), None)
        if not target:
            return False, "Appointment not found."
        target.cancel()
        data["appointments"] = [a.to_dict() for a in all_appts]
        self._storage.save_all(data)
        return True, "Appointment cancelled."

    def delete_appointment(self, user_id: int, appt_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        before = len(data["appointments"])
        data["appointments"] = [
            a for a in data["appointments"] if not (a["item_id"] == appt_id and a["user_id"] == user_id)
        ]
        if len(data["appointments"]) == before:
            return False, "Appointment not found."
        self._storage.save_all(data)
        return True, "Appointment deleted."

    # --- Tasks ---
    def get_user_tasks(self, user_id: int, current_date: str = None) -> List[Task]:
        data = self._storage.load_all()
        all_tasks = [Task.from_dict(t) for t in data["tasks"]]
        changed = False
        user_tasks = []
        for t in all_tasks:
            if t.user_id == user_id:
                if t.check_overdue(current_date):
                    changed = True
                user_tasks.append(t)
        if changed:
            data["tasks"] = [t.to_dict() for t in all_tasks]
            self._storage.save_all(data)
        return user_tasks

    def create_task(
        self,
        user_id: int,
        title: str,
        description: str,
        due_date: str,
        priority: str = "Medium",
        status: str = "To-Do",
        current_date: str = None,
    ) -> Tuple[bool, str, Optional[Task]]:
        data = self._storage.load_all()
        all_tasks = [Task.from_dict(t) for t in data["tasks"]]
        new_id = max((t.item_id for t in all_tasks), default=0) + 1

        task = Task(new_id, user_id, title, description, due_date, priority, status)
        if not task.validate():
            return False, "Invalid task details (title, date YYYY-MM-DD, priority Low/Medium/High).", None

        task.check_overdue(current_date)
        all_tasks.append(task)
        data["tasks"] = [t.to_dict() for t in all_tasks]
        self._storage.save_all(data)
        return True, "Task saved successfully.", task

    def update_task_status(self, user_id: int, task_id: int, new_status: str) -> Tuple[bool, str]:
        data = self._storage.load_all()
        all_tasks = [Task.from_dict(t) for t in data["tasks"]]
        target = next((t for t in all_tasks if t.item_id == task_id and t.user_id == user_id), None)
        if not target:
            return False, "Task not found."
        try:
            target.update_status(new_status)
        except ValueError as err:
            return False, str(err)
        data["tasks"] = [t.to_dict() for t in all_tasks]
        self._storage.save_all(data)
        return True, f"Task status updated to '{new_status}'."

    def delete_task(self, user_id: int, task_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        before = len(data["tasks"])
        data["tasks"] = [
            t for t in data["tasks"] if not (t["item_id"] == task_id and t["user_id"] == user_id)
        ]
        if len(data["tasks"]) == before:
            return False, "Task not found."
        self._storage.save_all(data)
        return True, "Task deleted."


# ------------------------------------------------------------------------------
# 3. GoalController (FR3)
# ------------------------------------------------------------------------------
class GoalController:
    """Handles personal goal creation, progress updates (0-100%), and deletion."""

    def __init__(self, storage: IStorage):
        self._storage = storage

    def get_user_goals(self, user_id: int) -> List[PersonalGoal]:
        data = self._storage.load_all()
        return [PersonalGoal.from_dict(g) for g in data["goals"] if g["user_id"] == user_id]

    def create_goal(
        self, user_id: int, title: str, target_date: str, initial_progress: int = 0
    ) -> Tuple[bool, str, Optional[PersonalGoal]]:
        data = self._storage.load_all()
        all_goals = [PersonalGoal.from_dict(g) for g in data["goals"]]
        new_id = max((g.goal_id for g in all_goals), default=0) + 1

        goal = PersonalGoal(new_id, user_id, title, target_date)
        if not goal.update_progress(initial_progress) or not goal.validate():
            return False, "Invalid goal details (title, date YYYY-MM-DD, progress 0-100).", None

        all_goals.append(goal)
        data["goals"] = [g.to_dict() for g in all_goals]
        self._storage.save_all(data)
        return True, "Personal goal created successfully.", goal

    def update_goal_progress(self, user_id: int, goal_id: int, percentage: int) -> Tuple[bool, str, Optional[PersonalGoal]]:
        data = self._storage.load_all()
        all_goals = [PersonalGoal.from_dict(g) for g in data["goals"]]
        target = next((g for g in all_goals if g.goal_id == goal_id and g.user_id == user_id), None)
        if not target:
            return False, "Goal not found.", None
        if not target.update_progress(percentage):
            return False, "Progress must be an integer between 0 and 100.", None

        data["goals"] = [g.to_dict() for g in all_goals]
        self._storage.save_all(data)
        return True, f"Goal updated: {target.progress}% ({target.status}).", target

    def delete_goal(self, user_id: int, goal_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        before = len(data["goals"])
        data["goals"] = [
            g for g in data["goals"] if not (g["goal_id"] == goal_id and g["user_id"] == user_id)
        ]
        if len(data["goals"]) == before:
            return False, "Goal not found."
        self._storage.save_all(data)
        return True, "Goal deleted."


# ------------------------------------------------------------------------------
# 4. EventController (FR4)
# ------------------------------------------------------------------------------
class EventController:
    """Handles personal/social events and reminder registration."""

    def __init__(self, storage: IStorage, notifier: INotifier):
        self._storage = storage
        self._notifier = notifier

    def get_user_events(self, user_id: int) -> List[Event]:
        data = self._storage.load_all()
        return [Event.from_dict(ev) for ev in data["events"] if ev["user_id"] == user_id]

    def create_event(
        self,
        user_id: int,
        title: str,
        event_type: str,
        event_date: str,
        event_time: str,
        reminder_enabled: bool = False,
        reminder_time: str = "",
    ) -> Tuple[bool, str, Optional[Event]]:
        data = self._storage.load_all()
        all_events = [Event.from_dict(ev) for ev in data["events"]]
        new_id = max((ev.event_id for ev in all_events), default=0) + 1

        event = Event(new_id, user_id, title, event_type or "General", event_date, event_time)
        if reminder_enabled:
            event.set_reminder(reminder_time or "1 hour before")
        if not event.validate():
            return False, "Invalid event details (date YYYY-MM-DD, time HH:MM).", None

        all_events.append(event)
        data["events"] = [ev.to_dict() for ev in all_events]
        self._storage.save_all(data)

        msg = "Event saved successfully."
        if event.reminder_enabled:
            msg += " " + self._notifier.schedule_reminder(event)
        return True, msg, event

    def delete_event(self, user_id: int, event_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        before = len(data["events"])
        data["events"] = [
            ev for ev in data["events"] if not (ev["event_id"] == event_id and ev["user_id"] == user_id)
        ]
        if len(data["events"]) == before:
            return False, "Event not found."
        self._storage.save_all(data)
        return True, "Event deleted."


# ------------------------------------------------------------------------------
# 5. FinanceController (FR5)
# ------------------------------------------------------------------------------
class FinanceController:
    """Handles Budgets and Expenses in EGP with 80% warning and >100% exceeded alerts."""

    def __init__(self, storage: IStorage, notifier: INotifier):
        self._storage = storage
        self._notifier = notifier

    def get_user_budgets(self, user_id: int) -> List[Budget]:
        data = self._storage.load_all()
        return [Budget.from_dict(b) for b in data["budgets"] if b["user_id"] == user_id]

    def get_user_expenses(self, user_id: int) -> List[Expense]:
        data = self._storage.load_all()
        return [Expense.from_dict(e) for e in data["expenses"] if e["user_id"] == user_id]

    def set_budget(
        self,
        user_id: int,
        category: str,
        period: str,
        limit_amount: float,
        alert_threshold: float = 80.0,
    ) -> Tuple[bool, str, Optional[Budget]]:
        data = self._storage.load_all()
        all_budgets = [Budget.from_dict(b) for b in data["budgets"]]

        existing = next(
            (
                b for b in all_budgets
                if b.user_id == user_id
                and b.category.lower() == category.strip().lower()
                and b.period.lower() == period.strip().lower()
            ),
            None,
        )
        new_id = existing.budget_id if existing else max((b.budget_id for b in all_budgets), default=0) + 1
        budget = Budget(new_id, user_id, category, period, limit_amount, alert_threshold)
        if not budget.validate():
            return False, "Invalid budget (limit must be > 0 EGP, threshold 1-100%).", None

        all_budgets = [b for b in all_budgets if b.budget_id != new_id]
        all_budgets.append(budget)
        data["budgets"] = [b.to_dict() for b in all_budgets]
        self._storage.save_all(data)
        return True, f"Budget set for '{budget.category}' ({budget.period}): {budget.limit_amount:.2f} EGP.", budget

    def add_expense(
        self, user: User, amount: float, category: str, expense_date: str, note: str = ""
    ) -> Tuple[bool, str, dict]:
        data = self._storage.load_all()
        all_expenses = [Expense.from_dict(e) for e in data["expenses"]]
        new_id = max((e.expense_id for e in all_expenses), default=0) + 1

        expense = Expense(new_id, user.user_id, amount, category, expense_date, note)
        if not expense.validate_amount():
            return False, "Invalid expense (amount > 0, valid date YYYY-MM-DD, category required).", {}

        all_expenses.append(expense)
        data["expenses"] = [e.to_dict() for e in all_expenses]
        self._storage.save_all(data)

        user_expenses = [e for e in all_expenses if e.user_id == user.user_id]
        matched_budget = next(
            (b for b in self.get_user_budgets(user.user_id) if b.category.lower() == expense.category.lower()),
            None,
        )

        summary = {
            "expense": expense,
            "total_spent": sum(e.amount for e in user_expenses if e.category.lower() == expense.category.lower()),
            "remaining": None,
            "alert_status": "NO_BUDGET",
            "alert_message": "",
        }

        if matched_budget:
            spent = matched_budget.calculate_total_spent(user_expenses)
            remaining = matched_budget.get_remaining_budget(user_expenses)
            status = matched_budget.check_threshold(user_expenses)
            summary.update({"total_spent": spent, "remaining": remaining, "alert_status": status})

            if status == "EXCEEDED":
                alert = (
                    f"BUDGET EXCEEDED for '{matched_budget.category}': "
                    f"Spent {spent:.2f} / {matched_budget.limit_amount:.2f} EGP "
                    f"(Overspent by {abs(remaining):.2f} EGP)."
                )
                self._notifier.send_alert(user, alert)
                summary["alert_message"] = alert
            elif status == "WARNING":
                pct = (spent / matched_budget.limit_amount) * 100
                alert = (
                    f"BUDGET WARNING for '{matched_budget.category}': "
                    f"Reached {pct:.1f}% ({spent:.2f} / {matched_budget.limit_amount:.2f} EGP). "
                    f"Remaining: {remaining:.2f} EGP."
                )
                self._notifier.send_alert(user, alert)
                summary["alert_message"] = alert

        return True, "Expense recorded successfully.", summary

    def delete_expense(self, user_id: int, expense_id: int) -> Tuple[bool, str]:
        data = self._storage.load_all()
        before = len(data["expenses"])
        data["expenses"] = [
            e for e in data["expenses"] if not (e["expense_id"] == expense_id and e["user_id"] == user_id)
        ]
        if len(data["expenses"]) == before:
            return False, "Expense not found."
        self._storage.save_all(data)
        return True, "Expense deleted."


# ------------------------------------------------------------------------------
# 6. DashboardController (FR6)
# ------------------------------------------------------------------------------
class DashboardController:
    """Loads and filters the Personal Dashboard summary."""

    def __init__(
        self,
        schedule_ctrl: ScheduleController,
        goal_ctrl: GoalController,
        event_ctrl: EventController,
        finance_ctrl: FinanceController,
    ):
        self._schedule = schedule_ctrl
        self._goals = goal_ctrl
        self._events = event_ctrl
        self._finance = finance_ctrl
        self._dashboard = Dashboard()

    def load_dashboard(
        self, user_id: int, period: str = "All", category: str = "", reference_date: datetime = None
    ) -> dict:
        self._dashboard.filter_data(period=period, category=category)
        return self._dashboard.get_summary(
            appointments=self._schedule.get_user_appointments(user_id),
            tasks=self._schedule.get_user_tasks(user_id),
            goals=self._goals.get_user_goals(user_id),
            events=self._events.get_user_events(user_id),
            budgets=self._finance.get_user_budgets(user_id),
            expenses=self._finance.get_user_expenses(user_id),
            reference_date=reference_date,
        )
