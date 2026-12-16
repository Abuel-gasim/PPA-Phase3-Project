from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import hashlib
from typing import List


# ==============================================================================
# 1. USER (FR1 - Account & Profile)
# ==============================================================================
class User:
    """Represents a registered student user with hashed password & 5-attempt lock."""

    MAX_FAILED_ATTEMPTS = 5

    def __init__(
        self,
        user_id: int,
        full_name: str,
        email: str,
        password_hash: str,
        failed_login_attempts: int = 0,
        is_locked: bool = False,
    ):
        self._user_id = user_id
        self._full_name = full_name
        self._email = email.lower().strip()
        self._password_hash = password_hash
        self._failed_login_attempts = failed_login_attempts
        self._is_locked = is_locked

    @staticmethod
    def hash_password(raw_password: str) -> str:
        return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def email(self) -> str:
        return self._email

    @property
    def failed_login_attempts(self) -> int:
        return self._failed_login_attempts

    @property
    def is_locked(self) -> bool:
        return self._is_locked

    def verify_password(self, raw_password: str) -> bool:
        return self._password_hash == self.hash_password(raw_password)

    def record_failed_login(self) -> int:
        self._failed_login_attempts += 1
        if self._failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
            self._is_locked = True
        return self._failed_login_attempts

    def reset_failed_logins(self) -> None:
        self._failed_login_attempts = 0

    def update_profile(self, full_name: str, email: str) -> bool:
        if not full_name.strip() or "@" not in email:
            return False
        self._full_name = full_name.strip()
        self._email = email.lower().strip()
        return True

    def change_password(self, old_pass: str, new_pass: str) -> bool:
        if not self.verify_password(old_pass) or len(new_pass) < 8:
            return False
        self._password_hash = self.hash_password(new_pass)
        return True

    def to_dict(self) -> dict:
        return {
            "user_id": self._user_id,
            "full_name": self._full_name,
            "email": self._email,
            "password_hash": self._password_hash,
            "failed_login_attempts": self._failed_login_attempts,
            "is_locked": self._is_locked,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(**data)


# ==============================================================================
# 2. SCHEDULE ITEM (Abstract Base Class - Abstraction & Encapsulation)
# ==============================================================================
class ScheduleItem(ABC):
    """Abstract parent class for Appointment and Task (OOP: Abstraction & Inheritance)."""

    def __init__(self, item_id: int, user_id: int, title: str, description: str, date: str):
        self._item_id = item_id
        self._user_id = user_id
        self._title = title
        self._description = description
        self._date = date  # YYYY-MM-DD

    @property
    def item_id(self) -> int:
        return self._item_id

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        if not value or not value.strip():
            raise ValueError("Title cannot be empty.")
        self._title = value.strip()

    @property
    def description(self) -> str:
        return self._description

    @property
    def date(self) -> str:
        return self._date

    @abstractmethod
    def validate(self) -> bool:
        pass

    @abstractmethod
    def get_details(self) -> str:
        pass

    @abstractmethod
    def to_dict(self) -> dict:
        pass


# ==============================================================================
# 3. APPOINTMENT (Inherits ScheduleItem - FR2)
# ==============================================================================
class Appointment(ScheduleItem):
    """Represents a scheduled appointment with time-conflict detection."""

    def __init__(
        self,
        item_id: int,
        user_id: int,
        title: str,
        description: str,
        date: str,
        start_time: str,
        end_time: str,
        location: str = "",
        status: str = "Scheduled",
    ):
        super().__init__(item_id, user_id, title, description, date)
        self._start_time = start_time  # HH:MM
        self._end_time = end_time
        self._location = location
        self._status = status

    @property
    def start_time(self) -> str:
        return self._start_time

    @property
    def end_time(self) -> str:
        return self._end_time

    @property
    def location(self) -> str:
        return self._location

    @property
    def status(self) -> str:
        return self._status

    def validate(self) -> bool:
        if not self._title or not self._title.strip():
            return False
        try:
            datetime.strptime(self._date, "%Y-%m-%d")
            t_start = datetime.strptime(self._start_time, "%H:%M")
            t_end = datetime.strptime(self._end_time, "%H:%M")
        except ValueError:
            return False
        return t_end > t_start

    def check_conflict(self, other: "Appointment") -> bool:
        if self._status == "Cancelled" or other.status == "Cancelled":
            return False
        if self._item_id == other.item_id or self._date != other.date:
            return False
        return self._start_time < other.end_time and other.start_time < self._end_time

    def reschedule(self, new_date: str, new_start: str, new_end: str) -> bool:
        old = (self._date, self._start_time, self._end_time)
        self._date, self._start_time, self._end_time = new_date, new_start, new_end
        if not self.validate():
            self._date, self._start_time, self._end_time = old
            return False
        self._status = "Scheduled"
        return True

    def cancel(self) -> None:
        self._status = "Cancelled"

    def get_details(self) -> str:
        loc = f" | Location: {self._location}" if self._location else ""
        return (
            f"[Appointment #{self._item_id}] {self._title} | Date: {self._date} "
            f"({self._start_time}-{self._end_time}){loc} | Status: {self._status}"
        )

    def to_dict(self) -> dict:
        return {
            "item_id": self._item_id,
            "user_id": self._user_id,
            "title": self._title,
            "description": self._description,
            "date": self._date,
            "start_time": self._start_time,
            "end_time": self._end_time,
            "location": self._location,
            "status": self._status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Appointment":
        return cls(**data)


# ==============================================================================
# 4. TASK (Inherits ScheduleItem - FR2)
# ==============================================================================
class Task(ScheduleItem):
    """Represents a user task with priority and automatic Overdue detection."""

    VALID_PRIORITIES = ("Low", "Medium", "High")
    VALID_STATUSES = ("To-Do", "In Progress", "Done", "Overdue")

    def __init__(
        self,
        item_id: int,
        user_id: int,
        title: str,
        description: str,
        due_date: str,
        priority: str = "Medium",
        status: str = "To-Do",
    ):
        super().__init__(item_id, user_id, title, description, due_date)
        self._priority = priority
        self._status = status

    @property
    def due_date(self) -> str:
        return self._date

    @property
    def priority(self) -> str:
        return self._priority

    @property
    def status(self) -> str:
        return self._status

    def validate(self) -> bool:
        if not self._title or not self._title.strip():
            return False
        if self._priority not in self.VALID_PRIORITIES or self._status not in self.VALID_STATUSES:
            return False
        try:
            datetime.strptime(self._date, "%Y-%m-%d")
        except ValueError:
            return False
        return True

    def update_status(self, new_status: str) -> None:
        if new_status not in self.VALID_STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        self._status = new_status

    def check_overdue(self, current_date: str = None) -> bool:
        if self._status == "Done":
            return False
        today_str = current_date or datetime.now().strftime("%Y-%m-%d")
        if self._date < today_str:
            self._status = "Overdue"
            return True
        return False

    def get_details(self) -> str:
        return (
            f"[Task #{self._item_id}] {self._title} | Due: {self._date} "
            f"| Priority: {self._priority} | Status: {self._status}"
        )

    def to_dict(self) -> dict:
        return {
            "item_id": self._item_id,
            "user_id": self._user_id,
            "title": self._title,
            "description": self._description,
            "due_date": self._date,
            "priority": self._priority,
            "status": self._status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(**data)


# ==============================================================================
# 5. PERSONAL GOAL (FR3)
# ==============================================================================
class PersonalGoal:
    """Represents a personal goal with 0-100% progress and auto status transitions."""

    def __init__(
        self,
        goal_id: int,
        user_id: int,
        title: str,
        target_date: str,
        progress: int = 0,
        status: str = "NotStarted",
    ):
        self._goal_id = goal_id
        self._user_id = user_id
        self._title = title
        self._target_date = target_date
        self._progress = progress
        self._status = status

    @property
    def goal_id(self) -> int:
        return self._goal_id

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def target_date(self) -> str:
        return self._target_date

    @property
    def progress(self) -> int:
        return self._progress

    @property
    def status(self) -> str:
        return self._status

    def validate(self) -> bool:
        if not self._title or not self._title.strip():
            return False
        if not (0 <= self._progress <= 100):
            return False
        try:
            datetime.strptime(self._target_date, "%Y-%m-%d")
        except ValueError:
            return False
        return True

    def update_progress(self, percentage: int) -> bool:
        if not isinstance(percentage, int) or percentage < 0 or percentage > 100:
            return False
        self._progress = percentage
        if percentage == 0:
            self._status = "NotStarted"
        elif percentage == 100:
            self._status = "Completed"
        else:
            self._status = "Active"
        return True

    def reset_progress(self) -> None:
        self._progress = 0
        self._status = "NotStarted"

    def get_details(self) -> str:
        return (
            f"[Goal #{self._goal_id}] {self._title} | Target: {self._target_date} "
            f"| Progress: {self._progress}% | Status: {self._status}"
        )

    def to_dict(self) -> dict:
        return {
            "goal_id": self._goal_id,
            "user_id": self._user_id,
            "title": self._title,
            "target_date": self._target_date,
            "progress": self._progress,
            "status": self._status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PersonalGoal":
        return cls(**data)


# ==============================================================================
# 6. EVENT (FR4)
# ==============================================================================
class Event:
    """Represents a personal or social event with optional reminder."""

    def __init__(
        self,
        event_id: int,
        user_id: int,
        title: str,
        event_type: str,
        event_date: str,
        event_time: str,
        reminder_enabled: bool = False,
        reminder_time: str = "",
    ):
        self._event_id = event_id
        self._user_id = user_id
        self._title = title
        self._event_type = event_type
        self._event_date = event_date
        self._event_time = event_time
        self._reminder_enabled = reminder_enabled
        self._reminder_time = reminder_time

    @property
    def event_id(self) -> int:
        return self._event_id

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def event_date(self) -> str:
        return self._event_date

    @property
    def event_time(self) -> str:
        return self._event_time

    @property
    def reminder_enabled(self) -> bool:
        return self._reminder_enabled

    @property
    def reminder_time(self) -> str:
        return self._reminder_time

    def validate(self) -> bool:
        if not self._title or not self._title.strip():
            return False
        try:
            datetime.strptime(self._event_date, "%Y-%m-%d")
            datetime.strptime(self._event_time, "%H:%M")
        except ValueError:
            return False
        return True

    def set_reminder(self, reminder_time: str) -> None:
        self._reminder_enabled = True
        self._reminder_time = reminder_time.strip()

    def get_details(self) -> str:
        rem = f" | Reminder: {self._reminder_time}" if self._reminder_enabled else " | Reminder: Off"
        return (
            f"[Event #{self._event_id}] {self._title} ({self._event_type}) | "
            f"{self._event_date} at {self._event_time}{rem}"
        )

    def to_dict(self) -> dict:
        return {
            "event_id": self._event_id,
            "user_id": self._user_id,
            "title": self._title,
            "event_type": self._event_type,
            "event_date": self._event_date,
            "event_time": self._event_time,
            "reminder_enabled": self._reminder_enabled,
            "reminder_time": self._reminder_time,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        return cls(**data)


# ==============================================================================
# 7 & 8. EXPENSE & BUDGET (FR5 - EGP Currency & 80% Threshold Alert)
# ==============================================================================
class Expense:
    """Represents a manual expense entry in EGP."""

    def __init__(
        self,
        expense_id: int,
        user_id: int,
        amount: float,
        category: str,
        expense_date: str,
        note: str = "",
    ):
        self._expense_id = expense_id
        self._user_id = user_id
        self._amount = float(amount)
        self._category = category.strip()
        self._expense_date = expense_date.strip()
        self._note = (note or "").strip()

    @property
    def expense_id(self) -> int:
        return self._expense_id

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def category(self) -> str:
        return self._category

    @property
    def expense_date(self) -> str:
        return self._expense_date

    def validate_amount(self) -> bool:
        if self._amount <= 0 or not self._category:
            return False
        try:
            datetime.strptime(self._expense_date, "%Y-%m-%d")
        except ValueError:
            return False
        return True

    def get_details(self) -> str:
        note_str = f" | Note: {self._note}" if self._note else ""
        return (
            f"[Expense #{self._expense_id}] {self._amount:.2f} EGP | "
            f"Category: {self._category} | Date: {self._expense_date}{note_str}"
        )

    def to_dict(self) -> dict:
        return {
            "expense_id": self._expense_id,
            "user_id": self._user_id,
            "amount": self._amount,
            "category": self._category,
            "expense_date": self._expense_date,
            "note": self._note,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        return cls(**data)


class Budget:
    """Represents a spending budget in EGP with default 80% warning threshold."""

    def __init__(
        self,
        budget_id: int,
        user_id: int,
        category: str,
        period: str,
        limit_amount: float,
        alert_threshold: float = 80.0,
    ):
        self._budget_id = budget_id
        self._user_id = user_id
        self._category = category.strip()
        self._period = period.strip()
        self._limit_amount = float(limit_amount)
        self._alert_threshold = float(alert_threshold)

    @property
    def budget_id(self) -> int:
        return self._budget_id

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def category(self) -> str:
        return self._category

    @property
    def period(self) -> str:
        return self._period

    @property
    def limit_amount(self) -> float:
        return self._limit_amount

    @property
    def alert_threshold(self) -> float:
        return self._alert_threshold

    def validate(self) -> bool:
        return (
            bool(self._category)
            and bool(self._period)
            and self._limit_amount > 0
            and 1 <= self._alert_threshold <= 100
        )

    def calculate_total_spent(self, expenses: List[Expense]) -> float:
        return sum(
            e.amount
            for e in expenses
            if e.user_id == self._user_id and e.category.lower() == self._category.lower()
        )

    def get_remaining_budget(self, expenses: List[Expense]) -> float:
        return self._limit_amount - self.calculate_total_spent(expenses)

    def check_threshold(self, expenses: List[Expense]) -> str:
        total_spent = self.calculate_total_spent(expenses)
        if total_spent > self._limit_amount:
            return "EXCEEDED"
        percentage = (total_spent / self._limit_amount) * 100 if self._limit_amount > 0 else 0
        if percentage >= self._alert_threshold:
            return "WARNING"
        return "OK"

    def to_dict(self) -> dict:
        return {
            "budget_id": self._budget_id,
            "user_id": self._user_id,
            "category": self._category,
            "period": self._period,
            "limit_amount": self._limit_amount,
            "alert_threshold": self._alert_threshold,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Budget":
        return cls(**data)


# ==============================================================================
# 9. NOTIFICATION SERVICE (SOLID: ISP & DIP via INotifier)
# ==============================================================================
class INotifier(ABC):
    """Abstract interface for notifications (SOLID: Open/Closed & Dependency Inversion)."""

    @abstractmethod
    def schedule_reminder(self, event: Event) -> str:
        pass

    @abstractmethod
    def send_alert(self, user: User, message: str) -> str:
        pass


class NotificationService(INotifier):
    """In-app notification service for event reminders, conflict warnings, and budget alerts."""

    def __init__(self, service_id: int = 1):
        self._service_id = service_id
        self._sent_notifications: List[str] = []

    @property
    def sent_notifications(self) -> List[str]:
        return list(self._sent_notifications)

    def schedule_reminder(self, event: Event) -> str:
        msg = (
            f"[REMINDER SCHEDULED] Event '{event.title}' on {event.event_date} "
            f"at {event.event_time} (Alert: {event.reminder_time})"
        )
        self._sent_notifications.append(msg)
        return msg

    def send_alert(self, user: User, message: str) -> str:
        msg = f"[ALERT for {user.full_name}] {message}"
        self._sent_notifications.append(msg)
        return msg


# ==============================================================================
# 10. DASHBOARD (FR6 - Summary & Period/Category Filters)
# ==============================================================================
class Dashboard:
    """Builds and filters the Personal Dashboard summary."""

    def __init__(self, filter_period: str = "All", filter_category: str = ""):
        self._filter_period = filter_period
        self._filter_category = filter_category

    def filter_data(self, period: str = "All", category: str = "") -> None:
        self._filter_period = period or "All"
        self._filter_category = (category or "").strip()

    def _date_in_period(self, date_str: str, reference_date: datetime = None) -> bool:
        if self._filter_period == "All":
            return True
        ref = reference_date or datetime.now()
        try:
            item_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return False
        ref_date = ref.date()
        if self._filter_period == "Today":
            return item_date == ref_date
        if self._filter_period == "This Week":
            return ref_date <= item_date <= ref_date + timedelta(days=7)
        if self._filter_period == "This Month":
            return item_date.year == ref_date.year and item_date.month == ref_date.month
        return True

    def get_summary(
        self,
        appointments: List[Appointment],
        tasks: List[Task],
        goals: List[PersonalGoal],
        events: List[Event],
        budgets: List[Budget],
        expenses: List[Expense],
        reference_date: datetime = None,
    ) -> dict:
        upcoming_appts = [
            a for a in appointments
            if a.status == "Scheduled" and self._date_in_period(a.date, reference_date)
        ]
        pending_tasks = [
            t for t in tasks
            if t.status != "Done" and self._date_in_period(t.due_date, reference_date)
        ]
        upcoming_events = [
            ev for ev in events
            if self._date_in_period(ev.event_date, reference_date)
        ]
        active_goals = [g for g in goals if g.status != "Completed"]

        filtered_budgets = budgets
        filtered_expenses = [
            e for e in expenses if self._date_in_period(e.expense_date, reference_date)
        ]
        if self._filter_category:
            cat = self._filter_category.lower()
            filtered_budgets = [b for b in budgets if b.category.lower() == cat]
            filtered_expenses = [e for e in filtered_expenses if e.category.lower() == cat]

        budget_summaries = []
        for b in filtered_budgets:
            spent = b.calculate_total_spent(filtered_expenses)
            budget_summaries.append({
                "category": b.category,
                "period": b.period,
                "limit": b.limit_amount,
                "spent": spent,
                "remaining": b.limit_amount - spent,
                "status": b.check_threshold(filtered_expenses),
            })

        return {
            "filter_period": self._filter_period,
            "filter_category": self._filter_category or "All",
            "upcoming_appointments": upcoming_appts,
            "pending_tasks": pending_tasks,
            "active_goals": active_goals,
            "upcoming_events": upcoming_events,
            "budgets": budget_summaries,
            "total_expenses": sum(e.amount for e in filtered_expenses),
        }
