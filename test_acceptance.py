from datetime import datetime
import os
import tempfile
import unittest

from storage import JsonStorage
from models import NotificationService, ScheduleItem
from controllers import (
    AuthController,
    DashboardController,
    EventController,
    FinanceController,
    GoalController,
    ScheduleController,
)


class TestPAAAcceptance(unittest.TestCase):
    """Automated unit tests verifying all 6 Acceptance Tests (AT1-AT6) from Section 10."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.storage = JsonStorage(os.path.join(self.tmp_dir.name, "test_paa.json"))
        self.notifier = NotificationService()

        self.auth = AuthController(self.storage)
        self.schedule = ScheduleController(self.storage, self.notifier)
        self.goals = GoalController(self.storage)
        self.events = EventController(self.storage, self.notifier)
        self.finance = FinanceController(self.storage, self.notifier)
        self.dashboard = DashboardController(self.schedule, self.goals, self.events, self.finance)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def _login_user(self):
        self.auth.register("Ali Hassan", "ali@cu.edu.eg", "SecurePass123")
        self.auth.login("ali@cu.edu.eg", "SecurePass123")
        return self.auth.current_user

    # AT1 (FR1): Register, Login, Profile Update, Password Change & 5-Attempt Lock
    def test_AT1_account_and_profile(self):
        ok, _ = self.auth.register("Abuelgasim Anas", "anas@cu.edu.eg", "Password123")
        self.assertTrue(ok)
        ok, _ = self.auth.login("anas@cu.edu.eg", "Password123")
        self.assertTrue(ok)

        ok, _ = self.auth.update_profile("Abuelgasim A.", "anas@cu.edu.eg")
        self.assertTrue(ok)
        self.assertEqual(self.auth.current_user.full_name, "Abuelgasim A.")

        ok, _ = self.auth.change_password("Password123", "NewPass4567")
        self.assertTrue(ok)
        self.auth.logout()

        # 5 failed attempts lock the account
        for _ in range(5):
            ok, msg = self.auth.login("anas@cu.edu.eg", "WrongPass")
            self.assertFalse(ok)
        self.assertIn("locked", msg.lower())

    # AT2 (FR2): Appointment Overlap Warning + Task Priority, Status & Auto-Overdue
    def test_AT2_appointments_and_tasks(self):
        user = self._login_user()

        ok, _, appt1 = self.schedule.create_appointment(
            user, "SE Lecture", "Room 101", "2026-12-20", "14:00", "15:00", "FCAI"
        )
        self.assertTrue(ok)
        self.assertIsInstance(appt1, ScheduleItem)

        # Overlapping appointment triggers warning
        ok, msg, _ = self.schedule.create_appointment(
            user, "Team Meeting", "", "2026-12-20", "14:30", "15:30"
        )
        self.assertFalse(ok)
        self.assertIn("Schedule Conflict Warning", msg)

        # Task creation & status update
        ok, _, task = self.schedule.create_task(user.user_id, "Phase 3", "", "2026-12-16", "High")
        self.assertTrue(ok)
        self.schedule.update_task_status(user.user_id, task.item_id, "Done")
        self.assertEqual(self.schedule.get_user_tasks(user.user_id, "2026-12-12")[0].status, "Done")

        # Past-due task automatically becomes Overdue
        ok, _, overdue = self.schedule.create_task(
            user.user_id, "Old Task", "", "2026-12-01", "Medium", current_date="2026-12-12"
        )
        self.assertTrue(ok)
        self.assertEqual(overdue.status, "Overdue")

        # Polymorphism check
        details = [item.get_details() for item in (appt1, overdue)]
        self.assertIn("[Appointment", details[0])
        self.assertIn("[Task", details[1])

    # AT3 (FR3): Personal Goal Progress 0% -> 50% -> 100%
    def test_AT3_personal_goals(self):
        user = self._login_user()
        ok, _, goal = self.goals.create_goal(user.user_id, "Learn Python", "2026-12-30")
        self.assertTrue(ok)
        self.assertEqual(goal.status, "NotStarted")

        ok, _, g50 = self.goals.update_goal_progress(user.user_id, goal.goal_id, 50)
        self.assertTrue(ok)
        self.assertEqual(g50.status, "Active")

        ok, _, g100 = self.goals.update_goal_progress(user.user_id, goal.goal_id, 100)
        self.assertTrue(ok)
        self.assertEqual(g100.status, "Completed")

    # AT4 (FR4): Event & Reminder Notification
    def test_AT4_events_and_reminders(self):
        user = self._login_user()
        ok, msg, ev = self.events.create_event(
            user.user_id, "Family Birthday", "Birthday", "2026-12-25", "19:00", True, "1 hour before"
        )
        self.assertTrue(ok)
        self.assertTrue(ev.reminder_enabled)
        self.assertIn("REMINDER SCHEDULED", msg)

    # AT5 (FR5): EGP Budget, Remaining Balance & 80% / >100% Alerts
    def test_AT5_budget_and_expenses(self):
        user = self._login_user()
        self.finance.set_budget(user.user_id, "Food", "Monthly", 1000.0)

        ok, _, summary = self.finance.add_expense(user, 850.0, "Food", "2026-12-12", "Groceries")
        self.assertTrue(ok)
        self.assertAlmostEqual(summary["remaining"], 150.0)
        self.assertEqual(summary["alert_status"], "WARNING")

        ok, _, summary2 = self.finance.add_expense(user, 200.0, "Food", "2026-12-12", "Dinner")
        self.assertTrue(ok)
        self.assertEqual(summary2["alert_status"], "EXCEEDED")

    # AT6 (FR6): Dashboard Summary & Period/Category Filters
    def test_AT6_dashboard_and_filters(self):
        user = self._login_user()
        ref = datetime(2026, 12, 12)
        self.schedule.create_appointment(user, "Doctor", "", "2026-12-14", "10:00", "11:00")
        self.schedule.create_task(user.user_id, "Study SE", "", "2026-12-15", "High")
        self.goals.create_goal(user.user_id, "Read Books", "2026-12-31", 20)
        self.events.create_event(user.user_id, "Party", "Social", "2026-12-16", "18:00")
        self.finance.set_budget(user.user_id, "Food", "Monthly", 1000.0)
        self.finance.set_budget(user.user_id, "Transport", "Monthly", 500.0)
        self.finance.add_expense(user, 300.0, "Food", "2026-12-12")
        self.finance.add_expense(user, 100.0, "Transport", "2026-12-12")

        res = self.dashboard.load_dashboard(user.user_id, "This Week", "Food", ref)
        self.assertEqual(len(res["upcoming_appointments"]), 1)
        self.assertEqual(len(res["budgets"]), 1)
        self.assertAlmostEqual(res["total_expenses"], 300.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
